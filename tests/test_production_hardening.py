"""
Production-Hardening Test Suite for GraphShield v4.0:
  - AES-256-GCM encryption at rest & ciphertext/AAD tamper rejection
  - Tamper-evident SHA-256 hash-chained Audit Ledger (detects insider DB modification)
  - Durable SQLite WAL crash recovery across process restarts
  - Iterative Tarjan SCC on 2,500-node deep cycle (immune to Python RecursionError)
  - 16-thread concurrent stress test (thread-safe RLock + exact idempotency)
  - Bounded-memory sliding-window edge compaction (OOM prevention)
  - HS256 JWT & X-API-Key RBAC enforcement (401 / 403 / 200)
  - Pydantic v2 strict validation & RFC 7807 error payloads (422)
  - Sliding-window Rate Limiter (HTTP 429) & Core Banking SLA Circuit Breaker
  - Prometheus /metrics, K8s /healthz & /readyz, OpenAPI 3.1 /api/docs, STR export & security headers
"""

from __future__ import annotations

import base64
import json
import sqlite3
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidTag

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from graphshield.config import GraphShieldConfig
from graphshield.engine import TemporalTransactionGraph
from graphshield.models import AccountNode, TransactionEdge
from graphshield.privacy import IdempotencyStore, PrivacyVault
from graphshield.resilience import CircuitBreaker
from graphshield.security import issue_jwt, verify_jwt, verify_webhook_signature
from graphshield.storage import DurableStorage


# ---------------------------------------------------------------------------
# 1. AES-256-GCM Encryption at Rest & AAD Tamper Detection
# ---------------------------------------------------------------------------
def test_aes256_gcm_vault_encrypts_pii_at_rest_and_detects_tampering(tmp_path):
    db_file = str(tmp_path / "vault_prod.db")
    store = DurableStorage(db_file)
    vault = PrivacyVault(secret_salt="PROD_SALT_13", master_key="SUPER_SECRET_AES256_KEY", storage=store)

    token = vault.register_account(
        {
            "account_id": "VCB_1029384756",
            "owner_name": "Nguyễn Thị Bảo Mật",
            "bank_code": "Vietcombank",
            "kyc_status": "VERIFIED_CHIP",
            "tax_id": "0109988776",
        }
    )
    assert token.startswith("hash_")

    # Inspect raw SQLite bytes on disk: ZERO plaintext account_id or owner_name!
    raw_conn = sqlite3.connect(db_file)
    row = raw_conn.execute(
        "SELECT pseudonym_id, nonce_b64, ciphertext_b64 FROM vault_records WHERE pseudonym_id = ?",
        (token,),
    ).fetchone()
    assert row is not None
    raw_blob = " ".join(str(x) for x in row)
    assert "VCB_1029384756" not in raw_blob
    assert "Bảo Mật" not in raw_blob

    # Authorized decrypt succeeds
    rec = vault.authorize_reveal(token, officer_role="AML_COMPLIANCE_OFFICER")
    assert rec is not None
    assert rec["account_id"] == "VCB_1029384756"
    assert rec["owner_name"] == "Nguyễn Thị Bảo Mật"

    # Tamper 1 bit in ciphertext on disk -> AES-GCM MUST reject with InvalidTag!
    orig_ct = bytearray(base64.b64decode(row[2]))
    orig_ct[0] ^= 0xFF
    tampered_ct_b64 = base64.b64encode(bytes(orig_ct)).decode("ascii")
    raw_conn.execute(
        "UPDATE vault_records SET ciphertext_b64 = ? WHERE pseudonym_id = ?",
        (tampered_ct_b64, token),
    )
    raw_conn.commit()
    raw_conn.close()

    with pytest.raises(InvalidTag):
        vault.authorize_reveal(token, officer_role="AML_COMPLIANCE_OFFICER")

    store.close()


# ---------------------------------------------------------------------------
# 2. Tamper-Evident SHA-256 Hash-Chained Audit Ledger
# ---------------------------------------------------------------------------
def test_sha256_audit_chain_detects_insider_database_tampering(tmp_path):
    db_file = str(tmp_path / "audit_prod.db")
    store = DurableStorage(db_file)

    for i in range(5):
        store.append_audit_event(
            event_type="TX_AUDIT_CHECK",
            actor_id=f"user_{i}",
            actor_role="AML_COMPLIANCE_OFFICER",
            target_hash=f"hash_0000{i}",
            payload={"step": i, "amount": 9_500_000},
        )

    ok_check = store.verify_audit_chain()
    assert ok_check["valid"] is True
    assert ok_check["checked_records"] == 5
    assert ok_check["broken_at_seq"] is None

    # Simulate malicious insider silently editing record #3 directly in SQLite!
    conn = sqlite3.connect(db_file)
    conn.execute("UPDATE audit_chain SET payload_json = '{\"amount\": 100, \"step\": 2}' WHERE seq_id = 3")
    conn.commit()
    conn.close()

    tampered_check = store.verify_audit_chain()
    assert tampered_check["valid"] is False
    assert tampered_check["broken_at_seq"] == 3
    assert tampered_check["reason"] == "ENTRY_HASH_TAMPERED"
    store.close()


