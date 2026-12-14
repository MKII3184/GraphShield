"""
GraphShield Core Engine: In-Memory Temporal Directed Multi-Graph & Hybrid ML Anomaly Detection.

Implements 5 core mechanisms:
1. Fan-out -> Fan-in Smurfing Detection (QĐ 2345/QĐ-NHNN 10M VND structuring evasion)
2. Tarjan's Strongly Connected Components (SCC) & Directed Cycle Detection O(|V| + |E|)
3. Drain Velocity & Holding Time Temporal Kinetics (Merchant Whitelist False-Positive Guard)
4. Composite Topological Risk Scoring + Pre-trained IsolationForest ML Anomaly Probability
5. Active Auto-Intervention & NAPAS 24/7 Emergency Freeze Protocol
"""

from __future__ import annotations

import bisect
import math
import time
import uuid
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

from graphshield.models import AccountNode, AlertEvent, RiskBreakdown, TransactionEdge

try:
    from sklearn.ensemble import IsolationForest
except ImportError:  # pragma: no cover - fallback when sklearn is absent
    IsolationForest = None  # type: ignore

# Module-level cached IsolationForest model trained on normal baseline Vietnamese banking profiles
_CACHED_ISO_FOREST: Optional[Any] = None


def _get_shared_ml_model() -> Optional[Any]:
    """Return a pre-fitted IsolationForest trained on normal account behavioral baselines."""
    global _CACHED_ISO_FOREST
    if _CACHED_ISO_FOREST is not None:
        return _CACHED_ISO_FOREST
    if IsolationForest is None:
        return None

    rng = np.random.default_rng(2345)
    n_normal = 400
    # Features: [in_deg, out_deg, drain_rate, inv_holding_time, near_2345_ratio, young_flag, bank_diversity]
    normal_p2p = np.column_stack(
        [
            rng.integers(0, 4, size=n_normal),               # in_deg
            rng.integers(0, 4, size=n_normal),               # out_deg
            rng.uniform(0.0, 0.45, size=n_normal),           # drain_rate
            rng.uniform(0.0, 0.05, size=n_normal),           # inv_holding_time (1/(1+Ht/60))
            rng.uniform(0.0, 0.05, size=n_normal),           # near_2345_ratio
            rng.choice([0.0, 0.0, 0.0, 0.2], size=n_normal), # young_flag
            rng.integers(1, 3, size=n_normal),               # bank_diversity
        ]
    )
    # Include legitimate high-fan-in retail merchants (many inflows, near-zero immediate drain, established age)
    n_merch = 60
    normal_merchants = np.column_stack(
        [
            rng.integers(5, 25, size=n_merch),               # high in_deg
            rng.integers(0, 2, size=n_merch),                # low out_deg
            rng.uniform(0.0, 0.15, size=n_merch),            # very low immediate drain
            rng.uniform(0.0, 0.02, size=n_merch),            # long holding time
            rng.uniform(0.0, 0.15, size=n_merch),            # occasional large order
            np.zeros(n_merch),                               # mature enterprise
            rng.integers(2, 6, size=n_merch),                # multi-bank VietQR customers
        ]
    )
    baseline = np.vstack([normal_p2p, normal_merchants])
    model = IsolationForest(
        n_estimators=80,
        contamination=0.04,
        random_state=2345,
        n_jobs=1,
    )
    model.fit(baseline)
    _CACHED_ISO_FOREST = model
    return _CACHED_ISO_FOREST


