"""
Durable WAL Persistence Layer & Cryptographic Tamper-Evident Audit Chain for GraphShield v4.0.

Uses thread-safe SQLite in Write-Ahead Logging (WAL) mode (supports ":memory:" for fast tests
or file-backed paths for crash recovery across process restarts).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

GENESIS_HASH = "0" * 64


class DurableStorage:
    """Thread-safe durable store for AES-256-GCM vault records, SHA-256 audit chain, idempotency & freezes."""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.db_path = db_path
        self._lock = threading.RLock()
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            cur = self._conn.cursor()
            if self.db_path != ":memory:":
                cur.execute("PRAGMA journal_mode=WAL;")
                cur.execute("PRAGMA synchronous=NORMAL;")
            cur.execute("PRAGMA foreign_keys=ON;")

            cur.executescript(
                """
                CREATE TABLE IF NOT EXISTS vault_records (
                    pseudonym_id TEXT PRIMARY KEY,
                    nonce_b64 TEXT NOT NULL,
                    ciphertext_b64 TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_chain (
                    seq_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_utc TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    actor_role TEXT NOT NULL,
                    target_hash TEXT,
                    payload_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS idempotency_records (
                    idem_key TEXT PRIMARY KEY,
                    response_json TEXT NOT NULL,
                    expires_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS freeze_dispatches (
                    dispatch_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    signature_hex TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS transactions_journal (
                    tx_id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    amount REAL NOT NULL,
                    timestamp REAL NOT NULL,
                    channel TEXT NOT NULL
                );
                """
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def health_check(self) -> bool:
        try:
            with self._lock:
                row = self._conn.execute("SELECT 1").fetchone()
                return row is not None and row[0] == 1
        except sqlite3.Error:
            return False

    # -------------------------------------------------------------------------
    # Encrypted Privacy Vault Storage (AES-256-GCM blobs only — zero plaintext)
    # -------------------------------------------------------------------------
    def upsert_vault_record(self, pseudonym_id: str, nonce_b64: str, ciphertext_b64: str) -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO vault_records (pseudonym_id, nonce_b64, ciphertext_b64, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(pseudonym_id) DO UPDATE SET
                    nonce_b64 = excluded.nonce_b64,
                    ciphertext_b64 = excluded.ciphertext_b64
                """,
                (pseudonym_id, nonce_b64, ciphertext_b64, now),
            )
            self._conn.commit()

    def get_vault_record(self, pseudonym_id: str) -> Optional[Tuple[str, str]]:
        with self._lock:
            row = self._conn.execute(
                "SELECT nonce_b64, ciphertext_b64 FROM vault_records WHERE pseudonym_id = ?",
                (pseudonym_id,),
            ).fetchone()
            if row is None:
                return None
            return str(row["nonce_b64"]), str(row["ciphertext_b64"])

    def count_vault_records(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) FROM vault_records").fetchone()
            return int(row[0]) if row else 0

    # -------------------------------------------------------------------------
    # Tamper-Evident Cryptographic Hash-Chained Audit Ledger (SHA-256)
    # -------------------------------------------------------------------------
    @staticmethod
    def _compute_entry_hash(
        timestamp_utc: str,
        event_type: str,
        actor_id: str,
        actor_role: str,
        target_hash: str,
        payload_json: str,
        prev_hash: str,
    ) -> str:
        canonical = "|".join(
            [prev_hash, timestamp_utc, event_type, actor_id, actor_role, target_hash, payload_json]
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def append_audit_event(
        self,
        event_type: str,
        actor_id: str = "system",
        actor_role: str = "SYSTEM",
        target_hash: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        ts = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        target_str = target_hash or ""
        payload_json = json.dumps(payload or {}, ensure_ascii=False, sort_keys=True)

        with self._lock:
            last = self._conn.execute(
                "SELECT entry_hash FROM audit_chain ORDER BY seq_id DESC LIMIT 1"
            ).fetchone()
            prev_hash = str(last["entry_hash"]) if last else GENESIS_HASH
            entry_hash = self._compute_entry_hash(
                ts, event_type, actor_id, actor_role, target_str, payload_json, prev_hash
            )
            cur = self._conn.execute(
                """
                INSERT INTO audit_chain (
                    timestamp_utc, event_type, actor_id, actor_role,
                    target_hash, payload_json, prev_hash, entry_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (ts, event_type, actor_id, actor_role, target_str, payload_json, prev_hash, entry_hash),
            )
            seq_id = int(cur.lastrowid)
            self._conn.commit()

        return {
            "seq_id": seq_id,
            "timestamp": ts[11:19],
            "timestamp_utc": ts,
            "event": event_type,
            "actor_id": actor_id,
            "actor_role": actor_role,
            "target_hash": target_str,
            "payload": payload or {},
            "prev_hash": prev_hash[:12],
            "entry_hash": entry_hash[:12],
            "full_entry_hash": entry_hash,
        }

    def get_recent_audit_events(self, limit: int = 40) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT seq_id, timestamp_utc, event_type, actor_id, actor_role,
                       target_hash, payload_json, prev_hash, entry_hash
                FROM audit_chain
                ORDER BY seq_id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        results: List[Dict[str, Any]] = []
        for r in rows:
            try:
                payload = json.loads(r["payload_json"])
            except json.JSONDecodeError:
                payload = {}
            results.append(
                {
                    "seq_id": int(r["seq_id"]),
                    "timestamp": str(r["timestamp_utc"])[11:19],
                    "timestamp_utc": str(r["timestamp_utc"]),
                    "event": str(r["event_type"]),
                    "actor_id": str(r["actor_id"]),
                    "actor_role": str(r["actor_role"]),
                    "target_hash": str(r["target_hash"] or ""),
                    "prev_hash": str(r["prev_hash"])[:12],
                    "entry_hash": str(r["entry_hash"])[:12],
                    **payload,
                }
            )
        return results

    def verify_audit_chain(self) -> Dict[str, Any]:
        """Recompute SHA-256 link from Genesis to Tip to detect any database tampering."""
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT seq_id, timestamp_utc, event_type, actor_id, actor_role,
                       target_hash, payload_json, prev_hash, entry_hash
                FROM audit_chain
                ORDER BY seq_id ASC
                """
            ).fetchall()

        expected_prev = GENESIS_HASH
        head_hash = GENESIS_HASH
        for r in rows:
            seq_id = int(r["seq_id"])
            if str(r["prev_hash"]) != expected_prev:
                return {
                    "valid": False,
                    "checked_records": seq_id,
                    "total_records": len(rows),
                    "broken_at_seq": seq_id,
                    "reason": "PREV_HASH_MISMATCH",
                    "head_hash": head_hash,
                }
            recomputed = self._compute_entry_hash(
                str(r["timestamp_utc"]),
                str(r["event_type"]),
                str(r["actor_id"]),
                str(r["actor_role"]),
                str(r["target_hash"] or ""),
                str(r["payload_json"]),
                expected_prev,
            )
            if recomputed != str(r["entry_hash"]):
                return {
                    "valid": False,
                    "checked_records": seq_id,
                    "total_records": len(rows),
                    "broken_at_seq": seq_id,
                    "reason": "ENTRY_HASH_TAMPERED",
                    "head_hash": head_hash,
                }
            expected_prev = recomputed
            head_hash = recomputed

        return {
            "valid": True,
            "checked_records": len(rows),
            "total_records": len(rows),
            "broken_at_seq": None,
            "head_hash": head_hash,
        }

    def count_audit_records(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) FROM audit_chain").fetchone()
            return int(row[0]) if row else 0

    # -------------------------------------------------------------------------
    # Durable Idempotency Records (Survives restarts)
    # -------------------------------------------------------------------------
    def get_idempotency_record(self, idem_key: str) -> Optional[Dict[str, Any]]:
        now = time.time()
        with self._lock:
            self._conn.execute("DELETE FROM idempotency_records WHERE expires_at <= ?", (now,))
            row = self._conn.execute(
                "SELECT response_json FROM idempotency_records WHERE idem_key = ?",
                (idem_key,),
            ).fetchone()
            self._conn.commit()
            if row is None:
                return None
            return json.loads(row["response_json"])

    def set_idempotency_record(self, idem_key: str, response: Dict[str, Any], ttl_seconds: float) -> None:
        expires_at = time.time() + ttl_seconds
        payload = json.dumps(response, ensure_ascii=False, default=str)
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO idempotency_records (idem_key, response_json, expires_at)
                VALUES (?, ?, ?)
                ON CONFLICT(idem_key) DO UPDATE SET
                    response_json = excluded.response_json,
                    expires_at = excluded.expires_at
                """,
                (idem_key, payload, expires_at),
            )
            self._conn.commit()

    def clear_idempotency_records(self) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM idempotency_records")
            self._conn.commit()

    # -------------------------------------------------------------------------
    # Signed NAPAS Freeze Dispatches & Transaction Journal
    # -------------------------------------------------------------------------
    def save_freeze_dispatch(self, dispatch_id: str, payload: Dict[str, Any], signature_hex: str) -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._lock:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO freeze_dispatches (dispatch_id, payload_json, signature_hex, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (dispatch_id, json.dumps(payload, ensure_ascii=False, default=str), signature_hex, now),
            )
            self._conn.commit()

    def list_freeze_dispatches(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload_json, signature_hex, created_at FROM freeze_dispatches ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        out: List[Dict[str, Any]] = []
        for r in rows:
            item = json.loads(r["payload_json"])
            item["signature_sha256"] = str(r["signature_hex"])
            out.append(item)
        return out

    def append_transaction_journal(
        self, tx_id: str, source_id: str, target_id: str, amount: float, timestamp: float, channel: str
    ) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT OR IGNORE INTO transactions_journal (tx_id, source_id, target_id, amount, timestamp, channel)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (tx_id, source_id, target_id, amount, timestamp, channel),
            )
            self._conn.commit()

    def count_journaled_transactions(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) FROM transactions_journal").fetchone()
            return int(row[0]) if row else 0