# ---------------------------------------------------------------------------
# 3. Durable WAL Crash Recovery Across Process Restarts
# ---------------------------------------------------------------------------
def test_durable_wal_crash_recovery_preserves_vault_idempotency_and_audit(tmp_path):
    db_file = str(tmp_path / "crash_recovery.db")

    # Process lifecycle #1
    s1 = DurableStorage(db_file)
    v1 = PrivacyVault(secret_salt="S_REC", master_key="M_REC", storage=s1)
    idem1 = IdempotencyStore(ttl_seconds=600.0, storage=s1)
    tok = v1.register_account({"account_id": "ACC_PERSIST", "owner_name": "Lê Bền Vững", "bank_code": "MB"})
    idem1.set("IDEM-CRASH-99", {"tx_id": "TX-SURVIVED", "status": "OK"})
    s1.append_audit_event("PRE_CRASH_EVENT", actor_id="sys", actor_role="SYSTEM", payload={"ok": True})
    s1.close()

    # Process lifecycle #2 (fresh instances opened against the same WAL SQLite file)
    s2 = DurableStorage(db_file)
    v2 = PrivacyVault(secret_salt="S_REC", master_key="M_REC", storage=s2)
    idem2 = IdempotencyStore(ttl_seconds=600.0, storage=s2)

    recovered_idem = idem2.get("IDEM-CRASH-99")
    assert recovered_idem is not None
    assert recovered_idem["tx_id"] == "TX-SURVIVED"

    recovered_pii = v2.authorize_reveal(tok, officer_role="AML_COMPLIANCE_OFFICER")
    assert recovered_pii is not None
    assert recovered_pii["owner_name"] == "Lê Bền Vững"

    chain_status = s2.verify_audit_chain()
    assert chain_status["valid"] is True
    assert chain_status["checked_records"] == 2  # PRE_CRASH_EVENT + VAULT_REVEAL_AUTHORIZED
    s2.close()


# ---------------------------------------------------------------------------
# 4. Iterative Tarjan SCC Resilience on 2,500-Node Deep Cycle (No RecursionError)
# ---------------------------------------------------------------------------
def test_iterative_tarjan_handles_2500_deep_cycle_without_recursion_error():
    eng = TemporalTransactionGraph(sliding_window_sec=600.0)
    t0 = 1_800_000_000.0
    n_nodes = 2500  # Exceeds default Python recursion limit (1000) by 2.5x!

    for i in range(n_nodes):
        eng.add_node(AccountNode(f"DEEP_{i:04d}", f"Shell {i}", "VCB" if i % 2 == 0 else "MB", "BASIC", 10, 50_000_000))
    for i in range(n_nodes):
        nxt = (i + 1) % n_nodes
        eng.add_transaction(
            TransactionEdge(f"E_{i}", f"DEEP_{i:04d}", f"DEEP_{nxt:04d}", 50_000_000.0, t0 + 1.0),
            persist=False,
        )

    cycles = eng.detect_tarjan_cycles()
    assert len(cycles) == 1
    assert cycles[0]["length"] == n_nodes
    assert cycles[0].get("large_scc") is True


# ---------------------------------------------------------------------------
# 5. Bounded Memory Sliding-Window Compaction & 16-Thread Concurrency Stress
# ---------------------------------------------------------------------------
def test_bounded_memory_compaction_evicts_stale_edges():
    eng = TemporalTransactionGraph(sliding_window_sec=300.0, max_retained_window_sec=600.0, max_edges_in_memory=100)
    t_old = 1_700_000_000.0
    t_new = t_old + 2000.0
    for i in range(40):
        eng.add_transaction(TransactionEdge(f"OLD_{i}", "A", "B", 100_000, t_old + i), persist=False)
    for i in range(10):
        eng.add_transaction(TransactionEdge(f"NEW_{i}", "A", "B", 100_000, t_new + i), persist=False)

    evicted = eng.compact_expired_edges(reference_time=t_new + 10)
    assert evicted == 40
    assert len(eng.edges) == 10
    assert eng.evicted_edges_total == 40


