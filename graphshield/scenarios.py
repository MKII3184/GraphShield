"""Pre-configured deterministic demo scenarios replayed through TemporalTransactionGraph."""

from __future__ import annotations

import time
from typing import Any, Dict

from graphshield.engine import TemporalTransactionGraph
from graphshield.models import AccountNode, TransactionEdge

SCENARIO_METADATA: Dict[str, Dict[str, str]] = {
    "normal": {
        "key": "normal",
        "title": "1. Kịch bản Giao dịch Hợp Lệ (VietQR P2P)",
        "badge": "SAFE",
        "badge_style": "safe",
        "description": (
            "Thanh toán ăn uống, siêu thị 65k - 500k VND qua VietQR & NAPAS 24/7. "
            "Tất cả tài khoản đều có thâm niên > 180 ngày, định danh CCCD gắn chip QĐ 2345, không có chu trình bất thường."
        ),
    },
    "smurfing": {
        "key": "smurfing",
        "title": "2. Kịch bản Smurfing né QĐ 2345 (Fan-out -> Fan-in)",
        "badge": "CRITICAL ALERT",
        "badge_style": "critical",
        "description": (
            "Nạn nhân bị thao túng tâm lý chia nhỏ tiền thành 4 món 9.2M - 9.8M VND (ngay dưới ngưỡng 10 triệu của QĐ 2345) "
            "chuyển vào 4 tài khoản rác mới mở 2-5 ngày, sau đó dồn về Trùm MASTER_ATM trong 95 giây."
        ),
    },
    "circular": {
        "key": "circular",
        "title": "3. Kịch bản Rửa Tiền Vòng Tròn (Tarjan SCC Cycle)",
        "badge": "CYCLIC ANOMALY",
        "badge_style": "warning",
        "description": (
            "Dòng tiền bất chính ~248 triệu VND luân chuyển khép kín qua 4 ngân hàng "
            "(VCB -> MB -> TCB -> VPB -> VCB) trong 140 giây với mức hao hụt < 3.5% nhằm xóa dấu vết."
        ),
    },
    "merchant_whitelist": {
        "key": "merchant_whitelist",
        "title": "4. Kiểm chứng Chống Chặn Nhầm (Merchant Whitelist)",
        "badge": "0% FALSE POSITIVE",
        "badge_style": "info",
        "description": (
            "Chuỗi Highlands Coffee (eKYC Doanh nghiệp, có MST, thâm niên 1.100 ngày) nhận 8 giao dịch VietQR liên tiếp "
            "(kể cả đơn catering 9.5M VND) nhưng Drain Rate = 0% -> Hệ thống phân biệt chính xác và duyệt ALLOW."
        ),
    },
}


