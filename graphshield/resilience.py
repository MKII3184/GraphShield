"""
Production Resilience & Observability Primitives for GraphShield v4.0:
  - Thread-safe SlidingWindowRateLimiter (HTTP 429 protection)
  - Core Banking SLA CircuitBreaker (CLOSED -> OPEN -> HALF_OPEN graceful degradation)
  - Thread-safe Prometheus MetricsRegistry (/metrics text exposition)
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Tuple


class SlidingWindowRateLimiter:
    """Thread-safe per-client sliding-window rate limiter."""

    def __init__(self, limit_per_minute: int = 600, window_seconds: float = 60.0) -> None:
        self.limit = max(1, limit_per_minute)
        self.window_seconds = window_seconds
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, client_key: str) -> Tuple[bool, int, int]:
        """Return (allowed, remaining, reset_in_seconds)."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            q = self._buckets[client_key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= self.limit:
                reset_sec = max(1, int(self.window_seconds - (now - q[0])))
                return False, 0, reset_sec
            q.append(now)
            remaining = max(0, self.limit - len(q))
            return True, remaining, int(self.window_seconds)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


class CircuitBreaker:
    """
    Protects Core Banking payment SLA (100ms):
      - CLOSED: normal graph engine execution
      - OPEN: tripped after consecutive engine failures; serves deterministic fail-safe decision
      - HALF_OPEN: probes engine recovery after recovery_timeout_sec
    """

    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

    def __init__(self, failure_threshold: int = 5, recovery_timeout_sec: float = 15.0) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout_sec = recovery_timeout_sec
        self._state = self.CLOSED
        self._failure_count = 0
        self._opened_at: float = 0.0
        self._lock = threading.Lock()

    @property
    def state(self) -> str:
        with self._lock:
            if self._state == self.OPEN and (time.monotonic() - self._opened_at) >= self.recovery_timeout_sec:
                self._state = self.HALF_OPEN
            return self._state

    def allow_request(self) -> bool:
        return self.state != self.OPEN

    def record_success(self) -> None:
        with self._lock:
            self._failure_count = 0
            self._state = self.CLOSED

    def record_failure(self) -> None:
        with self._lock:
            self._failure_count += 1
            if self._failure_count >= self.failure_threshold:
                self._state = self.OPEN
                self._opened_at = time.monotonic()

    def fallback_decision(self, amount_vnd: float) -> str:
        """Fail-Open for micro-payments, Fail-Safe Biometric Challenge for QĐ 2345 high-value transfers."""
        return "CHALLENGE_BIOMETRIC" if amount_vnd >= 10_000_000.0 else "ALLOW"

    def state_numeric(self) -> int:
        s = self.state
        return 0 if s == self.CLOSED else (1 if s == self.HALF_OPEN else 2)