def test_multithreaded_concurrency_stress_16_workers():
    eng = TemporalTransactionGraph(sliding_window_sec=300.0)
    base_t = time.time()
    errors = []

    def worker(worker_idx: int):
        try:
            for j in range(20):
                src = f"W{worker_idx}_SRC"
                dst = f"W{worker_idx}_DST_{j % 4}"
                eng.add_transaction(
                    TransactionEdge(f"TX_{worker_idx}_{j}", src, dst, 250_000.0, base_t + j * 0.1),
                    persist=False,
                )
                if j % 5 == 0:
                    eng.evaluate_all_risks()
        except Exception as exc:  # pragma: no cover
            errors.append(exc)

    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(worker, range(16)))

    assert errors == []
    assert len(eng.edges) == 320
    assert eng.total_ingested_tx == 320


# ---------------------------------------------------------------------------
# 6. HS256 JWT, RBAC Enforcement (401/403/200), Pydantic 422, Rate Limit 429
# ---------------------------------------------------------------------------
@pytest.fixture
def strict_prod_app():
    cfg = GraphShieldConfig(
        env="testing",
        db_path=":memory:",
        strict_auth=True,
        demo_auth_enabled=True,
        rate_limit_per_min=100,
    )
    application = create_app(cfg)
    return application, cfg


def test_jwt_issue_verify_tamper_and_expiry():
    secret = "UNIT_TEST_JWT_SECRET"
    tok = issue_jwt("officer_1", "AML_COMPLIANCE_OFFICER", secret, ttl_seconds=60)
    claims, err = verify_jwt(tok, secret)
    assert err is None
    assert claims is not None and claims["role"] == "AML_COMPLIANCE_OFFICER"

    # Tampered signature fails
    bad_tok = tok[:-4] + "AAAA"
    claims_bad, err_bad = verify_jwt(bad_tok, secret)
    assert claims_bad is None and err_bad == "INVALID_JWT_SIGNATURE"

    # Expired token fails
    exp_tok = issue_jwt("officer_1", "AML_COMPLIANCE_OFFICER", secret, ttl_seconds=-5)
    claims_exp, err_exp = verify_jwt(exp_tok, secret)
    assert claims_exp is None and err_exp == "EXPIRED_JWT"


def test_strict_rbac_401_403_200_and_api_key_auth(strict_prod_app):
    application, cfg = strict_prod_app
    client = application.test_client()

    # 1. Unauthenticated request blocked with 401 under strict_auth=True
    r_unauth = client.get("/api/v1/graph")
    assert r_unauth.status_code == 401
    assert r_unauth.get_json()["error_code"] == "AUTH_REQUIRED"
    assert "X-Request-ID" in r_unauth.headers

    # 2. Acquire SOC_ANALYST JWT -> can read graph (200) & freeze (200), FORBIDDEN on vault reveal (403) & STR (403)
    soc_jwt = client.post("/api/v1/auth/session", json={"role": "SOC_ANALYST"}).get_json()["access_token"]
    soc_hdr = {"Authorization": f"Bearer {soc_jwt}"}

    assert client.get("/api/v1/graph?masked=true", headers=soc_hdr).status_code == 200
    r_soc_reveal = client.post(
        "/api/v1/privacy/reveal",
        json={"account_id": "MULE_1", "reason": "Unauthorized analyst attempt"},
        headers=soc_hdr,
    )
    assert r_soc_reveal.status_code == 403
    assert r_soc_reveal.get_json()["error_code"] == "RBAC_VAULT_FORBIDDEN"

    r_soc_str = client.get("/api/v1/compliance/str-report", headers=soc_hdr)
    assert r_soc_str.status_code == 403

    # 3. Acquire AML_COMPLIANCE_OFFICER JWT -> vault reveal (200) & STR export (200) succeed!
    aml_jwt = client.post("/api/v1/auth/session", json={"role": "AML_COMPLIANCE_OFFICER"}).get_json()["access_token"]
    aml_hdr = {"Authorization": f"Bearer {aml_jwt}"}

    r_aml_reveal = client.post(
        "/api/v1/privacy/reveal",
        json={"account_id": "MULE_1", "reason": "Authorized QĐ 2345 Art. 11 check"},
        headers=aml_hdr,
    )
    assert r_aml_reveal.status_code == 200
    assert r_aml_reveal.get_json()["cipher"] == "AES-256-GCM"
    assert r_aml_reveal.get_json()["record"]["account_id"] == "MULE_1"

    r_str = client.get("/api/v1/compliance/str-report", headers=aml_hdr)
    assert r_str.status_code == 200
    str_data = r_str.get_json()
    assert str_data["report_id"].startswith("STR-VN-")
    assert str_data["audit_chain_integrity"]["valid"] is True

    # 4. X-API-Key authentication works for CORE_GATEWAY
    r_apikey = client.get("/api/v1/graph", headers={"X-API-Key": "gs_gw_live_key"})
    assert r_apikey.status_code == 200
    r_badkey = client.get("/api/v1/graph", headers={"X-API-Key": "wrong_key"})
    assert r_badkey.status_code == 401


