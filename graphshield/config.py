"""12-Factor Environment Configuration for GraphShield v4.0 Production Middleware."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict


def _parse_bool(val: str | None, default: bool) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _parse_api_keys(raw: str | None) -> Dict[str, str]:
    default_keys = {
        "gs_gw_live_key": "CORE_GATEWAY",
        "gs_soc_live_key": "SOC_ANALYST",
        "gs_aml_live_key": "AML_COMPLIANCE_OFFICER",
        "gs_aud_live_key": "NHNN_AUDITOR",
    }
    if not raw:
        return default_keys
    parsed: Dict[str, str] = {}
    for pair in raw.split(","):
        if ":" in pair:
            k, role = pair.split(":", 1)
            if k.strip() and role.strip():
                parsed[k.strip()] = role.strip().upper()
    return parsed or default_keys


@dataclass
class GraphShieldConfig:
    """Typed runtime configuration supporting 12-Factor environment overrides."""

    env: str = "production"
    host: str = "0.0.0.0"
    port: int = 5000
    log_level: str = "INFO"

    # Durable WAL SQLite storage path (or ":memory:" for ephemeral/unit tests)
    db_path: str = "data/graphshield_state.db"

    # Cryptographic keys (AES-256-GCM vault, NĐ13 HMAC salt, HS256 JWT, NAPAS Webhook)
    master_key: str = "GS_DEV_MASTER_KEY_REPLACE_IN_PROD_2026_AES256"
    nd13_salt: str = "GS_ND13_VN_CORE_BANKING_SALT_2026"
    jwt_secret: str = "GS_JWT_HS256_SIGNING_SECRET_2026_CORE"
    napas_webhook_secret: str = "GS_NAPAS_247_HMAC_WEBHOOK_SECRET_2026"

    # Security & RBAC
    strict_auth: bool = False
    demo_auth_enabled: bool = True
    jwt_ttl_seconds: int = 3600
    api_keys: Dict[str, str] = field(default_factory=lambda: _parse_api_keys(None))

    # Resilience & Bounded Memory Controls
    rate_limit_per_min: int = 600
    sla_budget_ms: float = 100.0
    sliding_window_sec: float = 300.0
    max_retained_window_sec: float = 3600.0
    max_edges_in_memory: int = 50_000
    circuit_failure_threshold: int = 5
    circuit_recovery_timeout_sec: float = 15.0

    @classmethod
    def from_env(cls) -> "GraphShieldConfig":
        return cls(
            env=os.environ.get("GRAPHSHIELD_ENV", "production"),
            host=os.environ.get("GRAPHSHIELD_HOST", "0.0.0.0"),
            port=int(os.environ.get("GRAPHSHIELD_PORT", "5000")),
            log_level=os.environ.get("GRAPHSHIELD_LOG_LEVEL", "INFO"),
            db_path=os.environ.get("GRAPHSHIELD_DB_PATH", "data/graphshield_state.db"),
            master_key=os.environ.get(
                "GRAPHSHIELD_MASTER_KEY", "GS_DEV_MASTER_KEY_REPLACE_IN_PROD_2026_AES256"
            ),
            nd13_salt=os.environ.get(
                "GRAPHSHIELD_ND13_SALT", "GS_ND13_VN_CORE_BANKING_SALT_2026"
            ),
            jwt_secret=os.environ.get(
                "GRAPHSHIELD_JWT_SECRET", "GS_JWT_HS256_SIGNING_SECRET_2026_CORE"
            ),
            napas_webhook_secret=os.environ.get(
                "NAPAS_WEBHOOK_SECRET", "GS_NAPAS_247_HMAC_WEBHOOK_SECRET_2026"
            ),
            strict_auth=_parse_bool(os.environ.get("GRAPHSHIELD_STRICT_AUTH"), False),
            demo_auth_enabled=_parse_bool(os.environ.get("GRAPHSHIELD_DEMO_AUTH_ENABLED"), True),
            jwt_ttl_seconds=int(os.environ.get("GRAPHSHIELD_JWT_TTL_SEC", "3600")),
            api_keys=_parse_api_keys(os.environ.get("GRAPHSHIELD_API_KEYS")),
            rate_limit_per_min=int(os.environ.get("GRAPHSHIELD_RATE_LIMIT_PER_MIN", "600")),
            sla_budget_ms=float(os.environ.get("GRAPHSHIELD_SLA_BUDGET_MS", "100.0")),
            sliding_window_sec=float(os.environ.get("GRAPHSHIELD_SLIDING_WINDOW_SEC", "300.0")),
            max_retained_window_sec=float(os.environ.get("GRAPHSHIELD_MAX_RETAINED_WINDOW_SEC", "3600.0")),
            max_edges_in_memory=int(os.environ.get("GRAPHSHIELD_MAX_EDGES_MEMORY", "50000")),
        )