class TemporalTransactionGraph:
    """In-memory Temporal Directed Multi-Graph Engine for real-time AML detection."""

    # QĐ 2345/QĐ-NHNN single-transaction biometric threshold = 10,000,000 VND
    QD2345_SINGLE_THRESHOLD = 10_000_000.0
    QD2345_STRUCTURING_LOW = 7_000_000.0
    QD2345_DAILY_THRESHOLD = 20_000_000.0

    def __init__(self, sliding_window_sec: float = 300.0) -> None:
        self.sliding_window_sec = sliding_window_sec
        self.nodes: Dict[str, AccountNode] = {}
        self.edges: List[TransactionEdge] = []
        self.out_adj: Dict[str, List[TransactionEdge]] = defaultdict(list)
        self.in_adj: Dict[str, List[TransactionEdge]] = defaultdict(list)
        self.risk_scores: Dict[str, RiskBreakdown] = {}
        self.alerts: List[AlertEvent] = []
        self.freeze_logs: List[Dict[str, Any]] = []
        self.audit_trail: List[Dict[str, Any]] = []
        self.detected_smurfing_rings: List[Dict[str, Any]] = []
        self.detected_cycles: List[Dict[str, Any]] = []
        self.last_latency_ms: float = 0.0
        self.prevented_loss_vnd: float = 0.0
        self.total_ingested_tx: int = 0
        self._ml_model = _get_shared_ml_model()

    def clear(self) -> None:
        self.nodes.clear()
        self.edges.clear()
        self.out_adj.clear()
        self.in_adj.clear()
        self.risk_scores.clear()
        self.alerts.clear()
        self.detected_smurfing_rings.clear()
        self.detected_cycles.clear()
        self.last_latency_ms = 0.0

    def add_node(self, node: AccountNode) -> None:
        self.nodes[node.account_id] = node

    def get_or_create_node(
        self,
        account_id: str,
        owner_name: Optional[str] = None,
        bank_code: str = "VCB",
        kyc_status: str = "UNVERIFIED",
        account_age_days: int = 5,
        balance: float = 0.0,
        role: str = "legit",
        is_whitelisted_merchant: bool = False,
        x: Optional[float] = None,
        y: Optional[float] = None,
    ) -> AccountNode:
        if account_id in self.nodes:
            return self.nodes[account_id]
        # Deterministic clean non-overlapping coordinate placement for dynamically injected nodes
        if x is None or y is None:
            idx = len(self.nodes)
            angle = (idx * 2.399963229728653)  # golden angle radians
            radius = 220 + (idx % 3) * 65
            x = round(radius * math.cos(angle), 1)
            y = round(radius * math.sin(angle), 1)
        node = AccountNode(
            account_id=account_id,
            owner_name=owner_name or f"TK {account_id}",
            bank_code=bank_code,
            kyc_status=kyc_status,
            account_age_days=account_age_days,
            balance=balance,
            role=role,
            is_whitelisted_merchant=is_whitelisted_merchant,
            x=x,
            y=y,
        )
        self.add_node(node)
        return node

    def add_transaction(self, edge: TransactionEdge) -> TransactionEdge:
        """Ingest a directed transaction edge into the temporal graph."""
        if edge.source_id not in self.nodes:
            self.get_or_create_node(edge.source_id)
        if edge.target_id not in self.nodes:
            self.get_or_create_node(edge.target_id)

        self.edges.append(edge)
        self.out_adj[edge.source_id].append(edge)
        self.in_adj[edge.target_id].append(edge)
        self.total_ingested_tx += 1

        # Update live balances conservatively
        src = self.nodes[edge.source_id]
        dst = self.nodes[edge.target_id]
        src.balance = max(0.0, src.balance - edge.amount)
        dst.balance += edge.amount

        self.audit_trail.insert(
            0,
            {
                "event": "TX_INGESTED",
                "tx_id": edge.tx_id,
                "source_id": edge.source_id,
                "target_id": edge.target_id,
                "amount": edge.amount,
                "channel": edge.channel,
                "timestamp": datetime.fromtimestamp(edge.timestamp).strftime("%H:%M:%S"),
            },
        )
        if len(self.audit_trail) > 100:
            self.audit_trail = self.audit_trail[:100]
        return edge

    def _get_active_edges(self, reference_time: Optional[float] = None) -> List[TransactionEdge]:
        if not self.edges:
            return []
        ref_t = reference_time if reference_time is not None else max(e.timestamp for e in self.edges)
        cutoff = ref_t - self.sliding_window_sec
        return [e for e in self.edges if e.timestamp >= cutoff]

    def _is_protected_merchant(self, node: AccountNode) -> bool:
        return (
            node.is_whitelisted_merchant
            or (node.kyc_status == "ENTERPRISE" and node.account_age_days >= 180)
        )

    # -------------------------------------------------------------------------
    # Mechanism 1: Fan-Out -> Fan-In Smurfing Detection (QĐ 2345 Evasion)
    # -------------------------------------------------------------------------
    def detect_smurfing_fanout_fanin(
        self, active_edges: Optional[List[TransactionEdge]] = None
    ) -> List[Dict[str, Any]]:
        """
        Detect 2-hop Smurfing Fan-Out -> Fan-In structures S -> {M_1..M_k} -> T
        designed to evade QĐ 2345's 10M VND single-transaction biometric threshold,
        as well as pre-aggregation structuring bursts (S -> >=3 young mules).
        """
        edges = active_edges if active_edges is not None else self._get_active_edges()
        out_map: Dict[str, List[TransactionEdge]] = defaultdict(list)
        for e in edges:
            out_map[e.source_id].append(e)

        findings: List[Dict[str, Any]] = []
        seen_signatures: Set[Tuple[str, Optional[str]]] = set()

        for src_id, src_edges in out_map.items():
            # Candidate near-threshold QĐ 2345 structuring transfers (7M to <10M VND)
            structuring_edges = [
                e
                for e in src_edges
                if self.QD2345_STRUCTURING_LOW <= e.amount < self.QD2345_SINGLE_THRESHOLD
                and e.target_id != src_id
                and not self._is_protected_merchant(self.nodes[e.target_id])
            ]
            if len(structuring_edges) < 3:
                continue

            # Map candidate aggregators T reached via 2-hop paths S -> M -> T
            agg_to_mules: Dict[str, Dict[str, Tuple[TransactionEdge, TransactionEdge]]] = defaultdict(dict)
            for e1 in structuring_edges:
                m_id = e1.target_id
                for e2 in out_map.get(m_id, []):
                    t_id = e2.target_id
                    if t_id == src_id or t_id == m_id:
                        continue
                    dt = e2.timestamp - e1.timestamp
                    if 0 <= dt <= self.sliding_window_sec:
                        # Check pass-through amount similarity per hop (>= 80% of inflow)
                        if 0.80 * e1.amount <= e2.amount <= 1.05 * e1.amount:
                            agg_to_mules[t_id][m_id] = (e1, e2)

            found_full_ring = False
            for agg_id, mule_hops in agg_to_mules.items():
                if len(mule_hops) >= 3:
                    sum_fanout = sum(pair[0].amount for pair in mule_hops.values())
                    sum_fanin = sum(pair[1].amount for pair in mule_hops.values())
                    conservation = sum_fanin / sum_fanout if sum_fanout > 0 else 0.0
                    if 0.80 <= conservation <= 1.05:
                        sig = (src_id, agg_id)
                        if sig not in seen_signatures:
                            seen_signatures.add(sig)
                            found_full_ring = True
                            mules_sorted = sorted(mule_hops.keys())
                            max_delay = max(
                                pair[1].timestamp - pair[0].timestamp
                                for pair in mule_hops.values()
                            )
                            findings.append(
                                {
                                    "type": "FULL_FANOUT_FANIN",
                                    "victim_id": src_id,
                                    "mule_ids": mules_sorted,
                                    "aggregator_id": agg_id,
                                    "total_fanout_vnd": sum_fanout,
                                    "total_fanin_vnd": sum_fanin,
                                    "flow_conservation": round(conservation, 4),
                                    "max_relay_seconds": round(max_delay, 1),
                                    "hop_count": len(mules_sorted),
                                }
                            )

            # Pre-aggregation burst detection (S -> >=3 young/unverified mules under 10M)
            if not found_full_ring:
                distinct_mules: Dict[str, TransactionEdge] = {}
                for e1 in structuring_edges:
                    m_node = self.nodes[e1.target_id]
                    if m_node.account_age_days < 15 or m_node.kyc_status in {
                        "UNVERIFIED",
                        "UNVERIFIED_BASIC",
                        "FAKE_ID",
                        "BASIC",
                    }:
                        distinct_mules[e1.target_id] = e1
                if len(distinct_mules) >= 3:
                    sig = (src_id, None)
                    if sig not in seen_signatures:
                        seen_signatures.add(sig)
                        total_amt = sum(e.amount for e in distinct_mules.values())
                        findings.append(
                            {
                                "type": "PRE_AGGREGATION_SMURFING",
                                "victim_id": src_id,
                                "mule_ids": sorted(distinct_mules.keys()),
                                "aggregator_id": None,
                                "total_fanout_vnd": total_amt,
                                "total_fanin_vnd": 0.0,
                                "flow_conservation": 0.0,
                                "max_relay_seconds": 0.0,
                                "hop_count": len(distinct_mules),
                            }
                        )

        return findings

    # -------------------------------------------------------------------------
    # Mechanism 2: Tarjan's SCC & Elementary Directed Cycle Detection O(|V|+|E|)
    # -------------------------------------------------------------------------
    def detect_tarjan_cycles(
        self, active_edges: Optional[List[TransactionEdge]] = None
    ) -> List[Dict[str, Any]]:
        """
        Run Tarjan's Strongly Connected Components (SCC) algorithm in O(|V| + |E|),
        then extract elementary directed cycles inside non-trivial SCCs with high
        monetary value retention (Circular Layering).
        """
        edges = active_edges if active_edges is not None else self._get_active_edges()
        adj: Dict[str, Dict[str, TransactionEdge]] = defaultdict(dict)
        active_nodes: Set[str] = set()

        for e in edges:
            if e.source_id == e.target_id:
                continue
            active_nodes.add(e.source_id)
            active_nodes.add(e.target_id)
            # Keep the highest-value edge between a pair in the current window
            prev = adj[e.source_id].get(e.target_id)
            if prev is None or e.amount > prev.amount:
                adj[e.source_id][e.target_id] = e

        index_counter = 0
        stack: List[str] = []
        on_stack: Set[str] = set()
        indices: Dict[str, int] = {}
        lowlink: Dict[str, int] = {}
        sccs: List[List[str]] = []

        def strongconnect(v: str) -> None:
            nonlocal index_counter
            indices[v] = index_counter
            lowlink[v] = index_counter
            index_counter += 1
            stack.append(v)
            on_stack.add(v)

            for w in adj.get(v, ()):
                if w not in indices:
                    strongconnect(w)
                    lowlink[v] = min(lowlink[v], lowlink[w])
                elif w in on_stack:
                    lowlink[v] = min(lowlink[v], indices[w])

            if lowlink[v] == indices[v]:
                component: List[str] = []
                while True:
                    w = stack.pop()
                    on_stack.remove(w)
                    component.append(w)
                    if w == v:
                        break
                if len(component) >= 2:
                    sccs.append(component)

        for node_id in sorted(active_nodes):
            if node_id not in indices:
                strongconnect(node_id)

        cycles_found: List[Dict[str, Any]] = []
        seen_cycle_sets: Set[Tuple[str, ...]] = set()

        for scc in sccs:
            scc_set = set(scc)
            # Extract elementary directed cycles (length 3..8, or length 2 high-value wash)
            for start in sorted(scc):
                path = [start]
                visited = {start}

                def dfs_cycle(curr: str, depth: int) -> None:
                    if depth > 7:
                        return
                    for nxt, edge in adj.get(curr, {}).items():
                        if nxt not in scc_set:
                            continue
                        if nxt == start and len(path) >= 3:
                            canon = tuple(sorted(path))
                            if canon in seen_cycle_sets:
                                continue
                            cycle_edges = [
                                adj[path[i]][path[(i + 1) % len(path)]]
                                for i in range(len(path))
                            ]
                            amounts = [ce.amount for ce in cycle_edges]
                            max_amt = max(amounts)
                            min_amt = min(amounts)
                            retention = min_amt / max_amt if max_amt > 0 else 0.0
                            # Filter trivial micro-payments; require meaningful circular layering
                            if retention >= 0.80 and max_amt >= 1_000_000:
                                seen_cycle_sets.add(canon)
                                banks = sorted(
                                    {self.nodes[nid].bank_code for nid in path if nid in self.nodes}
                                )
                                cycles_found.append(
                                    {
                                        "cycle_nodes": list(path),
                                        "length": len(path),
                                        "banks_involved": banks,
                                        "min_amount_vnd": min_amt,
                                        "max_amount_vnd": max_amt,
                                        "value_retention": round(retention, 4),
                                        "dissipation_pct": round((1.0 - retention) * 100.0, 2),
                                    }
                                )
                        elif nxt not in visited and nxt > start:
                            visited.add(nxt)
                            path.append(nxt)
                            dfs_cycle(nxt, depth + 1)
                            path.pop()
                            visited.remove(nxt)

                dfs_cycle(start, 1)

        return cycles_found

    # -------------------------------------------------------------------------
    # Mechanism 3: Drain Velocity & Holding Time Kinetics
    # -------------------------------------------------------------------------
    def compute_drain_velocity(
        self, active_edges: Optional[List[TransactionEdge]] = None
    ) -> Dict[str, Dict[str, Any]]:
        """Compute inflow, outflow, Drain Rate (Dr), and minimum Holding Time (Ht) per node."""
        edges = active_edges if active_edges is not None else self._get_active_edges()
        in_edges_map: Dict[str, List[TransactionEdge]] = defaultdict(list)
        out_edges_map: Dict[str, List[TransactionEdge]] = defaultdict(list)

        for e in edges:
            out_edges_map[e.source_id].append(e)
            in_edges_map[e.target_id].append(e)

        active_node_ids = set(in_edges_map.keys()) | set(out_edges_map.keys())
        stats: Dict[str, Dict[str, Any]] = {}
        for node_id in active_node_ids:
            node = self.nodes.get(node_id)
            if node is None:
                continue
            ins = in_edges_map.get(node_id, [])
            outs = out_edges_map.get(node_id, [])
            inflow = sum(e.amount for e in ins)
            outflow = sum(e.amount for e in outs)
            drain_rate = (outflow / inflow) if inflow > 0 else 0.0

            # Shortest non-negative holding interval between an inflow and a subsequent outflow: O(d_in log d_out)
            min_holding: Optional[float] = None
            if ins and outs:
                out_ts = sorted(e.timestamp for e in outs)
                n_out = len(out_ts)
                for e_in in ins:
                    pos = bisect.bisect_left(out_ts, e_in.timestamp)
                    if pos < n_out:
                        dt = out_ts[pos] - e_in.timestamp
                        if min_holding is None or dt < min_holding:
                            min_holding = dt

            distinct_in_banks = {
                self.nodes[e.source_id].bank_code for e in ins if e.source_id in self.nodes
            }
            distinct_out_banks = {
                self.nodes[e.target_id].bank_code for e in outs if e.target_id in self.nodes
            }

            stats[node_id] = {
                "in_degree": len(ins),
                "out_degree": len(outs),
                "inflow_vnd": inflow,
                "outflow_vnd": outflow,
                "drain_rate": round(min(drain_rate, 2.0), 4),
                "min_holding_seconds": round(min_holding, 1) if min_holding is not None else None,
                "bank_diversity": len(distinct_in_banks | distinct_out_banks | {node.bank_code}),
                "near_2345_count": sum(
                    1
                    for e in (ins + outs)
                    if self.QD2345_STRUCTURING_LOW <= e.amount < self.QD2345_SINGLE_THRESHOLD
                ),
            }

        return stats

    # -------------------------------------------------------------------------
    # Mechanism 4: Composite Topological + IsolationForest ML Risk Scoring
    # -------------------------------------------------------------------------
    def evaluate_all_risks(
        self, reference_time: Optional[float] = None
    ) -> Tuple[Dict[str, RiskBreakdown], List[AlertEvent], float]:
        """
        Execute all detection algorithms, compute Composite Risk Scores + ML anomaly
        probabilities for every node, and synthesize incident alerts.
        Returns: (risk_scores_by_node, alerts, measured_latency_ms)
        """
        t0 = time.perf_counter()
        active_edges = self._get_active_edges(reference_time=reference_time)

        smurf_rings = self.detect_smurfing_fanout_fanin(active_edges)
        cycles = self.detect_tarjan_cycles(active_edges)
        velocity_map = self.compute_drain_velocity(active_edges)

        self.detected_smurfing_rings = smurf_rings
        self.detected_cycles = cycles

        # Tag pattern membership
        smurf_victims: Set[str] = set()
        smurf_mules: Set[str] = set()
        smurf_bosses: Set[str] = set()
        for ring in smurf_rings:
            smurf_victims.add(ring["victim_id"])
            smurf_mules.update(ring["mule_ids"])
            if ring["aggregator_id"]:
                smurf_bosses.add(ring["aggregator_id"])

        cycle_nodes: Set[str] = set()
        for cyc in cycles:
            cycle_nodes.update(cyc["cycle_nodes"])

        # Prepare batch ML feature matrix ONLY for active nodes in current window (O(|V_active|))
        node_ids = list(self.nodes.keys())
        active_node_ids = [nid for nid in node_ids if nid in velocity_map]
        ml_probs: Dict[str, float] = {nid: 0.03 for nid in node_ids}

        if active_node_ids:
            features = []
            for nid in active_node_ids:
                node = self.nodes[nid]
                vel = velocity_map[nid]
                total_deg = max(1, vel["in_degree"] + vel["out_degree"])
                ht = vel["min_holding_seconds"]
                inv_ht = (1.0 / (1.0 + ht / 60.0)) if ht is not None else 0.0
                young_flag = 1.0 if node.account_age_days < 15 else (0.4 if node.account_age_days < 45 else 0.0)
                features.append(
                    [
                        float(vel["in_degree"]),
                        float(vel["out_degree"]),
                        float(min(vel["drain_rate"], 1.5)),
                        float(inv_ht),
                        float(vel["near_2345_count"]) / float(total_deg),
                        float(young_flag),
                        float(vel["bank_diversity"]),
                    ]
                )

            feat_arr = np.asarray(features, dtype=float)
            if self._ml_model is not None:
                raw_scores = self._ml_model.decision_function(feat_arr)
                # decision_function: positive => normal, negative => anomalous; map smoothly to [0.02, 0.99]
                for nid, s in zip(active_node_ids, raw_scores):
                    prob = 1.0 / (1.0 + math.exp(10.0 * float(s)))
                    ml_probs[nid] = round(max(0.01, min(0.99, prob)), 3)

        default_vel = {
            "in_degree": 0,
            "out_degree": 0,
            "inflow_vnd": 0.0,
            "outflow_vnd": 0.0,
            "drain_rate": 0.0,
            "min_holding_seconds": None,
            "bank_diversity": 1,
            "near_2345_count": 0,
        }
        max_deg = max(
            [1] + [velocity_map[nid]["in_degree"] + velocity_map[nid]["out_degree"] for nid in active_node_ids]
        )

        results: Dict[str, RiskBreakdown] = {}
        for nid in node_ids:
            node = self.nodes[nid]
            vel = velocity_map.get(nid, default_vel)
            reasons: List[str] = []
            is_protected = self._is_protected_merchant(node)

            # 1. Pattern Score (weight = 0.40)
            s_pattern = 0.0
            if nid in smurf_bosses:
                s_pattern = 100.0
                reasons.append("SMURFING_AGGREGATOR: Nút trùm gom dòng tiền băm nhỏ từ nhiều tài khoản rác")
            elif nid in smurf_mules:
                s_pattern = 100.0
                reasons.append("SMURFING_MULE_2345: Tài khoản trung gian nhận món tiền né ngưỡng 10 triệu QĐ 2345")
            elif nid in cycle_nodes:
                s_pattern = 100.0
                reasons.append("TARJAN_CYCLE_LAYERING: Tham gia chu trình rửa tiền khép kín liên ngân hàng")
            elif nid in smurf_victims:
                s_pattern = 55.0
                reasons.append("SUSPECTED_VICTIM_FANOUT: Phát hiện nhiều lệnh chuyển <10tr liên tiếp nghi vấn bị thao túng")

            # 2. KYC & Account Age Score (weight = 0.25)
            s_kyc = 0.0
            if is_protected:
                s_kyc = 0.0
                reasons.append("MERCHANT_WHITELIST: Doanh nghiệp đã xác thực eKYC & MST (Miễn trừ chặn nhầm)")
            else:
                if node.kyc_status in {"FAKE_ID", "UNVERIFIED", "UNVERIFIED_BASIC"}:
                    s_kyc += 65.0
                    reasons.append(f"KYC_WEAK_2345: Trạng thái định danh {node.kyc_status} (chưa xác thực CCCD gắn chip)")
                elif node.kyc_status == "BASIC":
                    s_kyc += 45.0
                    reasons.append("KYC_BASIC_ONLY: Chưa hoàn tất sinh trắc học chuẩn QĐ 2345")

                if node.account_age_days < 15:
                    s_kyc += 35.0
                    reasons.append(f"YOUNG_ACCOUNT: Tài khoản mới lập {node.account_age_days} ngày (< 14 ngày)")
                elif node.account_age_days < 45:
                    s_kyc += 25.0
                s_kyc = min(100.0, s_kyc)

            # 3. Drain Velocity & Holding Time Score (weight = 0.20)
            s_velocity = 0.0
            ht = vel["min_holding_seconds"]
            dr = vel["drain_rate"]
            if not is_protected:
                if dr >= 0.90 and ht is not None and ht <= 180.0:
                    s_velocity = 100.0
                    reasons.append(
                        f"HIGH_DRAIN_VELOCITY: Xả {round(dr * 100, 1)}% số dư chỉ sau {ht}s (< 180s)"
                    )
                elif nid in smurf_bosses and vel["in_degree"] >= 3:
                    s_velocity = 90.0
                    reasons.append(
                        f"RAPID_FANIN_BURST: Tập kết {vel['in_degree']} nguồn tiền liên ngân hàng trong cửa sổ 5 phút"
                    )
                elif nid in cycle_nodes and dr >= 0.80:
                    s_velocity = 90.0
                    reasons.append(
                        f"CYCLE_ROUNDTRIP_TURNAROUND: Khép vòng dòng tiền rửa tiền ({round(dr * 100, 1)}% giá trị) trong cửa sổ thời gian ngắn"
                    )
                elif dr >= 0.80 and ht is not None and ht <= 300.0:
                    s_velocity = 75.0
                elif nid in smurf_victims and vel["out_degree"] >= 3:
                    s_velocity = 40.0

            # 4. Network Centrality / Bridge Score (weight = 0.15)
            deg_ratio = (vel["in_degree"] + vel["out_degree"]) / float(max_deg)
            s_centrality = min(100.0, round(deg_ratio * 65.0 + min(35.0, vel["bank_diversity"] * 9.0), 1))
            if is_protected:
                # Cap centrality impact for whitelisted enterprise retail merchants
                s_centrality = min(s_centrality, 35.0)
                ml_probs[nid] = min(ml_probs[nid], 0.12)

            # Composite weighted risk formula
            raw_total = (
                0.40 * s_pattern
                + 0.25 * s_kyc
                + 0.20 * s_velocity
                + 0.15 * s_centrality
            )
            # Small ML calibration boost when IsolationForest flags extreme non-whitelisted anomaly
            if not is_protected and ml_probs[nid] >= 0.70 and s_pattern > 0:
                raw_total = min(99.0, raw_total + 4.0)

            total_score = int(round(max(1.0, min(99.0, raw_total))))

            if is_protected and s_pattern == 0:
                total_score = min(total_score, 12)
                decision = "ALLOW"
            elif nid in smurf_victims and nid not in smurf_mules and nid not in smurf_bosses:
                decision = "PROTECTIVE_HOLD"
            elif total_score >= 75:
                decision = "BLOCK_AND_FREEZE"
            elif total_score >= 50:
                decision = "CHALLENGE_BIOMETRIC"
            else:
                decision = "ALLOW"

            if not reasons:
                reasons.append("NORMAL_BEHAVIOR: Giao dịch ổn định, định danh CCCD gắn chip hợp lệ")

            results[nid] = RiskBreakdown(
                total_score=total_score,
                pattern_score=round(s_pattern, 1),
                kyc_score=round(s_kyc, 1),
                velocity_score=round(s_velocity, 1),
                centrality_score=round(s_centrality, 1),
                ml_anomaly_prob=ml_probs[nid],
                decision=decision,
                reasons=reasons,
                drain_rate=dr,
                min_holding_seconds=ht,
                in_degree=vel["in_degree"],
                out_degree=vel["out_degree"],
                inflow_vnd=vel["inflow_vnd"],
                outflow_vnd=vel["outflow_vnd"],
            )

        self.risk_scores = results
        alerts = self._build_alerts(smurf_rings, cycles, results)
        # Preserve recent SYSTEM_FREEZE alerts on top
        freeze_alerts = [a for a in self.alerts if a.pattern_type == "SYSTEM_FREEZE"]
        self.alerts = freeze_alerts + alerts

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_latency_ms = elapsed_ms
        return results, self.alerts, elapsed_ms

    def _build_alerts(
        self,
        smurf_rings: List[Dict[str, Any]],
        cycles: List[Dict[str, Any]],
        risks: Dict[str, RiskBreakdown],
    ) -> List[AlertEvent]:
        now_str = datetime.now().strftime("%H:%M:%S")
        emitted: List[AlertEvent] = []

        for ring in smurf_rings:
            mules = ring["mule_ids"]
            agg = ring["aggregator_id"]
            if ring["type"] == "FULL_FANOUT_FANIN" and agg:
                emitted.append(
                    AlertEvent(
                        alert_id=f"ALT-{uuid.uuid4().hex[:6].upper()}",
                        severity="CRITICAL",
                        pattern_type="SMURFING_2345",
                        title="PHÁT HIỆN SMURFING FAN-OUT -> FAN-IN NÉ QĐ 2345",
                        detail=(
                            f"Phát hiện {ring['hop_count']} tài khoản rác nhận tiền chia nhỏ dưới 10 triệu "
                            f"từ {ring['victim_id']} và gom {ring['total_fanin_vnd']:,.0f} đ về {agg} "
                            f"trong {ring['max_relay_seconds']}s (Bảo toàn luồng {ring['flow_conservation'] * 100:.1f}%)."
                        ),
                        involved_nodes=[ring["victim_id"]] + mules + [agg],
                        timestamp_str=now_str,
                        risk_score=risks[agg].total_score if agg in risks else 98,
                    )
                )
            else:
                emitted.append(
                    AlertEvent(
                        alert_id=f"ALT-{uuid.uuid4().hex[:6].upper()}",
                        severity="DANGER",
                        pattern_type="SMURFING_2345",
                        title="CẢNH BÁO PHÂN TÁN TIỀN BẤT THƯỜNG (PRE-AGGREGATION)",
                        detail=(
                            f"Tài khoản {ring['victim_id']} phát sinh {ring['hop_count']} giao dịch xấp xỉ ngưỡng 10 triệu "
                            f"(tổng {ring['total_fanout_vnd']:,.0f} đ) tới các tài khoản mới mở < 14 ngày."
                        ),
                        involved_nodes=[ring["victim_id"]] + mules,
                        timestamp_str=now_str,
                        risk_score=max([risks[m].total_score for m in mules] or [80]),
                    )
                )

        for cyc in cycles:
            path_str = " -> ".join(cyc["cycle_nodes"] + [cyc["cycle_nodes"][0]])
            emitted.append(
                AlertEvent(
                    alert_id=f"ALT-{uuid.uuid4().hex[:6].upper()}",
                    severity="DANGER",
                    pattern_type="TARJAN_CYCLE",
                    title=f"PHÁT HIỆN CHU TRÌNH RỬA TIỀN TARJAN SCC ({cyc['length']} TẦNG)",
                    detail=(
                        f"Luồng tiền khép kín {path_str} qua {len(cyc['banks_involved'])} ngân hàng "
                        f"({', '.join(cyc['banks_involved'])}), giá trị {cyc['max_amount_vnd']:,.0f} đ "
                        f"với mức hao hụt chỉ {cyc['dissipation_pct']}%."
                    ),
                    involved_nodes=list(cyc["cycle_nodes"]),
                    timestamp_str=now_str,
                    risk_score=max([risks[n].total_score for n in cyc["cycle_nodes"]] or [90]),
                )
            )

        if not emitted:
            protected_merchants = [
                nid for nid, n in self.nodes.items() if self._is_protected_merchant(n)
            ]
            if protected_merchants and any(
                risks[m].in_degree >= 5 for m in protected_merchants if m in risks
            ):
                m_id = protected_merchants[0]
                emitted.append(
                    AlertEvent(
                        alert_id=f"ALT-{uuid.uuid4().hex[:6].upper()}",
                        severity="INFO",
                        pattern_type="WHITELIST_SAFE",
                        title="KIỂM CHỨNG 0% CHẶN NHẦM (MERCHANT WHITELIST)",
                        detail=(
                            f"Đơn vị {self.nodes[m_id].owner_name} nhận {risks[m_id].in_degree} giao dịch VietQR "
                            f"liên tiếp nhưng Drain Rate = {risks[m_id].drain_rate * 100:.1f}% và đã xác thực eKYC Doanh nghiệp -> ALLOW."
                        ),
                        involved_nodes=[m_id],
                        timestamp_str=now_str,
                        risk_score=risks[m_id].total_score,
                    )
                )
            else:
                emitted.append(
                    AlertEvent(
                        alert_id=f"ALT-{uuid.uuid4().hex[:6].upper()}",
                        severity="INFO",
                        pattern_type="NORMAL",
                        title="LUỒNG THANH TOÁN VIETQR / NAPAS 247 ỔN ĐỊNH",
                        detail="100% tài khoản hoạt động tuân thủ QĐ 2345/QĐ-NHNN. Không phát hiện mẫu Smurfing hoặc chu trình rửa tiền.",
                        involved_nodes=[],
                        timestamp_str=now_str,
                        risk_score=max([r.total_score for r in risks.values()] or [5]),
                    )
                )

        return emitted

    # -------------------------------------------------------------------------
    # Mechanism 5: Active Auto-Intervention & NAPAS 24/7 Freeze Protocol
    # -------------------------------------------------------------------------
    def freeze_accounts(
        self,
        account_ids: Optional[List[str]] = None,
        mode: str = "auto_ring",
        reason: str = "Điều 11 QĐ 2345/QĐ-NHNN - Phong tỏa khẩn cấp mạng lưới nghi vấn rửa tiền",
    ) -> Dict[str, Any]:
        """Freeze either specified account(s) or all high-risk Mule/Aggregator/Cycle nodes."""
        if not self.risk_scores:
            self.evaluate_all_risks()

        targets: List[str] = []
        if mode == "single" and account_ids:
            targets = [aid for aid in account_ids if aid in self.nodes]
        else:
            for nid, risk in self.risk_scores.items():
                node = self.nodes[nid]
                if risk.decision == "BLOCK_AND_FREEZE" and not self._is_protected_merchant(node):
                    targets.append(nid)

        newly_frozen: List[str] = []
        saved_amount_vnd = 0.0
        for nid in targets:
            node = self.nodes[nid]
            if node.status != "FROZEN":
                node.status = "FROZEN"
                newly_frozen.append(nid)
                saved_amount_vnd += max(node.balance, self.risk_scores[nid].inflow_vnd)

        # Avoid double counting boss + mules balance for same ring money: cap to max(boss, sum(mules))
        if mode != "single" and self.detected_smurfing_rings and newly_frozen:
            ring_total = sum(
                max(r["total_fanout_vnd"], r["total_fanin_vnd"])
                for r in self.detected_smurfing_rings
            )
            if ring_total > 0:
                saved_amount_vnd = ring_total

        self.prevented_loss_vnd += saved_amount_vnd
        dispatch_id = f"NAPAS-FRZ-{uuid.uuid4().hex[:8].upper()}"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        receipt = {
            "success": True,
            "dispatch_id": dispatch_id,
            "mode": mode,
            "frozen_accounts": newly_frozen,
            "frozen_count": len(newly_frozen),
            "already_frozen_count": len(targets) - len(newly_frozen),
            "prevented_loss_this_action_vnd": round(saved_amount_vnd),
            "total_prevented_loss_vnd": round(self.prevented_loss_vnd),
            "timestamp": timestamp,
            "actions_dispatched": [
                "CORE_BANKING_DEBIT_FREEZE",
                "ATM_POS_CASHOUT_BLOCK",
                "NAPAS_247_INTERBANK_HASH_BROADCAST",
            ],
            "legal_basis": reason,
        }

        if newly_frozen:
            self.freeze_logs.insert(0, receipt)
            self.alerts.insert(
                0,
                AlertEvent(
                    alert_id=dispatch_id,
                    severity="CRITICAL",
                    pattern_type="SYSTEM_FREEZE",
                    title=f"ĐÃ PHONG TỎA KHẨN CẤP {len(newly_frozen)} TÀI KHOẢN ({dispatch_id})",
                    detail=(
                        f"Kích hoạt khóa Core Banking & chặn rút ATM qua NAPAS 24/7 cho: "
                        f"{', '.join(newly_frozen)}. Bảo toàn ước tính {saved_amount_vnd:,.0f} đ."
                    ),
                    involved_nodes=newly_frozen,
                    timestamp_str=datetime.now().strftime("%H:%M:%S"),
                    risk_score=99,
                ),
            )
            self.audit_trail.insert(
                0,
                {
                    "event": "AUTO_FREEZE_DISPATCHED",
                    "dispatch_id": dispatch_id,
                    "frozen_count": len(newly_frozen),
                    "saved_vnd": round(saved_amount_vnd),
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                },
            )

        return receipt
