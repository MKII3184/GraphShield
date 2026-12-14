"""Data models for GraphShield Real-time AML & Mule Network Detection Engine."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


@dataclass
class AccountNode:
    """Represents a bank account vertex in the temporal transaction graph."""

    account_id: str
    owner_name: str
    bank_code: str
    kyc_status: str = "VERIFIED_CHIP"  # VERIFIED_CHIP, ENTERPRISE, BASIC, UNVERIFIED, FAKE_ID
    account_age_days: int = 180
    balance: float = 0.0
    role: str = "legit"  # legit, merchant, victim, mule, boss, cycle
    is_whitelisted_merchant: bool = False
    tax_id: Optional[str] = None
    status: str = "ACTIVE"  # ACTIVE, FROZEN
    x: float = 0.0
    y: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TransactionEdge:
    """Represents a directed monetary transfer edge in the temporal transaction graph."""

    tx_id: str
    source_id: str
    target_id: str
    amount: float
    timestamp: float
    channel: str = "VietQR"  # VietQR, NAPAS247, INTERNAL
    idempotency_key: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RiskBreakdown:
    """Composite Graph + ML Risk Assessment for a single account node."""

    total_score: int
    pattern_score: float
    kyc_score: float
    velocity_score: float
    centrality_score: float
    ml_anomaly_prob: float
    decision: str  # ALLOW, CHALLENGE_BIOMETRIC, BLOCK_AND_FREEZE, PROTECTIVE_HOLD
    reasons: List[str] = field(default_factory=list)
    drain_rate: float = 0.0
    min_holding_seconds: Optional[float] = None
    in_degree: int = 0
    out_degree: int = 0
    inflow_vnd: float = 0.0
    outflow_vnd: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AlertEvent:
    """Real-time AML / anti-mule incident alert emitted by the graph engine."""

    alert_id: str
    severity: str  # INFO, WARN, DANGER, CRITICAL
    pattern_type: str  # NORMAL, SMURFING_2345, TARJAN_CYCLE, HIGH_DRAIN_MULE, WHITELIST_SAFE, SYSTEM_FREEZE
    title: str
    detail: str
    involved_nodes: List[str]
    timestamp_str: str
    risk_score: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
