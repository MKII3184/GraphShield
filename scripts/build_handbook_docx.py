"""
Compile the 6-file Vietnamese Zero-to-Mastery Handbook (docs/handbook/*.md)
into a richly formatted Word study book: docs/GraphShield_Technical_Handbook.docx.

Usage:
    python -X utf8 scripts/build_handbook_docx.py
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import List, Tuple

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent.parent
HANDBOOK_DIR = ROOT_DIR / "docs" / "handbook"
DIAGRAMS_DIR = ROOT_DIR / "docs" / "diagrams"
OUT_DOCX = ROOT_DIR / "docs" / "GraphShield_Technical_Handbook.docx"

CHAPTER_FILES = [
    ("README.md", None),
    ("01_NGHIEP_VU_NGAN_HANG_VA_PHAP_LY.md", ("business_process_flow.png", "Hình 1.1: Luồng nghiệp vụ VietQR / NAPAS 24/7 & Trạm gác GraphShield SLA < 100 ms")),
    ("02_THUAT_TOAN_DO_THI_VA_CONG_THUC_RISK.md", ("risk_score_decomposition.png", "Hình 2.1: Phân rã điểm rủi ro tổng hợp 40-25-20-15 và quyết định xử lý từng vai trò")),
    ("03_KIEN_TRUC_BAO_MAT_VA_PRODUCTION.md", ("system_architecture.png", "Hình 3.1: Kiến trúc tổng thể 4 tầng chuẩn Production của GraphShield v4.0")),
    ("04_GIAI_PHAU_MA_NGUON_TUNG_FILE.md", ("latency_graph_vs_sql.png", "Hình 4.1: Thực nghiệm đối chứng độ trễ truy vết đa tầng GraphShield vs SQL RDBMS (5.000 GD)")),
    ("05_LUONG_CHAY_END_TO_END_VA_CHEAT_SHEET_BAO_VE.md", ("detection_accuracy_metrics.png", "Hình 5.1: Kết quả độ chính xác phát hiện (F1 = 100%, Merchant Whitelist FPR = 0.0%)")),
]

# Color palette (clean corporate FinTech navy + cyan + slate)
NAVY = RGBColor(0x0F, 0x17, 0x2A)
BLUE = RGBColor(0x03, 0x69, 0xA1)
CYAN_DARK = RGBColor(0x0E, 0x74, 0x90)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
CODE_CLR = RGBColor(0x0F, 0x4C, 0x5C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def _set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def _set_cell_margins(cell, top=80, bottom=80, left=130, right=130) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _set_table_borders(table, color="CBD5E1", sz="4") -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _set_paragraph_bottom_border(paragraph, color="0284C7", sz="12") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    pbdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/>'
        f"</w:pBdr>"
    )
    p_pr.append(pbdr)


def _add_page_number_field(run) -> None:
    fld_begin = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
    instr = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>')
    fld_sep = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
    fld_end = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def _add_numpages_field(run) -> None:
    fld_begin = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
    instr = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> NUMPAGES </w:instrText>')
    fld_sep = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
    fld_end = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def _strip_emoji_prefix(text: str) -> str:
    return re.sub(r"^[\U0001F300-\U0001FAFF\u2600-\u27BF]+\s*", "", text).strip()


def _clean_links(text: str) -> str:
    # Convert markdown links [label](target) -> label
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)


INLINE_TOKEN_RE = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)")


def _add_inline_formatted_runs(paragraph, text: str, base_size: float = 10.5, base_color: RGBColor = SLATE, base_bold: bool = False) -> None:
    cleaned = _clean_links(text).replace(r"\|", "|")
    pos = 0
    for match in INLINE_TOKEN_RE.finditer(cleaned):
        if match.start() > pos:
            r = paragraph.add_run(cleaned[pos : match.start()])
            r.font.name = "Calibri"
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
            r.bold = base_bold

        tok = match.group(0)
        if tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(max(8.5, base_size - 1.0))
            r.font.color.rgb = CODE_CLR
            r.bold = base_bold
        elif tok.startswith("**") and tok.endswith("**"):
            inner = tok[2:-2]
            # Handle bold wrapping inline code e.g. **`foo`**
            if inner.startswith("`") and inner.endswith("`"):
                r = paragraph.add_run(inner[1:-1])
                r.font.name = "Consolas"
                r.font.size = Pt(max(8.5, base_size - 1.0))
                r.font.color.rgb = NAVY
                r.bold = True
            else:
                r = paragraph.add_run(inner)
                r.font.name = "Calibri"
                r.font.size = Pt(base_size)
                r.font.color.rgb = NAVY if base_color == SLATE else base_color
                r.bold = True
        elif tok.startswith("*") and tok.endswith("*"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = "Calibri"
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
            r.italic = True
            r.bold = base_bold
        pos = match.end()

    if pos < len(cleaned):
        r = paragraph.add_run(cleaned[pos:])
        r.font.name = "Calibri"
        r.font.size = Pt(base_size)
        r.font.color.rgb = base_color
        r.bold = base_bold


def _add_code_box(doc: Document, lang: str, lines: List[str]) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    _set_cell_shading(cell, "F1F5F9")
    _set_cell_margins(cell, top=90, bottom=90, left=140, right=140)
    _set_table_borders(tbl, color="CBD5E1", sz="6")

    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(2)
    p0.paragraph_format.line_spacing = 1.1

    if lang:
        lbl = p0.add_run(f"[{lang.upper()}]\n")
        lbl.font.name = "Consolas"
        lbl.font.size = Pt(7.5)
        lbl.font.bold = True
        lbl.font.color.rgb = CYAN_DARK

    code_text = "\n".join(lines)
    run = p0.add_run(code_text)
    run.font.name = "Consolas"
    run.font.size = Pt(8.2)
    run.font.color.rgb = NAVY

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def _add_callout_box(doc: Document, lines: List[str]) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    _set_cell_shading(cell, "ECFEFF")
    _set_cell_margins(cell, top=90, bottom=90, left=160, right=140)
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="A5F3FC"/>'
        f'  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="A5F3FC"/>'
        f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="A5F3FC"/>'
        f'  <w:left w:val="single" w:sz="24" w:space="0" w:color="0891B2"/>'
        f"</w:tcBorders>"
    )
    tc_pr.append(borders)

    for idx, line in enumerate(lines):
        p = cell.paragraphs[0] if idx == 0 else cell.add_paragraph()
        p.paragraph_format.space_before = Pt(0 if idx == 0 else 2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        _add_inline_formatted_runs(p, line, base_size=9.8, base_color=NAVY)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def _parse_table_row(line: str) -> List[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    # Split on unescaped pipe
    parts = re.split(r"(?<!\\)\|", stripped)
    return [p.strip().replace(r"\|", "|") for p in parts]


def _is_table_separator(line: str) -> bool:
    cells = _parse_table_row(line)
    return bool(cells) and all(re.match(r"^:?-{2,}:?$", c.replace(" ", "")) for c in cells)


def _add_markdown_table(doc: Document, table_lines: List[str]) -> None:
    if len(table_lines) < 2:
        return
    headers = _parse_table_row(table_lines[0])
    data_rows = [_parse_table_row(ln) for ln in table_lines[2:] if ln.strip()]
    n_cols = len(headers)

    tbl = doc.add_table(rows=1 + len(data_rows), cols=n_cols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl, color="CBD5E1", sz="4")

    # Header row
    hdr_row = tbl.rows[0]
    tr_pr = hdr_row._tr.get_or_add_trPr()
    tr_pr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for c_idx, h_text in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, "0F172A")
        _set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        _add_inline_formatted_runs(p, h_text, base_size=9.2, base_color=WHITE, base_bold=True)

    # Data rows
    for r_idx, row_vals in enumerate(data_rows):
        row = tbl.rows[r_idx + 1]
        fill = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx in range(n_cols):
            val = row_vals[c_idx] if c_idx < len(row_vals) else ""
            cell = row.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            _set_cell_shading(cell, fill)
            _set_cell_margins(cell, top=65, bottom=65, left=100, right=100)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            _add_inline_formatted_runs(p, val, base_size=9.0, base_color=SLATE)

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(5)


def _add_cover_page(doc: Document) -> None:
    # Top accent banner table
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = banner.cell(0, 0)
    _set_cell_shading(c, "0F172A")
    _set_cell_margins(c, top=180, bottom=180, left=220, right=220)
    p = c.paragraphs[0]
    r1 = p.add_run("FINTECH SECURITY & REAL-TIME AML ENGINEERING HANDBOOK\n")
    r1.font.name = "Calibri"
    r1.font.size = Pt(10)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor(0x38, 0xBD, 0xF8)
    r2 = p.add_run("GRAPHSHIELD v4.0 PRODUCTION")
    r2.font.name = "Calibri"
    r2.font.size = Pt(24)
    r2.font.bold = True
    r2.font.color.rgb = WHITE

    p_space = doc.add_paragraph()
    p_space.paragraph_format.space_before = Pt(18)

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_after = Pt(8)
    rt = p_title.add_run("CẨM NANG TOÀN TẬP TỪ CON SỐ 0 ĐẾN MỨC PRODUCTION")
    rt.font.name = "Calibri"
    rt.font.size = Pt(20)
    rt.font.bold = True
    rt.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_after = Pt(18)
    p_sub.paragraph_format.line_spacing = 1.25
    rs = p_sub.add_run(
        "Tài liệu tự học và tra cứu toàn diện: Nghiệp vụ Ngân hàng Số & Pháp lý Việt Nam "
        "(QĐ 2345/QĐ-NHNN, NĐ 13/2023/NĐ-CP, Luật PCRT 14/2022/QH15) · "
        "Toán học Đồ thị Thời gian & Học máy IsolationForest · "
        "Kiến trúc Mật mã AES-256-GCM / SHA-256 Audit Chain / RBAC · "
        "Giải phẫu Chi tiết Từng File Mã Nguồn & Bộ 15 Câu Hỏi Bảo Vệ Hội Đồng."
    )
    rs.font.name = "Calibri"
    rs.font.size = Pt(11.5)
    rs.font.color.rgb = SLATE

    # Metadata summary card
    meta_rows: List[Tuple[str, str]] = [
        ("Phiên bản hệ thống", "GraphShield v4.0 Production-Hardened Middleware"),
        ("Kho mã nguồn (GitHub)", "https://github.com/MKII3184/GraphShield"),
        ("Bản Demo Web trực tiếp", "https://mkii3184.github.io/GraphShield/"),
        ("Chuẩn pháp lý áp dụng", "QĐ 2345/QĐ-NHNN · NĐ 13/2023/NĐ-CP · Luật PCRT 14/2022/QH15 · NĐ 53/2022/NĐ-CP"),
        ("Kiểm chứng chất lượng", "36/36 Pytest Passed · F1-Score 100.0% · Merchant FPR 0.0% · 7.7x nhanh hơn SQL 5-Hop"),
        ("Ngày biên soạn", datetime.now().strftime("%d/%m/%Y")),
    ]
    mt = doc.add_table(rows=len(meta_rows), cols=2)
    mt.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(mt, color="CBD5E1", sz="4")
    for idx, (k, v) in enumerate(meta_rows):
        row = mt.rows[idx]
        c0, c1 = row.cells[0], row.cells[1]
        _set_cell_shading(c0, "F1F5F9")
        _set_cell_shading(c1, "FFFFFF")
        _set_cell_margins(c0, top=80, bottom=80, left=120, right=120)
        _set_cell_margins(c1, top=80, bottom=80, left=120, right=120)
        p0 = c0.paragraphs[0]
        rk = p0.add_run(k)
        rk.font.name = "Calibri"
        rk.font.size = Pt(10)
        rk.font.bold = True
        rk.font.color.rgb = NAVY
        p1 = c1.paragraphs[0]
        rv = p1.add_run(v)
        rv.font.name = "Calibri"
        rv.font.size = Pt(10)
        rv.font.color.rgb = SLATE

    p_toc_h = doc.add_paragraph()
    p_toc_h.paragraph_format.space_before = Pt(22)
    p_toc_h.paragraph_format.space_after = Pt(6)
    rtoc = p_toc_h.add_run("CẤU TRÚC 6 PHẦN CỦA CUỐN CẨM NANG")
    rtoc.font.name = "Calibri"
    rtoc.font.size = Pt(11.5)
    rtoc.font.bold = True
    rtoc.font.color.rgb = BLUE

    toc_items = [
        "Phần Mở Đầu: Hiểu GraphShield Trong 60 Giây, Bản Đồ Thư Mục & Từ Điển 28 Thuật Ngữ Bình Dân",
        "Chương 1: Nghiệp Vụ Ngân Hàng Số, Thủ Đoạn Rửa Tiền & Pháp Lý Việt Nam",
        "Chương 2: Toán Học, 4 Thuật Toán Đồ Thị & Học Máy IsolationForest — Tính Tay Từng Con Số",
        "Chương 3: Kiến Trúc Bảo Mật, Lưu Trữ Bền Vững & Hạ Tầng Production v4.0",
        "Chương 4: Giải Phẫu Chi Tiết Từng File Code, Class & Hàm Trong Dự Án (12 Module + 36 Tests)",
        "Chương 5: Truy Vết 3 Luồng Chạy End-to-End & 15 Câu Hỏi – Đáp Bảo Vệ Hội Đồng",
    ]
    for item in toc_items:
        pi = doc.add_paragraph()
        pi.paragraph_format.left_indent = Inches(0.2)
        pi.paragraph_format.space_before = Pt(2)
        pi.paragraph_format.space_after = Pt(3)
        ri = pi.add_run(f"▸  {item}")
        ri.font.name = "Calibri"
        ri.font.size = Pt(10.2)
        ri.font.color.rgb = NAVY

    doc.add_page_break()


def _render_markdown_file(doc: Document, md_path: Path, diagram_info: Tuple[str, str] | None) -> None:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    i = 0
    n = len(lines)
    inserted_diagram = False

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Skip horizontal rules and "Tiếp theo:" navigation footer lines
        if stripped in {"---", "***", "___"}:
            i += 1
            continue
        if stripped.startswith("> 👉") or stripped.startswith("👉"):
            i += 1
            continue

        # Blank line
        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines: List[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # consume closing ```
            _add_code_box(doc, lang, code_lines)
            continue

        # Markdown table
        if "|" in stripped and i + 1 < n and "|" in lines[i + 1] and _is_table_separator(lines[i + 1]):
            tbl_lines = [lines[i], lines[i + 1]]
            i += 2
            while i < n and lines[i].strip().startswith("|") and "|" in lines[i]:
                tbl_lines.append(lines[i])
                i += 1
            _add_markdown_table(doc, tbl_lines)
            continue

        # Blockquote callout
        if stripped.startswith(">"):
            q_lines: List[str] = []
            while i < n and lines[i].strip().startswith(">"):
                content = lines[i].strip()[1:].strip()
                if content:
                    q_lines.append(content)
                i += 1
            if q_lines:
                _add_callout_box(doc, q_lines)
            continue

        # Headings
        if stripped.startswith("# "):
            title_txt = _strip_emoji_prefix(stripped[2:].strip())
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.keep_with_next = True
            _set_paragraph_bottom_border(p, color="0284C7", sz="12")
            r = p.add_run(title_txt)
            r.font.name = "Calibri"
            r.font.size = Pt(16.5)
            r.font.bold = True
            r.font.color.rgb = NAVY
            i += 1
            continue

        if stripped.startswith("## "):
            h2_txt = _strip_emoji_prefix(stripped[3:].strip())
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(h2_txt)
            r.font.name = "Calibri"
            r.font.size = Pt(13.2)
            r.font.bold = True
            r.font.color.rgb = BLUE
            i += 1
            continue

        if stripped.startswith("### "):
            h3_txt = _strip_emoji_prefix(stripped[4:].strip())
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(h3_txt)
            r.font.name = "Calibri"
            r.font.size = Pt(11.3)
            r.font.bold = True
            r.font.color.rgb = CYAN_DARK
            i += 1
            continue

        if stripped.startswith("#### "):
            h4_txt = _strip_emoji_prefix(stripped[5:].strip())
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(h4_txt)
            r.font.name = "Calibri"
            r.font.size = Pt(10.6)
            r.font.bold = True
            r.font.color.rgb = NAVY
            i += 1
            continue

        # Bullet list item (supports nested indentation)
        m_bul = re.match(r"^(\s*)[-*]\s+(.*)$", line)
        if m_bul:
            indent_spaces = len(m_bul.group(1))
            body = m_bul.group(2).strip()
            p = doc.add_paragraph()
            level = 1 if indent_spaces >= 2 else 0
            p.paragraph_format.left_indent = Inches(0.28 + level * 0.22)
            p.paragraph_format.first_line_indent = Inches(-0.14)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2.5)
            p.paragraph_format.line_spacing = 1.15
            bullet_char = "◦ " if level > 0 else "• "
            rb = p.add_run(bullet_char)
            rb.font.name = "Calibri"
            rb.font.size = Pt(10.2)
            rb.font.bold = True
            rb.font.color.rgb = BLUE
            _add_inline_formatted_runs(p, body, base_size=10.2, base_color=SLATE)
            i += 1
            continue

        # Numbered list item
        m_num = re.match(r"^(\s*)(\d+)\.\s+(.*)$", line)
        if m_num:
            indent_spaces = len(m_num.group(1))
            num_str = m_num.group(2)
            body = m_num.group(3).strip()
            p = doc.add_paragraph()
            level = 1 if indent_spaces >= 2 else 0
            p.paragraph_format.left_indent = Inches(0.30 + level * 0.22)
            p.paragraph_format.first_line_indent = Inches(-0.20)
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            rn = p.add_run(f"{num_str}. ")
            rn.font.name = "Calibri"
            rn.font.size = Pt(10.2)
            rn.font.bold = True
            rn.font.color.rgb = NAVY
            _add_inline_formatted_runs(p, body, base_size=10.2, base_color=SLATE)
            i += 1
            continue

        # Regular paragraph
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(4.5)
        p.paragraph_format.line_spacing = 1.18
        _add_inline_formatted_runs(p, stripped, base_size=10.3, base_color=SLATE)
        i += 1

    # Append chapter reference diagram at end of chapter if available
    if diagram_info and not inserted_diagram:
        img_name, caption = diagram_info
        img_path = DIAGRAMS_DIR / img_name
        if img_path.exists():
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(8)
            p_img.paragraph_format.space_after = Pt(3)
            p_img.add_run().add_picture(str(img_path), width=Inches(6.2))

            p_cap = doc.add_paragraph()
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.space_before = Pt(0)
            p_cap.paragraph_format.space_after = Pt(8)
            rc = p_cap.add_run(caption)
            rc.font.name = "Calibri"
            rc.font.size = Pt(9.2)
            rc.font.italic = True
            rc.font.color.rgb = MUTED


def build_handbook_docx() -> Path:
    doc = Document()

    # Page margins
    for sec in doc.sections:
        sec.top_margin = Inches(0.8)
        sec.bottom_margin = Inches(0.8)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
        sec.different_first_page_header_footer = True

        # Header
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rh = hdr.add_run("GraphShield v4.0 Production — Cẩm Nang Kỹ Thuật Toàn Tập")
        rh.font.name = "Calibri"
        rh.font.size = Pt(8.5)
        rh.font.color.rgb = MUTED

        # Footer with dynamic page numbers
        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_pre = ftr.add_run("GraphShield Technical Handbook · Trang ")
        r_pre.font.name = "Calibri"
        r_pre.font.size = Pt(8.5)
        r_pre.font.color.rgb = MUTED
        r_pg = ftr.add_run()
        r_pg.font.name = "Calibri"
        r_pg.font.size = Pt(8.5)
        r_pg.font.color.rgb = MUTED
        _add_page_number_field(r_pg)
        r_mid = ftr.add_run(" / ")
        r_mid.font.name = "Calibri"
        r_mid.font.size = Pt(8.5)
        r_mid.font.color.rgb = MUTED
        r_tot = ftr.add_run()
        r_tot.font.name = "Calibri"
        r_tot.font.size = Pt(8.5)
        r_tot.font.color.rgb = MUTED
        _add_numpages_field(r_tot)

    # Normal style defaults
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.3)
    normal.font.color.rgb = SLATE

    _add_cover_page(doc)

    for idx, (fname, diag) in enumerate(CHAPTER_FILES):
        md_file = HANDBOOK_DIR / fname
        if not md_file.exists():
            raise FileNotFoundError(f"Missing handbook chapter: {md_file}")
        _render_markdown_file(doc, md_file, diag)
        if idx < len(CHAPTER_FILES) - 1:
            doc.add_page_break()

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    return OUT_DOCX


if __name__ == "__main__":
    out = build_handbook_docx()
    size_kb = out.stat().st_size / 1024.0
    print(f"Generated Word Handbook: {out} ({size_kb:.1f} KB)")
