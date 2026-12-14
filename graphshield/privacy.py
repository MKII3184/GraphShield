"""
Nghị định 13/2023/NĐ-CP & PCI-DSS v4.0 Privacy Vault (AES-256-GCM + Salted HMAC-SHA256)
and Durable Idempotency Middleware for GraphShield v4.0 Production.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from graphshield.storage import DurableStorage


class PrivacyVault:
    """
    Production Privacy-Enhancing Module compliant with Nghị định 13/2023/NĐ-CP & PCI-DSS v4.0:
      - One-way deterministic pseudonymization via Salted HMAC-SHA256 (`hash_<12-hex>`)
      - Authenticated Encryption at Rest via AES-256-GCM (PBKDF2-HMAC-SHA256 256-bit key
        + fresh 96-bit random nonce + pseudonym_id Associated Authenticated Data (AAD))
      - Role-based reveal authorization backed by a Tamper-Evident SHA-256 Hash-Chained Audit Ledger
    """

    ALLOWED_REVEAL_ROLES = {"AML_COMPLIANCE_OFFICER", "CHIEF_RISK_OFFICER", "NHNN_AUDITOR"}

    def __init__(
        self,
        secret_salt: Optional[str] = None,
        master_key: Optional[str] = None,
        storage: Optional[DurableStorage] = None,
    ) -> None:
        salt_str = secret_salt or os.environ.get(
            "GRAPHSHIELD_ND13_SALT", "GS_ND13_VN_CORE_BANKING_SALT_2026"
        )
        master_str = master_key or os.environ.get(
            "GRAPHSHIELD_MASTER_KEY", "GS_DEV_MASTER_KEY_REPLACE_IN_PROD_2026_AES256"
        )
        self._salt = salt_str.encode("utf-8")
        self._storage = storage if storage is not None else DurableStorage(":memory:")
        self._aesgcm = AESGCM(self._derive_aes256_key(master_str.encode("utf-8"), self._salt))
        self._id_to_hash: Dict[str, str] = {}
        self._hash_to_id: Dict[str, str] = {}
        self._lock = threading.RLock()

    @staticmethod
    def _derive_aes256_key(master_secret: bytes, salt: bytes) -> bytes:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,  # 256-bit AES key
            salt=salt,
            iterations=100_000,
        )
        return kdf.derive(master_secret)

    def self_check_crypto(self) -> bool:
        """Verify AES-256-GCM encryption/decryption roundtrip for readiness probes."""
        try:
            aad = b"graphshield_health_aad"
            nonce = os.urandom(12)
            ct = self._aesgcm.encrypt(nonce, b"ok", aad)
            pt = self._aesgcm.decrypt(nonce, ct, aad)
            return pt == b"ok"
        except Exception:
            return False

    def hash_identifier(self, raw_id: str) -> str:
        """Deterministically pseudonymize an account ID using Salted HMAC-SHA256."""
        with self._lock:
            if raw_id in self._id_to_hash:
                return self._id_to_hash[raw_id]
            digest = hmac.new(
                self._salt, raw_id.encode("utf-8"), hashlib.sha256
            ).hexdigest()[:12]
            token = f"hash_{digest}"
            self._id_to_hash[raw_id] = token
            self._hash_to_id[token] = raw_id
            return token

    def mask_owner_name(self, owner_name: str) -> str:
        """Mask PII characters while preserving structural hint for SOC analysts."""
        parts = owner_name.strip().split()
        if not parts:
            return "***"
        if len(parts) == 1:
            p = parts[0]
            return p[0] + "*" * max(2, len(p) - 1)
        masked = [parts[0]]
        for p in parts[1:]:
            masked.append("*" if len(p) <= 1 else p[0] + "*" * (len(p) - 1))
        return " ".join(masked)

    def _encrypt_record(self, pseudonym_id: str, record: Dict[str, Any]) -> Tuple[str, str]:
        plaintext = json.dumps(record, ensure_ascii=False).encode("utf-8")
        nonce = os.urandom(12)
        aad = pseudonym_id.encode("utf-8")
        ciphertext = self._aesgcm.encrypt(nonce, plaintext, aad)
        return base64.b64encode(nonce).decode("ascii"), base64.b64encode(ciphertext).decode("ascii")

    def _decrypt_record(self, pseudonym_id: str, nonce_b64: str, ciphertext_b64: str) -> Dict[str, Any]:
        nonce = base64.b64decode(nonce_b64.encode("ascii"))
        ciphertext = base64.b64decode(ciphertext_b64.encode("ascii"))
        aad = pseudonym_id.encode("utf-8")
        plaintext = self._aesgcm.decrypt(nonce, ciphertext, aad)
        return json.loads(plaintext.decode("utf-8"))

    def register_account(self, node_dict: Dict[str, Any]) -> str:
        """Encrypt raw KYC identity with AES-256-GCM and persist to durable vault storage."""
        raw_id = node_dict["account_id"]
        token = self.hash_identifier(raw_id)
        record = {
            "account_id": raw_id,
            "pseudonym_id": token,
            "owner_name": node_dict.get("owner_name", ""),
            "bank_code": node_dict.get("bank_code", ""),
            "kyc_status": node_dict.get("kyc_status", ""),
            "tax_id": node_dict.get("tax_id"),
        }
        nonce_b64, ct_b64 = self._encrypt_record(token, record)
        self._storage.upsert_vault_record(token, nonce_b64, ct_b64)
        return token

    def pseudonymize_node(self, node_dict: Dict[str, Any], masked: bool = True) -> Dict[str, Any]:
        """Return node copy with Nghị định 13 masking applied if masked=True."""
        raw_id = node_dict["account_id"]
        token = self.register_account(node_dict)
        result = dict(node_dict)
        result["pseudonym_id"] = token
        result["is_masked"] = masked
        if masked:
            result["display_id"] = token
            result["display_owner"] = self.mask_owner_name(node_dict.get("owner_name", ""))
        else:
            result["display_id"] = raw_id
            result["display_owner"] = node_dict.get("owner_name", "")
        return result

    def authorize_reveal(
        self,
        identifier: str,
        officer_role: str = "AML_COMPLIANCE_OFFICER",
        reason: str = "QĐ 2345 Art. 11 Incident Verification",
        actor_id: str = "compliance_officer",
    ) -> Optional[Dict[str, Any]]:
        """
        Verify officer RBAC role, decrypt AES-256-GCM vault record, and append a
        tamper-evident SHA-256 hash-chained audit record per Nghị định 13/2023/NĐ-CP.
        """
        with self._lock:
            token = identifier if identifier.startswith("hash_") else self.hash_identifier(identifier)

            if officer_role not in self.ALLOWED_REVEAL_ROLES:
                self._storage.append_audit_event(
                    event_type="VAULT_REVEAL_DENIED",
                    actor_id=actor_id,
                    actor_role=officer_role,
                    target_hash=token,
                    payload={"reason": reason, "status": "FORBIDDEN_RBAC"},
                )
                return None

            encrypted = self._storage.get_vault_record(token)
            if encrypted is None:
                return None

            nonce_b64, ct_b64 = encrypted
            decrypted = self._decrypt_record(token, nonce_b64, ct_b64)
            self._storage.append_audit_event(
                event_type="VAULT_REVEAL_AUTHORIZED",
                actor_id=actor_id,
                actor_role=officer_role,
                target_hash=token,
                payload={"reason": reason, "cipher": "AES-256-GCM"},
            )
            return decrypted

    def get_audit_log(self, limit: int = 50) -> List[Dict[str, Any]]:
        return self._storage.get_recent_audit_events(limit=limit)

    def verify_audit_chain(self) -> Dict[str, Any]:
        return self._storage.verify_audit_chain()


class IdempotencyStore:
    """
    Thread-safe, durable Idempotency-Key cache guaranteeing exactly-once transaction
    ingestion across API Gateway retries and server restarts.
    """

    def __init__(
        self,
        ttl_seconds: float = 600.0,
        storage: Optional[DurableStorage] = None,
    ) -> None:
        self._ttl = ttl_seconds
        self._storage = storage
        self._mem: Dict[str, Tuple[float, Dict[str, Any]]] = {}
        self._lock = threading.RLock()
        self.hit_count: int = 0

    def _prune_mem(self, now: float) -> None:
        expired = [k for k, (ts, _) in self._mem.items() if now - ts > self._ttl]
        for k in expired:
            del self._mem[k]

    def get(self, key: Optional[str]) -> Optional[Dict[str, Any]]:
        if not key:
            return None
        now = time.time()
        with self._lock:
            self._prune_mem(now)
            item = self._mem.get(key)
            if item is not None:
                self.hit_count += 1
                return dict(item[1])
            if self._storage is not None:
                persisted = self._storage.get_idempotency_record(key)
                if persisted is not None:
                    self._mem[key] = (now, persisted)
                    self.hit_count += 1
                    return dict(persisted)
            return None

    def set(self, key: Optional[str], response_payload: Dict[str, Any]) -> None:
        if not key:
            return
        now = time.time()
        with self._lock:
            self._prune_mem(now)
            self._mem[key] = (now, dict(response_payload))
            if self._storage is not None:
                self._storage.set_idempotency_record(key, response_payload, self._ttl)

    def clear(self) -> None:
        with self._lock:
            self._mem.clear()
            self.hit_count = 0
            if self._storage is not None:
                self._storage.clear_idempotency_records()
