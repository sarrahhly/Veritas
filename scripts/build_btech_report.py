"""
Build Sarah Ali's B.Tech CSE Major Project Report (.docx) for Veritas
strictly from `reports/template.docx` and verified workspace data.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = ROOT / "reports" / "template.docx"
OUT_DOCX = ROOT / "reports" / "Veritas_Major_Project_Report_Sarah_Ali_Dec_2026.docx"

ARTIFACT_DIR = Path(os.environ.get("VERITAS_ARTIFACT_DIR", ROOT / "reports" / "artifacts"))
SCRATCH_DIR = ARTIFACT_DIR / "scratch"
DIAGRAMS_DIR = SCRATCH_DIR / "diagrams"
SHOTS_DIR = SCRATCH_DIR / "screenshots_cropped"

TITLE_TEXT = "Veritas: Explainable Forensic-Accounting Screening for Indian Listed Companies"
STUDENT_NAME = "Sarah Ali"
ROLL_NO = "2023BTCSE014"
SUPERVISOR = "Dr. Shweta Singh"
SUPERVISOR_DESIG = "Assistant Professor"
COORDINATOR_NAME = "Dr. Dileep Kumar Singh"
SUBMISSION_DATE = "____________________"


# ---------------------------------------------------------------------------
# XML / Field Helpers
# ---------------------------------------------------------------------------

def set_run_font(run, font_name: str, size_pt: float = 12.0, bold: Optional[bool] = None, italic: Optional[bool] = None, color: Optional[RGBColor] = None):
    run.font.name = font_name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rFonts.set(qn(f"w:{attr}"), font_name)
    run.font.size = Pt(size_pt)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def set_run_tnr(run, size_pt: float = 12.0, bold: Optional[bool] = None, italic: Optional[bool] = None, color: Optional[RGBColor] = None):
    set_run_font(run, "Times New Roman", size_pt=size_pt, bold=bold, italic=italic, color=color)


def set_run_courier(run, size_pt: float = 10.0, bold: Optional[bool] = None, color: Optional[RGBColor] = None):
    set_run_font(run, "Courier New", size_pt=size_pt, bold=bold, color=color)


def format_para(p, align=None, line_spacing: float = 1.5, space_before: float = 0, space_after: float = 6, keep_with_next: bool = False):
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = line_spacing
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.keep_with_next = keep_with_next
    pf.widow_control = True


def add_field(p, instr: str, placeholder: str = "", size_pt: float = 12.0, bold: bool = False):
    """Insert a real Word field complex (begin / instrText / separate / placeholder / end)."""
    def _make_run(txt=None, fld_char=None, instr_txt=None):
        r = OxmlElement("w:r")
        rPr = OxmlElement("w:rPr")
        rFonts = OxmlElement("w:rFonts")
        for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
            rFonts.set(qn(f"w:{attr}"), "Times New Roman")
        rPr.append(rFonts)
        if bold:
            rPr.append(OxmlElement("w:b"))
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(size_pt * 2)))
        szCs = OxmlElement("w:szCs")
        szCs.set(qn("w:val"), str(int(size_pt * 2)))
        rPr.append(sz)
        rPr.append(szCs)
        r.append(rPr)
        if fld_char is not None:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), fld_char)
            r.append(fc)
        if instr_txt is not None:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = instr_txt
            r.append(it)
        if txt is not None:
            t = OxmlElement("w:t")
            t.set(qn("xml:space"), "preserve")
            t.text = txt
            r.append(t)
        p._element.append(r)

    _make_run(fld_char="begin")
    _make_run(instr_txt=f" {instr} ")
    _make_run(fld_char="separate")
    _make_run(txt=placeholder or "1")
    _make_run(fld_char="end")


def set_section_a4_margins(section):
    section.page_width = Inches(8.27)   # A4 width 210mm
    section.page_height = Inches(11.69) # A4 height 297mm
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    section.left_margin = Inches(1.5)


def set_section_page_numbering(section, fmt: str = "decimal", start: Optional[int] = None):
    sectPr = section._sectPr
    pgNumType = sectPr.find(qn("w:pgNumType"))
    if pgNumType is None:
        pgNumType = OxmlElement("w:pgNumType")
        sectPr.append(pgNumType)
    pgNumType.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNumType.set(qn("w:start"), str(start))
    elif qn("w:start") in pgNumType.attrib:
        del pgNumType.attrib[qn("w:start")]


def clear_footer(footer):
    footer.is_linked_to_previous = False
    for p in list(footer.paragraphs):
        p._element.getparent().remove(p._element)


def add_page_x_of_n_footer(section):
    footer = section.footer
    footer.is_linked_to_previous = False
    for p in list(footer.paragraphs):
        p._element.getparent().remove(p._element)
    p = footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)

    r1 = p.add_run("Page ")
    set_run_tnr(r1, 12.0)
    add_field(p, "PAGE", "1", size_pt=12.0)
    r2 = p.add_run(" of ")
    set_run_tnr(r2, 12.0)
    add_field(p, "NUMPAGES", "1", size_pt=12.0)


def _get_or_add_para_style(doc: Document, name: str):
    if name in doc.styles:
        return doc.styles[name]
    st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    if name == "Heading 3":
        st._element.set(qn("w:styleId"), "Heading3")
        if qn("w:customStyle") in st._element.attrib:
            del st._element.attrib[qn("w:customStyle")]
        nm = st._element.find(qn("w:name"))
        if nm is not None:
            nm.set(qn("w:val"), "heading 3")
        if st._element.find(qn("w:qFormat")) is None:
            st._element.append(OxmlElement("w:qFormat"))
    st.base_style = doc.styles["Normal"]
    return st


def _set_style_outline_lvl(style, level: int):
    pPr = style.element.get_or_add_pPr()
    ol = pPr.find(qn("w:outlineLvl"))
    if ol is None:
        ol = OxmlElement("w:outlineLvl")
        pPr.append(ol)
    ol.set(qn("w:val"), str(level))


def configure_styles(doc: Document):
    # Ensure updateFields on open and enable automatic hyphenation to avoid stretched justified lines
    settings_el = doc.settings.element
    if settings_el.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings_el.append(uf)
    if settings_el.find(qn("w:autoHyphenation")) is None:
        hyp = OxmlElement("w:autoHyphenation")
        hyp.set(qn("w:val"), "true")
        settings_el.append(hyp)

    # Normal style: 12 pt TNR, 1.5 line spacing, widow/orphan control
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rFonts.set(qn(f"w:{attr}"), "Times New Roman")
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.widow_control = True

    # Heading 1: 16 pt bold centered TNR, 1.5 spacing
    h1 = _get_or_add_para_style(doc, "Heading 1")
    h1.font.name = "Times New Roman"
    h1.font.size = Pt(16)
    h1.font.bold = True
    h1.font.color.rgb = RGBColor(0, 0, 0)
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1.paragraph_format.line_spacing = 1.5
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(10)
    h1.paragraph_format.keep_with_next = True
    h1.paragraph_format.widow_control = True
    _set_style_outline_lvl(h1, 0)

    # Heading 2: 14 pt bold left TNR, 1.5 spacing
    h2 = _get_or_add_para_style(doc, "Heading 2")
    h2.font.name = "Times New Roman"
    h2.font.size = Pt(14)
    h2.font.bold = True
    h2.font.color.rgb = RGBColor(0, 0, 0)
    h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h2.paragraph_format.line_spacing = 1.5
    h2.paragraph_format.space_before = Pt(10)
    h2.paragraph_format.space_after = Pt(6)
    h2.paragraph_format.keep_with_next = True
    h2.paragraph_format.widow_control = True
    _set_style_outline_lvl(h2, 1)

    # Heading 3: 12 pt bold left TNR, 1.5 spacing
    h3 = _get_or_add_para_style(doc, "Heading 3")
    h3.font.name = "Times New Roman"
    h3.font.size = Pt(12)
    h3.font.bold = True
    h3.font.color.rgb = RGBColor(0, 0, 0)
    h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    h3.paragraph_format.line_spacing = 1.5
    h3.paragraph_format.space_before = Pt(8)
    h3.paragraph_format.space_after = Pt(4)
    h3.paragraph_format.keep_with_next = True
    h3.paragraph_format.widow_control = True
    _set_style_outline_lvl(h3, 2)

    cap = _get_or_add_para_style(doc, "Caption")
    cap.font.name = "Times New Roman"
    cap.font.size = Pt(12)
    cap.font.bold = True
    cap.font.color.rgb = RGBColor(0, 0, 0)
    cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.line_spacing = 1.5
    cap.paragraph_format.widow_control = True

    # Ensure TOC / LOT / LOF styles use TNR 12 pt 1.5 spacing, right-aligned dot leaders, and hanging indents
    # TOC 1 (major chapters) MUST be bold; TOC 2/3 (sub-headings) and Table of Figures MUST be normal weight
    toc_indents = {
        "TOC 1": (Inches(0.0), Inches(0.0), True),
        "TOC 2": (Inches(0.35), Inches(-0.15), False),
        "TOC 3": (Inches(0.60), Inches(-0.15), False),
        "Table of Figures": (Inches(0.95), Inches(-0.95), False),
    }
    for st_name in ("TOC 1", "TOC 2", "TOC 3", "TOC Heading", "Table of Figures"):
        st = _get_or_add_para_style(doc, st_name)
        st.font.name = "Times New Roman"
        st.font.size = Pt(12)
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.paragraph_format.line_spacing = 1.5
        if st_name in toc_indents:
            li, fli, is_b = toc_indents[st_name]
            st.font.bold = is_b
            st.paragraph_format.left_indent = li
            st.paragraph_format.first_line_indent = fli
            st.paragraph_format.right_indent = Inches(0.45)
            st.paragraph_format.tab_stops.clear_all()
            st.paragraph_format.tab_stops.add_tab_stop(
                Inches(5.77), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
            )


def replace_txbx_strings(paragraph_el):
    for txbx in paragraph_el.xpath(".//*[local-name()='txbxContent']"):
        all_txt = "".join(t.text or "" for t in txbx.xpath(".//*[local-name()='t']"))
        if "Project Guide" in all_txt:
            repls = [
                ("Mr./Mrs./Miss. Abc Def", SUPERVISOR),
                ("<Designation>", SUPERVISOR_DESIG),
            ]
        elif "Project Coordinator" in all_txt:
            repls = [
                ("Mr./Mrs./Miss. Abc Def", COORDINATOR_NAME),
                ("Abc Def", COORDINATOR_NAME),
                ("Mr./Mrs./Miss. ", ""),
            ]
        else:
            repls = []
        for t_el in txbx.xpath(".//*[local-name()='t']"):
            if t_el.text:
                txt = t_el.text
                for old, new in repls:
                    if old in txt:
                        txt = txt.replace(old, new)
                t_el.text = txt


def _set_cell_width_dxa(cell, width_in: float):
    cell.width = Inches(width_in)
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = tcPr.find(qn("w:tcW"))
    if tcW is None:
        tcW = OxmlElement("w:tcW")
        tcPr.append(tcW)
    tcW.set(qn("w:w"), str(int(width_in * 1440)))
    tcW.set(qn("w:type"), "dxa")


def _set_table_width_dxa(tblPr, total_width_in: float):
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), str(int(total_width_in * 1440)))
    tblW.set(qn("w:type"), "dxa")


_NUMERIC_CELL_RE = re.compile(r"^[+\-\u2212]?\d+(\.\d+)?(\s*\*|\s*yrs|%)?$")


def _is_numeric_cell(val: object) -> bool:
    s = str(val).strip()
    return bool(_NUMERIC_CELL_RE.match(s)) or s in {"null", "N/A", "—", "-", "None"}

class ReportBuilder:
    def __init__(self, doc: Document):
        self.doc = doc
        self.seq_counters = {"Table": 0, "Figure": 0}
        self.current_chapter = 0

    def reset_chapter_captions(self, chapter_num: int):
        self.current_chapter = chapter_num
        self.seq_counters["Table"] = 0
        self.seq_counters["Figure"] = 0

    def add_body(self, text: str, align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold: bool = False, italic: bool = False, space_after: float = 6):
        p = self.doc.add_paragraph(style="Normal")
        format_para(p, align=align, line_spacing=1.5, space_after=space_after)
        r = p.add_run(text)
        set_run_tnr(r, 12.0, bold=bold, italic=italic)
        return p

    def add_bullet(self, lead_bold: str, rest: str):
        p = self.doc.add_paragraph(style="Normal")
        format_para(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.5, space_after=4)
        p.paragraph_format.left_indent = Inches(0.25)
        r0 = p.add_run("• ")
        set_run_tnr(r0, 12.0, bold=True)
        if lead_bold:
            r1 = p.add_run(lead_bold)
            set_run_tnr(r1, 12.0, bold=True)
        r2 = p.add_run(rest)
        set_run_tnr(r2, 12.0)
        return p

    def add_code_block(self, code_lines: Sequence[str]):
        # Keep every code listing on a single page via cantSplit + compact line spacing
        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        cell = tbl.cell(0, 0)
        cell.width = Inches(5.77)
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8F9FA"/>'))
        tcPr.append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="94A3B8"/>'
            '<w:left w:val="single" w:sz="12" w:space="0" w:color="334155"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="94A3B8"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="94A3B8"/>'
            '</w:tcBorders>'
        ))
        p = cell.paragraphs[0]
        format_para(p, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.15, space_after=2)
        p.paragraph_format.keep_together = True
        for idx, line in enumerate(code_lines):
            r = p.add_run(line + ("\n" if idx < len(code_lines) - 1 else ""))
            set_run_courier(r, 10.0)
        sp = self.doc.add_paragraph(style="Normal")
        format_para(sp, line_spacing=1.5, space_after=4)

    def add_chapter_heading(self, chapter_num: int, title: str, page_break: bool = True):
        if page_break:
            self.doc.add_page_break()
        self.reset_chapter_captions(chapter_num)
        p = self.doc.add_paragraph(style="Heading 1")
        format_para(p, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.5, space_before=0, space_after=10, keep_with_next=True)
        r = p.add_run(f"CHAPTER {chapter_num}: {title}")
        set_run_tnr(r, 16.0, bold=True)
        return p

    def add_front_heading(self, title: str, page_break: bool = True):
        if page_break:
            self.doc.add_page_break()
        p = self.doc.add_paragraph(style="Normal")
        format_para(p, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.5, space_before=0, space_after=10, keep_with_next=True)
        r = p.add_run(title)
        set_run_tnr(r, 16.0, bold=True)
        return p

    def add_h2(self, title: str):
        p = self.doc.add_paragraph(style="Heading 2")
        format_para(p, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_before=10, space_after=6, keep_with_next=True)
        r = p.add_run(title)
        set_run_tnr(r, 14.0, bold=True)
        return p

    def add_h3(self, title: str):
        p = self.doc.add_paragraph(style="Heading 3")
        format_para(p, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_before=8, space_after=4, keep_with_next=True)
        r = p.add_run(title)
        set_run_tnr(r, 12.0, bold=True)
        return p

    def add_caption(self, kind: str, title: str, align=WD_ALIGN_PARAGRAPH.CENTER):
        """
        Add a real Word Caption paragraph with chapter number + live SEQ field
        so TOC \\c "Table" and TOC \\c "Figure" populate dynamically!
        """
        self.seq_counters[kind] += 1
        num = self.seq_counters[kind]
        style_name = "Caption" if "Caption" in self.doc.styles else "Normal"
        p = self.doc.add_paragraph(style=style_name)
        format_para(p, align=align, line_spacing=1.5, space_before=4, space_after=6, keep_with_next=(kind == "Table"))
        r1 = p.add_run(f"{kind} {self.current_chapter}.")
        set_run_tnr(r1, 12.0, bold=True)
        instr = f"SEQ {kind} \\r 1 \\* ARABIC" if num == 1 else f"SEQ {kind} \\* ARABIC"
        add_field(p, instr, str(num), size_pt=12.0, bold=True)
        r2 = p.add_run(f": {title}")
        set_run_tnr(r2, 12.0, bold=True)
        return f"{kind} {self.current_chapter}.{num}"

    def add_figure(self, img_path: Path, title: str, width_inches: float = 5.77, max_height_in: float = 8.0) -> str:
        from PIL import Image as _PILImage
        with _PILImage.open(img_path) as _im:
            w_px, h_px = _im.size
        aspect = h_px / max(1, w_px)
        eff_w = min(width_inches, max_height_in / max(0.01, aspect))
        p_img = self.doc.add_paragraph(style="Normal")
        format_para(p_img, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.5, space_before=6, space_after=2, keep_with_next=True)
        run = p_img.add_run()
        run.add_picture(str(img_path), width=Inches(eff_w))
        return self.add_caption("Figure", title, align=WD_ALIGN_PARAGRAPH.CENTER)

    def add_table(self, title: str, headers: Sequence[str], rows: Sequence[Sequence[str]], col_widths_in: Optional[Sequence[float]] = None, font_size: float = 11.0) -> str:
        ref = self.add_caption("Table", title, align=WD_ALIGN_PARAGRAPH.CENTER)
        tbl = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False

        tblPr = tbl._tbl.tblPr
        if col_widths_in:
            _set_table_width_dxa(tblPr, sum(col_widths_in))
        tblLayout = OxmlElement("w:tblLayout")
        tblLayout.set(qn("w:type"), "fixed")
        tblPr.append(tblLayout)

        # Borders
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="6" w:space="0" w:color="1E293B"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="94A3B8"/>'
            '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="1E293B"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="94A3B8"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            '</w:tblBorders>'
        )
        tblPr.append(borders)

        # Header row repeat across pages
        trPr = tbl.rows[0]._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:tblHeader"))

        numeric_cols = [
            bool(rows) and all(_is_numeric_cell(r[ci]) for r in rows)
            for ci in range(len(headers))
        ]

        for ci, h in enumerate(headers):
            cell = tbl.cell(0, ci)
            if col_widths_in:
                _set_cell_width_dxa(cell, col_widths_in[ci])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="E2E8F0"/>'))
            p = cell.paragraphs[0]
            h_align = WD_ALIGN_PARAGRAPH.CENTER if numeric_cols[ci] else WD_ALIGN_PARAGRAPH.LEFT
            format_para(p, align=h_align, line_spacing=1.5, space_after=1)
            r = p.add_run(str(h))
            set_run_tnr(r, font_size, bold=True)

        for ri, row in enumerate(rows):
            # Prevent row split across pages
            r_trPr = tbl.rows[ri + 1]._tr.get_or_add_trPr()
            r_trPr.append(OxmlElement("w:cantSplit"))
            for ci, val in enumerate(row):
                cell = tbl.cell(ri + 1, ci)
                if col_widths_in:
                    _set_cell_width_dxa(cell, col_widths_in[ci])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if ri % 2 == 1:
                    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>'))
                p = cell.paragraphs[0]
                c_align = WD_ALIGN_PARAGRAPH.CENTER if _is_numeric_cell(val) else WD_ALIGN_PARAGRAPH.LEFT
                format_para(p, align=c_align, line_spacing=1.5, space_after=1)
                r = p.add_run(str(val))
                set_run_tnr(r, font_size)

        sp = self.doc.add_paragraph(style="Normal")
        format_para(sp, line_spacing=1.5, space_after=4)
        return ref


# ---------------------------------------------------------------------------
# Main Build Routine
# ---------------------------------------------------------------------------

def load_real_data():
    conn = sqlite3.connect(ROOT / "veritas.db")
    cur = conn.cursor()
    cur.execute("SELECT id, name, sector, bse_code, nse_symbol, consolidated_or_standalone FROM companies ORDER BY id")
    companies = cur.fetchall()
    cur.execute("""
        SELECT c.name, cy.fiscal_year, cy.statement_fields_complete, cy.data_quality, cy.flags,
               sr.model_name, sr.score, sr.zone, sr.status, sr.data_quality
        FROM companies c
        JOIN company_years cy ON cy.company_id = c.id
        LEFT JOIN score_results sr ON sr.company_year_id = cy.id
        ORDER BY c.name, cy.fiscal_year, sr.model_name
    """)
    joined = cur.fetchall()
    conn.close()

    with open(ROOT / "backtest_summary.json", "r", encoding="utf-8") as f:
        backtest = json.load(f)
    old_snap = SCRATCH_DIR / "old_db_beneish_snapshot.json"
    if old_snap.exists():
        with open(old_snap, "r", encoding="utf-8") as f:
            old_beneish_db = json.load(f)
    else:
        old_beneish_db = []
    with open(ROOT / "results.json", "r", encoding="utf-8") as f:
        new_results = json.load(f)
    with open(ARTIFACT_DIR / "axe_report.json", "r", encoding="utf-8") as f:
        axe_report = json.load(f)
    with open(ARTIFACT_DIR / "nav_stress_report.json", "r", encoding="utf-8") as f:
        stress_report = json.load(f)
    return companies, joined, backtest, old_beneish_db, new_results, axe_report, stress_report


def _make_borderless_table(doc: Document, rows: int, cols: int, col_widths_in: Sequence[float]):
    tbl = doc.add_table(rows=rows, cols=cols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    _set_table_width_dxa(tblPr, sum(col_widths_in))
    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    ))
    return tbl


def _fill_sig_cell(cell, width_in: float, lines: Sequence, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing: float = 1.35, space_before: float = 6, space_after: float = 4):
    _set_cell_width_dxa(cell, width_in)
    p = cell.paragraphs[0]
    format_para(p, align=align, line_spacing=line_spacing, space_before=space_before, space_after=space_after)
    for idx, line in enumerate(lines):
        suffix = "\n" if idx < len(lines) - 1 else ""
        # Support either (text, is_bold) or tuple of ((seg, is_bold), ...)
        if isinstance(line, tuple) and len(line) == 2 and isinstance(line[0], str):
            text, is_bold = line
            set_run_tnr(p.add_run(f"{text}{suffix}"), 12.0, bold=is_bold)
        else:
            for si, (seg_txt, seg_bold) in enumerate(line):
                tail = suffix if si == len(line) - 1 else ""
                set_run_tnr(p.add_run(f"{seg_txt}{tail}"), 12.0, bold=seg_bold)


def prepare_template() -> Document:
    doc = Document(TEMPLATE_PATH)
    configure_styles(doc)

    # 1. Remove sample Table 0 (placeholder TOC from template instructions)
    for tbl in list(doc.tables):
        tbl._element.getparent().remove(tbl._element)

    # 2. Remove instructional preamble P000..P047 and everything from P137 ('Table of Contents') to end!
    # Also replace loose Name/Roll/Signature/Date blocks on Ack/Cert/Decl with borderless aligned tables.
    paras = list(doc.paragraphs)
    keep_start = 48
    keep_end = 136
    trim_blanks = {
        50, 57, 58, 62, 63, 67, 69, 71, 73, 76, 77,
        90,  # replaced by Ack student signature table anchored at P089
        102, 103, 104, 108, 109, 111,  # P102 replaced by Cert student signature table anchored at P101
        118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136,
    }

    ack_sig_anchor = None
    cert_sig_anchor = None
    cert_date_para = None
    ack_para = None
    decl_para = None
    decl_body_last_para = None

    for idx, p in enumerate(paras):
        if idx < keep_start or idx > keep_end or idx in trim_blanks:
            p._element.getparent().remove(p._element)
            continue
        # Remove floating DrawingML textbox paragraphs (P107 Guide & P110 Coordinator/Head)
        if idx in (107, 110):
            p._element.getparent().remove(p._element)
            continue
        p.style = doc.styles["Normal"]
        if idx == 89:
            ack_sig_anchor = p
        elif idx == 101:
            cert_sig_anchor = p
        elif idx == 106:
            cert_date_para = p
        elif idx == 116:
            decl_body_last_para = p

    # 3. Clean up & replace placeholders on Cover, Ack, Cert, Decl
    # Crucially reset any template paragraph indents (e.g. P078 ACKNOWLEDGMENT had left_indent = 2.32"!)
    for p in list(doc.paragraphs):
        p.paragraph_format.left_indent = Inches(0)
        p.paragraph_format.first_line_indent = Inches(0)
        p.paragraph_format.right_indent = Inches(0)
        txt = p.text
        if not txt.strip():
            format_para(p, align=p.alignment, line_spacing=1.5, space_after=0)
            for r in p.runs:
                set_run_tnr(r, 12.0)
            continue

        new_txt = txt
        is_bold = any(r.bold for r in p.runs)
        sz = 12.0
        handled_rich = False
        if "TITLE OF YOUR PROJECT" in txt:
            new_txt = "VERITAS: EXPLAINABLE FORENSIC-\nACCOUNTING SCREENING FOR\nINDIAN LISTED COMPANIES"
            sz = 16.0
            is_bold = True
        elif "( specialization in" in txt:
            new_txt = "(specialization in Computer Science & Engineering)"
        elif "Abc Def (Roll Number)" in txt:
            new_txt = f"{STUDENT_NAME} ({ROLL_NO})"
        elif "Ghi Jkl (Roll Number)" in txt:
            p._element.getparent().remove(p._element)
            continue
        elif "Name of Supervisor" in txt:
            new_txt = SUPERVISOR
        elif "Designation of Supervisor" in txt:
            new_txt = f"{SUPERVISOR_DESIG}, JSEN"
        elif txt.strip() == "ACKNOWLEDGMENT":
            ack_para = p
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            sz = 16.0
            is_bold = True
        elif txt.strip() == "CERTIFICATE":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            sz = 16.0
            is_bold = True
        elif "DECLARATION" in txt and len(txt.strip()) < 130:
            decl_para = p
            new_txt = "DECLARATION"
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            sz = 16.0
            is_bold = True
        elif "I/We hereby certify that the work which is being presented" in txt:
            handled_rich = True
            for r in list(p.runs):
                r._element.getparent().remove(r._element)
            for seg, b_flag in [
                ("I hereby certify that the work which is being presented in the B.Tech. Major Project Report entitled ", False),
                (f'“{TITLE_TEXT}”', True),
                (", in partial fulfilment of the requirements for the award of the ", False),
                ("Bachelor of Technology (CSE)", True),
                (" is an authentic record of my own work carried out during the session ", False),
                ("Jul-Dec, 2026 (7th semester)", True),
                (" under the guidance of ", False),
                (f"{SUPERVISOR} (Project Guide/Project Supervisor), {SUPERVISOR_DESIG}, JSEN.", True),
            ]:
                set_run_tnr(p.add_run(seg), 12.0, bold=b_flag)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif "I hereby declare that the Major Project Report" in txt:
            handled_rich = True
            for r in list(p.runs):
                r._element.getparent().remove(r._element)
            for seg, b_flag in [
                ("I hereby declare that the Major Project Report entitled ", False),
                (f'“{TITLE_TEXT}”', True),
                (" submitted in partial fulfillment of the requirements for the award of the degree of ", False),
                ("Bachelor of Technology (CSE) to Jagran Lakecity University, Bhopal", True),
                (", is the result of my own work carried out under the guidance of ", False),
                (f"{SUPERVISOR} (Project Guide/Project Supervisor), {SUPERVISOR_DESIG}, JSEN.", True),
            ]:
                set_run_tnr(p.add_run(seg), 12.0, bold=b_flag)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif ("It is indeed a great pleasure" in txt or "I/We" in txt or "my/our" in txt or
              "me/us" in txt or "am/are" in txt or "us/me" in txt or "student(s)" in txt or
              "I further declare" in txt):
            is_bold = False
            new_txt = (txt
                .replace("I/We", "I")
                .replace("my/our", "my")
                .replace("me/us", "me")
                .replace("am/are", "am")
                .replace("us/me", "me")
                .replace("student(s)", "student")
                .replace("Dr./Mr./Mrs./Miss Abc", SUPERVISOR)
                .replace("“Title of your Project”", f'"{TITLE_TEXT}"')
                .replace("(CSE/CSE-AIML)", "(CSE)")
                .replace("Mr. Abc (Project guide/Project Supervisor) Def, Assistant Professor, JSEN.",
                         f"{SUPERVISOR} (Project Supervisor), {SUPERVISOR_DESIG}, JSEN.")
            ).strip()

        # Strip trailing page break on last decl para so our Section break cleanly separates Declaration -> Abstract
        for br in p._element.xpath(".//w:br[@w:type='page']"):
            br.getparent().remove(br)

        if not handled_rich:
            if new_txt != txt or sz != 12.0 or ("I hereby certify" in new_txt):
                for r in list(p.runs):
                    r._element.getparent().remove(r._element)
                nr = p.add_run(new_txt)
                set_run_tnr(nr, sz, bold=is_bold)
            else:
                for r in p.runs:
                    set_run_tnr(r, 12.0)

        format_para(p, align=p.alignment, line_spacing=1.5)

    # Acknowledgment: borderless aligned 2-col table with bold labels (matching reference p.2)
    if ack_sig_anchor is not None:
        ack_tbl = _make_borderless_table(doc, 1, 2, [3.1, 2.67])
        _fill_sig_cell(
            ack_tbl.cell(0, 0), 3.1,
            [(("Name: ", True), (STUDENT_NAME, False)), (("Roll No: ", True), (ROLL_NO, False))],
            align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_before=18,
        )
        _fill_sig_cell(
            ack_tbl.cell(0, 1), 2.67,
            [(("Signature: ", True), (SUBMISSION_DATE, False))],
            align=WD_ALIGN_PARAGRAPH.RIGHT, line_spacing=1.5, space_before=18,
        )
        ack_sig_anchor._element.addnext(ack_tbl._tbl)
        ack_sig_anchor._element.getparent().remove(ack_sig_anchor._element)

    # Certificate: borderless aligned 2-col table with bold labels (matching reference p.3)
    if cert_sig_anchor is not None:
        cs_tbl = _make_borderless_table(doc, 1, 2, [3.1, 2.67])
        _fill_sig_cell(
            cs_tbl.cell(0, 0), 3.1,
            [(("Name: ", True), (STUDENT_NAME, False)), (("Roll No: ", True), (ROLL_NO, False))],
            align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_before=8,
        )
        _fill_sig_cell(
            cs_tbl.cell(0, 1), 2.67,
            [(("Signature: ", True), (SUBMISSION_DATE, False))],
            align=WD_ALIGN_PARAGRAPH.RIGHT, line_spacing=1.5, space_before=8,
        )
        cert_sig_anchor._element.addnext(cs_tbl._tbl)
        cert_sig_anchor._element.getparent().remove(cert_sig_anchor._element)

    # Bold "Date:" label on cert_date_para
    if cert_date_para is not None:
        for r in list(cert_date_para.runs):
            r._element.getparent().remove(r._element)
        set_run_tnr(cert_date_para.add_run("Date: "), 12.0, bold=True)
        set_run_tnr(cert_date_para.add_run(SUBMISSION_DATE), 12.0, bold=False)

    # Certificate signatures: two clean, separate aligned blocks (Dr. Shweta Singh left, Dr. Dileep Kumar Singh ONCE right)
    if cert_date_para is not None:
        sig_tbl = _make_borderless_table(doc, 1, 2, [2.885, 2.885])
        _fill_sig_cell(
            sig_tbl.cell(0, 0), 2.885,
            [
                ("____________________", False),
                (SUPERVISOR, True),
                (f"Project Guide, {SUPERVISOR_DESIG}, JSEN", False),
                ("Jagran Lakecity University, Bhopal", False),
            ],
            align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.35, space_before=28, space_after=0,
        )
        _fill_sig_cell(
            sig_tbl.cell(0, 1), 2.885,
            [
                ("____________________", False),
                (COORDINATOR_NAME, True),
                ("Head & Project Coordinator (B.Tech), JSEN", False),
                ("Jagran Lakecity University, Bhopal", False),
            ],
            align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.35, space_before=28, space_after=0,
        )
        cert_date_para._element.addnext(sig_tbl._tbl)

    # Declaration bottom block matching reference p.4 cleanly
    if decl_body_last_para is not None:
        decl_tbl = _make_borderless_table(doc, 3, 1, [5.77])
        _fill_sig_cell(
            decl_tbl.cell(0, 0), 5.77,
            [("Place: Bhopal", False), (f"Date: {SUBMISSION_DATE}", False)],
            align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_before=16, space_after=12,
        )
        _fill_sig_cell(
            decl_tbl.cell(1, 0), 5.77,
            [
                ("____________________", False),
                ("Signature of the Student", False),
                (STUDENT_NAME, True),
                (f"Roll No.: {ROLL_NO}", False),
            ],
            align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.35, space_before=8, space_after=14,
        )
        _fill_sig_cell(
            decl_tbl.cell(2, 0), 5.77,
            [
                ("Certified By:", False),
                ("____________________", False),
                (f"{SUPERVISOR} (Project Guide/Project Supervisor), {SUPERVISOR_DESIG}, JSEN.", True),
            ],
            align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.35, space_before=8, space_after=4,
        )
        decl_body_last_para._element.addnext(decl_tbl._tbl)

    # Set clean page_break_before on ACKNOWLEDGMENT and DECLARATION (CERTIFICATE already has break from P093)
    if ack_para is not None:
        ack_para.paragraph_format.page_break_before = True
    if decl_para is not None:
        decl_para.paragraph_format.page_break_before = True

    # Configure initial section(s) as unnumbered Cover+FrontCerts with A4 margins
    for sec in doc.sections:
        set_section_a4_margins(sec)
        sec.different_first_page_header_footer = False
        clear_footer(sec.footer)
        clear_footer(sec.header)

    return doc


def main():
    companies, joined, backtest, old_beneish_db, new_results, axe_report, stress_report = load_real_data()
    total_companies = len(companies)
    ledger_keys = {(row[0], row[1]) for row in joined}
    total_years = len(ledger_keys)
    total_scores = sum(1 for row in joined if row[5] is not None)
    doc = prepare_template()

    # ── Section Break: Unnumbered Front Certificates -> Roman-numeral Front Matter ──
    sec_roman = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_a4_margins(sec_roman)
    set_section_page_numbering(sec_roman, fmt="lowerRoman", start=1)
    add_page_x_of_n_footer(sec_roman)

    rb = ReportBuilder(doc)

    # ── ABSTRACT (1 page, <= 150 words, with keywords) ──
    rb.add_front_heading("ABSTRACT", page_break=False)
    abstract_text = (
        "Traditional financial analysis tools either compute isolated ratios manually or aggregate opaque signals "
        "into unverified composite risk ratings. I present Veritas, an explainable forensic-accounting screening "
        "platform for Indian listed companies built on the premise \"signals, never verdicts.\" Veritas implements "
        "two peer-reviewed academic models independently—the Altman Z-Score (1968) and the Beneish M-Score (1999, "
        "with a documented cash-flow variant for TATA)—in a deterministic Python engine backed by FastAPI, "
        "SQLAlchemy, and a React/Three.js interface. Strict sector-applicability and non-imputation gates withhold "
        "invalid scores for banks/NBFCs and incomplete statements, reporting a four-state data-quality taxonomy, "
        "same-year sector risk percentiles, ratio driver breakdowns, and ReportLab PDF dossiers. Across a "
        "retrospective six-company Indian backtest (Elevated cutoff), Beneish flagged 3 of 5 cases (0 control "
        "false positives) and Altman flagged 4 of 5 cases (1 false positive, 1 false negative on Satyam)."
    )
    abs_wc = len(abstract_text.split())
    assert abs_wc <= 150, f"Abstract word count {abs_wc} exceeds 150!"
    print(f"Abstract word count verified: {abs_wc} words (<= 150 limit)")
    rb.add_body(abstract_text)
    p_kw = doc.add_paragraph(style="Normal")
    format_para(p_kw, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=6)
    r_kw1 = p_kw.add_run("Keywords: ")
    set_run_tnr(r_kw1, 12.0, bold=True)
    r_kw2 = p_kw.add_run("Forensic Accounting, Altman Z-Score, Beneish M-Score, Explainable Screening, Non-Imputation, Indian Corporate Distress.")
    set_run_tnr(r_kw2, 12.0)

    # ── TABLE OF CONTENTS (Live Word Field, matching reference Index format) ──
    rb.add_front_heading("TABLE OF CONTENTS", page_break=True)
    p_toc_hdr = doc.add_paragraph(style="Normal")
    format_para(p_toc_hdr, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=6, keep_with_next=True)
    p_toc_hdr.paragraph_format.tab_stops.add_tab_stop(Inches(5.77), WD_TAB_ALIGNMENT.RIGHT)
    set_run_tnr(p_toc_hdr.add_run("Title\tPage No."), 12.0, bold=True)
    for fm_title in (
        "Acknowledgment",
        "Certificate",
        "Declaration",
        "Abstract",
        "Table of Contents",
        "List of Tables",
        "List of Figures",
        "List of Abbreviations",
    ):
        p_fm = doc.add_paragraph(style="Normal")
        format_para(p_fm, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=2)
        set_run_tnr(p_fm.add_run(fm_title), 12.0, bold=False)
    p_toc = doc.add_paragraph(style="Normal")
    format_para(p_toc, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=6)
    add_field(p_toc, 'TOC \\o "1-3" \\h \\z \\u', "Table of Contents will update in Word.", size_pt=12.0)

    # ── LIST OF TABLES (Live Word Field from Table Captions) ──
    rb.add_front_heading("LIST OF TABLES", page_break=True)
    p_lot_hdr = doc.add_paragraph(style="Normal")
    format_para(p_lot_hdr, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=6, keep_with_next=True)
    p_lot_hdr.paragraph_format.tab_stops.add_tab_stop(Inches(0.95), WD_TAB_ALIGNMENT.LEFT)
    p_lot_hdr.paragraph_format.tab_stops.add_tab_stop(Inches(5.77), WD_TAB_ALIGNMENT.RIGHT)
    set_run_tnr(p_lot_hdr.add_run("Table\tTitle\tPage No."), 12.0, bold=True)
    p_lot = doc.add_paragraph(style="Normal")
    format_para(p_lot, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=6)
    add_field(p_lot, 'TOC \\h \\z \\c "Table"', "List of Tables will update in Word.", size_pt=12.0)

    # ── LIST OF FIGURES (Live Word Field from Figure Captions) ──
    rb.add_front_heading("LIST OF FIGURES", page_break=True)
    p_lof_hdr = doc.add_paragraph(style="Normal")
    format_para(p_lof_hdr, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=6, keep_with_next=True)
    p_lof_hdr.paragraph_format.tab_stops.add_tab_stop(Inches(0.95), WD_TAB_ALIGNMENT.LEFT)
    p_lof_hdr.paragraph_format.tab_stops.add_tab_stop(Inches(5.77), WD_TAB_ALIGNMENT.RIGHT)
    set_run_tnr(p_lof_hdr.add_run("Figure\tTitle\tPage No."), 12.0, bold=True)
    p_lof = doc.add_paragraph(style="Normal")
    format_para(p_lof, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=6)
    add_field(p_lof, 'TOC \\h \\z \\c "Figure"', "List of Figures will update in Word.", size_pt=12.0)

    # ── LIST OF ABBREVIATIONS ──
    rb.add_front_heading("LIST OF ABBREVIATIONS", page_break=True)
    abbrevs = [
        ("API", "Application Programming Interface"),
        ("AQI", "Asset Quality Index (Beneish M-Score variable)"),
        ("ASE", "BSE / NSE Listed Indian Equity Exchanges"),
        ("BSE", "Bombay Stock Exchange"),
        ("CFO", "Cash Flow from Operating Activities"),
        ("COGS", "Cost of Goods Sold"),
        ("CSV", "Comma-Separated Values"),
        ("DEPI", "Depreciation Index (Beneish M-Score variable)"),
        ("DFD", "Data Flow Diagram"),
        ("DGCA", "Directorate General of Civil Aviation"),
        ("DSRI", "Days Sales in Receivables Index (Beneish M-Score variable)"),
        ("EBIT", "Earnings Before Interest and Taxes"),
        ("ERD", "Entity-Relationship Diagram"),
        ("FN / FP", "False Negative / False Positive"),
        ("FR / NFR", "Functional Requirement / Non-Functional Requirement"),
        ("FY", "Fiscal Year (period_end calendar year)"),
        ("GMI", "Gross Margin Index (Beneish M-Score variable)"),
        ("IBC", "Insolvency and Bankruptcy Code, 2016"),
        ("JSON", "JavaScript Object Notation"),
        ("LVGI", "Leverage Index (Beneish M-Score variable)"),
        ("NBFC", "Non-Banking Financial Company"),
        ("NCLT", "National Company Law Tribunal"),
        ("NSE", "National Stock Exchange of India"),
        ("ORM", "Object-Relational Mapping (SQLAlchemy)"),
        ("PBT", "Profit Before Tax"),
        ("PDF", "Portable Document Format"),
        ("PP&E", "Property, Plant and Equipment (net_block)"),
        ("R3F", "React Three Fiber (WebGL 3D Renderer for React)"),
        ("REST", "Representational State Transfer"),
        ("SEBI", "Securities and Exchange Board of India"),
        ("SG&A", "Selling, General and Administrative Expenses"),
        ("SGAI", "SG&A Expense Index (Beneish M-Score variable)"),
        ("SGI", "Sales Growth Index (Beneish M-Score variable)"),
        ("SQL", "Structured Query Language"),
        ("SRS", "Software Requirements Specification"),
        ("TATA", "Total Accruals to Total Assets (Beneish M-Score variable)"),
        ("TN / TP", "True Negative / True Positive"),
        ("UI / UX", "User Interface / User Experience"),
        ("WAL", "Write-Ahead Logging (SQLite concurrency mode)"),
        ("WCAG", "Web Content Accessibility Guidelines (2.0 Level AA)"),
    ]
    tbl_ab = _make_borderless_table(doc, len(abbrevs), 2, [1.40, 4.37])
    for ri, (k, v) in enumerate(abbrevs):
        tbl_ab.rows[ri]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        c0, c1 = tbl_ab.cell(ri, 0), tbl_ab.cell(ri, 1)
        _set_cell_width_dxa(c0, 1.40)
        _set_cell_width_dxa(c1, 4.37)
        p0, p1 = c0.paragraphs[0], c1.paragraphs[0]
        format_para(p0, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=1)
        format_para(p1, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=1)
        set_run_tnr(p0.add_run(k), 12.0, bold=True)
        set_run_tnr(p1.add_run(v), 12.0)

    # ── Section Break: Roman Front Matter -> Arabic Body Chapters (restarting at Page 1) ──
    sec_body = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_a4_margins(sec_body)
    # Configure Section 2 (Body Chapters) explicit decimal numbering
    set_section_page_numbering(sec_body, fmt="decimal", start=1)
    add_page_x_of_n_footer(sec_body)

    # =========================================================================
    # CHAPTER 1: INTRODUCTION
    # =========================================================================
    rb.add_chapter_heading(1, "INTRODUCTION", page_break=False)

    rb.add_h2("1.1 Problem Definition")
    rb.add_body(
        "Retail investors, commerce students, and independent reviewers examining Indian listed companies frequently "
        "encounter financial statements published across Screener.in exports, stock-exchange filings, and market feeds "
        "without accessible tools to translate raw accounting line items into disciplined screening indicators. "
        "Classic academic accounting models—specifically Altman's (1968) five-variable Z-Score for corporate distress "
        "[1] and Beneish's (1999) eight-variable M-Score for earnings manipulation likelihood [2]—require multi-year "
        "statement alignment, consistent denominator checks, and domain restrictions that manual spreadsheets rarely "
        "enforce systematically."
    )
    rb.add_body(
        "Three recurring failure modes arise when such models are applied ad hoc. First, missing financial fields are "
        "often silently treated as zeros, turning undefined ratios into extreme numerical artifacts. Second, models "
        "derived from manufacturing populations are sometimes evaluated mechanically on banks and Non-Banking Financial "
        "Companies (NBFCs), whose leverage and working-capital structures violate Altman's assumptions [1]. Third, "
        "solvency distress and accrual distortion are frequently merged into a single opaque score or labeled as "
        "definitive fraud or bankruptcy verdicts. Veritas addresses these gaps through an auditable, deterministic "
        "screening system governed strictly by the principle \"signals, never verdicts.\""
    )

    rb.add_h2("1.2 Project Overview and Specifications")
    rb.add_body(
        "I designed and implemented Veritas as a full-stack screening platform organized into four decoupled layers: "
        "(1) a data-acquisition and normalization pipeline (load_screener.py, screener_csv.py, and "
        "yfinance_batch.py under loader/ and veritas_api/ingest/); (2) a pure-Python scoring engine package "
        "(veritas_engine, model version veritas-0.1.0) with zero web dependencies; (3) a SQLAlchemy ORM persistence "
        "and FastAPI REST API layer paired with a ReportLab PDF dossier generator; and (4) an interactive React 19 "
        "web application styled in an auditor working-paper theme with Recharts 2D charts, React Three Fiber (R3F) "
        "3D visualizations, and accessible 2D tabular equivalents across all eight views."
    )
    rb.add_body(
        f"At the time of final verification, the SQLite database (veritas.db) holds {total_companies} Indian corporate entities spanning "
        f"{total_years} company-year records and {total_scores} score rows ({total_years} Altman Z-Score and {total_years} Beneish M-Score rows). Six entities appear "
        "in the retrospective case-study benchmark (events.json: Bhushan Steel, Kingfisher Airlines, Amtek Auto, Cox & "
        "Kings, JSW Steel, and Satyam Computer Services), one entity (Tata Steel) is stored as a peer-only cohort "
        "company ingested via yfinance, and one NBFC entity (Dewan Housing Finance Corporation / DHFL) is retained in a "
        "data-pending, Altman-blocked state to demonstrate sector-applicability enforcement."
    )

    rb.add_h2("1.3 Hardware Specification")
    rb.add_body(
        "Veritas is engineered to run on commodity CPU hardware without a dedicated GPU (NFR-10), using headless "
        "SwiftShader WebGL fallback when hardware acceleration is absent. Table 1.1 summarizes the measured development "
        "and verification hardware environment recorded directly via Python's psutil and platform utilities."
    )
    t11 = rb.add_table(
        "Development and Verification Hardware Specification",
        ["Component", "Measured Specification"],
        [
            ["Hardware Platform", "Dell laptop"],
            ["Operating System", "Windows 11 (Windows-11-10.0.26200-SP0, 64-bit)"],
            ["Processor Architecture", "Intel Core i3-1005G1 @ 1.20 GHz (2 cores, 4 threads)"],
            ["System Memory (RAM)", "7.77 GiB Physical Memory"],
            ["Graphics / WebGL", "Commodity CPU; SwiftShader Software WebGL verified for 3D R3F views"],
            ["Storage / Runtime Footprint", "Local SSD workspace with SQLite WAL database (veritas.db)"],
        ],
        col_widths_in=[2.17, 3.60],
    )
    rb.add_body(f"As documented in {t11}, no specialized workstation GPU or paid hardware appliance is required.")

    rb.add_h2("1.4 Software Specification")
    rb.add_body(
        "All software package versions installed and verified in the project virtual environment (venv) and frontend "
        "manifest (frontend/package.json) are cataloged in Table 1.2."
    )
    t12 = rb.add_table(
        "Verified Backend and Frontend Software Stack",
        ["Layer / Package", "Exact Version", "Role in Veritas"],
        [
            ["Python Runtime", "3.14.4", "Core execution runtime for engine, API, loader, tests"],
            ["FastAPI / Starlette / Uvicorn", "0.165.0 / 1.10.0 / 0.55.0", "HTTP/JSON REST API server and ASGI lifecycle"],
            ["SQLAlchemy / Pydantic", "2.1.9 / 2.14.4", "ORM schema, SQLite WAL / PostgreSQL support, validation"],
            ["pandas / numpy / openpyxl", "3.1.0 / 2.5.4 / 3.1.5", "Screener.in XLSX/CSV parsing and numerical checks"],
            ["yfinance / ReportLab", "1.8.0 / 5.1.2", "Background market/statement batch ingest and PDF export"],
            ["pytest", "9.1.1", "Automated unit, loader, backtest, and API test suite"],
            ["React / React DOM / Vite", "19.3.1 / 19.3.1 / 8.3.4", "Single-page web frontend and production bundler"],
            ["Tailwind CSS / Recharts", "4.3.5 / 3.11.3", "Auditor paper-ink styling and 2D historical charts"],
            ["Three.js / R3F / Drei", "0.187.0 / 9.8.2 / 10.7.9", "3D time-travel trajectory and sector peer scatter views"],
            ["Playwright / @axe-core/playwright", "1.65.1 / 4.14.1", "Cross-viewport E2E walkthrough, AA audit, and stress test"],
        ],
        col_widths_in=[2.07, 1.45, 2.25],
    )
    rb.add_body(
        f"Every dependency listed in {t12} is open-source, ensuring full reproducibility without proprietary licenses."
    )

    # =========================================================================
    # CHAPTER 2: RELATED WORK
    # =========================================================================
    rb.add_chapter_heading(2, "RELATED WORK", page_break=True)

    rb.add_h2("2.1 Existing System")
    rb.add_body(
        "Existing corporate screening practices generally rely on either manual ratio calculation in spreadsheets or "
        "published multivariate accounting formulas applied without automated provenance or guardrails. Edward I. Altman "
        "(1968) introduced Multiple Discriminant Analysis across five liquidity, profitability, leverage, solvency, and "
        "turnover ratios (X1 through X5) on a sample of publicly traded U.S. manufacturing firms, establishing cutoff "
        "zones at Z < 1.81 (distress) and Z > 2.99 (safe) [1]. Messod D. Beneish (1999) formulated an eight-variable "
        "probit model (DSRI, GMI, AQI, SGI, DEPI, SGAI, LVGI, TATA) comparing period t against period t-1 to estimate "
        "earnings-manipulation probability relative to an unweighted threshold of -1.78 [2]."
    )
    rb.add_body(
        "While both models remain widely taught and cited benchmarks, ad-hoc spreadsheet implementations suffer from "
        "structural weaknesses. First, analysts must manually reconcile statement line items across years; absent "
        "prior-year balances or missing tax/cash-flow rows are often coerced to zero, distorting ratios. Second, "
        "Altman's original 1968 manufacturing specification is explicitly inappropriate for banks and financial "
        "intermediaries whose balance sheets carry high deposit leverage and lack conventional working capital [1]. "
        "Third, static spreadsheets rarely track whether a row relies on an accounting proxy, whether a fiscal period "
        "reflects a 9-month stub or post-acquisition structural break, or which specific variable drove an elevated "
        "flag."
    )

    rb.add_h2("2.2 Proposed System")
    rb.add_body(
        "Veritas preserves the published coefficients of Altman (1968) [1] and Beneish (1999) [2] in a single "
        "versioned constants module (veritas_engine/constants.py, version veritas-0.1.0), forbidding sample-specific "
        "weight tuning. Seven of the eight Beneish indices (DSRI, GMI, AQI, SGI, DEPI, SGAI, LVGI) use the published "
        "definitions (with net_block representing PP&E and Kingfisher Airlines using a disclosed COGS proxy), while "
        "TATA uses a documented cash-flow variant ((Net Profit - CFO) / Total Assets) because current debt "
        "maturities and income tax payable are absent from the canonical schema. Before evaluating either formula, "
        "every record passes through Gate 1 (sector-applicability check blocking banks and NBFCs from Altman Z) and "
        "Gate 2 (strict non-imputation check preserving nulls as SQL NULL and returning not_computable)."
    )
    t21 = rb.add_table(
        "Comparison of Traditional Screening Workflows and the Proposed Veritas System",
        ["Dimension", "Conventional Spreadsheet / Ad-Hoc Script", "Proposed Veritas Platform"],
        [
            ["Model Independence", "Often blended into arbitrary composite ratings", "Strictly separated Altman Z & Beneish M cards"],
            ["Missing Data Handling", "Frequently zero-filled or silently dropped", "Strict null preservation; status not_computable"],
            ["Bank / NBFC Guard", "Relies on manual user awareness", "Programmatic Gate 1 returns incompatible_type"],
            ["Data Quality Provenance", "Unrecorded proxies or stub periods", "4-state data_quality + flags + retrieval_date"],
            ["Explainability", "Single raw numeric score only", "Per-ratio prior/current table + beginner/technical text"],
            ["Audit Export & Access", "Ad-hoc screenshots or manual tables", "Versioned ReportLab PDF + WCAG AA dual 3D/2D UI"],
        ],
        col_widths_in=[1.47, 2.05, 2.25],
    )
    rb.add_body(
        f"As contrasted in {t21}, Veritas decouples deterministic financial math from web presentation while pairing "
        "every 3D trajectory and peer-cohort canvas with an equivalent 2D tabular working paper."
    )

    rb.add_h2("2.3 Feasibility Study")
    rb.add_h3("2.3.1 Technical Feasibility")
    rb.add_body(
        "Veritas is technically feasible on standard commodity hardware because the scoring equations are closed-form "
        "algebraic expressions executing in sub-millisecond time in Python, backed by a lightweight SQLite WAL database "
        "or PostgreSQL via SQLAlchemy 2.1.9. All UI charts and WebGL 3D scenes execute client-side in standard modern "
        "browsers without requiring a dedicated GPU."
    )
    rb.add_h3("2.3.2 Economic Feasibility")
    rb.add_body(
        "All backend, database, PDF, and frontend libraries—including Python, FastAPI, SQLAlchemy, React, Three.js, "
        "ReportLab, and Playwright—are open-source with zero licensing fees. Historical data relies on manual "
        "Screener.in workbook exports and the public yfinance library rather than paid commercial financial terminals."
    )
    rb.add_h3("2.3.3 Operational Feasibility")
    rb.add_body(
        "From an operational standpoint, automated pytest verification (53/53 passing tests), background yfinance "
        "isolation so live user requests never block on external network calls, plain-language beginner/technical "
        "explanations, and WCAG 2.0 Level AA accessibility ensure that non-specialist users and academic reviewers can "
        "operate the system reliably with persistent \"signals, never verdicts\" disclaimers."
    )

    # =========================================================================
    # CHAPTER 3: SYSTEM ANALYSIS & DESIGN
    # =========================================================================
    rb.add_chapter_heading(3, "SYSTEM ANALYSIS & DESIGN", page_break=True)

    rb.add_h2("3.1 Requirement Specification")
    rb.add_h3("3.1.1 Purpose, Scope, and Constraints")
    rb.add_body(
        "Following the structure of IEEE Std 830-1998 [3] and ISO/IEC/IEEE 29148:2018 [4], the requirement "
        "specification defines the deterministic scoring rules, API contracts, accessibility guarantees, and ethical "
        "boundaries of Veritas. The system covers Indian public companies ingested into the canonical schema across "
        "manufacturing, airline, technology, services, and NBFC/bank classifications. Key constraints include strict "
        "prohibition of fraud or bankruptcy verdicts, zero imputation of missing accounting items, unmerged display of "
        "Altman Z and Beneish M outputs, and local cached serving without paid data feeds."
    )

    rb.add_h3("3.1.2 User Classes")
    rb.add_body(
        "Three target user classes govern the explanation depth, disclaimer prominence, and provenance controls of the "
        "application, as summarized in Table 3.1."
    )
    t31 = rb.add_table(
        "Target User Classes and Design Implications",
        ["User Class", "Characteristics and System Implications"],
        [
            ["Retail Investor (Primary)", "No formal accounting training; requires plain-language explanations, explicit data-quality confidence, and prominent non-advice framing (Beginner mode)."],
            ["Finance / Commerce Student", "Familiar with ratio analysis; inspects underlying component values, year-over-year direction, and published academic formulas (Technical mode)."],
            ["Academic Reviewer / Evaluator", "Requires source provenance, model versioning, honest disclosure of sample size and false positives/negatives, and downloadable PDF audit dossiers."],
        ],
        col_widths_in=[1.82, 3.95],
    )
    rb.add_body(f"These user profiles in {t31} directly motivate the dual Beginner/Technical toggle and audit-paper UI.")

    rb.add_h3("3.1.3 Functional Requirements (FR-1 to FR-27)")
    fr_rows = [
        ["FR-1", "High", "Retrieve income statement, balance sheet, and cash-flow data across available fiscal years."],
        ["FR-2", "High", "Normalize every retrieved record into the canonical schema before scoring."],
        ["FR-3", "High", "Record data source, retrieval date, fiscal year, and statement scope for every record."],
        ["FR-4", "High", "Preserve unavailable values as null; never substitute zero, estimates, or carry-forwards."],
        ["FR-5", "High", "Confine external source field naming to dedicated ingestion modules only."],
        ["FR-6", "High", "Classify each covered company by sector (manufacturing, services, technology, bank/NBFC, airline, other)."],
        ["FR-7", "High", "Withhold standard Altman Z-Score for bank/NBFC entities and return incompatible_type."],
        ["FR-8", "High", "Attach and display sector-applicability limitation notices wherever scores appear."],
        ["FR-9", "High", "Compute Beneish M-Score using published 1999 coefficients from periods t and t-1."],
        ["FR-10", "High", "Withhold Beneish M-Score (not_computable) when prior year t-1 or required fields are absent."],
        ["FR-11", "High", "Compute Altman Z-Score using published 1968 coefficients subject to Gate 1 sector rules."],
        ["FR-12", "High", "Return structured score, 3-state zone, independent data_quality, model_version, and warnings."],
        ["FR-13", "High", "Classify Beneish (lower/gray/elevated) and Altman (safe/gray/distress) per published cutoffs."],
        ["FR-14", "High", "Compute same-year, same-sector peer percentile rank separately for each model."],
        ["FR-15", "High", "Invert Altman Z direction in percentile calculation so higher percentile always indicates higher risk."],
        ["FR-16", "High", "Never combine Altman Z and Beneish M into a single composite risk score."],
        ["FR-17", "High", "Present per-variable ratio table with prior, current, direction, and risk effect."],
        ["FR-18", "High", "Generate descriptive plain-language summaries naming top drivers without claiming fraud."],
        ["FR-19", "Medium", "Provide selectable Beginner and Technical explanation modes."],
        ["FR-20", "High", "Display multi-year score trajectories as 2D time-series charts with cutoff bands."],
        ["FR-21", "Medium", "Provide 3D risk-trajectory visualization on direction-consistent labeled axes."],
        ["FR-22", "Medium", "Provide 3D and tabular sector peer-comparison view distinguishing outliers."],
        ["FR-23", "High", "Provide an equivalent 2D tabular view for every 3D scene (no 3D-exclusive function)."],
        ["FR-24", "High", "Present retrospective case studies with fiscal years, scores, stored event dates, and lead times."],
        ["FR-25", "High", "Include at least one non-event control peer (JSW Steel) evaluated by the identical pipeline."],
        ["FR-26", "High", "Include documented model failure/limitation cases (Satyam FN on Altman; JSW Steel FP)."],
        ["FR-27", "Medium", "Export downloadable per-company ReportLab PDF dossier with provenance and ratio breakdown."],
    ]
    t32 = rb.add_table(
        "Functional Requirements Specification (FR-1 through FR-27)",
        ["ID", "Priority", "Requirement Summary"],
        fr_rows,
        col_widths_in=[0.85, 0.85, 4.07],
    )
    rb.add_body(f"{t32} enumerates all 27 functional requirements verified against the implementation.")

    rb.add_h3("3.1.4 Non-Functional Requirements (NFR-1 to NFR-12)")
    nfr_rows = [
        ["NFR-1", "Correctness", "Reproduce published worked examples within 0.01 tolerance in offline unit tests."],
        ["NFR-2", "Determinism", "Identical canonical inputs must produce identical outputs without time or network dependence."],
        ["NFR-3", "Performance", "User-facing endpoints read cached DB state; no synchronous external network fetch on profile load."],
        ["NFR-4", "Availability", "External data source outages must leave existing database records intact."],
        ["NFR-5", "Traceability", "Every displayed score traces to source, fiscal year, statement scope, and retrieval date."],
        ["NFR-6", "Testability", "Pure scoring engine (veritas_engine) has zero web framework imports and runs standalone."],
        ["NFR-7", "Maintainability", "Adding a new data source requires changes only inside veritas_api/ingest/."],
        ["NFR-8", "Usability", "Non-specialist users can read signal meaning, data quality, and disclaimers on the profile page."],
        ["NFR-9", "Accessibility", "Every 3D view provides a tabular twin; UI verified against WCAG 2.0 Level AA contrast and semantics."],
        ["NFR-10", "Portability", "Runs on commodity CPU hardware without GPU or paid financial data subscriptions."],
        ["NFR-11", "Reproducibility", "Constants declared in one versioned module (veritas-0.1.0) and stamped on every score."],
        ["NFR-12", "Framing Integrity", "No UI element, API payload, or PDF report asserts fraud, bankruptcy verdicts, or investment advice."],
    ]
    t33 = rb.add_table(
        "Non-Functional Requirements Specification (NFR-1 through NFR-12)",
        ["ID", "Category", "Requirement Summary"],
        nfr_rows,
        col_widths_in=[0.85, 1.20, 3.72],
    )
    rb.add_body(f"{t33} summarizes the 12 non-functional guarantees enforced across backend and frontend.")

    rb.add_h2("3.2 Architecture, Flowcharts, DFDs, Use Cases, and ERDs")
    rb.add_body(
        "Figures 3.1 through 3.5 were generated directly from the Veritas repository modules (veritas_engine, "
        "veritas_api/models.py, veritas_api/api.py, and frontend/src) to document the system structure, actor "
        "interactions, data flows, relational schema, and decision gates."
    )
    f31 = rb.add_figure(DIAGRAMS_DIR / "fig3_1_architecture_pipeline.png", "Veritas System Architecture and Two-Gate Screening Pipeline")
    rb.add_body(
        f"As illustrated in {f31}, external CSV and yfinance inputs are normalized into canonical CompanyYear records, "
        "screened by the sector-applicability gate and strict null gate, evaluated independently in veritas_engine, "
        "persisted through SQLAlchemy, and served over FastAPI JSON and ReportLab PDF endpoints to the React frontend."
    )
    f32 = rb.add_figure(DIAGRAMS_DIR / "fig3_2_use_case.png", "Veritas Use Case Diagram")
    rb.add_body(f"{f32} maps the eight core system use cases across retail, student, academic-reviewer, and external-source actors.")
    f33 = rb.add_figure(DIAGRAMS_DIR / "fig3_3_dfd.png", "Veritas Level-1 Data Flow Diagram (DFD)")
    rb.add_body(f"{f33} traces data movement from canonical files and upstream feeds through gating, scoring, and API enrichment.")
    f34 = rb.add_figure(DIAGRAMS_DIR / "fig3_4_erd.png", "Veritas Entity-Relationship Diagram (SQLAlchemy Schema)")
    rb.add_body(f"{f34} depicts the four relational tables, foreign keys, uniqueness constraints, and nullable numeric fields.")
    f35 = rb.add_figure(DIAGRAMS_DIR / "fig3_5_flowchart.png", "Veritas Two-Gate Screening Decision Flowchart")
    rb.add_body(f"{f35} details the deterministic control flow from raw input validation through zone classification and driver explanation.")

    rb.add_h2("3.3 Design and Test Criteria")
    rb.add_body(
        "The SQLAlchemy ORM schema in veritas_api/models.py enforces strict normalization and audit provenance across "
        "four tables summarized in Table 3.4. Crucially, the statement-level completeness indicator "
        "(statement_fields_complete: 'complete' | 'uses proxy' | 'insufficient') is stored separately from the "
        "score-level quality indicator (data_quality), and Pydantic validation (ScoreResponse._enforce_null_score_data_quality) "
        "guarantees that a null score can never display high_quality."
    )
    t34 = rb.add_table(
        "Relational Database Schema Summary (veritas_api/models.py)",
        ["Table Name", "Primary / Unique Keys", "Core Columns and Integrity Role"],
        [
            ["companies", "PK id; UQ name", "sector, bse_code, nse_symbol, isin, consolidated_or_standalone, timestamps"],
            ["company_years", "PK id; FK company_id; UQ (company_id, fiscal_year)", "14 P&L, 12 BS, 4 CF/Market, 9 Derived nullable Float columns; source, retrieval_date, statement_fields_complete, data_quality, flags"],
            ["score_results", "PK id; FK company_year_id; UQ (company_year_id, model_name)", "model_name ('altman_z'|'beneish_m'), model_version, nullable score, zone, label, status, data_quality, components_json, missing_fields_json, warnings_json"],
            ["case_studies", "PK id; FK company_id", "role ('case'|'control'), event_description, event_date (nullable), verified (Boolean)"],
        ],
        col_widths_in=[1.25, 1.75, 2.77],
    )
    rb.add_body(f"Every record in {t34} maps to one of the four standardized data-quality states defined in Table 3.5.")
    t35 = rb.add_table(
        "Standardized Four-State Data Quality Taxonomy",
        ["Data Quality State", "Score Value", "Trigger Condition in Code"],
        [
            ["high_quality", "Computed Float", "All required fields present and no proxy/fallback flags active."],
            ["partial", "Computed Float", "Computed using a documented proxy (e.g., Kingfisher COGS proxy or share-count fallback)."],
            ["not_computable", "Strictly null", "Missing required inputs, missing prior year t-1 (Beneish), zero denominator, or DHFL data pending."],
            ["incompatible_type", "Strictly null", "Entity sector in INCOMPATIBLE_ALTMAN_SECTORS (bank, banking, nbfc, financial_services, insurance, finance)."],
        ],
        col_widths_in=[1.45, 1.12, 3.20],
    )
    rb.add_body(f"The state rules in {t35} are enforced by unit tests in tests/test_veritas_engine.py and tests/test_api.py.")

    rb.add_h2("3.4 Algorithms and Pseudocode")
    rb.add_body(
        "All model parameters reside solely in veritas_engine/constants.py (MODEL_VERSION = 'veritas-0.1.0'). Tables 3.6 "
        "and 3.7 list the exact coefficients and cutoffs implemented in code."
    )
    t36 = rb.add_table(
        "Altman Z-Score (1968) Coefficients and Thresholds (veritas_engine/constants.py)",
        ["Variable / Threshold", "Definition", "Exact Value in Code"],
        [
            ["X1", "Working Capital / Total Assets", "1.2"],
            ["X2", "Retained Earnings / Total Assets", "1.4"],
            ["X3", "EBIT / Total Assets", "3.3"],
            ["X4", "Market Value of Equity / Total Liabilities", "0.6"],
            ["X5", "Sales / Total Assets", "1.0"],
            ["distress_cutoff", "Distress Zone (elevated) threshold: Z < 1.81", "1.81"],
            ["safe_cutoff", "Safe Zone (lower) threshold: Z > 2.99 (1.81 <= Z <= 2.99 is gray)", "2.99"],
        ],
        col_widths_in=[1.45, 2.95, 1.37],
    )
    t37 = rb.add_table(
        "Beneish M-Score (1999) Coefficients and Thresholds (veritas_engine/constants.py)",
        ["Variable / Threshold", "Definition", "Exact Value in Code"],
        [
            ["intercept", "Constant baseline term", "-4.84"],
            ["DSRI", "(Receivables_t / Sales_t) / (Receivables_{t-1} / Sales_{t-1})", "0.920"],
            ["GMI", "Gross Margin_{t-1} / Gross Margin_t (Beneish 1999 Table 3; Kingfisher proxy COGS)", "0.528"],
            ["AQI", "[1 - (CA_t + NetBlock_t)/TA_t] / [1 - (CA_{t-1} + NetBlock_{t-1})/TA_{t-1}]", "0.404"],
            ["SGI", "Sales_t / Sales_{t-1}", "0.892"],
            ["DEPI", "[Dep_{t-1} / (Dep_{t-1} + NetBlock_{t-1})] / [Dep_t / (Dep_t + NetBlock_t)]", "0.115"],
            ["SGAI", "(SGA_t / Sales_t) / (SGA_{t-1} / Sales_{t-1})", "-0.172"],
            ["LVGI", "[(CL_t + LongTermDebt_t) / TA_t] / [(CL_{t-1} + LongTermDebt_{t-1}) / TA_{t-1}]", "-0.327"],
            ["TATA", "(NetProfit_t - CFO_t) / TA_t (Cash-Flow Variant)", "4.679"],
            ["manipulation_cutoff", "Elevated probability threshold: M > -1.78", "-1.78"],
            ["gray_lower", "Lower probability threshold: M < -2.22 (-2.22 <= M <= -1.78 is gray)", "-2.22"],
        ],
        col_widths_in=[1.45, 3.05, 1.27],
    )
    rb.add_body(
        f"As documented in {t37}, all eight regression weights match Beneish (1999) Table 3 [2]. Indices DSRI, GMI, AQI, "
        "SGI, DEPI, SGAI, and LVGI implement the published index formulas (using net_block for PP&E, and marking Kingfisher "
        "Airlines COGS proxy rows as partial data quality). Because current maturities of long-term debt and income tax "
        "payable are absent from the canonical schema, TATA is implemented as a cash-flow variant ((Net Profit - CFO) / "
        "Total Assets) and is labeled as a cash-flow variant across the engine, API, UI, PDF dossier, and this report. "
        "Critically, the +4.679 TATA coefficient in Beneish (1999) [2] was estimated using balance-sheet working-capital "
        "accruals rather than cash-flow accruals, so computed M-Scores are not strictly comparable to published M-Scores. "
        "Furthermore, heavily loss-making companies whose net loss is much more negative than operating cash flow can "
        "yield large negative TATA values and strongly negative composite M-Scores—for example, Bhushan Steel in FY2018 "
        "(M = -5.75, TATA = -0.6615) and Kingfisher Airlines in FY2013 (M = -9.25, TATA = -1.0256) are both classified "
        "in the 'lower' zone during acute distress years—because Beneish measures earnings manipulation, not distress."
    )
    rb.add_h3("3.4.1 Pseudocode: Applicability Gate, Null Handling, Altman Z, Beneish M, Sector Percentile, and Backtest")
    rb.add_code_block([
        "ALGORITHM EvaluateCompanyYear(stmt_t, stmt_prev, sector, model):",
        "  1. GATE 1 (Applicability):",
        "     IF normalize(sector) IN INCOMPATIBLE_ALTMAN_SECTORS:",
        "       RETURN {score: NULL, zone: NULL, status: 'incompatible_type',",
        "               data_quality: 'incompatible_type'}",
        "  2. GATE 2 (Strict Null Rule):",
        "     IF model == 'beneish_m' AND stmt_prev IS NULL:",
        "       RETURN {score: NULL, status: 'not_computable',",
        "               missing: ['previous_year']}",
        "     missing = [f for f in REQUIRED(model) if is_null(stmt_t[f])]",
        "     IF missing OR bad_denominator(stmt_t, stmt_prev):",
        "       RETURN {score: NULL, status: 'not_computable',",
        "               data_quality: 'not_computable', missing: missing}",
        "  3. PURE SCORING:",
        "     Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5",
        "     zone_Z = 'distress' if Z<1.81 else ('safe' if Z>2.99 else 'gray')",
        "     M = -4.84 + 0.920*DSRI + 0.528*GMI + 0.404*AQI + 0.892*SGI",
        "         + 0.115*DEPI - 0.172*SGAI - 0.327*LVGI + 4.679*TATA",
        "     zone_M = 'elevated' if M>-1.78 else ('lower' if M<-2.22 else 'gray')",
        "     quality = 'partial' if ('proxy'|'fallback' in flags) else 'high_quality'",
        "  4. SECTOR PERCENTILE (same model, sector, fiscal_year):",
        "     risk(s) = -s if model == 'altman_z' else s",
        "     pct = round(((count(r < target) + 0.5*count(r == target)) / N)*100, 1)",
        "  5. BACKTEST RULE (each entity in events.json):",
        "     flagged = zone IN {'elevated','high','gray','medium'} if incl_gray",
        "               else {'elevated','high'}",
        "     case: TP if flagged before event_date else FN",
        "     control: FP if any year flagged else TN (no precision/recall)",
    ])

    rb.add_h2("3.5 Testing Process and Observed Results")
    rb.add_body(
        "Verification combined offline unit/integration pytest suites, cross-viewport Playwright browser walkthroughs, "
        "automated WCAG 2.0 AA contrast/accessibility auditing via @axe-core/playwright, and a 15-iteration client-side "
        "navigation stress test. During test hardening, I diagnosed and fixed a hang in tests/test_api.py caused by "
        "SQLite StaticPool locking paired with FastAPI lifespan execution against the production engine; replacing the "
        "fixture with an isolated temporary-file SQLite database (with test_engine.dispose() and VERITAS_TESTING=1 "
        "lifespan guard) and running outside the sandbox resolved the stall cleanly. Note that Starlette's TestClient "
        "anyio portal still stalls inside the restricted Windows sandbox, whereas outside the sandbox all 53 tests pass "
        "in 6.46 seconds."
    )
    rb.add_body(
        "Similarly, an initial 15-iteration stress test uncovered 66 React unmount console errors and 15 DOM removeChild "
        "page errors caused by @react-three/drei <Html> nested portals and unmemoized THREE.Line objects. Replacing "
        "<Html> with WebGL canvas-texture sprites (SpriteLabel.jsx) and centralizing geometry/material cleanup "
        "(SceneCleanup.jsx) eliminated all console and page errors. Automated axe-core checks also identified insufficient "
        "contrast on --ink-faint and --ochre plus 375px header wrapping overflow; darkening --ink-faint to #645E54 and "
        "--ochre to #7A530D, adding aria-labels to <select> controls, adding tabIndex={0} to scrollable tables, and "
        "wrapping the header navigation achieved zero violations across all viewports. Table 3.8 reports the final "
        "observed verification metrics."
    )
    t38 = rb.add_table(
        "Automated Verification Suite Results (Post-Final Edit)",
        ["Verification Suite", "Scope Covered", "Observed Result"],
        [
            ["pytest (tests/)", "53 tests: api(12), backtest(1), loader(5), scoring(8), engine(27)", "53 passed, 0 failed in 6.46s"],
            ["Playwright Walkthrough (1440px & 375px)", "8 core screens + DHFL profile (18 page loads)", "18/18 rendered; layoutIssues: []; consoleErrorCount: 0"],
            ["axe-core Accessibility Audit", "WCAG 2.0 A & AA (excl. <canvas>) at 1440px & 375px", "totalViolations: 0 across all 18 screen-viewport pairs"],
            ["15x R3F Navigation Stress Test", "15 cycles: Profile -> 3D Time-Travel -> Sector -> Profile", "15/15 canvases; 0 console/pageErrors; Heap 45.39->76.77->53.25 MB"],
            ["Vite Production Build (npm run build)", "Full React 19 + Tailwind + Three.js production bundle", "1,199 modules transformed; built in 3.23s"],
        ],
        col_widths_in=[1.65, 1.95, 2.17],
    )
    rb.add_body(f"Every metric reported in {t38} was captured directly from tool output after the final code changes.")

    # =========================================================================
    # CHAPTER 4: RESULTS / OUTPUTS
    # =========================================================================
    rb.add_chapter_heading(4, "RESULTS / OUTPUTS", page_break=True)

    rb.add_h2("4.1 Web Application Walkthrough (All 8 Screens + DHFL Notice)")
    rb.add_body(
        "Figures 4.1 through 4.9 show full-resolution 1440px browser captures from the final verified build, including "
        "all eight working-paper screens and the DHFL NBFC inapplicability state."
    )
    screen_captions = [
        ("01_landing.png", "Landing Screen Showing Comparable Latest Fiscal Years and Persistent Legal Notice"),
        ("02_company_search.png", "Company Search Screen with Sector Filters and Data Quality Indicators"),
        ("03_company_profile.png", "Company Profile Screen (Bhushan Steel) with Unmerged Altman Z and Beneish M Cards"),
        ("04_ratio_breakdown.png", "Ratio Breakdown Screen Showing Prior/Current Values, Directions, and Explanations"),
        ("05_time_travel_3d.png", "Time-Travel History Screen with 3D Risk Surface and Equivalent 2D Ledger Table"),
        ("06_sector_comparison_3d.png", "Sector Peer Comparison Screen (Manufacturing Cohort) with 3D Scatter and Table"),
        ("07_case_studies_backtest.png", "Case Studies & Retrospective Backtest Screen (Raw Contingency Counts Only)"),
        ("08_data_limitations.png", "Data Sources, Model Specifications, and Methodological Limitations Screen"),
        ("09_dhfl_profile.png", "DHFL Profile Screen Showing Explicit NBFC Exclusion Rule and Data Pending Notice"),
    ]
    fig_refs = []
    for fname, cap in screen_captions:
        fig_refs.append(rb.add_figure(SHOTS_DIR / fname, cap, width_inches=5.77))
    rb.add_body(
        f"Collectively, {fig_refs[0]} through {fig_refs[8]} confirm that no two model scores are merged, every "
        "3D canvas pairs with a synchronized tabular ledger, both landing cards and Bhushan Steel's default profile "
        "select the latest non-break comparable year (FY 2018 for Bhushan Steel), Tata Steel carries a Peer Only chip, "
        "and DHFL explicitly displays \"Altman Z-Score is inapplicable to banks/NBFCs (FR-7, FR-8). Data pending.\""
    )

    rb.add_h2("4.2 Complete Company Score Ledger (veritas.db)")
    rb.add_body(
        f"Table 4.1 presents all {total_years} company-year records stored in veritas.db across the {total_companies} covered companies, showing "
        "Altman Z-Score, Beneish M-Score, zone labels, statement-completeness flags, and score data quality."
    )
    # Pivot joined rows by (company, fy)
    ledger_map = {}
    for name, fy, st_comp, cy_dq, flags, mname, score, zone, status, sr_dq in joined:
        key = (name, fy)
        if key not in ledger_map:
            ledger_map[key] = {"st_comp": st_comp, "flags": flags or "—", "alt": None, "ben": None}
        if mname == "altman_z":
            ledger_map[key]["alt"] = (score, zone, sr_dq)
        elif mname == "beneish_m":
            ledger_map[key]["ben"] = (score, zone, sr_dq)

    ledger_rows = []
    for (name, fy), d in sorted(ledger_map.items(), key=lambda x: (x[0][0], x[0][1])):
        az = d["alt"]
        bm = d["ben"]
        az_s = f"{az[0]:.2f} ({az[1]})" if az and az[0] is not None else (az[2] if az else "—")
        bm_s = f"{bm[0]:.2f} ({bm[1]})" if bm and bm[0] is not None else (bm[2] if bm else "—")
        dq_s = f"{az[2] if az else '—'} / {bm[2] if bm else '—'}"
        ledger_rows.append([name, f"FY{fy}", az_s, bm_s, dq_s, d["flags"]])

    t41 = rb.add_table(
        f"Complete Company-Year Screening Scores across All {total_companies} Entities in veritas.db ({total_years} Years)",
        ["Company", "FY", "Altman Z (Zone)", "Beneish M (Zone)", "Z / M Quality", "Flags"],
        ledger_rows,
        col_widths_in=[1.05, 0.63, 0.99, 1.11, 1.13, 0.86],
        font_size=10.0,
    )
    rb.add_body(f"Every null score in {t41} reports not_computable or incompatible_type rather than high_quality.")

    rb.add_h2("4.3 Beneish Formula Corrections (DEPI, SGAI, LVGI, and Cash-Flow TATA) Before/After Comparison")
    rb.add_body(
        "During Phase 1 verification, four Beneish sub-index proxies in veritas_engine/beneish.py and "
        "veritas_scoring/beneish.py (DEPI = Dep_{t-1}/Dep_t, SGAI = SGA_t/Sales_t, LVGI = WC_t/WC_{t-1}, and "
        "TATA = Tax_t/(PBT_t - Tax_t)) were replaced with the published definitions for DEPI, SGAI, and LVGI and "
        "with the documented cash-flow variant TATA = (NetProfit_t - CFO_t)/TotalAssets_t (keeping GMI = 0.528 and all "
        "published coefficients unchanged). Removing the unused tax prerequisite also restored computability for Bhushan "
        "Steel FY2019–FY2021 and Kingfisher Airlines FY2013, while enforcing strict non-imputation on Tata Steel "
        "(missing COGS and long_term_debt in veritas.db). Table 4.2 lists every changed Beneish row in veritas.db."
    )
    old_db_map = {(r["company"], r["fiscal_year"]): r for r in old_beneish_db}
    ben_diff_rows = []
    zone_dist_counts = {"elevated": 0, "gray": 0, "lower": 0, "not_computable": 0}
    zone_change_count = 0
    for (name, fy), d in sorted(ledger_map.items(), key=lambda x: (x[0][0], x[0][1])):
        bm = d["ben"]
        ns, nz, ndq = bm if bm else (None, None, "not_computable")
        z_bucket = nz if nz else "not_computable"
        zone_dist_counts[z_bucket] = zone_dist_counts.get(z_bucket, 0) + 1
        old_rec = old_db_map.get((name, fy), {})
        os_v, oz = old_rec.get("score"), old_rec.get("zone")
        if os_v != ns or oz != nz:
            os_s = f"{os_v:.4f}" if os_v is not None else "null"
            ns_s = f"{ns:.4f}" if ns is not None else "null"
            diff_s = f"{(ns - os_v):+.4f}" if (ns is not None and os_v is not None) else "N/A"
            ben_diff_rows.append([name, f"FY{fy}", os_s, str(oz or "null"), ns_s, str(nz or "null"), diff_s])
            if oz != nz:
                zone_change_count += 1
    t42 = rb.add_table(
        f"Before/After Beneish M-Score Values Following DEPI/SGAI/LVGI/CF-TATA Fix ({len(ben_diff_rows)} Changed Rows)",
        ["Company", "FY", "Old Proxy M", "Old Zone", "New M", "New Zone", "Diff"],
        ben_diff_rows,
        col_widths_in=[1.25, 0.57, 0.78, 0.77, 0.78, 0.77, 0.85],
    )
    rb.add_body(
        f"Across {t42}, {zone_change_count} of {total_years} rows changed zone status. Under the corrected formulation, "
        f"the {total_years}-row veritas.db Beneish distribution is: {zone_dist_counts.get('elevated', 0)} elevated, "
        f"{zone_dist_counts.get('gray', 0)} gray, {zone_dist_counts.get('lower', 0)} lower, and "
        f"{zone_dist_counts.get('not_computable', 0)} not_computable (including first-year rows, Tata Steel, and DHFL)."
    )

    rb.add_h2("4.4 Retrospective Backtest Results (N = 6)")
    rb.add_body(
        "Per backtest/run_backtest.py and backtest_summary.json, backtest results are reported exclusively as raw "
        "contingency counts (TP, FP, FN, TN) without precision, recall, or F1 due to the small sample (N = 6). "
        "Table 4.3 presents both definitions: Headline (Elevated Only: Z < 1.81, M > -1.78) and Inclusive (Elevated + "
        "Gray: Z <= 2.99, M >= -2.22). Table 4.4 gives the case-by-case first flagged fiscal year, event date, and "
        "pre-event lead time."
    )
    h_bt = backtest["headline_elevated_only"]["contingency_table"]
    g_bt = backtest["inclusive_elevated_and_gray"]["contingency_table"]
    t43 = rb.add_table(
        "Retrospective Backtest Contingency Tables (Headline Elevated-Only vs. Elevated + Gray)",
        ["Model", "Definition", "TP (Cases)", "FP (Ctrl)", "FN (Missed)", "TN (Clean)"],
        [
            ["Altman Z (1968)", "Headline (Elevated Only: Z < 1.81)", h_bt["Altman"]["TP"], h_bt["Altman"]["FP"], f"{h_bt['Altman']['FN']} (Satyam)", h_bt["Altman"]["TN"]],
            ["Altman Z (1968)", "Inclusive (Elevated + Gray: Z <= 2.99)", g_bt["Altman"]["TP"], g_bt["Altman"]["FP"], f"{g_bt['Altman']['FN']} (Satyam)", g_bt["Altman"]["TN"]],
            ["Beneish M (1999 CF-TATA)", "Headline (Elevated Only: M > -1.78)", h_bt["Beneish"]["TP"], h_bt["Beneish"]["FP"], h_bt["Beneish"]["FN"], h_bt["Beneish"]["TN"]],
            ["Beneish M (1999 CF-TATA)", "Inclusive (Elevated + Gray: M >= -2.22)", g_bt["Beneish"]["TP"], g_bt["Beneish"]["FP"], g_bt["Beneish"]["FN"], g_bt["Beneish"]["TN"]],
        ],
        col_widths_in=[1.07, 1.70, 0.72, 0.72, 0.84, 0.72],
    )
    case_rows = []
    h_cases = backtest["headline_elevated_only"]["cases"]
    g_cases = backtest["inclusive_elevated_and_gray"]["cases"]
    for cname in h_cases:
        hc, gc = h_cases[cname], g_cases[cname]
        ev_d = hc["event_date"] or "N/A (Control)"
        for mod, mkey in [("Altman Z", "altman"), ("Beneish M", "beneish")]:
            hf = f"FY{hc[f'{mkey}_first_flagged_year']}" if hc[f"{mkey}_first_flagged_year"] else "None"
            hl = f"{hc[f'{mkey}_lead_years']} yrs" if hc[f"{mkey}_lead_years"] is not None else "—"
            gf = f"FY{gc[f'{mkey}_first_flagged_year']}" if gc[f"{mkey}_first_flagged_year"] else "None"
            gl = f"{gc[f'{mkey}_lead_years']} yrs" if gc[f"{mkey}_lead_years"] is not None else "—"
            case_rows.append([cname, hc["role"], ev_d, mod, f"{hc[f'{mkey}_outcome']} / {hf} ({hl})", f"{gc[f'{mkey}_outcome']} / {gf} ({gl})"])

    t44 = rb.add_table(
        "Case-by-Case Backtest Outcomes, First Flagged Fiscal Years, and Lead Times (N = 6)",
        ["Company", "Role", "Event Date", "Model", "Headline (Elevated Only)", "Inclusive (Elevated + Gray)"],
        case_rows,
        col_widths_in=[1.00, 0.62, 0.85, 0.72, 1.29, 1.29],
    )
    rb.add_body(
        f"As shown in {t43} and {t44}, under the Headline cutoff (Elevated Only), Beneish flagged 3 of 5 cases "
        "(Bhushan Steel FY2013, 4.32 yrs; Kingfisher Airlines FY2007, 5.31 yrs; Satyam FY2007, 1.77 yrs) with "
        "0 false positives on JSW Steel (TN = 1), whereas pure debt-distress cases Amtek Auto and Cox & Kings did not "
        "exceed M > -1.78 (FN = 2). Expanding to Inclusive (Elevated + Gray) picks up Cox & Kings in FY2018 (M = -2.20, "
        "1.24 yrs lead) and pushes JSW Steel into Gray in FY2022 (M = -2.12, FP = 1). Event dates in Table 4.4 are "
        "sourced directly from the local benchmark registry (events.json), where each milestone description and ISO "
        "event date is recorded with verified: false and without court, order, or regulatory filing numbers (NCLT "
        "insolvency admission dates 2017-07-26 for Bhushan Steel and 2017-07-24 for Amtek Auto; DGCA permit suspension "
        "2012-10-20 for Kingfisher Airlines; commercial paper default 2019-06-27 for Cox & Kings; and chairman "
        "accounting-misstatement disclosure 2009-01-07 for Satyam Computer Services, with JSW Steel having event_date: "
        "null as the continuous solvent control). Two methodological caveats apply: (a) lead times are bounded by each "
        "firm's first available data year (all four Altman hits occurred in their first data year, and all three "
        "Headline Beneish hits occurred in their first computable comparative year), and (b) counting 'any flagged year' "
        "as TP for cases vs. FP for the 10-year control creates asymmetry favouring detection."
    )

    rb.add_h2("4.5 Sanity Check of the Eight Beneish Indices (Selected Stress and Collapse Years)")
    _conn_sc = sqlite3.connect(ROOT / "veritas.db")
    _sc_rows = _conn_sc.execute(
        """
        SELECT c.name, cy.fiscal_year, sr.score, sr.zone, sr.components_json
        FROM companies c
        JOIN company_years cy ON cy.company_id = c.id
        JOIN score_results sr ON sr.company_year_id = cy.id
        WHERE sr.model_name = 'beneish_m'
          AND ((c.name = 'Bhushan Steel' AND cy.fiscal_year IN (2013, 2018))
            OR (c.name = 'Kingfisher Airlines' AND cy.fiscal_year IN (2008, 2013)))
        """
    ).fetchall()
    _conn_sc.close()
    _sc_map = {(n, fy): (sc, zn, json.loads(cj)) for n, fy, sc, zn, cj in _sc_rows}
    _sanity_notes = {
        "DSRI": "Within bounds (0.64 to 1.78); Bhushan FY2013 receivables grew faster than sales.",
        "GMI": "Kingfisher FY2013 is -0.0405 (inverted sign): FY2013 gross margin turned -247.4% vs FY2012 +10.0%.",
        "AQI": "Kingfisher FY2013 rose to 3.2139 as net block halved (1,443 to 712 Cr) and total assets shrank 69%.",
        "SGI": "Kingfisher FY2013 collapsed to 0.0905 (sales fell 90.9%, 5,468.6 to 495.1 Cr); FY2008 is 9m vs 12m.",
        "DEPI": "Bhushan FY2018 dropped to 0.5677 after heavy asset write-down (net block 51,764 to 30,362 Cr).",
        "SGAI": "Kingfisher FY2013 spiked to 5.6848 as fixed SG&A (1,026.7 Cr) fell far slower than revenue.",
        "LVGI": "Kingfisher FY2013 surged to 3.5527 as debt + CL rose (14,755 to 16,310 Cr) on shrunken assets.",
        "TATA": "Strongly negative CF-TATA in distress: Bhushan FY2018 (-0.6615) and Kingfisher FY2013 (-1.0256).",
    }
    _targets_sc = [
        ("Bhushan Steel", 2013),
        ("Bhushan Steel", 2018),
        ("Kingfisher Airlines", 2008),
        ("Kingfisher Airlines", 2013),
    ]
    _sanity_table_rows = []
    for idx_name in ["DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA"]:
        vals = [f"{_sc_map[k][2][idx_name]:.4f}" for k in _targets_sc]
        _sanity_table_rows.append([idx_name, *vals, _sanity_notes[idx_name]])
    _sanity_table_rows.append([
        "M-Score (Zone)",
        *[f"{_sc_map[k][0]:.2f} ({_sc_map[k][1]})" for k in _targets_sc],
        "Distress years score 'lower' due to negative CF-TATA (-5.75 and -9.25).",
    ])
    t45 = rb.add_table(
        "Sanity Check of All Eight Beneish Indices for Bhushan Steel (FY2013, FY2018) and Kingfisher Airlines (FY2008, FY2013)",
        ["Index", "Bhushan FY2013", "Bhushan FY2018", "Kingfisher FY2008", "Kingfisher FY2013", "Implausibility Check & Likely Cause"],
        _sanity_table_rows,
        col_widths_in=[0.77, 0.85, 0.85, 0.88, 0.88, 1.54],
    )
    rb.add_body(
        f"As audited in {t45}, none of the 32 index values across these four firm-years breach the > 10 or < -10 "
        "extreme-magnitude threshold. However, structural accounting distortions are flagged and reported transparently "
        "without altering model outputs: (1) Kingfisher FY2013 exhibits a negative GMI (-0.0405) plus elevated "
        "SGAI (5.6848), LVGI (3.5527), and AQI (3.2139) alongside SGI = 0.0905 because flight revenue collapsed 90.9% "
        "after grounding while overhead and debt stayed high; (2) Bhushan Steel FY2018 (TATA = -0.6615) and Kingfisher "
        "FY2013 (TATA = -1.0256) show deeply negative cash-flow TATA values because large net losses far outweighed "
        "operating cash flow, pushing both distress years into the 'lower' manipulation zone; and (3) Kingfisher "
        "FY2008 compares a 9-month fiscal stub against a 12-month prior year, as flagged in veritas.db."
    )

    rb.add_h2("4.6 Sample Exported PDF Dossier Output")
    f410 = rb.add_figure(SCRATCH_DIR / "bhushan_dossier_p1.png", "Sample Generated ReportLab PDF Dossier for Bhushan Steel (Page 1, FY 2018 Default)", width_inches=5.2)
    rb.add_body(
        f"{f410} demonstrates the exported PDF dossier generated directly by veritas_api/pdf_report.py defaulting to "
        "Bhushan Steel's latest comparable fiscal year (FY 2018), showing unmerged score tables, rendered subscript "
        "glyphs, ratio direction arrows, the Cash-Flow Variant TATA disclosure, and clean event description/date metadata."
    )

    # =========================================================================
    # CHAPTER 5: CONCLUSIONS / RECOMMENDATIONS
    # =========================================================================
    rb.add_chapter_heading(5, "CONCLUSIONS / RECOMMENDATIONS", page_break=True)

    rb.add_h2("5.1 Summary of Findings")
    rb.add_body(
        "I built and verified Veritas as a transparent, deterministic financial-screening system implementing Altman's "
        "(1968) Z-Score and Beneish's (1999) M-Score (with a documented cash-flow variant for TATA) without tuning model "
        "weights, merging outputs, or imputing missing fields. All 53 automated Python tests, all 18 dual-viewport "
        "Playwright + axe-core WCAG AA checks, and 15 consecutive 3D navigation cycles completed with zero errors."
    )

    rb.add_h2("5.2 Honest Limitations")
    rb.add_bullet("Very Small Backtest Sample (N = 6) and Single Control Benchmark: ", "Only five documented distress/controversy cases and one solvent control peer (JSW Steel) reside in events.json. Because only one control company exists, no statistical false-alarm rate can be estimated, and precision, recall, and F1 metrics are intentionally omitted.")
    rb.add_bullet("JSW Steel Control False Positive (Altman FP = 1; Beneish Gray FP = 1): ", "JSW Steel, selected as the solvent manufacturing control, triggered Altman distress flags in FY2017 (Z = 1.76) and FY2020 (Z = 1.41) due to cyclical steel leverage. Under the corrected Beneish formulas, JSW Steel stayed below M > -1.78 (Headline TN = 1) and crossed only into Gray once in FY2022 (M = -2.12, Inclusive FP = 1), underscoring that signals are never verdicts.")
    rb.add_bullet("Divergent Model Blind Spots (Satyam FN vs. Amtek/Cox & Kings): ", "Altman Z scored Satyam Computer Services in the Safe Zone (FY2006 Z = 11.79, FY2007 Z = 11.09, FY2008 Z = 9.21) because management falsified cash balances prior to January 2009; ratio models cannot detect fabricated source inputs reliably. Conversely, Beneish M missed operational debt-distress cases Amtek Auto and Cox & Kings under Headline cutoffs because their accrual patterns did not breach M > -1.78.")
    rb.add_bullet("Bounded Lead Times & 'Any Flagged Year' Asymmetry: ", "Backtest lead times are upper-bounded by each company's earliest available statement year rather than the true start of financial distress (affecting Altman hits Bhushan Steel FY2012, Kingfisher FY2006, Amtek Auto FY2014, Cox & Kings FY2016, and Headline Beneish hits Bhushan FY2013, Kingfisher FY2007, Satyam FY2007). Furthermore, counting any pre-event flagged year as a hit for cases vs. any flagged year over a 10-year span as a false positive for the control introduces multi-year asymmetry favouring detection.")
    rb.add_bullet("DHFL Real Financial Data Not Sourced: ", "Dewan Housing Finance Corporation (DHFL) is included strictly as an NBFC structural-exclusion demonstration with pure nulls ('data pending'); historical NBFC statements were not sourced.")
    rb.add_bullet("Tiny Sector Peer Cohorts, Cash-Flow TATA Variant, and Loss-Making Sensitivity: ", "Same-year sector percentiles operate on cohorts of 1 to 4 entities in veritas.db (making ranks sensitive to single-company additions), and Kingfisher Airlines uses a disclosed COGS proxy (data_quality = 'partial'). Furthermore, TATA uses the cash-flow variant ((Net Profit - CFO) / Total Assets) paired with Beneish's +4.679 weight originally estimated on balance-sheet accruals [2], so computed scores are not strictly comparable to published M-Scores. Loss-making firms can score strongly negative on this variant—for instance, Bhushan Steel FY2018 (M = -5.75) and Kingfisher Airlines FY2013 (M = -9.25) both classify in the 'lower' manipulation zone during acute distress years because Beneish measures earnings manipulation rather than financial distress.")

    rb.add_h2("5.3 Recommendations and Future Work")
    rb.add_body(
        "Future extensions include expanding the Indian sector cohorts using official XBRL regulatory filings so peer "
        "percentiles reflect statistically robust sector distributions, adding Altman's Z'' emerging-market / "
        "non-manufacturing variant alongside domain-specific banking/NBFC health metrics, sourcing real historical "
        "NBFC filings, and adding explicit end-to-end automated backtest checks covering point-in-time filing dates "
        "rather than fiscal period-end dates alone."
    )

    # =========================================================================
    # CHAPTER 6: REFERENCES
    # =========================================================================
    rb.add_chapter_heading(6, "REFERENCES", page_break=True)
    refs = [
        "[1] Altman, E. I. (1968). \"Financial Ratios, Discriminant Analysis and the Prediction of Corporate Bankruptcy.\" The Journal of Finance, Vol. 23, No. 4, pp. 589–609.",
        "[2] Beneish, M. D. (1999). \"The Detection of Earnings Manipulation.\" Financial Analysts Journal, Vol. 55, No. 5, pp. 24–36.",
        "[3] IEEE Std 830-1998, IEEE Recommended Practice for Software Requirements Specifications, Institute of Electrical and Electronics Engineers, 1998.",
        "[4] ISO/IEC/IEEE 29148:2018, Systems and Software Engineering — Life Cycle Processes — Requirements Engineering, International Organization for Standardization, 2018.",
    ]
    for rf in refs:
        p = doc.add_paragraph(style="Normal")
        format_para(p, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.5, space_after=4)
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        set_run_tnr(p.add_run(rf), 12.0)

    # =========================================================================
    # CHAPTER 7: APPENDICES
    # =========================================================================
    rb.add_chapter_heading(7, "APPENDICES", page_break=True)

    rb.add_h2("Appendix 1: Submission Folder Structure")
    rb.add_body(
        "Per Jagran School of Engineering submission guidelines, the project archive is organized into the six "
        "required directories below:"
    )
    for folder, desc in [
        ("Presentation/ ", "Oral defense slide deck (up to 40–50 slides; prepared separately upon request)."),
        ("Documentation/ ", "Final Microsoft Word (.docx) and PDF copies of this B.Tech Major Project Report."),
        ("Source Code/ ", "Full Veritas workspace (veritas_engine/, veritas_api/, veritas_scoring/, loader/, backtest/, frontend/, tests/)."),
        ("Program/ ", "Run scripts / packaged build artifacts (frontend/dist/ and uvicorn launch scripts)."),
        ("Support/ ", "Dependency manifests (requirements.txt, frontend/package.json) and environment setup notes."),
        ("Help/ ", "User manual instructions reproduced in Appendix 4."),
    ]:
        rb.add_bullet(folder, desc)

    rb.add_h2("Appendix 2: Versioned Constants and Coefficients (veritas_engine/constants.py)")
    rb.add_code_block([
        'MODEL_VERSION = "veritas-0.1.0"',
        'ALTMAN_COEFFICIENTS = {',
        '    "X1": 1.2, "X2": 1.4, "X3": 3.3, "X4": 0.6, "X5": 1.0',
        '}',
        'ALTMAN_THRESHOLDS = {"distress_cutoff": 1.81, "safe_cutoff": 2.99}',
        'BENEISH_COEFFICIENTS = {',
        '    "intercept": -4.84, "DSRI": 0.920, "GMI": 0.528, "AQI": 0.404,',
        '    "SGI": 0.892, "DEPI": 0.115, "SGAI": -0.172,',
        '    "LVGI": -0.327, "TATA": 4.679',
        '}',
        'BENEISH_THRESHOLDS = {',
        '    "manipulation_cutoff": -1.78, "gray_lower": -2.22',
        '}',
        'INCOMPATIBLE_ALTMAN_SECTORS = {',
        '    "bank", "banking", "nbfc", "financial_services",',
        '    "insurance", "finance"',
        '}',
    ])

    rb.add_h2("Appendix 3: Full FR and NFR Traceability Matrix with Observed Evidence")
    fr_trace = [
        ["FR-1", "loader/load_screener.py, veritas_api/ingest/screener_csv.py, yfinance_batch.py", "tests/test_loader.py (5/5 PASS), test_screener_csv_upload PASS"],
        ["FR-2", "veritas_api/models.py (CompanyYear), screener_csv.py", "tests/test_loader.py::test_row_counts, test_balance_sheet_identity PASS"],
        ["FR-3", "CompanyYear.source, retrieval_date, fiscal_year, consolidated_or_standalone", "tests/test_api.py::test_get_company_year PASS"],
        ["FR-4", "veritas_engine/altman.py & beneish.py (_is_null)", "test_null_rule_altman, test_null_rule_beneish PASS"],
        ["FR-5", "veritas_api/ingest/ isolated from veritas_engine/", "veritas_engine imports zero ingest/web modules (verified)"],
        ["FR-6", "Company.sector & screener_csv.py sector mapping", "veritas.db companies (manufacturing, airline, technology, services, nbfc)"],
        ["FR-7", "INCOMPATIBLE_ALTMAN_SECTORS gate in altman.py & CompanyProfile.jsx", "test_nbfc_block_altman (7/7), test_nbfc_block_enforced_in_api, DHFL 09_dhfl_profile.png"],
        ["FR-8", "ScoreChip.jsx, CompanyProfile.jsx NBFC notice, pdf_report.py", "09_dhfl_profile.png & 03_company_profile.png verified in Playwright"],
        ["FR-9", "veritas_engine/beneish.py (GMI=0.528, TATA CF variant, DEPI/SGAI/LVGI)", "test_beneish_statement_indices_hand_worked_* & test_beneish_published_worked_example_* PASS"],
        ["FR-10", "beneish.py prior_statement is None & REQUIRED_BENEISH_FIELDS check", "test_beneish_prior_year_none, test_beneish_missing_prior_year PASS"],
        ["FR-11", "veritas_engine/altman.py (X1..X5 weights)", "test_altman_published_worked_example_* (3/3 PASS within 0.01)"],
        ["FR-12", "ScoreResponse schema & enrichment.py", "test_null_score_never_high_quality, test_get_scores_endpoint PASS"],
        ["FR-13", "altman.py & beneish.py 3-state zones", f"veritas.db {total_scores} score rows + test_scoring.py PASS"],
        ["FR-14", "veritas_engine/percentiles.py + enrichment.py", "test_percentile_ratio_table_and_explanation_in_api PASS"],
        ["FR-15", "percentiles.py target_risk = -float(target_score) for altman_z", "test_altman_percentile_flipped_higher_is_riskier PASS"],
        ["FR-16", "ScoreResult per-model rows; separate ScoreChip cards", "test_get_company_details (2 distinct scores/year); 03_company_profile.png"],
        ["FR-17", "explanation.py generate_ratio_table_*", "test_ratio_table_altman_direction_and_effect, beneish PASS; 04_ratio_breakdown.png"],
        ["FR-18", "explanation.py explain_altman & explain_beneish", "test_plain_language_explanations_beginner_and_technical PASS"],
        ["FR-19", "BeginnerTechnicalToggle.jsx & ExplanationPanel.jsx", "Verified via RatioBreakdown.jsx & API explanation.{beginner,technical}"],
        ["FR-20", "HistoryChart.jsx (Recharts + threshold reference lines)", "05_time_travel_3d.png & TimeTravelHistory.jsx"],
        ["FR-21", "RiskTerrain3D.jsx (R3F + SpriteLabel + SceneCleanup)", "05_time_travel_3d.png + 15/15 stress-test renders PASS"],
        ["FR-22", "SectorComparison.jsx & PeerSpace3D.jsx", "06_sector_comparison_3d.png + 15/15 stress-test renders PASS"],
        ["FR-23", "Ledger twin tables inside RiskTerrain3D.jsx & PeerSpace3D.jsx", "Verified in 05_time_travel_3d.png & 06_sector_comparison_3d.png"],
        ["FR-24", "backtest/run_backtest.py, events.json, CaseStudies.jsx", "test_backtest_summary PASS; 07_case_studies_backtest.png"],
        ["FR-25", "events.json JSW Steel (role: control)", "test_backtest_summary total_controls_altman == 1 PASS"],
        ["FR-26", "events.json Satyam (Altman FN=1) & JSW Steel (FP=1)", "test_backtest_summary Altman FN == 1 PASS"],
        ["FR-27", "veritas_api/pdf_report.py & GET /api/companies/{id}/pdf", "test_pdf_report_endpoint PASS + fresh Bhushan dossier PDF verified"],
    ]
    t71 = rb.add_table(
        "Functional Requirements Traceability Matrix (FR-1 through FR-27)",
        ["ID", "Implementing Modules", "Observed Verification Evidence"],
        fr_trace,
        col_widths_in=[0.90, 2.22, 2.65],
        font_size=10.0,
    )
    nfr_trace = [
        ["NFR-1", "test_veritas_engine.py published & hand-worked examples", "8/8 example tests PASS within tolerance"],
        ["NFR-2", "veritas_engine pure deterministic functions", "test_altman_and_beneish_determinism (1,000 iterations) PASS"],
        ["NFR-3", "GET /api/companies* reads local SQLite; yfinance uses BackgroundTasks", "test_yfinance_batch_trigger_non_blocking PASS"],
        ["NFR-4", "yfinance_batch.py exception isolation", "test_source_outage_isolation (mocked HTTP 504 leaves DB intact) PASS"],
        ["NFR-5", "CompanyYear provenance columns + PDF dossier metadata", "test_get_company_year & test_pdf_report_endpoint PASS"],
        ["NFR-6", "veritas_engine/ package decoupled from FastAPI/SQLAlchemy", "Standalone pytest tests/test_veritas_engine.py (27/27 PASS)"],
        ["NFR-7", "Ingest isolation under veritas_api/ingest/", "screener_csv.py & yfinance_batch.py cleanly decoupled"],
        ["NFR-8", "DisclaimerBar.jsx, ScoreChip.jsx, Beginner mode", "03_company_profile.png & test_plain_language_explanations PASS"],
        ["NFR-9", "2D Ledger twins + WCAG AA CSS tokens + aria-labels", "axe_report.json: 0 WCAG 2.0 AA violations at 1440px & 375px"],
        ["NFR-10", "CPU-only execution + SwiftShader headless WebGL", "Verified on 2-core/7.77 GiB machine; stress test 15/15 PASS"],
        ["NFR-11", "MODEL_VERSION = 'veritas-0.1.0' in constants.py & ScoreResult", "test_get_scores_endpoint verifies model_version on every score"],
        ["NFR-12", "DisclaimerBar.jsx, pdf_report.py, explanation.py wording", "Inspected across all 8 screens & Bhushan PDF dossier"],
    ]
    t72 = rb.add_table(
        "Non-Functional Requirements Specification (NFR-1 through NFR-12) Traceability",
        ["ID", "Verification Mechanism", "Observed Evidence"],
        nfr_trace,
        col_widths_in=[0.90, 2.22, 2.65],
        font_size=10.0,
    )
    rb.add_body(f"Tables {t71} and {t72} confirm end-to-end verification across all 39 SRS requirements.")

    rb.add_h2("Appendix 4: User Manual Summary")
    rb.add_code_block([
        "1. Backend Setup & Seed (Windows / Python 3.14):",
        "   venv\\Scripts\\python -m pip install -r requirements.txt",
        "   venv\\Scripts\\python -m veritas_api.seed",
        "   venv\\Scripts\\python -m uvicorn veritas_api.main:app \\",
        "       --host 127.0.0.1 --port 8000",
        "2. Frontend Setup & Launch (Node.js):",
        "   cd frontend && npm install",
        "   npm run dev -- --host 127.0.0.1 --port 5173",
        "3. Automated Verification:",
        "   venv\\Scripts\\pytest tests/ -v",
        "   node frontend/verify_all.mjs all",
    ])

    rb.add_h2("Appendix 5: Sample Exported PDF Dossier Pages (Bhushan Steel)")
    f71 = rb.add_figure(SCRATCH_DIR / "bhushan_dossier_p1.png", "Exported Bhushan Steel PDF Dossier — Page 1 (Summary & Multi-Year Ledger)", width_inches=4.7)
    f72 = rb.add_figure(SCRATCH_DIR / "bhushan_dossier_p2.png", "Exported Bhushan Steel PDF Dossier — Page 2 (Factor Breakdown & Case Study)", width_inches=4.7)
    rb.add_body(f"{f71} and {f72} present the complete two-page audit report exported directly from the backend.")

    rb.add_h2("Appendix 6: Key Code Listings (Selected Excerpts)")
    rb.add_h3("6.1 Gate 1 & Core Scoring (veritas_engine/altman.py)")
    rb.add_code_block([
        "if clean_sector in INCOMPATIBLE_ALTMAN_SECTORS:",
        "    return AltmanResult(",
        "        score=None, zone=None, label='not applicable',",
        "        data_quality=DATA_QUALITY_INCOMPATIBLE,",
        "        status=STATUS_INCOMPATIBLE,",
        "        warnings=['Altman Z-Score is inapplicable to banks/NBFCs.'],",
        "    )",
        "z_score = float(",
        "    coeffs['X1']*x1 + coeffs['X2']*x2 + coeffs['X3']*x3",
        "    + coeffs['X4']*x4 + coeffs['X5']*x5",
        ")",
    ])
    rb.add_h3("6.2 Null-Score Quality Guard (veritas_api/schemas.py)")
    rb.add_code_block([
        "@model_validator(mode='after')",
        "def _enforce_null_score_data_quality(self) -> 'ScoreResponse':",
        "    if self.score is None and self.data_quality == 'high_quality':",
        "        self.data_quality = 'not_computable'",
        "    return self",
    ])
    rb.add_h3("6.3 WebGL Resource Cleanup (frontend/src/components/SceneCleanup.jsx)")
    rb.add_code_block([
        "useEffect(() => {",
        "  return () => {",
        "    scene?.traverse((obj) => { obj.geometry?.dispose(); disposeMaterials(obj.material); });",
        "    gl?.renderLists?.dispose();",
        "  };",
        "}, [gl, scene]);",
    ])

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_DOCX)
    print(f"Saved report DOCX: {OUT_DOCX}")


if __name__ == "__main__":
    main()
