"""Pydantic v2 Strict API Request Validation Schemas & RFC 7807 Problem Details Helper."""

from __future__ import annotations

from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

ACCOUNT_ID_REGEX = r"^[A-Za-z0-9_\-\.]{2,64}$"


class TransactionIngestSchema(BaseModel):
    """Strict input contract for POST /api/transactions and POST /api/v1/transactions."""

    model_config = ConfigDict(extra="ignore")

    source_id: str = Field(..., pattern=ACCOUNT_ID_REGEX, description="Source bank account ID")
    target_id: str = Field(..., pattern=ACCOUNT_ID_REGEX, description="Target bank account ID")
    amount: float = Field(..., gt=0, le=500_000_000_000, description="Transfer value in VND")
    channel: Literal["VietQR", "NAPAS247", "INTERNAL", "IBFT"] = "VietQR"
    source_owner: Optional[str] = Field(default=None, max_length=120)
    source_bank: str = Field(default="Vietcombank", min_length=2, max_length=40)
    source_kyc: Literal["VERIFIED_CHIP", "ENTERPRISE", "BASIC", "UNVERIFIED", "FAKE_ID"] = "VERIFIED_CHIP"
    source_age_days: int = Field(default=200, ge=0, le=36500)
    target_owner: Optional[str] = Field(default=None, max_length=120)
    target_bank: str = Field(default="VPBank", min_length=2, max_length=40)
    target_kyc: Literal["VERIFIED_CHIP", "ENTERPRISE", "BASIC", "UNVERIFIED", "FAKE_ID"] = "UNVERIFIED"
    target_age_days: int = Field(default=3, ge=0, le=36500)
    is_whitelisted_merchant: bool = False
    idempotency_key: Optional[str] = Field(default=None, max_length=128)
    masked: bool = False

    @field_validator("target_id")
    @classmethod
    def check_not_self_transfer(cls, v: str, info) -> str:
        src = info.data.get("source_id")
        if src and v == src:
            raise ValueError("source_id and target_id must be distinct accounts")
        return v


class FreezeRequestSchema(BaseModel):
    """Strict input contract for POST /api/freeze and POST /api/v1/freeze."""

    model_config = ConfigDict(extra="ignore")

    mode: Optional[Literal["auto_ring", "single"]] = None
    account_id: Optional[str] = Field(default=None, pattern=ACCOUNT_ID_REGEX)
    reason: str = Field(
        default="Điều 11 QĐ 2345/QĐ-NHNN - Phong tỏa khẩn cấp mạng lưới nghi vấn rửa tiền",
        min_length=5,
        max_length=300,
    )
    masked: bool = False


class VaultRevealSchema(BaseModel):
    """Strict input contract for POST /api/privacy/reveal and POST /api/v1/privacy/reveal."""

    model_config = ConfigDict(extra="ignore")

    account_id: str = Field(..., min_length=2, max_length=80)
    officer_role: Optional[str] = Field(default=None, max_length=64)
    reason: str = Field(
        default="QĐ 2345 Art. 11 Incident Verification",
        min_length=5,
        max_length=300,
    )


class DemoSessionSchema(BaseModel):
    """Input contract for issuing a scoped SOC session JWT."""

    model_config = ConfigDict(extra="ignore")

    role: Literal["CORE_GATEWAY", "SOC_ANALYST", "AML_COMPLIANCE_OFFICER", "NHNN_AUDITOR"] = "AML_COMPLIANCE_OFFICER"
    subject: str = Field(default="soc_operator_01", min_length=2, max_length=64)


def problem_payload(
    status: int,
    title: str,
    detail: str,
    error_code: str,
    request_id: str,
    errors: Optional[Any] = None,
) -> Dict[str, Any]:
    """Build an RFC 7807 Problem Details JSON error response."""
    body: Dict[str, Any] = {
        "type": f"https://graphshield.local/errors/{error_code.lower()}",
        "title": title,
        "status": status,
        "detail": detail,
        "error_code": error_code,
        "request_id": request_id,
        "success": False,
    }
    if errors is not None:
        body["errors"] = errors
    return body