def test_pydantic_v2_strict_validation_returns_rfc7807_422(strict_prod_app):
    application, cfg = strict_prod_app
    client = application.test_client()
    hdr = {"X-API-Key": "gs_gw_live_key"}

    # Negative amount
    r1 = client.post("/api/v1/transactions", json={"source_id": "A1", "target_id": "B2", "amount": -500}, headers=hdr)
    assert r1.status_code == 422
    assert r1.get_json()["error_code"] == "VALIDATION_ERROR"

    # Self-transfer
    r2 = client.post("/api/v1/transactions", json={"source_id": "SAME_ACC", "target_id": "SAME_ACC", "amount": 100000}, headers=hdr)
    assert r2.status_code == 422

    # SQL-injection-like malformed account ID
    r3 = client.post("/api/v1/transactions", json={"source_id": "ACC; DROP TABLE--", "target_id": "B2", "amount": 100000}, headers=hdr)
    assert r3.status_code == 422


def test_rate_limiter_enforces_http_429():
    cfg = GraphShieldConfig(env="testing", db_path=":memory:", strict_auth=False, rate_limit_per_min=5)
    application = create_app(cfg)
    client = application.test_client()

    statuses = [client.get("/api/health").status_code for _ in range(6)]
    assert statuses[:5] == [200, 200, 200, 200, 200]
    assert statuses[5] == 429
    r_429 = client.get("/api/health")
    assert r_429.status_code == 429
    assert r_429.headers["X-RateLimit-Remaining"] == "0"
    assert "Retry-After" in r_429.headers


def test_circuit_breaker_lifecycle_and_degraded_fallback():
    cb = CircuitBreaker(failure_threshold=3, recovery_timeout_sec=0.05)
    assert cb.state == CircuitBreaker.CLOSED
    cb.record_failure()
    cb.record_failure()
    assert cb.allow_request() is True
    cb.record_failure()
    assert cb.state == CircuitBreaker.OPEN
    assert cb.allow_request() is False
    assert cb.fallback_decision(500_000) == "ALLOW"
    assert cb.fallback_decision(15_000_000) == "CHALLENGE_BIOMETRIC"

    time.sleep(0.06)
    assert cb.state == CircuitBreaker.HALF_OPEN
    assert cb.allow_request() is True
    cb.record_success()
    assert cb.state == CircuitBreaker.CLOSED


def test_signed_napas_freeze_warrant_hmac_verification():
    cfg = GraphShieldConfig(env="testing", db_path=":memory:", strict_auth=False, napas_webhook_secret="TEST_NAPAS_SECRET")
    application = create_app(cfg)
    client = application.test_client()

    resp = client.post("/api/v1/freeze", json={"mode": "auto_ring"})
    assert resp.status_code == 200
    receipt = resp.get_json()
    sig = receipt.pop("signature_sha256")
    receipt.pop("graph_state")
    canonical = json.dumps(receipt, ensure_ascii=False, sort_keys=True).encode("utf-8")
    assert verify_webhook_signature(canonical, sig, "TEST_NAPAS_SECRET") is True
    assert verify_webhook_signature(canonical, sig, "WRONG_SECRET") is False


def test_observability_probes_prometheus_openapi_and_security_headers():
    cfg = GraphShieldConfig(env="testing", db_path=":memory:", strict_auth=False)
    application = create_app(cfg)
    client = application.test_client()

    # K8s Liveness & Readiness
    assert client.get("/healthz").status_code == 200
    r_ready = client.get("/readyz")
    assert r_ready.status_code == 200
    assert r_ready.get_json()["checks"]["aes256_gcm_vault"] == "UP"

    # Security Headers
    assert r_ready.headers["X-Content-Type-Options"] == "nosniff"
    assert r_ready.headers["X-Frame-Options"] == "DENY"
    assert "X-Request-ID" in r_ready.headers

    # Prometheus /metrics
    r_metrics = client.get("/metrics")
    assert r_metrics.status_code == 200
    text = r_metrics.data.decode("utf-8")
    assert "graphshield_active_graph_vertices" in text
    assert "graphshield_circuit_breaker_state" in text
    assert "graphshield_audit_chain_length" in text

    # OpenAPI 3.1 & Swagger UI
    r_spec = client.get("/api/openapi.json")
    assert r_spec.status_code == 200
    spec = r_spec.get_json()
    assert spec["openapi"] == "3.1.0"
    assert "/api/v1/transactions" in spec["paths"]
    assert client.get("/api/docs").status_code == 200

    # Audit Chain Verify endpoint
    r_ver = client.get("/api/v1/audit/verify")
    assert r_ver.status_code == 200
    assert r_ver.get_json()["valid"] is True


