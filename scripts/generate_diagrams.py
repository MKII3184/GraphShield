"""
Generate 5 high-DPI (220 DPI) diagrams & empirical evaluation charts for GraphShield:
  1. docs/diagrams/system_architecture.png
  2. docs/diagrams/business_process_flow.png
  3. docs/diagrams/latency_graph_vs_sql.png
  4. docs/diagrams/detection_accuracy_metrics.png
  5. docs/diagrams/risk_score_decomposition.png
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from graphshield.engine import TemporalTransactionGraph
from graphshield.scenarios import load_scenario_into_engine

OUT_DIR = ROOT_DIR / "docs" / "diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Configure full Vietnamese glyph support on Windows
plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "Tahoma", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

NAVY = "#0F172A"
SLATE = "#334155"
MUTED = "#64748B"
LIGHT_BG = "#F8FAFC"
CYAN = "#0284C7"
TEAL = "#0D9488"
EMERALD = "#059669"
AMBER = "#D97706"
CRIMSON = "#DC2626"
PURPLE = "#7C3AED"


def draw_box(ax, x, y, w, h, title, subtitle, facecolor, edgecolor, title_color="#FFFFFF", sub_color="#E2E8F0", title_size=9.8, sub_size=8.0):
    box = mpatches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.0,rounding_size=0.018",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=1.8,
        zorder=3,
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2,
        y + h * 0.68,
        title,
        ha="center",
        va="center",
        fontsize=title_size,
        fontweight="bold",
        color=title_color,
        zorder=4,
    )
    if subtitle:
        ax.text(
            x + w / 2,
            y + h * 0.30,
            subtitle,
            ha="center",
            va="center",
            fontsize=sub_size,
            color=sub_color,
            zorder=4,
        )


def draw_arrow(ax, x1, y1, x2, y2, color=SLATE, label="", lx=None, ly=None):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>", color=color, lw=1.8, mutation_scale=14),
        zorder=2,
    )
    if label:
        mx = lx if lx is not None else (x1 + x2) / 2
        my = ly if ly is not None else (y1 + y2) / 2
        ax.text(
            mx,
            my,
            label,
            ha="center",
            va="center",
            fontsize=7.8,
            fontweight="bold",
            color=NAVY,
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=0.8),
            zorder=5,
        )


def build_system_architecture() -> None:
    fig, ax = plt.subplots(figsize=(13, 7.6), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(
        0.5,
        0.96,
        "KIẾN TRÚC HỆ THỐNG 4 TẦNG — GRAPHIELD REAL-TIME AML MIDDLEWARE",
        ha="center",
        va="center",
        fontsize=14,
        fontweight="bold",
        color=NAVY,
    )
    ax.text(
        0.5,
        0.922,
        "Tuân thủ Quyết định 2345/QĐ-NHNN (Sinh trắc học >10tr) & Nghị định 13/2023/NĐ-CP (Ẩn danh hóa HMAC-SHA256)",
        ha="center",
        va="center",
        fontsize=9.5,
        color=MUTED,
    )

    # Layer bands with generous top header clearance
    layers = [
        (0.025, 0.725, 0.95, 0.165, "#EFF6FF", "#93C5FD", "TẦNG 1: TIẾP NHẬN & CỔNG API (INGESTION GATEWAY)"),
        (0.025, 0.520, 0.95, 0.165, "#F0FDF4", "#86EFAC", "TẦNG 2: ẨN DANH HÓA & LUỒNG SỰ KIỆN (PRIVACY & ASYNC STREAM)"),
        (0.025, 0.255, 0.95, 0.225, "#FEF2F2", "#FCA5A5", "TẦNG 3: ĐỘNG CƠ ĐỒ THỊ THỜI GIAN THỰC & ML HYBRID (GRAPHIELD ENGINE < 30ms)"),
        (0.025, 0.025, 0.95, 0.185, "#F5F3FF", "#C4B5FD", "TẦNG 4: PHẢN ỨNG CHỦ ĐỘNG & QUẢN TRỊ SOC (ACTIVE INTERVENTION)"),
    ]
    for lx, ly, lw, lh, bg, bd, label in layers:
        rect = mpatches.FancyBboxPatch(
            (lx, ly), lw, lh, boxstyle="round,pad=0.0,rounding_size=0.015",
            facecolor=bg, edgecolor=bd, linewidth=1.3, zorder=1
        )
        ax.add_patch(rect)
        ax.text(lx + 0.015, ly + lh - 0.022, label, ha="left", va="center", fontsize=8.4, fontweight="bold", color=NAVY, zorder=2)

    # Layer 1 boxes
    draw_box(ax, 0.045, 0.745, 0.25, 0.105, "Mobile Banking / VietQR", "Khởi tạo lệnh chuyển 24/7\nXác thực CCCD Chip QĐ 2345", "#1E3A8A", "#1D4ED8")
    draw_box(ax, 0.365, 0.745, 0.27, 0.105, "API Gateway (FAPI / mTLS)", "Idempotency-Key chống gửi trùng\nRate Limiting & TLS 1.3", "#0369A1", "#0284C7")
    draw_box(ax, 0.705, 0.745, 0.25, 0.105, "Core Banking Ledger", "Sổ cái bất biến (Immutable)\nGhi nhận hạch toán độc lập", "#0F766E", "#0D9488")

    draw_arrow(ax, 0.295, 0.797, 0.365, 0.797, CYAN)
    draw_arrow(ax, 0.635, 0.797, 0.705, 0.797, TEAL, "Sync Ledger")

    # Layer 2 boxes
    draw_box(ax, 0.055, 0.540, 0.39, 0.105, "Privacy Vault (Nghị định 13/2023/NĐ-CP)", "Băm 1 chiều Salted HMAC-SHA256 (STK -> hash_xxx)\nChe giấu PII, lưu Vault ánh xạ có Audit Log", "#065F46", "#059669")
    draw_box(ax, 0.545, 0.540, 0.40, 0.105, "Event Stream & Sliding Window Buffer", "Đẩy sự kiện bất đồng bộ (Kafka / In-Memory Queue)\nCửa sổ trượt Δt = 300s (dọn dữ liệu cũ tự động)", "#047857", "#10B981")

    draw_arrow(ax, 0.45, 0.745, 0.25, 0.645, EMERALD, "Async Event", lx=0.35, ly=0.705)
    draw_arrow(ax, 0.445, 0.592, 0.545, 0.592, EMERALD, "Hashed Edge")

    # Layer 3 boxes (4 mechanisms)
    draw_box(ax, 0.045, 0.275, 0.215, 0.155, "1. Smurfing Detector", "Fan-out -> Fan-in (2-hop)\nNgưỡng né 7M-10M VND\nBảo toàn luồng >= 80%", "#991B1B", CRIMSON)
    draw_box(ax, 0.278, 0.275, 0.215, 0.155, "2. Tarjan SCC Cycle", "DFS tìm chu trình khép kín\nĐộ phức tạp O(|V| + |E|)\nHao hụt dòng tiền < 20%", "#B91C1C", "#EF4444")
    draw_box(ax, 0.511, 0.275, 0.215, 0.155, "3. Drain Velocity & Guard", "Holding Time Ht < 180s\nDrain Rate Dr > 90%\nMerchant Whitelist 0% FPR", "#B45309", AMBER)
    draw_box(ax, 0.744, 0.275, 0.215, 0.155, "4. Composite + ML Score", "0.40*Pat + 0.25*KYC\n+ 0.20*Vel + 0.15*Cent\nIsolationForest Anomaly", "#6D28D9", PURPLE)

    draw_arrow(ax, 0.745, 0.540, 0.152, 0.430, CRIMSON)
    draw_arrow(ax, 0.745, 0.540, 0.385, 0.430, CRIMSON)
    draw_arrow(ax, 0.745, 0.540, 0.618, 0.430, AMBER)
    draw_arrow(ax, 0.745, 0.540, 0.851, 0.430, PURPLE)

    # Layer 4 boxes
    draw_box(ax, 0.045, 0.045, 0.285, 0.120, "Auto-Freeze API & ATM Block", "Risk >= 75: Khóa ghi nợ Core Banking\nChặn rút tiền mặt tại ATM/POS ngay lập tức", "#7F1D1D", CRIMSON)
    draw_box(ax, 0.358, 0.045, 0.285, 0.120, "NAPAS 24/7 Security Webhook", "Phát tán mã băm tài khoản mule liên NH\nChặn chuyển tiền xuyên ngân hàng", "#4C1D95", PURPLE)
    draw_box(ax, 0.671, 0.045, 0.285, 0.120, "SOC Analyst Web Dashboard", "Đồ thị tương tác Vis.js tĩnh 100%\nCông tắc ẩn danh NĐ13 & Audit Trail", "#0F172A", CYAN)

    draw_arrow(ax, 0.851, 0.275, 0.187, 0.165, CRIMSON, "BLOCK >= 75", lx=0.33, ly=0.232)
    draw_arrow(ax, 0.851, 0.275, 0.500, 0.165, PURPLE, "NAPAS Signal", lx=0.61, ly=0.232)
    draw_arrow(ax, 0.851, 0.275, 0.813, 0.165, CYAN, "Live Telemetry", lx=0.87, ly=0.232)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "system_architecture.png", dpi=220, bbox_inches="tight")
    plt.close()


def build_business_process_flow() -> None:
    fig, ax = plt.subplots(figsize=(13, 6.2), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(
        0.5, 0.94,
        "QUY TRÌNH NGHIỆP VỤ & MA TRẬN RA QUYẾT ĐỊNH THỜI GIAN THỰC (QĐ 2345/QĐ-NHNN)",
        ha="center", va="center", fontsize=13.5, fontweight="bold", color=NAVY,
    )

    # Main horizontal pipeline
    draw_box(ax, 0.03, 0.60, 0.16, 0.18, "1. Giao dịch đến", "VietQR / NAPAS 24/7\nKèm Idempotency-Key", "#1E3A8A", CYAN)
    draw_box(ax, 0.23, 0.60, 0.17, 0.18, "2. Ẩn danh NĐ 13", "Salted HMAC-SHA256\nChèn cạnh vào Graph", "#065F46", EMERALD)
    draw_box(ax, 0.44, 0.60, 0.20, 0.18, "3. Quét đồ thị & ML", "Fan-out/Fan-in + Tarjan\nDrain Velocity + IsoForest", "#0F172A", CYAN)
    draw_box(ax, 0.68, 0.60, 0.16, 0.18, "4. Điểm rủi ro", "Composite Score\n(0 - 99 điểm)", "#4C1D95", PURPLE)

    draw_arrow(ax, 0.19, 0.69, 0.23, 0.69, SLATE)
    draw_arrow(ax, 0.40, 0.69, 0.44, 0.69, SLATE)
    draw_arrow(ax, 0.64, 0.69, 0.68, 0.69, SLATE)

    # 3 Decision Outcomes
    draw_box(ax, 0.06, 0.14, 0.26, 0.24, "ALLOW (Risk < 50)", "Hoặc Merchant Whitelist đã eKYC\n• Cho phép hạch toán tức thì\n• Lưu dấu vết Audit chuẩn hóa\n• 0% chặn nhầm cửa hàng hợp lệ", "#ECFDF5", EMERALD, title_color="#065F46", sub_color=SLATE)
    draw_box(ax, 0.37, 0.14, 0.26, 0.24, "CHALLENGE (50 <= Risk < 75)", "Hoặc Nạn nhân bị thao túng (Hold)\n• Bắt buộc quét khuôn mặt CCCD chip\n• Cảnh báo ma sát chống thao túng\n• Tạm giữ bảo vệ số dư nạn nhân", "#FFFBEB", AMBER, title_color="#92400E", sub_color=SLATE)
    draw_box(ax, 0.68, 0.14, 0.28, 0.24, "BLOCK & AUTO-FREEZE (Risk >= 75)", "Mule Ring / Master ATM / Tarjan Cycle\n• Khóa ghi nợ Core Banking ngay\n• Chặn rút tiền mặt tại cây ATM\n• Phát bản tin cảnh báo NAPAS 24/7", "#FEF2F2", CRIMSON, title_color="#991B1B", sub_color=SLATE)

    draw_arrow(ax, 0.76, 0.60, 0.19, 0.38, EMERALD, "Score < 50 / Whitelist", lx=0.38, ly=0.49)
    draw_arrow(ax, 0.76, 0.60, 0.50, 0.38, AMBER, "50 - 74 / Victim", lx=0.61, ly=0.48)
    draw_arrow(ax, 0.76, 0.60, 0.82, 0.38, CRIMSON, "Score >= 75", lx=0.84, ly=0.49)

    ax.text(
        0.5, 0.045,
        "Lưu ý tuân thủ: Khi mở khóa định danh gốc để lập biên bản điều tra, Cán bộ AML phải đi qua Vault Role-Based Authorization (Ghi nhận Audit Log bất biến).",
        ha="center", va="center", fontsize=8.8, style="italic", color=MUTED,
    )

    plt.tight_layout()
    plt.savefig(OUT_DIR / "business_process_flow.png", dpi=220, bbox_inches="tight")
    plt.close()


def build_latency_chart(bench: dict) -> None:
    hops = bench["latency_comparison_ms"]["hops"]
    sql_ms = bench["latency_comparison_ms"]["sql_rdbms_ms"]
    gs_ms = bench["latency_comparison_ms"]["graphshield_ms"]
    sla = bench["latency_comparison_ms"]["core_banking_sla_ms"]
    speedup = bench["latency_comparison_ms"]["speedup_5hop_x"]

    x = np.arange(len(hops))
    width = 0.36

    fig, ax = plt.subplots(figsize=(10.5, 5.8), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor(LIGHT_BG)

    bars_sql = ax.bar(x - width / 2, sql_ms, width, label="SQL RDBMS (Multi-hop Self-JOIN)", color="#DC2626", alpha=0.88, edgecolor="#991B1B", linewidth=1.2)
    bars_gs = ax.bar(x + width / 2, gs_ms, width, label="GraphShield Engine — O(|V| + |E|)", color="#0284C7", alpha=0.92, edgecolor="#0369A1", linewidth=1.2)

    ax.axhline(sla, color=AMBER, linestyle="--", linewidth=2.0, label=f"Ngưỡng SLA Core Banking ({int(sla)} ms)")

    for bar in bars_sql:
        h = bar.get_height()
        if abs(h - sla) < 10:
            ax.text(bar.get_x() + bar.get_width() / 2, h - 6.5, f"{h:.2f} ms", ha="center", va="center", fontsize=9, fontweight="bold", color="#FFFFFF")
        else:
            ax.text(bar.get_x() + bar.get_width() / 2, h + 2.2, f"{h:.2f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold", color="#991B1B")
    for bar in bars_gs:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 2.2, f"{h:.2f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold", color="#0369A1")

    ax.set_title(
        f"SO SÁNH ĐỘ TRỄ TRUY VẾT ĐA TẦNG: SQL RDBMS vs GRAPHIELD (5.000 GIAO DỊCH)\n"
        f"Tại độ sâu 5-Hop: GraphShield nhanh hơn {speedup}x và luôn nằm dưới ngưỡng SLA Core Banking 100ms",
        fontsize=12, fontweight="bold", color=NAVY, pad=14,
    )
    ax.set_ylabel("Độ trễ thực thi trung bình (mili-giây)", fontsize=10.5, fontweight="bold", color=SLATE)
    ax.set_xlabel("Độ sâu truy vết dòng tiền (Multi-hop Depth)", fontsize=10.5, fontweight="bold", color=SLATE)
    ax.set_xticks(x)
    ax.set_xticklabels(hops, fontsize=10.5, fontweight="bold", color=NAVY)
    ax.set_ylim(0, max(max(sql_ms), sla) * 1.22)
    ax.grid(axis="y", linestyle=":", alpha=0.6, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=9.5)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "latency_graph_vs_sql.png", dpi=220, bbox_inches="tight")
    plt.close()


def build_accuracy_chart(bench: dict) -> None:
    acc = bench["detection_accuracy"]
    categories = ["Smurfing QĐ 2345\n(Fan-out -> Fan-in)", "Rửa Tiền Vòng Tròn\n(Tarjan SCC Cycle)", "Tổng Hợp Toàn Hệ Thống\n(5.000 Giao Dịch)"]
    prec = [acc["smurfing_2345"]["precision_pct"], acc["circular_layering"]["precision_pct"], acc["overall"]["precision_pct"]]
    rec = [acc["smurfing_2345"]["recall_pct"], acc["circular_layering"]["recall_pct"], acc["overall"]["recall_pct"]]
    f1 = [acc["smurfing_2345"]["f1_pct"], acc["circular_layering"]["f1_pct"], acc["overall"]["f1_pct"]]

    x = np.arange(len(categories))
    w = 0.24

    fig, ax = plt.subplots(figsize=(10.5, 5.6), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor(LIGHT_BG)

    b1 = ax.bar(x - w, prec, w, label="Precision (%)", color=CYAN, edgecolor="#0369A1")
    b2 = ax.bar(x, rec, w, label="Recall (%)", color=EMERALD, edgecolor="#047857")
    b3 = ax.bar(x + w, f1, w, label="F1-Score (%)", color=PURPLE, edgecolor="#5B21B6")

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 1.2, f"{h:.1f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=NAVY)

    merch_fpr = acc["merchant_whitelist"]["merchant_fpr_pct"]
    merch_tot = acc["merchant_whitelist"]["total_merchants"]
    ax.text(
        0.5,
        -0.18,
        f"Kiểm chứng False Positive Rate trên {merch_tot} Chuỗi Bán Lẻ Hợp Lệ (Merchant Whitelist): FPR = {merch_fpr:.1f}% (0/{merch_tot} bị chặn nhầm) | TP={acc['overall']['tp']}, FP={acc['overall']['fp']}, FN={acc['overall']['fn']}, TN={acc['overall']['tn']}",
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=9.2,
        fontweight="bold",
        color="#065F46",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#ECFDF5", edgecolor=EMERALD, lw=1.2),
    )

    ax.set_title(
        "HIỆU QUẢ PHÁT HIỆN GIAN LẬN TRÊN TẬP DỮ LIỆU MÔ PHỎNG VIETQR / NAPAS 247",
        fontsize=12, fontweight="bold", color=NAVY, pad=14,
    )
    ax.set_ylabel("Tỷ lệ chính xác (%)", fontsize=10.5, fontweight="bold", color=SLATE)
    ax.set_xticks(x)
    ax.set_xticklabels(categories, fontsize=10, fontweight="bold", color=NAVY)
    ax.set_ylim(0, 114)
    ax.grid(axis="y", linestyle=":", alpha=0.6, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=9.5)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "detection_accuracy_metrics.png", dpi=220, bbox_inches="tight")
    plt.close()


def build_risk_decomposition_chart() -> None:
    """Compute real Composite Risk Score decomposition across 5 representative accounts from scenarios."""
    eng = TemporalTransactionGraph()
    samples = []

    res_norm = load_scenario_into_engine(eng, "normal")
    samples.append(("Khách Hàng Hợp Lệ\n(VietQR P2P)", res_norm["risks"]["USER_AN"]))

    res_merch = load_scenario_into_engine(eng, "merchant_whitelist")
    samples.append(("Merchant Whitelist\n(Highlands Coffee - 8 GD)", res_merch["risks"]["MERCH_HIGHLANDS"]))

    res_circ = load_scenario_into_engine(eng, "circular")
    samples.append(("Nút Chu Trình Rửa Tiền\n(Tarjan Cycle - CIR_B)", res_circ["risks"]["CIR_B"]))

    res_smurf = load_scenario_into_engine(eng, "smurfing")
    samples.append(("Tài Khoản Rác Mule\n(Smurfing < 10M - MULE_1)", res_smurf["risks"]["MULE_1"]))
    samples.append(("Trùm Gom Tiền ATM\n(Aggregator - MASTER_ATM)", res_smurf["risks"]["MASTER_ATM"]))

    labels = [s[0] for s in samples]
    p_pat = [0.40 * s[1].pattern_score for s in samples]
    p_kyc = [0.25 * s[1].kyc_score for s in samples]
    p_vel = [0.20 * s[1].velocity_score for s in samples]
    p_cen = [0.15 * s[1].centrality_score for s in samples]
    totals = [s[1].total_score for s in samples]

    y = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(11, 5.6), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor(LIGHT_BG)

    ax.barh(y, p_pat, height=0.55, label="0.40 × Pattern Score (Smurfing / Tarjan Cycle)", color=CRIMSON)
    ax.barh(y, p_kyc, left=p_pat, height=0.55, label="0.25 × KYC & Age Score (QĐ 2345)", color=AMBER)
    left_2 = np.add(p_pat, p_kyc)
    ax.barh(y, p_vel, left=left_2, height=0.55, label="0.20 × Drain Velocity Score (Ht & Dr)", color=PURPLE)
    left_3 = np.add(left_2, p_vel)
    ax.barh(y, p_cen, left=left_3, height=0.55, label="0.15 × Network Centrality Score", color=CYAN)

    ax.axvline(50, color=AMBER, linestyle="--", linewidth=1.6, label="Ngưỡng Challenge Biometric (50)")
    ax.axvline(75, color=CRIMSON, linestyle="--", linewidth=1.8, label="Ngưỡng Auto-Freeze (75)")

    for idx, tot in enumerate(totals):
        dec = samples[idx][1].decision
        txt_col = CRIMSON if tot >= 75 else (AMBER if tot >= 50 else EMERALD)
        ax.text(min(tot + 1.8, 102), idx, f"{tot}/100 ({dec})", va="center", ha="left", fontsize=9.2, fontweight="bold", color=txt_col)

    ax.set_title(
        "PHÂN RÃ ĐIỂM RỦI RO TỔNG HỢP (COMPOSITE GRAPH RISK SCORE) THEO TỪNG ĐỐI TƯỢNG",
        fontsize=12, fontweight="bold", color=NAVY, pad=14,
    )
    ax.set_xlabel("Điểm rủi ro đóng góp (Thang 0 - 100)", fontsize=10.5, fontweight="bold", color=SLATE)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.5, fontweight="bold", color=NAVY)
    ax.set_xlim(0, 138)
    ax.grid(axis="x", linestyle=":", alpha=0.6, color="#CBD5E1")
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=8.3)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "risk_score_decomposition.png", dpi=220, bbox_inches="tight")
    plt.close()


def main() -> None:
    bench_path = ROOT_DIR / "benchmarks" / "benchmark_results.json"
    with open(bench_path, "r", encoding="utf-8") as f:
        bench = json.load(f)

    build_system_architecture()
    build_business_process_flow()
    build_latency_chart(bench)
    build_accuracy_chart(bench)
    build_risk_decomposition_chart()
    print(f"Generated 5 high-DPI diagrams in {OUT_DIR}")


if __name__ == "__main__":
    main()
