"""
Build a sleek 12-slide widescreen (16:9) PowerPoint presentation for GraphShield
aligned with Section 7 of FinTech_Final_Project_Assignment.pdf:
Problem -> Solution -> Technology -> Architecture & Process -> Live Demo ->
Empirical Benchmark -> Accuracy & Explainability -> Business Model ->
Security & Regulations -> Future Work & Conclusion.

Output: docs/GraphShield_Final_Presentation.pptx
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT_DIR = Path(__file__).resolve().parent.parent
DIAGRAMS_DIR = ROOT_DIR / "docs" / "diagrams"
BENCH_PATH = ROOT_DIR / "benchmarks" / "benchmark_results.json"
OUT_PPTX = ROOT_DIR / "docs" / "GraphShield_Final_Presentation.pptx"

# Cohesive Dark SOC Executive Palette
BG_DARK = RGBColor(0x0B, 0x0F, 0x19)
CARD_DARK = RGBColor(0x13, 0x1C, 0x31)
CARD_ALT = RGBColor(0x1E, 0x29, 0x3B)
BORDER_SLATE = RGBColor(0x33, 0x41, 0x55)
CYAN = RGBColor(0x06, 0xB6, 0xD4)
EMERALD = RGBColor(0x10, 0xB9, 0x81)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
CRIMSON = RGBColor(0xEF, 0x44, 0x44)
PURPLE = RGBColor(0xA8, 0x55, 0xF7)
WHITE = RGBColor(0xF8, 0xFA, 0xFC)
MUTED = RGBColor(0x94, 0xA3, 0xB8)
LIGHT_CARD = RGBColor(0xFF, 0xFF, 0xFF)


def _add_styled_run(p, text: str, size: float, color: RGBColor, bold: bool = False, font_name: str = "Segoe UI"):
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return r


def _set_slide_bg(slide, color: RGBColor = BG_DARK) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_header(slide, section_tag: str, title: str, slide_num: int, total_slides: int = 12) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = CYAN
    bar.line.fill.background()

    tag_box = slide.shapes.add_textbox(Inches(0.55), Inches(0.22), Inches(9.5), Inches(0.3))
    tf_tag = tag_box.text_frame
    tf_tag.word_wrap = True
    tf_tag.margin_left = tf_tag.margin_top = 0
    _add_styled_run(tf_tag.paragraphs[0], section_tag.upper(), 10.5, CYAN, bold=True)

    title_box = slide.shapes.add_textbox(Inches(0.55), Inches(0.50), Inches(12.2), Inches(0.6))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    tf_t.margin_left = tf_t.margin_top = 0
    _add_styled_run(tf_t.paragraphs[0], title, 23, WHITE, bold=True)

    div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.14), Inches(12.23), Inches(0.02))
    div.fill.solid()
    div.fill.fore_color.rgb = BORDER_SLATE
    div.line.fill.background()

    foot = slide.shapes.add_textbox(Inches(0.55), Inches(7.05), Inches(12.23), Inches(0.3))
    tf_f = foot.text_frame
    tf_f.margin_left = tf_f.margin_top = 0
    _add_styled_run(
        tf_f.paragraphs[0],
        f"GraphShield v4.0 Production · FinTech Final Project (QĐ 2345/QĐ-NHNN & NĐ 13/2023/NĐ-CP)     |     Slide {slide_num} / {total_slides}",
        9.5,
        MUTED,
    )


def _add_card(slide, x, y, w, h, title: str, bullets: Sequence[str], accent: RGBColor = CYAN, bg: RGBColor = CARD_DARK, title_size: float = 13.5, body_size: float = 11.0) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg
    shape.line.color.rgb = accent
    shape.line.width = Pt(1.4)

    tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.14), Inches(w - 0.36), Inches(h - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    p0.space_after = Pt(6)
    _add_styled_run(p0, title, title_size, accent, bold=True)

    for line in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(4.0)
        _add_styled_run(p, line, body_size, WHITE)


def _add_kpi_tile(slide, x, y, w, h, label: str, value: str, sub: str, accent: RGBColor) -> None:
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = CARD_DARK
    shape.line.color.rgb = accent
    shape.line.width = Pt(1.5)

    tb = slide.shapes.add_textbox(Inches(x + 0.10), Inches(y + 0.10), Inches(w - 0.20), Inches(h - 0.18))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    _add_styled_run(p1, label, 10.5, MUTED)

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(3)
    p2.space_after = Pt(3)
    _add_styled_run(p2, value, 23, accent, bold=True)

    p3 = tf.add_paragraph()
    p3.alignment = PP_ALIGN.CENTER
    _add_styled_run(p3, sub, 9.5, WHITE)


def _add_framed_image(slide, img_name: str, x, y, w, h) -> None:
    frame = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    frame.fill.solid()
    frame.fill.fore_color.rgb = LIGHT_CARD
    frame.line.color.rgb = CYAN
    frame.line.width = Pt(1.2)

    img_path = DIAGRAMS_DIR / img_name
    if img_path.exists():
        with Image.open(img_path) as im:
            iw, ih = im.size
        pad = 0.12
        max_w = w - 2 * pad
        max_h = h - 2 * pad
        aspect = iw / ih
        if max_w / max_h > aspect:
            pic_h = max_h
            pic_w = pic_h * aspect
        else:
            pic_w = max_w
            pic_h = pic_w / aspect
        px = x + (w - pic_w) / 2
        py = y + (h - pic_h) / 2
        slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), width=Inches(pic_w), height=Inches(pic_h))


def _set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def build_pptx() -> Path:
    with open(BENCH_PATH, "r", encoding="utf-8") as f:
        bench = json.load(f)

    lat = bench["latency_comparison_ms"]
    perf = bench["graphshield_performance"]
    acc = bench["detection_accuracy"]

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # SLIDE 1: TITLE SLIDE
    s1 = prs.slides.add_slide(blank)
    _set_slide_bg(s1)
    top_bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = CYAN
    top_bar.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.85), Inches(1.10), Inches(11.6), Inches(1.3))
    tf = tb.text_frame
    _add_styled_run(tf.paragraphs[0], "FINTECH FINAL PROJECT · CORE BANKING REAL-TIME SECURITY MIDDLEWARE", 12.5, EMERALD, bold=True)
    p2 = tf.add_paragraph()
    p2.space_before = Pt(8)
    _add_styled_run(p2, "GraphShield v4.0 Production", 44, WHITE, bold=True)

    tb_sub = s1.shapes.add_textbox(Inches(0.85), Inches(2.60), Inches(11.5), Inches(1.3))
    tfs = tb_sub.text_frame
    tfs.word_wrap = True
    _add_styled_run(
        tfs.paragraphs[0],
        "Hệ thống Real-time Graph Intelligence & Hybrid ML phát hiện mạng lưới Tài khoản rác (Mule Accounts) "
        "và Rửa tiền vi mô (Smurfing) tuân thủ Quyết định 2345/QĐ-NHNN & Nghị định 13/2023/NĐ-CP",
        18.5,
        MUTED,
    )

    _add_kpi_tile(s1, 0.85, 4.30, 2.7, 1.48, "Truy vết 5-Hop", f"{lat['graphshield_ms'][3]:.2f} ms", f"Nhanh hơn {lat['speedup_5hop_x']}x SQL RDBMS", CYAN)
    _add_kpi_tile(s1, 3.80, 4.30, 2.7, 1.48, "F1-Score (5.000 GD)", f"{acc['overall']['f1_pct']:.1f}%", "115/115 tài khoản gian lận", EMERALD)
    _add_kpi_tile(s1, 6.75, 4.30, 2.7, 1.48, "Merchant Whitelist FPR", f"{acc['merchant_whitelist']['merchant_fpr_pct']:.1f}%", "0/10 chuỗi bán lẻ bị chặn nhầm", AMBER)
    _add_kpi_tile(s1, 9.70, 4.30, 2.7, 1.48, "Ingestion Throughput", f"{int(perf['ingestion_tps']):,}", "Giao dịch/giây (In-Memory)", PURPLE)

    tb_link = s1.shapes.add_textbox(Inches(0.85), Inches(6.22), Inches(11.6), Inches(0.6))
    _add_styled_run(tb_link.text_frame.paragraphs[0], "GitHub: https://github.com/MKII3184/GraphShield   |   Live Demo: https://mkii3184.github.io/GraphShield/", 12, CYAN)
    _set_notes(s1, "Phút 00:00 - 00:45: Chào thầy cô và giới thiệu đề tài GraphShield — bảo vệ thanh toán số Việt Nam bằng đồ thị thời gian thực dưới 30ms.")

    # SLIDE 2: PROBLEM STATEMENT
    s2 = prs.slides.add_slide(blank)
    _set_slide_bg(s2)
    _add_header(s2, "01 · Problem Statement", "Lỗ hổng hậu Quyết định 2345 & Điểm mù của hệ thống SQL truyền thống", 2)
    _add_card(
        s2, 0.55, 1.40, 5.95, 2.60,
        "1. Thủ đoạn Smurfing & Chợ đen Tài khoản Rác tại VN",
        [
            "• QĐ 2345/QĐ-NHNN bắt buộc quét mặt CCCD chip cho GD > 10 triệu VND.",
            "• Tội phạm băm nhỏ tiền lừa đảo thành nhiều lệnh 8.5 – 9.9 triệu VND để né sinh trắc học.",
            "• Thu mua tài khoản rác mới mở (< 14 ngày), dồn về 1 trùm ATM và rút sạch trong 60–180 giây.",
            "• Thao túng tâm lý ép nạn nhân tự quét mặt -> Sinh trắc học hợp lệ nhưng giao dịch là lừa đảo.",
        ],
        CRIMSON,
    )
    _add_card(
        s2, 6.80, 1.40, 5.95, 2.60,
        "2. Điểm mù Toán học của SQL RDBMS Truyền thống",
        [
            "• Nhìn từng dòng giao dịch rời rạc: mỗi lệnh 9.5 triệu trông hoàn toàn 'hợp lệ'.",
            "• Truy vết chuỗi k = 5 tầng trung gian cần 4 phép SELF-JOIN tăng theo hàm mũ O(|E| · d^(k-1)).",
            "• Ngay ở 5.000 GD, SQL 5-Hop đã chạm 94.64 ms (sát ngưỡng SLA Core Banking 100 ms).",
            "• Hậu kiểm cuối ngày (Batch AML) hoàn toàn bất lực khi tiền đã rút khỏi ATM sau 2 phút.",
        ],
        AMBER,
    )
    _add_card(
        s2, 0.55, 4.22, 12.20, 2.48,
        "3. Ba nhóm đối tượng chịu tác động trực tiếp cần giải pháp tức thời",
        [
            "• Người dân / Khách hàng bán lẻ: Mất trắng tiền tiết kiệm trong 'thời gian vàng' 2 phút mà không có lớp bảo vệ cấu trúc luồng tiền.",
            "• Ngân hàng thương mại: Áp lực tuân thủ QĐ 2345 & Luật PCRT 14/2022; tốn hàng nghìn giờ tra soát thủ công; rủi ro chặn nhầm cửa hàng hợp lệ.",
            "• Chuyển mạch NAPAS 24/7: Chuỗi rửa tiền vòng tròn chạy xuyên 4–5 ngân hàng; cần chia sẻ tín hiệu rủi ro mà không vi phạm Nghị định 13/2023/NĐ-CP.",
        ],
        CYAN,
    )
    _set_notes(s2, "Phút 00:45 - 02:00: Nhấn mạnh kẽ hở hành vi của QĐ 2345 (băm dưới 10tr & thao túng tự quét mặt) và điểm mù SELF-JOIN hàm mũ của SQL.")

    # SLIDE 3: PROPOSED SOLUTION & 5 CORE MECHANISMS
    s3 = prs.slides.add_slide(blank)
    _set_slide_bg(s3)
    _add_header(s3, "02 · Proposed FinTech Solution", "GraphShield: Chuyển từ Giám sát Giao dịch sang Đồ thị Dòng tiền Thời gian thực", 3)
    _add_card(
        s3, 0.55, 1.38, 5.95, 2.58,
        "Cơ chế 1: Smurfing Fan-out -> Fan-in (2-Hop)",
        [
            "• Cửa sổ trượt Δt = 300s trên đồ thị có hướng G = (V, E).",
            "• Bắt nguồn S chuyển ≥ 3 lệnh [7M – 9.99M] tới tài khoản mới (< 14 ngày) rồi dồn về trùm T.",
            "• Bảo toàn luồng: 0.80 ≤ ΣW(M->T) / ΣW(S->M) ≤ 1.05.",
            "• Bảo vệ nạn nhân bằng cờ PROTECTIVE_HOLD thay vì khóa oan.",
        ],
        CRIMSON,
    )
    _add_card(
        s3, 6.80, 1.38, 5.95, 2.58,
        "Cơ chế 2: Tarjan's SCC Cycle Detection O(|V| + |E|)",
        [
            "• Phát hiện chu trình rửa tiền vòng tròn liên ngân hàng (A -> B -> C -> D -> A).",
            "• Duyệt chiều sâu tuyến tính O(|V| + |E|), độc lập với độ sâu hop.",
            "• Kiểm tra tỷ lệ bảo toàn vòng lặp R_cycle = min(W)/max(W) ≥ 80%.",
            "• Bắt trọn toàn bộ mắt xích trong < 15 ms.",
        ],
        AMBER,
    )
    _add_card(
        s3, 0.55, 4.18, 5.95, 2.58,
        "Cơ chế 3: Drain Velocity & Merchant Whitelist Guard",
        [
            "• Holding Time H_t = min(t_out - t_in) tính bằng bisect_left O(d_in log d_out).",
            "• Tài khoản rác: Drain Rate ≥ 90% và H_t ≤ 180s (xả sạch tức thì).",
            "• Chuỗi bán lẻ (Highlands, WinMart+): eKYC ENTERPRISE + MST + Drain Rate ≈ 0% -> 0.0% False Positive.",
        ],
        EMERALD,
    )
    _add_card(
        s3, 6.80, 4.18, 5.95, 2.58,
        "Cơ chế 4 & 5: Composite + IsolationForest & Auto-Freeze",
        [
            "• Risk = 0.40·Pattern + 0.25·KYC + 0.20·Velocity + 0.15·Centrality.",
            "• Kết hợp IsolationForest (80 cây, 7 đặc trưng tô-pô thời gian).",
            "• Risk ≥ 75 -> Phát song song 3 lệnh: Khóa Core Banking + Chặn ATM + NAPAS 24/7 Hash Broadcast.",
        ],
        PURPLE,
    )
    _set_notes(s3, "Phút 02:00 - 03:30: Giải thích rõ 5 cơ chế cốt lõi và công thức minh bạch giúp giải trình trước Thanh tra NHNN.")

    # SLIDE 4: RELATED TECHNOLOGIES
    s4 = prs.slides.add_slide(blank)
    _set_slide_bg(s4)
    _add_header(s4, "03 · Technology Deep Dive", "Ngăn xếp Công nghệ: Mỗi công nghệ giải quyết một bài toán tài chính cụ thể", 4)
    _add_card(
        s4, 0.55, 1.42, 3.85, 5.30,
        "Graph Engine & Hybrid AI",
        [
            "• In-Memory Multi-Graph:",
            "  Lưu danh sách kề out_adj/in_adj trong RAM, truy cập O(1).",
            "",
            "• Sliding Window (300s):",
            "  Tự động cắt tỉa cạnh hết hạn, chống tràn bộ nhớ RAM.",
            "",
            "• IsolationForest ML:",
            "  Học không giám sát trên 460 hồ sơ chuẩn P2P & Merchant, phát hiện biến thể lẩn trốn mới.",
        ],
        CYAN,
    )
    _add_card(
        s4, 4.72, 1.42, 3.85, 5.30,
        "Open Banking API & Resilience",
        [
            "• Flask RESTful Middleware:",
            "  Tách hoàn toàn khỏi Core Banking Ledger theo luồng bất đồng bộ.",
            "",
            "• Idempotency-Key Cache:",
            "  Chặn 100% lỗi mạng retry nạp trùng cạnh, tránh báo động Smurfing giả.",
            "",
            "• FAPI 1.0 & Mutual TLS:",
            "  Chuẩn bảo mật kết nối tài chính cho giao tiếp liên ngân hàng.",
        ],
        EMERALD,
    )
    _add_card(
        s4, 8.90, 1.42, 3.85, 5.30,
        "Privacy & SOC Experience",
        [
            "• Privacy Vault (NĐ 13):",
            "  Băm 1 chiều Salted HMAC-SHA256 (STK -> hash_xxx), ẩn PII khách hàng.",
            "",
            "• Role-Based Reveal Audit:",
            "  Chỉ AML Officer được giải mã Vault, ghi Audit Trail bất biến.",
            "",
            "• Zero-Jitter SOC UI:",
            "  Vis.js tọa độ tĩnh cố định, hỗ trợ chạy Dual-Runtime (Flask API / GitHub Pages).",
        ],
        PURPLE,
    )
    _set_notes(s4, "Phút 03:30 - 04:15: Nhấn mạnh không liệt kê công nghệ suông mà chỉ rõ cách từng công nghệ giải quyết bài toán Core Banking & NĐ 13.")

    # SLIDE 5: SYSTEM ARCHITECTURE
    s5 = prs.slides.add_slide(blank)
    _set_slide_bg(s5)
    _add_header(s5, "04 · System Design — Architecture", "Kiến trúc Hệ thống 4 Tầng (Asynchronous Event-Driven Middleware)", 5)
    _add_framed_image(s5, "system_architecture.png", 0.55, 1.36, 12.23, 5.48)
    _set_notes(s5, "Phút 04:15 - 04:45: Trình bày luồng đi qua 4 tầng — lưu ý Core Banking hạch toán độc lập không bị chậm khi quét đồ thị.")

    # SLIDE 6: BUSINESS PROCESS & DECISION MATRIX
    s6 = prs.slides.add_slide(blank)
    _set_slide_bg(s6)
    _add_header(s6, "05 · System Design — Process & Decision Matrix", "Quy trình Nghiệp vụ Thời gian thực & 3 Nhánh Can thiệp Chủ động", 6)
    _add_framed_image(s6, "business_process_flow.png", 0.55, 1.36, 12.23, 5.48)
    _set_notes(s6, "Phút 04:45 - 05:15: Giải thích 3 ngưỡng quyết định (<50 ALLOW, 50-74 CHALLENGE/PROTECTIVE_HOLD, >=75 BLOCK_AND_FREEZE).")

    # SLIDE 7: LIVE DEMO WALKTHROUGH
    s7 = prs.slides.add_slide(blank)
    _set_slide_bg(s7)
    _add_header(s7, "06 · Live Interactive Prototype Demo", "Trình diễn Trực tiếp trên GraphShield SOC Dashboard (http://127.0.0.1:5000)", 7)
    _add_card(
        s7, 0.55, 1.42, 5.95, 2.52,
        "Bước 1 & 2: Kịch bản Hợp lệ vs Smurfing QĐ 2345",
        [
            "• Kịch bản 1 (VietQR Thường Ngày): Node xanh, Risk 5–14/100 (ALLOW).",
            "• Kịch bản 2 (Smurfing né 10tr): Nạn nhân Hoa -> 4 Mule (9.2–9.8tr) -> MASTER_ATM.",
            "• Nhấp Node MULE_1: xem 4 thanh phân rã điểm 94/100, Drain 99.5%, Ht = 62s, ML IsoForest.",
        ],
        CYAN,
    )
    _add_card(
        s7, 6.80, 1.42, 5.95, 2.52,
        "Bước 3 & 4: Công tắc NĐ 13 & Tiêm GD VietQR Live",
        [
            "• Bật 'Ẩn danh NĐ 13: ON' -> Toàn bộ STK biến thành hash_xxx, che tên khách hàng.",
            "• Bấm 'Giải mã Vault NĐ 13' -> Ghi nhận ngay vào tab Audit Log bất biến.",
            "• Mở 'Giả lập GD VietQR' -> Tiêm MULE_5 (9.6tr) & gửi lặp Idempotency-Key để test chống trùng.",
        ],
        AMBER,
    )
    _add_card(
        s7, 0.55, 4.18, 5.95, 2.52,
        "Bước 5: Kịch bản 3 (Tarjan Cycle) & 4 (Merchant Whitelist)",
        [
            "• Kịch bản 3 (Rửa tiền vòng tròn): VCB -> MB -> TCB -> VPB -> VCB (248tr), Risk 88–99/100.",
            "• Kịch bản 4 (Highlands Coffee - 8 GD VietQR kể cả đơn 9.5tr): Risk giữ 5/100 -> 0% chặn nhầm!",
        ],
        EMERALD,
    )
    _add_card(
        s7, 6.80, 4.18, 5.95, 2.52,
        "Bước 6: Kích hoạt Phong tỏa Khẩn cấp NAPAS 24/7",
        [
            "• Bấm '⚡ KHÓA KHẨN CẤP MULE' trên kịch bản Smurfing.",
            "• Đóng băng tức thì 5 tài khoản tội phạm (bảo vệ nguyên trạng nạn nhân VICTIM_HOA).",
            "• Xuất biên bản điện mật NAPAS-FRZ-* bảo toàn 38.100.000 VND.",
        ],
        CRIMSON,
    )
    _set_notes(s7, "Phút 05:15 - 09:00: Chuyển màn hình sang trình duyệt mở http://127.0.0.1:5000 (hoặc https://mkii3184.github.io/GraphShield/) và đi lần lượt 6 bước demo.")

    # SLIDE 8: EMPIRICAL BENCHMARK — LATENCY
    s8 = prs.slides.add_slide(blank)
    _set_slide_bg(s8)
    _add_header(s8, "07 · Empirical Evaluation — Speed & Scalability", "Thực nghiệm Độ trễ Đa tầng: GraphShield vs SQL RDBMS (5.000 Giao dịch)", 8)
    _add_framed_image(s8, "latency_graph_vs_sql.png", 0.55, 1.38, 8.20, 5.44)
    _add_kpi_tile(s8, 9.00, 1.38, 3.78, 1.65, "Tốc độ 5-Hop (GraphShield)", f"{lat['graphshield_ms'][3]:.2f} ms", f"SQL RDBMS: {lat['sql_rdbms_ms'][3]:.2f} ms ({lat['speedup_5hop_x']}x)", CYAN)
    _add_kpi_tile(s8, 9.00, 3.24, 3.78, 1.65, "Độ trễ TB mỗi cửa sổ trượt", f"{perf['avg_window_eval_ms']:.2f} ms", f"P95 = {perf['p95_window_eval_ms']:.2f} ms (SLA < 100ms)", EMERALD)
    _add_kpi_tile(s8, 9.00, 5.10, 3.78, 1.72, "Thông lượng nạp cạnh", f"{int(perf['ingestion_tps']):,} TPS", f"Streaming Eval: {int(perf['streaming_eval_tps']):,} TPS", PURPLE)
    _set_notes(s8, "Phút 09:00 - 09:45: Chỉ ra ngay trên 5.000 GD, SQL 5-Hop đã tăng 24 lần lên 94.64ms sát trần 100ms, còn GraphShield giữ ổn định 12.22ms.")

    # SLIDE 9: DETECTION ACCURACY & RISK EXPLAINABILITY
    s9 = prs.slides.add_slide(blank)
    _set_slide_bg(s9)
    _add_header(s9, "08 · Empirical Evaluation — Accuracy & Explainability", "Độ chính xác 100% F1, 0% Chặn nhầm Merchant & Tính giải thích Minh bạch", 9)
    _add_framed_image(s9, "detection_accuracy_metrics.png", 0.55, 1.40, 6.00, 5.40)
    _add_framed_image(s9, "risk_score_decomposition.png", 6.78, 1.40, 6.00, 5.40)
    _set_notes(s9, "Phút 09:45 - 10:30: Trình bày Confusion Matrix (TP=115, FP=0, FN=0, TN=610), 0/10 Merchant bị chặn nhầm và biểu đồ phân tách rõ rệt giữa hợp lệ (5-14đ) và tội phạm (91-99đ).")

    # SLIDE 10: BUSINESS MODEL CANVAS
    s10 = prs.slides.add_slide(blank)
    _set_slide_bg(s10)
    _add_header(s10, "09 · Business Value & Commercialization", "Mô hình Kinh doanh B2B (Business Model Canvas) & Lộ trình Triển khai tại VN", 10)
    _add_card(
        s10, 0.55, 1.40, 3.90, 2.56,
        "Khách hàng Mục tiêu",
        [
            "• Ngân hàng thương mại Tier 1–3 (VCB, TCB, MB, VPB, ACB, VIB...).",
            "• Ví điện tử & TGTT (MoMo, ZaloPay, VNPay, ShopeePay).",
            "• Hạ tầng chuyển mạch NAPAS.",
        ],
        CYAN,
    )
    _add_card(
        s10, 4.70, 1.40, 3.90, 2.56,
        "Tuyên bố Giá trị (Value Prop)",
        [
            "• Giảm > 85% tổn thất Smurfing né QĐ 2345.",
            "• Tự động hóa 90% công tác tra soát FDS.",
            "• 0% chặn nhầm chuỗi bán lẻ hợp lệ.",
            "• Tuân thủ sẵn QĐ 2345 & NĐ 13.",
        ],
        EMERALD,
    )
    _add_card(
        s10, 8.85, 1.40, 3.90, 2.56,
        "Mô hình Doanh thu",
        [
            "• B2B SaaS / API Metering: 80–150 đ / 1.000 GD.",
            "• On-Premise License: 1,2–3,5 tỷ VND/năm/NH.",
            "• Phí tích hợp Core Banking & bảo trì 18%/năm.",
        ],
        AMBER,
    )
    _add_card(
        s10, 0.55, 4.18, 5.95, 2.54,
        "Đối tác Chiến lược & Cơ cấu Chi phí",
        [
            "• Đối tác: NAPAS, CIC, C06 Bộ Công an (CCCD chip), Viettel/FPT/VNPT Cloud.",
            "• Chi phí: 45% R&D (Graph/ML/Sec) · 25% Hạ tầng HA · 15% PCI-DSS/ISO · 15% B2B Sales.",
        ],
        PURPLE,
    )
    _add_card(
        s10, 6.80, 4.18, 5.95, 2.54,
        "Lộ trình Triển khai 3 Giai đoạn tại Việt Nam",
        [
            "• GĐ 1 (0–6 tháng): Chạy Shadow Mode qua Fintech Sandbox NHNN.",
            "• GĐ 2 (6–18 tháng): Bật Active Auto-Freeze cho VietQR / NAPAS 24/7.",
            "• GĐ 3 (18–36 tháng): Liên minh đồ thị mã băm xuyên 40+ ngân hàng.",
        ],
        CYAN,
    )
    _set_notes(s10, "Phút 10:30 - 11:15: Nhấn mạnh tính khả thi thương mại tại Việt Nam với gói On-Premise phù hợp yêu cầu lưu trữ dữ liệu trong nước.")

    # SLIDE 11: SECURITY, RISK & REGULATION
    s11 = prs.slides.add_slide(blank)
    _set_slide_bg(s11)
    _add_header(s11, "10 · Security, Risk & Legal Compliance", "Quản trị Rủi ro Toàn diện & Tuân thủ Pháp luật Việt Nam", 11)
    _add_card(
        s11, 0.55, 1.42, 5.95, 5.30,
        "4 Trụ cột Tuân thủ Pháp lý Việt Nam",
        [
            "• Quyết định 2345/QĐ-NHNN:",
            "  Bám sát ngưỡng 10tr/20tr, kiểm tra cờ VERIFIED_CHIP và hỗ trợ phong tỏa theo Điều 11.",
            "",
            "• Nghị định 13/2023/NĐ-CP (Dữ liệu cá nhân):",
            "  Salted HMAC-SHA256 Privacy Vault, ẩn PII trên SOC, phân quyền giải mã có Audit Log bất biến.",
            "",
            "• Luật Phòng, chống rửa tiền 14/2022/QH15:",
            "  Xuất bằng chứng cấu trúc đồ thị hỗ trợ báo cáo STR gửi Cục PCRT.",
            "",
            "• Nghị định 53/2022/NĐ-CP (An ninh mạng):",
            "  Lưu trữ dữ liệu nội địa (On-Premise / VN Private Cloud) + TLS 1.3 / mTLS / FAPI 1.0.",
        ],
        CYAN,
    )
    _add_card(
        s11, 6.80, 1.42, 5.95, 5.30,
        "Ma trận Giảm thiểu Rủi ro Kỹ thuật & Tài chính",
        [
            "• Rủi ro nghẽn Core Banking / tràn RAM:",
            "  Tách luồng Async Event-Driven + Circuit Breaker (Fail-Open) + Sliding Window 300s tự dọn cạnh cũ.",
            "",
            "• Rủi ro gửi trùng bản tin do lỗi mạng:",
            "  Idempotency-Key TTL Cache đảm bảo nạp đúng 1 lần (Exactly-Once).",
            "",
            "• Rủi ro chặn nhầm doanh nghiệp (False Positive):",
            "  Merchant Whitelist 3 lớp (eKYC Doanh nghiệp + MST + Drain Rate ≈ 0%) -> 0.0% FPR.",
            "",
            "• Rủi ro tội phạm đổi chiến thuật (Adversarial):",
            "  Bổ trợ bằng IsolationForest không giám sát & thách thức VNeID mức 2.",
        ],
        CRIMSON,
    )
    _set_notes(s11, "Phút 11:15 - 12:00: Nêu rõ tính tuân thủ đồng thời 4 văn bản pháp luật Việt Nam và cách phòng ngừa rủi ro kỹ thuật/chặn nhầm.")

    # SLIDE 12: CONCLUSION & FUTURE WORK
    s12 = prs.slides.add_slide(blank)
    _set_slide_bg(s12)
    _add_header(s12, "11 · Conclusion & Future Development", "Tổng kết Thành tựu & Lộ trình Công nghệ Tương lai", 12)
    _add_card(
        s12, 0.55, 1.42, 5.95, 3.68,
        "Kết quả Đạt được của Dự án (v4.0 Production)",
        [
            "• Động cơ đồ thị đa luồng (RLock) + Tarjan SCC lặp (vượt 2.500 tầng) + IsolationForest + Bounded RAM.",
            "• An ninh cấp ngân hàng: AES-256-GCM Vault, SHA-256 Audit Chain, JWT RBAC, Rate Limit & Circuit Breaker.",
            "• Hiệu năng: 5-Hop 12.22 ms (7.7x SQL), 111.914 TPS, 100% F1, 0% Merchant FPR.",
            "• Vận hành Production: Docker Compose + Prometheus /metrics + OpenAPI 3.1 + 36/36 Pytest + GitHub CI.",
        ],
        EMERALD,
    )
    _add_card(
        s12, 6.80, 1.42, 5.95, 3.68,
        "Hướng Phát triển Tương lai (Future Work)",
        [
            "• Temporal Graph Neural Networks (TGN / GraphSAGE): Tự học các mẫu rửa tiền đa ngày phức tạp.",
            "• Federated Graph Learning liên ngân hàng: Phối hợp truy vết qua NAPAS mà không lộ dữ liệu thô giữa các ngân hàng.",
            "• Behavioral Biometrics: Tích hợp cảm biến điện thoại phát hiện nạn nhân đang bị thao túng tâm lý.",
            "• Distributed Rust / Apache Flink Cluster: Mở rộng lên quy mô > 50.000 TPS cấp quốc gia.",
        ],
        PURPLE,
    )

    banner = s12.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(5.36), Inches(12.23), Inches(1.40))
    banner.fill.solid()
    banner.fill.fore_color.rgb = CARD_ALT
    banner.line.color.rgb = CYAN
    banner.line.width = Pt(1.6)
    tb_end = s12.shapes.add_textbox(Inches(0.8), Inches(5.52), Inches(11.7), Inches(1.1))
    tfe = tb_end.text_frame
    tfe.word_wrap = True
    pe1 = tfe.paragraphs[0]
    pe1.alignment = PP_ALIGN.CENTER
    _add_styled_run(pe1, "TRÂN TRỌNG CẢM ƠN THẦY CÔ VÀ CÁC BẠN ĐÃ LẮNG NGHE! — Q&A SESSION", 17, WHITE, bold=True)

    pe2 = tfe.add_paragraph()
    pe2.alignment = PP_ALIGN.CENTER
    pe2.space_before = Pt(6)
    _add_styled_run(pe2, "GitHub Source & Docs: https://github.com/MKII3184/GraphShield   |   Live Demo: https://mkii3184.github.io/GraphShield/", 11.5, CYAN)
    _set_notes(s12, "Phút 12:00 - 12:30: Chốt hạ giá trị thực chiến của dự án và mời hội đồng đặt câu hỏi phản biện (sử dụng 6 câu Q&A chuẩn trong PRESENTATION_SLIDES_AND_SCRIPT.md).")

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    return OUT_PPTX


if __name__ == "__main__":
    out = build_pptx()
    print(f"Successfully generated PowerPoint presentation: {out} ({out.stat().st_size:,} bytes)")