def test_demo_auth_disabled_in_locked_production():
    cfg = GraphShieldConfig(env="testing", db_path=":memory:", strict_auth=True, demo_auth_enabled=False)
    client = create_app(cfg).test_client()
    r = client.post("/api/v1/auth/session", json={"role": "AML_COMPLIANCE_OFFICER"})
    assert r.status_code == 403
    assert r.get_json()["error_code"] == "DEMO_AUTH_DISABLED"


def test_circuit_breaker_open_triggers_degraded_mode_on_ingest():
    cfg = GraphShieldConfig(env="testing", db_path=":memory:", strict_auth=False, circuit_failure_threshold=2)
    application = create_app(cfg)
    cb = application.extensions["graphshield"]["circuit_breaker"]
    cb.record_failure()
    cb.record_failure()
    assert cb.state == CircuitBreaker.OPEN

    client = application.test_client()
    r_low = client.post("/api/v1/transactions", json={"source_id": "A1", "target_id": "B1", "amount": 200_000})
    assert r_low.status_code == 200
    assert r_low.get_json()["degraded_mode"] is True
    assert r_low.get_json()["decision"] == "ALLOW"

    r_high = client.post("/api/v1/transactions", json={"source_id": "A1", "target_id": "B2", "amount": 15_000_000})
    assert r_high.status_code == 200
    assert r_high.get_json()["degraded_mode"] is True
    assert r_high.get_json()["decision"] == "CHALLENGE_BIOMETRIC"
    assert client.get("/readyz").status_code == 503


def test_nhnn_auditor_role_permissions_matrix(strict_prod_app):
    application, cfg = strict_prod_app
    client = application.test_client()
    aud_jwt = issue_jwt("nhnn_inspector_01", "NHNN_AUDITOR", cfg.jwt_secret)
    hdr = {"Authorization": f"Bearer {aud_jwt}"}

    # Auditor can verify audit chain & export STR, CANNOT freeze accounts or inject transactions
    assert client.get("/api/v1/audit/verify", headers=hdr).status_code == 200
    assert client.get("/api/v1/compliance/str-report", headers=hdr).status_code == 200
    assert client.post("/api/v1/freeze", json={"mode": "auto_ring"}, headers=hdr).status_code == 403
    assert client.post("/api/v1/transactions", json={"source_id": "A1", "target_id": "B1", "amount": 50000}, headers=hdr).status_code == 403


def test_vault_aad_prevents_ciphertext_record_swapping(tmp_path):
    db_file = str(tmp_path / "aad_swap.db")
    store = DurableStorage(db_file)
    vault = PrivacyVault(secret_salt="S_AAD", master_key="M_AAD", storage=store)
    t1 = vault.register_account({"account_id": "ACC_ALICE", "owner_name": "Alice", "bank_code": "VCB"})
    t2 = vault.register_account({"account_id": "ACC_BOB", "owner_name": "Bob", "bank_code": "MB"})

    # Swap encrypted ciphertext of Alice into Bob's row on disk -> AAD mismatch MUST raise InvalidTag!
    nonce1, ct1 = store.get_vault_record(t1)
    store.upsert_vault_record(t2, nonce1, ct1)
    with pytest.raises(InvalidTag):
        vault.authorize_reveal(t2, officer_role="AML_COMPLIANCE_OFFICER")
    store.close()


def test_invalid_bearer_jwt_rejected_with_401(strict_prod_app):
    application, _ = strict_prod_app
    client = application.test_client()
    r1 = client.get("/api/v1/graph", headers={"Authorization": "Bearer not.a.validjwt"})
    assert r1.status_code == 401
    r2 = client.get("/api/v1/graph", headers={"Authorization": "Basic dXNlcjpwYXNz"})
    assert r2.status_code == 401
    assert r2.get_json()["error_code"] == "INVALID_AUTH_SCHEME"

