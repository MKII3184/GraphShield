"""Nghị định 13/2023/NĐ-CP Privacy Vault (Salted HMAC-SHA256) & Idempotency Middleware."""

from __future__ import annotations

import hashlib
import hmac
import os
import threading
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


class PrivacyVault:
    """
    Implements Pseudonymization (Ẩn danh hóa một chiều) per Nghị định 13/2023/NĐ-CP.

    Account IDs and customer names are hashed/masked before entering the SOC analyst
    view. Raw KYC details remain inside the Core Banking Vault and require explicit
    role-based authorization with an immutable audit trail to reveal.
    """

    def __init__(self, secret_salt: Optional[str] = None) -> None:
        salt_str = secret_salt or os.environ.get(
            "GRAPHSHIELD_ND13_SALT", "GS_ND13_VN_CORE_BANKING_SALT_2026"
        )
        self._salt = salt_str.encode("utf-8")
        self._id_to_hash: Dict[str, str] = {}
        self._hash_to_id: Dict[str, str] = {}
        self._vault_records: Dict[str, Dict[str, Any]] = {}
        self._audit_log: List[Dict[str, Any]] = []
        self._lock = threading.Lock()

    def hash_identifier(self, raw_id: str) -> str:
        """Deterministically pseudonymize an account ID using HMAC-SHA256."""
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
            if len(p) <= 1:
                masked.append("*")
            else:
                masked.append(p[0] + "*" * (len(p) - 1))
        return " ".join(masked)

    def register_account(self, node_dict: Dict[str, Any]) -> str:
        """Store raw account identity inside the secure vault and return its hash token."""
        raw_id = node_dict["account_id"]
        token = self.hash_identifier(raw_id)
        with self._lock:
            self._vault_records[raw_id] = {
                "account_id": raw_id,
                "pseudonym_id": token,
                "owner_name": node_dict.get("owner_name", ""),
                "bank_code": node_dict.get("bank_code", ""),
                "kyc_status": node_dict.get("kyc_status", ""),
                "tax_id": node_dict.get("tax_id"),
            }
        return token

    def pseudonymize_node(self, node_dict: Dict[str, Any], masked: bool = True) -> Dict[str, Any]:
        """Return a copy of the node payload with NĐ13 masking applied if masked=True."""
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
    ) -> Optional[Dict[str, Any]]:
        """
        Reveal raw KYC identity from vault for an authorized officer and append
        an immutable audit record per Nghị định 13/2023/NĐ-CP.
        """
        allowed_roles = {"AML_COMPLIANCE_OFFICER", "CHIEF_RISK_OFFICER", "NHNN_AUDITOR"}
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            raw_id = self._hash_to_id.get(identifier, identifier)
            record = self._vault_records.get(raw_id)
            if officer_role not in allowed_roles:
                self._audit_log.insert(
                    0,
                    {
                        "event": "VAULT_REVEAL_DENIED",
                        "target": identifier,
                        "officer_role": officer_role,
                        "reason": reason,
                        "timestamp": timestamp,
                    },
                )
                return None

            if not record:
                return None

            self._audit_log.insert(
                0,
                {
                    "event": "VAULT_REVEAL_AUTHORIZED",
                    "target_hash": record["pseudonym_id"],
                    "officer_role": officer_role,
                    "reason": reason,
                    "timestamp": timestamp,
                },
            )
            return dict(record)

    def get_audit_log(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._audit_log[:limit])


class IdempotencyStore:
    """
    Thread-safe Idempotency-Key cache to guarantee exactly-once transaction ingestion
    on API Gateway / Mobile Banking retries (prevents double-counting velocity or
    duplicate graph edge insertion).
    """

    def __init__(self, ttl_seconds: float = 600.0) -> None:
        self._ttl = ttl_seconds
        self._store: Dict[str, Tuple[float, Dict[str, Any]]] = {}
        self._lock = threading.Lock()
        self.hit_count: int = 0

    def _prune(self, now: float) -> None:
        expired = [k for k, (ts, _) in self._store.items() if now - ts > self._ttl]
        for k in expired:
            del self._store[k]

    def get(self, key: Optional[str]) -> Optional[Dict[str, Any]]:
        if not key:
            return None
        now = time.time()
        with self._lock:
            self._prune(now)
            item = self._store.get(key)
            if item is not None:
                self.hit_count += 1
                return dict(item[1])
            return None

    def set(self, key: Optional[str], response_payload: Dict[str, Any]) -> None:
        if not key:
            return
        now = time.time()
        with self._lock:
            self._prune(now)
            self._store[key] = (now, dict(response_payload))

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
            self.hit_count = 0
