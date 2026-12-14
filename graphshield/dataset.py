"""Synthetic Vietnamese Interbank (VietQR & NAPAS 24/7) Dataset Generator for GraphShield."""

from __future__ import annotations

import csv
import os
import random
from pathlib import Path
from typing import Dict, List, Tuple

BANKS = [
    "Vietcombank",
    "Techcombank",
    "MBBank",
    "VPBank",
    "BIDV",
    "ACB",
    "VietinBank",
    "VIB",
    "TPBank",
    "MSB",
    "OCB",
    "LPBank",
]


def generate_vietqr_napas_dataset(
    output_csv_path: str | Path,
    total_target_tx: int = 5000,
    seed: int = 2345,
) -> Tuple[List[Dict[str, object]], Dict[str, Dict[str, object]]]:
    """
    Generate a reproducible synthetic Vietnamese interbank transaction dataset
    with ground-truth AML labels:
      - Normal P2P / payroll / e-commerce traffic (~4,640 edges)
      - High-fan-in Legitimate Whitelisted Retail Merchants (~200 edges) for FPR testing
      - 15 Smurfing QĐ 2345 Evasion Rings (~120 fraud edges, 4 mules/ring)
      - 10 Multi-Bank Circular Layering Rings (~40 fraud edges, 4 banks/ring)
    """
    rng = random.Random(seed)
    base_ts = 1_765_000_000.0  # Fixed deterministic reference epoch

    accounts: Dict[str, Dict[str, object]] = {}
    rows: List[Dict[str, object]] = []
    tx_counter = 1

    # 1. Create 600 regular retail accounts (VERIFIED_CHIP, mature age)
    regular_ids: List[str] = []
    for i in range(1, 601):
        aid = f"ACC_{i:04d}"
        regular_ids.append(aid)
        accounts[aid] = {
            "account_id": aid,
            "owner_name": f"Khách hàng {i:04d}",
            "bank_code": rng.choice(BANKS[:8]),
            "kyc_status": "VERIFIED_CHIP",
            "account_age_days": rng.randint(120, 1500),
            "is_whitelisted_merchant": False,
            "is_fraud_account": False,
            "fraud_typology": "NONE",
        }

    # 2. Create 10 high-volume whitelisted enterprise retail merchants (False Positive test)
    merchant_ids: List[str] = []
    merchant_names = [
        "Highlands Coffee",
        "The Coffee House",
        "WinMart+",
        "Circle K VN",
        "GS25 Vietnam",
        "Phuc Long Tea",
        "Bach Hoa Xanh",
        "FPT Shop",
        "Long Chau Pharmacy",
        "Katinat Saigon",
    ]
    for i, mname in enumerate(merchant_names, start=1):
        mid = f"MERCH_{i:03d}"
        merchant_ids.append(mid)
        accounts[mid] = {
            "account_id": mid,
            "owner_name": mname,
            "bank_code": rng.choice(["Techcombank", "Vietcombank", "BIDV", "ACB"]),
            "kyc_status": "ENTERPRISE",
            "account_age_days": rng.randint(500, 1800),
            "is_whitelisted_merchant": True,
            "is_fraud_account": False,
            "fraud_typology": "WHITELIST_MERCHANT",
        }

    # 3. Inject 15 QĐ 2345 Smurfing Fan-out -> Fan-in Mule Rings (each 4 mules = 8 edges -> 120 edges)
    for r in range(1, 16):
        ring_ts = base_ts + r * 180.0
        victim_id = regular_ids[r * 10]
        boss_id = f"BOSS_SMURF_{r:02d}"
        accounts[boss_id] = {
            "account_id": boss_id,
            "owner_name": f"Aggregator Boss {r:02d}",
            "bank_code": rng.choice(["LPBank", "VPBank", "OCB"]),
            "kyc_status": "FAKE_ID",
            "account_age_days": rng.randint(4, 14),
            "is_whitelisted_merchant": False,
            "is_fraud_account": True,
            "fraud_typology": "SMURFING_2345",
        }

        for m in range(1, 5):
            mule_id = f"MULE_{r:02d}_{m}"
            accounts[mule_id] = {
                "account_id": mule_id,
                "owner_name": f"Mule Account {r:02d}-{m}",
                "bank_code": rng.choice(["VIB", "VPBank", "TPBank", "MSB", "OCB"]),
                "kyc_status": "UNVERIFIED",
                "account_age_days": rng.randint(1, 10),
                "is_whitelisted_merchant": False,
                "is_fraud_account": True,
                "fraud_typology": "SMURFING_2345",
            }
            amt_in = float(rng.randint(85, 99) * 100_000)  # 8.5M - 9.9M VND
            amt_out = round(amt_in * rng.uniform(0.96, 0.995), -3)
            t1 = ring_ts + m * 8.0
            t2 = t1 + rng.uniform(35.0, 110.0)

            rows.append(
                {
                    "tx_id": f"TX_{tx_counter:06d}",
                    "timestamp": round(t1, 2),
                    "source_id": victim_id,
                    "target_id": mule_id,
                    "amount_vnd": amt_in,
                    "channel": "NAPAS247",
                    "source_bank": accounts[victim_id]["bank_code"],
                    "target_bank": accounts[mule_id]["bank_code"],
                    "target_kyc": accounts[mule_id]["kyc_status"],
                    "target_age_days": accounts[mule_id]["account_age_days"],
                    "is_whitelisted_merchant": False,
                    "is_fraud": 1,
                    "fraud_typology": "SMURFING_2345",
                }
            )
            tx_counter += 1
            rows.append(
                {
                    "tx_id": f"TX_{tx_counter:06d}",
                    "timestamp": round(t2, 2),
                    "source_id": mule_id,
                    "target_id": boss_id,
                    "amount_vnd": amt_out,
                    "channel": "NAPAS247",
                    "source_bank": accounts[mule_id]["bank_code"],
                    "target_bank": accounts[boss_id]["bank_code"],
                    "target_kyc": accounts[boss_id]["kyc_status"],
                    "target_age_days": accounts[boss_id]["account_age_days"],
                    "is_whitelisted_merchant": False,
                    "is_fraud": 1,
                    "fraud_typology": "SMURFING_2345",
                }
            )
            tx_counter += 1

    # 4. Inject 10 Multi-Bank Circular Layering Rings (4 accounts/ring = 40 edges)
    for c in range(1, 11):
        cyc_ts = base_ts + 1200.0 + c * 180.0
        cycle_banks = rng.sample(BANKS[:8], 4)
        c_nodes: List[str] = []
        for step in range(4):
            cid = f"CYC_{c:02d}_{step+1}"
            c_nodes.append(cid)
            accounts[cid] = {
                "account_id": cid,
                "owner_name": f"Shell Layer {c:02d}-{step+1}",
                "bank_code": cycle_banks[step],
                "kyc_status": "BASIC" if step < 3 else "UNVERIFIED",
                "account_age_days": rng.randint(10, 35),
                "is_whitelisted_merchant": False,
                "is_fraud_account": True,
                "fraud_typology": "CIRCULAR_LAYERING",
            }
        amount = float(rng.randint(120, 320) * 1_000_000)
        for step in range(4):
            src = c_nodes[step]
            dst = c_nodes[(step + 1) % 4]
            t_step = cyc_ts + step * rng.uniform(22.0, 45.0)
            rows.append(
                {
                    "tx_id": f"TX_{tx_counter:06d}",
                    "timestamp": round(t_step, 2),
                    "source_id": src,
                    "target_id": dst,
                    "amount_vnd": round(amount, -3),
                    "channel": "NAPAS247",
                    "source_bank": accounts[src]["bank_code"],
                    "target_bank": accounts[dst]["bank_code"],
                    "target_kyc": accounts[dst]["kyc_status"],
                    "target_age_days": accounts[dst]["account_age_days"],
                    "is_whitelisted_merchant": False,
                    "is_fraud": 1,
                    "fraud_typology": "CIRCULAR_LAYERING",
                }
            )
            tx_counter += 1
            amount *= rng.uniform(0.985, 0.995)  # 0.5% - 1.5% layering fee per hop

    # 5. Inject 200 High-Fan-In Legitimate Merchant VietQR transactions (20 per merchant)
    for m_idx, mid in enumerate(merchant_ids):
        burst_ts = base_ts + 2400.0 + m_idx * 40.0
        buyers = rng.sample(regular_ids[200:], 20)
        for b_idx, buyer in enumerate(buyers):
            amt = float(rng.choice([45_000, 65_000, 89_000, 120_000, 240_000, 450_000, 9_200_000]))
            rows.append(
                {
                    "tx_id": f"TX_{tx_counter:06d}",
                    "timestamp": round(burst_ts + b_idx * 10.0, 2),
                    "source_id": buyer,
                    "target_id": mid,
                    "amount_vnd": amt,
                    "channel": "VietQR",
                    "source_bank": accounts[buyer]["bank_code"],
                    "target_bank": accounts[mid]["bank_code"],
                    "target_kyc": accounts[mid]["kyc_status"],
                    "target_age_days": accounts[mid]["account_age_days"],
                    "is_whitelisted_merchant": True,
                    "is_fraud": 0,
                    "fraud_typology": "NONE",
                }
            )
            tx_counter += 1

    # 6. Fill remaining transactions up to total_target_tx with normal acyclic P2P traffic
    # Concentrated inside a realistic 1-hour peak NAPAS/VietQR burst (3,600s)
    remaining = max(0, total_target_tx - len(rows))
    for k in range(remaining):
        i_idx = rng.randint(0, len(regular_ids) - 2)
        j_idx = rng.randint(i_idx + 1, min(len(regular_ids) - 1, i_idx + 25))
        src = regular_ids[i_idx]
        dst = regular_ids[j_idx]
        amt = float(rng.choice([50_000, 120_000, 250_000, 500_000, 1_200_000, 2_500_000, 4_800_000]))
        t_norm = base_ts + rng.uniform(0.0, 3_600.0)
        rows.append(
            {
                "tx_id": f"TX_{tx_counter:06d}",
                "timestamp": round(t_norm, 2),
                "source_id": src,
                "target_id": dst,
                "amount_vnd": amt,
                "channel": rng.choice(["VietQR", "NAPAS247", "INTERNAL"]),
                "source_bank": accounts[src]["bank_code"],
                "target_bank": accounts[dst]["bank_code"],
                "target_kyc": accounts[dst]["kyc_status"],
                "target_age_days": accounts[dst]["account_age_days"],
                "is_whitelisted_merchant": False,
                "is_fraud": 0,
                "fraud_typology": "NONE",
            }
        )
        tx_counter += 1

    rows.sort(key=lambda r: float(r["timestamp"]))

    out_path = Path(output_csv_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "tx_id",
        "timestamp",
        "source_id",
        "target_id",
        "amount_vnd",
        "channel",
        "source_bank",
        "target_bank",
        "target_kyc",
        "target_age_days",
        "is_whitelisted_merchant",
        "is_fraud",
        "fraud_typology",
    ]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return rows, accounts


if __name__ == "__main__":
    default_csv = Path(__file__).resolve().parent.parent / "data" / "simulated_vietqr_napas_5000.csv"
    txs, accs = generate_vietqr_napas_dataset(default_csv)
    fraud_txs = sum(1 for r in txs if r["is_fraud"] == 1)
    print(f"Generated {len(txs)} transactions across {len(accs)} accounts ({fraud_txs} fraud edges) -> {default_csv}")