def load_scenario_into_engine(engine: TemporalTransactionGraph, scenario_key: str) -> Dict[str, Any]:
    """Reset the graph engine and replay a full scenario as live transactions."""
    if scenario_key not in SCENARIO_METADATA:
        raise ValueError(f"Unknown scenario: {scenario_key}")

    engine.clear()
    base_t = time.time() - 120.0

    if scenario_key == "normal":
        nodes = [
            AccountNode("USER_AN", "Nguyễn Văn An", "Vietcombank", "VERIFIED_CHIP", 450, 16_000_000, "legit", False, None, "ACTIVE", -240, -90),
            AccountNode("SHOP_COFFEE", "The Coffee House", "Techcombank", "ENTERPRISE", 1200, 85_000_000, "merchant", True, "0312867172", "ACTIVE", 0, -170),
            AccountNode("USER_BINH", "Trần Thị Bình", "MBBank", "VERIFIED_CHIP", 320, 6_000_000, "legit", False, None, "ACTIVE", 240, -90),
            AccountNode("SHOP_MART", "WinMart+", "BIDV", "ENTERPRISE", 900, 120_000_000, "merchant", True, "0104918404", "ACTIVE", -130, 140),
            AccountNode("USER_CUONG", "Lê Văn Cường", "ACB", "VERIFIED_CHIP", 210, 9_900_000, "legit", False, None, "ACTIVE", 150, 140),
        ]
        for n in nodes:
            engine.add_node(n)
        txs = [
            TransactionEdge("TX-N01", "USER_AN", "SHOP_COFFEE", 65_000, base_t + 10, "VietQR"),
            TransactionEdge("TX-N02", "USER_BINH", "SHOP_COFFEE", 120_000, base_t + 30, "VietQR"),
            TransactionEdge("TX-N03", "USER_AN", "SHOP_MART", 340_000, base_t + 55, "VietQR"),
            TransactionEdge("TX-N04", "USER_CUONG", "USER_BINH", 500_000, base_t + 80, "NAPAS247"),
        ]
        for tx in txs:
            engine.add_transaction(tx)

    elif scenario_key == "smurfing":
        nodes = [
            AccountNode("VICTIM_HOA", "Đặng Thu Hoa", "Vietcombank", "VERIFIED_CHIP", 850, 50_100_000, "victim", False, None, "ACTIVE", -380, 0),
            AccountNode("MULE_1", "Trần Văn X (Mule 1)", "VIB", "UNVERIFIED", 3, 0, "mule", False, None, "ACTIVE", -20, -180),
            AccountNode("MULE_2", "Lê Thị Y (Mule 2)", "VPBank", "UNVERIFIED", 5, 0, "mule", False, None, "ACTIVE", -20, -60),
            AccountNode("MULE_3", "Nguyễn Văn Z (Mule 3)", "TPBank", "UNVERIFIED", 2, 0, "mule", False, None, "ACTIVE", -20, 60),
            AccountNode("MULE_4", "Hoàng Văn K (Mule 4)", "MSB", "UNVERIFIED", 4, 0, "mule", False, None, "ACTIVE", -20, 180),
            AccountNode("MASTER_ATM", "Master ATM Aggregator", "LPBank", "FAKE_ID", 11, 9_400_000, "boss", False, None, "ACTIVE", 350, 0),
        ]
        for n in nodes:
            engine.add_node(n)
        txs = [
            # Phase 1: Fan-out structuring just under 10M VND threshold
            TransactionEdge("TX-S01", "VICTIM_HOA", "MULE_1", 9_500_000, base_t + 10, "NAPAS247"),
            TransactionEdge("TX-S02", "VICTIM_HOA", "MULE_2", 9_800_000, base_t + 18, "NAPAS247"),
            TransactionEdge("TX-S03", "VICTIM_HOA", "MULE_3", 9_200_000, base_t + 26, "NAPAS247"),
            TransactionEdge("TX-S04", "VICTIM_HOA", "MULE_4", 9_600_000, base_t + 35, "NAPAS247"),
            # Phase 2: Rapid Fan-in aggregation (< 90s holding time, ~99% drain rate)
            TransactionEdge("TX-S05", "MULE_1", "MASTER_ATM", 9_450_000, base_t + 72, "NAPAS247"),
            TransactionEdge("TX-S06", "MULE_2", "MASTER_ATM", 9_750_000, base_t + 84, "NAPAS247"),
            TransactionEdge("TX-S07", "MULE_3", "MASTER_ATM", 9_150_000, base_t + 96, "NAPAS247"),
            TransactionEdge("TX-S08", "MULE_4", "MASTER_ATM", 9_550_000, base_t + 105, "NAPAS247"),
        ]
        for tx in txs:
            engine.add_transaction(tx)

    elif scenario_key == "circular":
        nodes = [
            AccountNode("CIR_A", "Cty Ma Shell A", "Vietcombank", "BASIC", 35, 260_000_000, "cycle", False, None, "ACTIVE", 0, -180),
            AccountNode("CIR_B", "Trung Gian Tầng 1", "MBBank", "BASIC", 24, 5_000_000, "cycle", False, None, "ACTIVE", 260, 0),
            AccountNode("CIR_C", "Đại Lý P2P Tầng 2", "Techcombank", "BASIC", 19, 3_000_000, "cycle", False, None, "ACTIVE", 0, 180),
            AccountNode("CIR_D", "Sàn OTC Crypto D", "VPBank", "UNVERIFIED", 12, 2_000_000, "cycle", False, None, "ACTIVE", -260, 0),
        ]
        for n in nodes:
            engine.add_node(n)
        txs = [
            TransactionEdge("TX-C01", "CIR_A", "CIR_B", 248_000_000, base_t + 10, "NAPAS247"),
            TransactionEdge("TX-C02", "CIR_B", "CIR_C", 245_000_000, base_t + 45, "NAPAS247"),
            TransactionEdge("TX-C03", "CIR_C", "CIR_D", 242_000_000, base_t + 85, "NAPAS247"),
            TransactionEdge("TX-C04", "CIR_D", "CIR_A", 240_000_000, base_t + 118, "NAPAS247"),
        ]
        for tx in txs:
            engine.add_transaction(tx)

    elif scenario_key == "merchant_whitelist":
        merchant = AccountNode(
            "MERCH_HIGHLANDS",
            "Highlands Coffee VN",
            "Techcombank",
            "ENTERPRISE",
            1150,
            215_000_000,
            "merchant",
            True,
            "0309965814",
            "ACTIVE",
            160,
            0,
        )
        engine.add_node(merchant)
        customers = [
            ("CUST_01", "Phạm Minh Anh", "Vietcombank", 520, 65_000, -280, -210),
            ("CUST_02", "Nguyễn Quốc Bảo", "MBBank", 390, 135_000, -280, -150),
            ("CUST_03", "Đỗ Ngọc Châu", "ACB", 610, 89_000, -280, -90),
            ("CUST_04", "Lê Hoàng Dũng", "BIDV", 480, 210_000, -280, -30),
            ("CUST_05", "Trần Thanh Hằng", "VPBank", 710, 9_500_000, -280, 30),  # Corporate catering order near 10M!
            ("CUST_06", "Vũ Gia Huy", "TPBank", 290, 55_000, -280, 90),
            ("CUST_07", "Bùi Khánh Linh", "Techcombank", 840, 145_000, -280, 150),
            ("CUST_08", "Ngô Đức Mạnh", "VietinBank", 430, 79_000, -280, 210),
        ]
        for idx, (cid, name, bank, age, amt, x, y) in enumerate(customers):
            engine.add_node(
                AccountNode(cid, name, bank, "VERIFIED_CHIP", age, amt + 5_000_000, "legit", False, None, "ACTIVE", x, y)
            )
            engine.add_transaction(
                TransactionEdge(f"TX-M0{idx+1}", cid, "MERCH_HIGHLANDS", amt, base_t + 10 + idx * 12, "VietQR")
            )

    risks, alerts, latency_ms = engine.evaluate_all_risks()
    return {
        "scenario": SCENARIO_METADATA[scenario_key],
        "risks": risks,
        "alerts": alerts,
        "latency_ms": latency_ms,
    }