class MetricsRegistry:
    """Thread-safe Prometheus text exposition metrics registry."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.http_requests_total: Dict[Tuple[str, str, int], int] = defaultdict(int)
        self.tx_ingested_total: Dict[Tuple[str, str], int] = defaultdict(int)
        self.idempotency_hits_total: int = 0
        self.rate_limited_total: int = 0
        self.vault_reveals_authorized_total: int = 0
        self.vault_reveals_denied_total: int = 0
        self.accounts_frozen_total: int = 0
        self.eval_latencies_ms: Deque[float] = deque(maxlen=500)

    def observe_http(self, method: str, endpoint: str, status: int) -> None:
        with self._lock:
            self.http_requests_total[(method, endpoint, status)] += 1

    def observe_tx(self, channel: str, decision: str, latency_ms: float) -> None:
        with self._lock:
            self.tx_ingested_total[(channel, decision)] += 1
            self.eval_latencies_ms.append(latency_ms)

    def inc_idempotency_hit(self) -> None:
        with self._lock:
            self.idempotency_hits_total += 1

    def inc_rate_limited(self) -> None:
        with self._lock:
            self.rate_limited_total += 1

    def inc_vault_reveal(self, authorized: bool) -> None:
        with self._lock:
            if authorized:
                self.vault_reveals_authorized_total += 1
            else:
                self.vault_reveals_denied_total += 1

    def inc_accounts_frozen(self, count: int) -> None:
        with self._lock:
            self.accounts_frozen_total += count

    def render_prometheus_text(
        self,
        *,
        active_vertices: int,
        active_edges: int,
        evicted_edges: int,
        smurfing_rings: int,
        tarjan_cycles: int,
        prevented_loss_vnd: float,
        audit_chain_length: int,
        circuit_state_num: int,
    ) -> str:
        with self._lock:
            lats = list(self.eval_latencies_ms)
            avg_lat = round(sum(lats) / len(lats), 3) if lats else 0.0
            max_lat = round(max(lats), 3) if lats else 0.0

            lines = [
                "# HELP graphshield_active_graph_vertices Current number of bank accounts in memory graph",
                "# TYPE graphshield_active_graph_vertices gauge",
                f"graphshield_active_graph_vertices {active_vertices}",
                "# HELP graphshield_active_graph_edges Current number of transaction edges in memory graph",
                "# TYPE graphshield_active_graph_edges gauge",
                f"graphshield_active_graph_edges {active_edges}",
                "# HELP graphshield_evicted_edges_total Edges evicted by bounded-memory sliding window compaction",
                "# TYPE graphshield_evicted_edges_total counter",
                f"graphshield_evicted_edges_total {evicted_edges}",
                "# HELP graphshield_smurfing_rings_active Detected Fan-out -> Fan-in Smurfing rings in active window",
                "# TYPE graphshield_smurfing_rings_active gauge",
                f"graphshield_smurfing_rings_active {smurfing_rings}",
                "# HELP graphshield_tarjan_cycles_active Detected Tarjan SCC circular layering cycles in active window",
                "# TYPE graphshield_tarjan_cycles_active gauge",
                f"graphshield_tarjan_cycles_active {tarjan_cycles}",
                "# HELP graphshield_accounts_frozen_total Total mule/laundering accounts frozen via Auto-Intervention",
                "# TYPE graphshield_accounts_frozen_total counter",
                f"graphshield_accounts_frozen_total {self.accounts_frozen_total}",
                "# HELP graphshield_prevented_loss_vnd_total Total estimated victim funds protected in VND",
                "# TYPE graphshield_prevented_loss_vnd_total counter",
                f"graphshield_prevented_loss_vnd_total {round(prevented_loss_vnd)}",
                "# HELP graphshield_idempotency_hits_total Duplicate transaction retries blocked by Idempotency-Key",
                "# TYPE graphshield_idempotency_hits_total counter",
                f"graphshield_idempotency_hits_total {self.idempotency_hits_total}",
                "# HELP graphshield_rate_limited_total Requests rejected with HTTP 429 Too Many Requests",
                "# TYPE graphshield_rate_limited_total counter",
                f"graphshield_rate_limited_total {self.rate_limited_total}",
                "# HELP graphshield_vault_reveals_total Privacy Vault AES-256-GCM reveal attempts by status",
                "# TYPE graphshield_vault_reveals_total counter",
                f'graphshield_vault_reveals_total{{status="authorized"}} {self.vault_reveals_authorized_total}',
                f'graphshield_vault_reveals_total{{status="denied"}} {self.vault_reveals_denied_total}',
                "# HELP graphshield_audit_chain_length Total records in SHA-256 tamper-evident audit ledger",
                "# TYPE graphshield_audit_chain_length gauge",
                f"graphshield_audit_chain_length {audit_chain_length}",
                "# HELP graphshield_circuit_breaker_state Circuit breaker state (0=CLOSED, 1=HALF_OPEN, 2=OPEN)",
                "# TYPE graphshield_circuit_breaker_state gauge",
                f"graphshield_circuit_breaker_state {circuit_state_num}",
                "# HELP graphshield_eval_latency_ms_avg Rolling average graph risk evaluation latency (ms)",
                "# TYPE graphshield_eval_latency_ms_avg gauge",
                f"graphshield_eval_latency_ms_avg {avg_lat}",
                "# HELP graphshield_eval_latency_ms_max Rolling max graph risk evaluation latency (ms)",
                "# TYPE graphshield_eval_latency_ms_max gauge",
                f"graphshield_eval_latency_ms_max {max_lat}",
                "# HELP graphshield_transactions_ingested_total Total transactions ingested by channel and decision",
                "# TYPE graphshield_transactions_ingested_total counter",
            ]
            for (ch, dec), cnt in sorted(self.tx_ingested_total.items()):
                lines.append(f'graphshield_transactions_ingested_total{{channel="{ch}",decision="{dec}"}} {cnt}')
            lines.append("# HELP graphshield_http_requests_total Total HTTP requests processed")
            lines.append("# TYPE graphshield_http_requests_total counter")
            for (method, ep, st), cnt in sorted(self.http_requests_total.items()):
                lines.append(f'graphshield_http_requests_total{{method="{method}",endpoint="{ep}",status="{st}"}} {cnt}')
            return "\n".join(lines) + "\n"
