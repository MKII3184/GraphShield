"""
Enterprise Security Module for GraphShield v4.0 Production:
  - Stateless HS256 JWT issuance & verification (zero external JWT dependency drift)
  - Service X-API-Key authentication
  - Fine-grained RBAC Permission Matrix (CORE_GATEWAY, SOC_ANALYST, AML_COMPLIANCE_OFFICER, NHNN_AUDITOR)
  - HMAC-SHA256 webhook signature generator & constant-time verifier
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional, Set, Tuple

from graphshield.config import GraphShieldConfig

ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    "CORE_GATEWAY": {"tx:ingest", "graph:read"},
    "SOC_ANALYST": {"graph:read", "tx:ingest", "account:freeze", "audit:read"},
    "AML_COMPLIANCE_OFFICER": {
        "graph:read",
        "tx:ingest",
        "account:freeze",
        "vault:reveal",
        "audit:read",
        "audit:verify",
        "compliance:str",
    },
    "NHNN_AUDITOR": {"graph:read", "audit:read", "audit:verify", "compliance:str"},
}


@dataclass(frozen=True)
class Principal:
    subject: str
    role: str
    auth_method: str  # "jwt", "api_key", "demo_fallback"

    def has_permission(self, perm: str) -> bool:
        return perm in ROLE_PERMISSIONS.get(self.role, set())


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode((segment + padding).encode("ascii"))


def issue_jwt(subject: str, role: str, secret: str, ttl_seconds: int = 3600) -> str:
    """Issue a signed HS256 JSON Web Token."""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": subject,
        "role": role,
        "iss": "graphshield-aml",
        "iat": now,
        "exp": now + ttl_seconds,
    }
    h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"


def verify_jwt(token: str, secret: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Verify an HS256 JWT signature and expiration. Returns (claims, error_reason)."""
    parts = token.strip().split(".")
    if len(parts) != 3:
        return None, "MALFORMED_JWT"
    h_b64, p_b64, s_b64 = parts
    try:
        header = json.loads(_b64url_decode(h_b64).decode("utf-8"))
        if header.get("alg") != "HS256":
            return None, "UNSUPPORTED_JWT_ALG"
        expected_sig = hmac.new(
            secret.encode("utf-8"), f"{h_b64}.{p_b64}".encode("ascii"), hashlib.sha256
        ).digest()
        provided_sig = _b64url_decode(s_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None, "INVALID_JWT_SIGNATURE"
        claims = json.loads(_b64url_decode(p_b64).decode("utf-8"))
    except Exception:
        return None, "CORRUPTED_JWT"

    exp = claims.get("exp")
    if not isinstance(exp, (int, float)) or time.time() > float(exp):
        return None, "EXPIRED_JWT"
    if "role" not in claims or claims["role"] not in ROLE_PERMISSIONS:
        return None, "INVALID_JWT_ROLE"
    return claims, None


def sign_webhook_payload(payload_bytes: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()


def verify_webhook_signature(payload_bytes: bytes, signature_hex: str, secret: str) -> bool:
    expected = sign_webhook_payload(payload_bytes, secret)
    return hmac.compare_digest(expected, signature_hex)


def resolve_principal(
    auth_header: Optional[str],
    api_key_header: Optional[str],
    config: GraphShieldConfig,
    fallback_role: str = "AML_COMPLIANCE_OFFICER",
) -> Tuple[Optional[Principal], Optional[str]]:
    """
    Resolve caller identity from Authorization: Bearer <jwt> or X-API-Key.
    Returns (Principal, error_code).
    - If an explicit Authorization/X-API-Key header is provided, it is ALWAYS strictly verified.
    - If no credential header is provided:
        * When config.strict_auth=True -> returns (None, "AUTH_REQUIRED") -> HTTP 401.
        * When config.strict_auth=False -> returns demo fallback principal.
    """
    if auth_header:
        if not auth_header.startswith("Bearer "):
            return None, "INVALID_AUTH_SCHEME"
        token = auth_header[7:].strip()
        claims, err = verify_jwt(token, config.jwt_secret)
        if err or claims is None:
            return None, err or "INVALID_JWT"
        return Principal(subject=str(claims.get("sub", "jwt_user")), role=str(claims["role"]), auth_method="jwt"), None

    if api_key_header:
        role = config.api_keys.get(api_key_header.strip())
        if not role:
            return None, "INVALID_API_KEY"
        return Principal(subject=f"apikey:{role.lower()}", role=role, auth_method="api_key"), None

    if config.strict_auth:
        return None, "AUTH_REQUIRED"

    return Principal(subject="demo_session", role=fallback_role, auth_method="demo_fallback"), None
