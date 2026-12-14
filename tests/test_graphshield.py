"""Automated Unit & Integration Test Suite for GraphShield Real-time AML Engine."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import app as flask_app_module
from graphshield.engine import TemporalTransactionGraph
from graphshield.models import AccountNode, TransactionEdge
from graphshield.privacy import IdempotencyStore, PrivacyVault
from graphshield.scenarios import load_scenario_into_engine


# ---------------------------------------------------------------------------
# 1. Core Graph Engine Unit Tests
# ---------------------------------------------------------------------------
def test_normal_scenario_all_allowed():
    eng = TemporalTransactionGraph()
    res = load_scenario_into_engine(eng, "normal")
    assert res["latency_ms"] < 100.0
    assert len(eng.detected_smurfing_rings) == 0
    assert len(eng.detected_cycles) == 0
    for nid, risk in res["risks"].items():
        assert risk.decision == "ALLOW", f"Expected ALLOW for {nid}, got {risk.decision}"
        assert risk.total_score < 25


def test_smurfing_fanout_fanin_detection():
    eng = TemporalTransactionGraph()
    res = load_scenario_into_engine(eng, "smurfing")
    assert len(eng.detected_smurfing_rings) == 1
    ring = eng.detected_smurfing_rings[0]
    assert ring["type"] == "FULL_FANOUT_FANIN"
    assert ring["victim_id"] == "VICTIM_HOA"
    assert ring["aggregator_id"] == "MASTER_ATM"
    assert len(ring["mule_ids"]) == 4
    assert 0.90 <= ring["flow_conservation"] <= 1.05

    for mule in ["MULE_1", "MULE_2", "MULE_3", "MULE_4", "MASTER_ATM"]:
        rb = res["risks"][mule]
        assert rb.total_score >= 85
        assert rb.decision == "BLOCK_AND_FREEZE"
        assert rb.pattern_score == 100.0

    # Victim receives protective hold rather than criminal mule freeze
    assert res["risks"]["VICTIM_HOA"].decision == "PROTECTIVE_HOLD"


def test_pre_aggregation_smurfing_burst_detected():
    eng = TemporalTransactionGraph(sliding_window_sec=300.0)
    t0 = time.time()
    eng.add_node(AccountNode("VIC", "Nạn nhân A", "VCB", "VERIFIED_CHIP", 500, 40_000_000, "victim"))
    for i in range(1, 4):
        mid = f"M_{i}"
        eng.add_node(AccountNode(mid, f"Mule {i}", "VIB", "UNVERIFIED", 3, 0, "mule"))
        eng.add_transaction(TransactionEdge(f"TX-{i}", "VIC", mid, 9_500_000, t0 + i * 5, "NAPAS247"))

    risks, _, _ = eng.evaluate_all_risks()
    assert len(eng.detected_smurfing_rings) == 1
    assert eng.detected_smurfing_rings[0]["type"] == "PRE_AGGREGATION_SMURFING"
    assert risks["M_1"].total_score >= 70


def test_tarjan_cycle_detection_and_latency():
    eng = TemporalTransactionGraph()
    res = load_scenario_into_engine(eng, "circular")
    assert res["latency_ms"] < 50.0
    assert len(eng.detected_cycles) == 1
    cyc = eng.detected_cycles[0]
    assert cyc["length"] == 4
    assert len(cyc["banks_involved"]) == 4
    assert cyc["value_retention"] >= 0.95

    for node_id in ["CIR_A", "CIR_B", "CIR_C", "CIR_D"]:
        rb = res["risks"][node_id]
        assert rb.total_score >= 85
        assert rb.decision == "BLOCK_AND_FREEZE"


def test_tarjan_ignores_acyclic_dag():
    eng = TemporalTransactionGraph()
    t0 = time.time()
    for cid in ["A", "B", "C", "D"]:
        eng.add_node(AccountNode(cid, f"User {cid}", "VCB", "VERIFIED_CHIP", 300, 100_000_000))
    eng.add_transaction(TransactionEdge("E1", "A", "B", 50_000_000, t0 + 10))
    eng.add_transaction(TransactionEdge("E2", "B", "C", 49_000_000, t0 + 20))
    eng.add_transaction(TransactionEdge("E3", "C", "D", 48_000_000, t0 + 30))
    cycles = eng.detect_tarjan_cycles()
    assert len(cycles) == 0


def test_merchant_whitelist_zero_false_positives():
    eng = TemporalTransactionGraph()
    res = load_scenario_into_engine(eng, "merchant_whitelist")
    merch_risk = res["risks"]["MERCH_HIGHLANDS"]
    assert merch_risk.in_degree == 8
    assert merch_risk.drain_rate == 0.0
    assert merch_risk.total_score < 20
    assert merch_risk.decision == "ALLOW"
    assert any("MERCHANT_WHITELIST" in r for r in merch_risk.reasons)


def test_drain_velocity_and_holding_time_calculation():
    eng = TemporalTransactionGraph(sliding_window_sec=300.0)
    t0 = time.time()
    eng.add_node(AccountNode("S", "Sender", "VCB", "VERIFIED_CHIP", 400, 20_000_000))
    eng.add_node(AccountNode("M", "Transient Mule", "VPB", "UNVERIFIED", 2, 0))
    eng.add_node(AccountNode("T", "Target Boss", "LPB", "FAKE_ID", 5, 0))
    eng.add_transaction(TransactionEdge("T1", "S", "M", 9_500_000, t0 + 10))
    eng.add_transaction(TransactionEdge("T2", "M", "T", 9_400_000, t0 + 55))

    stats = eng.compute_drain_velocity()
    assert stats["M"]["min_holding_seconds"] == pytest.approx(45.0, abs=0.1)
    assert stats["M"]["drain_rate"] == pytest.approx(9_400_000 / 9_500_000, rel=1e-3)


def test_auto_freeze_ring_protects_victim_and_freezes_mules():
    eng = TemporalTransactionGraph()
    load_scenario_into_engine(eng, "smurfing")
    receipt = eng.freeze_accounts(mode="auto_ring")

    assert receipt["success"] is True
    assert receipt["frozen_count"] == 5  # 4 mules + 1 master aggregator
    assert "VICTIM_HOA" not in receipt["frozen_accounts"]
    assert eng.nodes["VICTIM_HOA"].status == "ACTIVE"
    assert eng.nodes["MASTER_ATM"].status == "FROZEN"
    assert receipt["prevented_loss_this_action_vnd"] >= 37_000_000


# ---------------------------------------------------------------------------
# 2. Nghị định 13 Privacy Vault & Idempotency Tests
# ---------------------------------------------------------------------------
def test_privacy_vault_pseudonymization_and_authorized_reveal():
    vault = PrivacyVault(secret_salt="TEST_SALT_ND13")
    node_dict = {
        "account_id": "MULE_1",
        "owner_name": "Trần Văn X",
        "bank_code": "VIB",
        "kyc_status": "UNVERIFIED",
    }
    masked = vault.pseudonymize_node(node_dict, masked=True)
    assert masked["display_id"].startswith("hash_")
    assert masked["display_id"] != "MULE_1"
    assert "*" in masked["display_owner"]

    # Deterministic hashing
    assert vault.hash_identifier("MULE_1") == masked["pseudonym_id"]

    # Unauthorized role denied
    denied = vault.authorize_reveal(masked["pseudonym_id"], officer_role="INTERN_VIEWER")
    assert denied is None

    # Authorized AML officer granted and logged
    revealed = vault.authorize_reveal(masked["pseudonym_id"], officer_role="AML_COMPLIANCE_OFFICER")
    assert revealed is not None
    assert revealed["account_id"] == "MULE_1"
    assert revealed["owner_name"] == "Trần Văn X"
    audit = vault.get_audit_log()
    assert audit[0]["event"] == "VAULT_REVEAL_AUTHORIZED"
    assert audit[1]["event"] == "VAULT_REVEAL_DENIED"


def test_idempotency_store_caches_and_counts_hits():
    store = IdempotencyStore(ttl_seconds=60.0)
    assert store.get("KEY-001") is None
    store.set("KEY-001", {"tx": "TX-1", "status": "OK"})
    hit = store.get("KEY-001")
    assert hit is not None
    assert hit["tx"] == "TX-1"
    assert store.hit_count == 1


# ---------------------------------------------------------------------------
# 3. Flask REST API Integration Tests
# ---------------------------------------------------------------------------
@pytest.fixture
def client():
    flask_app_module.app.config["TESTING"] = True
    flask_app_module.idempotency_store.clear()
    load_scenario_into_engine(flask_app_module.engine, "smurfing")
    with flask_app_module.app.test_client() as c:
        yield c


def test_api_index_and_health(client):
    r_idx = client.get("/")
    assert r_idx.status_code == 200
    assert b"GraphShield" in r_idx.data

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    data = r_health.get_json()
    assert data["status"] == "ONLINE"
    assert "QD_2345_QD_NHNN" in data["compliance"]


def test_api_all_four_scenarios_and_privacy_masking(client):
    for sc in ["normal", "smurfing", "circular", "merchant_whitelist"]:
        resp = client.get(f"/api/scenario/{sc}?masked=true")
        assert resp.status_code == 200
        payload = resp.get_json()
        assert payload["masked"] is True
        assert len(payload["nodes"]) > 0
        assert all(n["display_id"].startswith("hash_") for n in payload["nodes"])

    resp_404 = client.get("/api/scenario/nonexistent")
    assert resp_404.status_code == 404


def test_api_live_transaction_and_idempotency_deduplication(client):
    client.get("/api/scenario/smurfing")
    initial_edges = len(flask_app_module.engine.edges)
    idem_key = "TEST-IDEM-KEY-2345"

    tx_body = {
        "source_id": "VICTIM_HOA",
        "target_id": "MULE_5",
        "amount": 9_600_000,
        "channel": "NAPAS247",
        "target_kyc": "UNVERIFIED",
        "target_age_days": 2,
    }
    r1 = client.post("/api/transactions", json=tx_body, headers={"Idempotency-Key": idem_key})
    assert r1.status_code == 200
    d1 = r1.get_json()
    assert d1["success"] is True
    assert d1["idempotent_replay"] is False
    assert len(flask_app_module.engine.edges) == initial_edges + 1

    # Send duplicate retry with same Idempotency-Key -> MUST NOT add second edge!
    r2 = client.post("/api/transactions", json=tx_body, headers={"Idempotency-Key": idem_key})
    assert r2.status_code == 200
    d2 = r2.get_json()
    assert d2["idempotent_replay"] is True
    assert len(flask_app_module.engine.edges) == initial_edges + 1


def test_api_freeze_and_reveal_endpoints(client):
    client.get("/api/scenario/smurfing?masked=true")
    r_frz = client.post("/api/freeze", json={"mode": "auto_ring", "masked": True})
    assert r_frz.status_code == 200
    frz_data = r_frz.get_json()
    assert frz_data["success"] is True
    assert frz_data["frozen_count"] == 5

    r_rev = client.post(
        "/api/privacy/reveal",
        json={"account_id": "MULE_1", "officer_role": "AML_COMPLIANCE_OFFICER"},
    )
    assert r_rev.status_code == 200
    assert r_rev.get_json()["record"]["account_id"] == "MULE_1"


def test_api_benchmark_endpoint(client):
    resp = client.get("/api/benchmark")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["dataset"]["total_transactions"] == 5000
    assert len(data["latency_comparison_ms"]["sql_rdbms_ms"]) == 4
    assert data["detection_accuracy"]["merchant_whitelist"]["merchant_fpr_pct"] == 0.0


def test_api_legacy_analyze_endpoint(client):
    resp = client.post("/api/analyze", json={"amount": 9_500_000, "target_age": 3, "fan_in_count": 4})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "BLOCK"
    assert data["risk_score"] >= 75


def test_sliding_window_prunes_stale_edges():
    eng = TemporalTransactionGraph(sliding_window_sec=300.0)
    t_old = 1_000_000.0
    t_now = t_old + 1200.0
    eng.add_node(AccountNode("A", "Old Sender", "VCB", "VERIFIED_CHIP", 400, 50_000_000))
    eng.add_node(AccountNode("B", "Old Target", "MB", "UNVERIFIED", 3, 0))
    eng.add_transaction(TransactionEdge("OLD-1", "A", "B", 9_500_000, t_old))
    eng.add_transaction(TransactionEdge("NEW-1", "A", "B", 100_000, t_now))

    active = eng._get_active_edges(reference_time=t_now)
    assert len(active) == 1
    assert active[0].tx_id == "NEW-1"


def test_dataset_generator_reproducible(tmp_path):
    from graphshield.dataset import generate_vietqr_napas_dataset

    out_csv = tmp_path / "test_dataset.csv"
    rows, accs = generate_vietqr_napas_dataset(out_csv, total_target_tx=600, seed=2345)
    assert out_csv.exists()
    assert len(rows) == 600
    assert any(r["fraud_typology"] == "SMURFING_2345" for r in rows)
    assert any(r["fraud_typology"] == "CIRCULAR_LAYERING" for r in rows)
    assert sum(1 for a in accs.values() if a["is_whitelisted_merchant"]) == 10

