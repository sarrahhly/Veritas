"""
Programmatically verify formatting, margins, fonts, spacing, page numbering,
live fields, caption cross-references, front-matter order, and [CONFIRM] items
on the final DOCX and exported PDF, and render key inspection page PNGs.
"""
import os
import re
from pathlib import Path
from PIL import Image, ImageDraw
import pymupdf
from docx import Document
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
DOCX_PATH = ROOT / "reports" / "Veritas_Major_Project_Report_Sarah_Ali_Dec_2026.docx"
PDF_PATH = ROOT / "reports" / "Veritas_Major_Project_Report_Sarah_Ali_Dec_2026.pdf"
PAGE_IMG_DIR = Path(os.environ.get("VERITAS_REPORT_PAGES_DIR", ROOT / "reports" / "pages"))
PAGE_IMG_DIR.mkdir(parents=True, exist_ok=True)


def check_docx():
    doc = Document(DOCX_PATH)
    print("=== DOCX COMPLIANCE AUDIT ===")
    for i, s in enumerate(doc.sections):
        print(f"Section {i}: w={s.page_width.inches:.2f}\" h={s.page_height.inches:.2f}\" "
              f"top={s.top_margin.inches:.2f}\" bot={s.bottom_margin.inches:.2f}\" "
              f"left={s.left_margin.inches:.2f}\" right={s.right_margin.inches:.2f}\"")
        pg = s._sectPr.find(qn("w:pgNumType"))
        if pg is not None:
            print(f"  pgNumType: fmt={pg.get(qn('w:fmt'))} start={pg.get(qn('w:start'))}")
        else:
            print("  pgNumType: none (unnumbered)")

    non_tnr = []
    line_spacing_issues = []
    h1s, h2s, h3s = [], [], []
    body_sizes = set()
    table_sizes = set()

    for p in doc.paragraphs:
        st = p.style.name
        ls = p.paragraph_format.line_spacing
        if p.text.strip() and ls not in (1.5, None):
            line_spacing_issues.append((st, ls, p.text[:40]))
        if st == "Heading 1" and p.text.strip():
            h1s.append((p.text, p.alignment, [r.font.size.pt if r.font.size else None for r in p.runs], [r.bold for r in p.runs]))
        elif st == "Heading 2" and p.text.strip():
            h2s.append((p.text, p.alignment, [r.font.size.pt if r.font.size else None for r in p.runs], [r.bold for r in p.runs]))
        elif st in ("Heading 3", "Heading 31") and p.text.strip():
            h3s.append((st, p.text, p.alignment, [r.font.size.pt if r.font.size else None for r in p.runs], [r.bold for r in p.runs]))
        elif st == "Normal" and p.text.strip():
            for r in p.runs:
                sz = r.font.size.pt if r.font.size else (p.style.font.size.pt if p.style.font.size else 12.0)
                body_sizes.add(sz)
        for r in p.runs:
            if r.text and r.font.name and r.font.name != "Times New Roman":
                non_tnr.append((st, r.font.name, r.text[:30]))

    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for r in p.runs:
                        if r.font.size:
                            table_sizes.add(r.font.size.pt)
                        if r.text and r.font.name and r.font.name not in ("Times New Roman", "Courier New"):
                            non_tnr.append(("Table", r.font.name, r.text[:30]))

    print(f"H1 count: {len(h1s)} | sample: {h1s[0] if h1s else None}")
    print(f"H2 count: {len(h2s)} | sample: {h2s[0] if h2s else None}")
    print(f"H3 count: {len(h3s)} | sample: {h3s[0] if h3s else None}")
    print(f"Body font sizes (pt): {sorted(body_sizes)}")
    print(f"Table/Code cell font sizes (pt): {sorted(table_sizes)}")
    print(f"Non-TNR (excluding Courier New code blocks) runs: {len(non_tnr)} -> {non_tnr[:5]}")
    print(f"Non-1.5 line spacing paragraphs: {len(line_spacing_issues)} -> {line_spacing_issues[:5]}")

    # Check fields across body and footers
    full_xml = doc.element.xml + "".join(sec.footer._element.xml for sec in doc.sections)
    for fld in ["TOC \\o", 'c "Table"', 'c "Figure"', "SEQ Table", "SEQ Figure", "PAGE", "NUMPAGES"]:
        cnt = full_xml.count(fld)
        print(f"Live field '{fld}': count={cnt}")

    # Check captions & text references
    captions = [p.text.strip() for p in doc.paragraphs if p.style.name == "Caption"]
    body_text = "\n".join(p.text for p in doc.paragraphs if p.style.name != "Caption")
    print(f"Captions count: {len(captions)}")
    unreferenced = []
    for cap in captions:
        m = re.match(r"^(Table|Figure)\s+(\d+\.\d+)", cap)
        if m:
            label = f"{m.group(1)} {m.group(2)}"
            if label not in body_text:
                unreferenced.append(label)
    print(f"Unreferenced captions: {unreferenced}")

    # Audit forbidden strings ([CONFIRM, "5 of 5", GitHub URLs)
    all_texts = [p.text for p in doc.paragraphs]
    for p in doc.paragraphs:
        if "txbxContent" in p._element.xml:
            all_texts.extend(re.findall(r"<w:t[^>]*>([^<]+)</w:t>", p._element.xml))
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                all_texts.append(cell.text)
    joined_all = "\n".join(all_texts)
    confirms = re.findall(r"\[CONFIRM[^\]]*\]", joined_all, flags=re.IGNORECASE)
    five_of_five = re.findall(r"5\s+of\s+5", joined_all, flags=re.IGNORECASE)
    githubs = re.findall(r"github\.com|Repository URL", joined_all, flags=re.IGNORECASE)
    print(f"[CONFIRM] count: {len(confirms)} -> {confirms[:5]}")
    print(f"'5 of 5' count: {len(five_of_five)} -> {five_of_five[:5]}")
    print(f"GitHub/Repository URL mentions: {len(githubs)} -> {githubs[:5]}")


def check_pdf_and_render():
    pdf = pymupdf.open(PDF_PATH)
    print(f"\n=== PDF AUDIT & FULL-PAGE RENDER ===")
    total_pages = len(pdf)
    print(f"Total PDF pages: {total_pages}")

    sizes = set()
    pdf_fonts = set()
    key_pages = {}
    low_content_pages = []
    overflow_warnings = []
    orphan_heading_warnings = []
    all_page_imgs = []

    # Clear old PNGs in PAGE_IMG_DIR
    for old_png in PAGE_IMG_DIR.glob("*.png"):
        old_png.unlink()

    for idx, page in enumerate(pdf):
        pno = idx + 1
        r = page.rect
        sizes.add((round(r.width, 1), round(r.height, 1)))
        for f in page.get_fonts():
            pdf_fonts.add(f[3])
        txt = page.get_text()
        lines = [l.strip() for l in txt.splitlines() if l.strip()]
        non_footer_lines = [l for l in lines if not re.match(r"^Page\s+\d+\s+of\s+\d+$", l)]
        if pno > 5 and len(non_footer_lines) <= 2:
            low_content_pages.append((pno, non_footer_lines))

        # Check horizontal overflow beyond 1" right margin (595.3 - 72 = 523.3 pt; allow small punctuation margin 530 pt)
        for blk in page.get_text("blocks"):
            x0, y0, x1, y1, btxt = blk[:5]
            if x1 > r.width - 52 and btxt.strip():
                overflow_warnings.append((pno, round(x1, 1), btxt.strip()[:45]))

        # Check last non-footer line looks like an orphan H2/H3 heading
        if non_footer_lines:
            last_non_ftr = non_footer_lines[-1]
            if re.match(r"^(\d+\.\d+(\.\d+)?|Appendix\s+\d+:|CHAPTER\s+\d+:)\s+\S", last_non_ftr):
                orphan_heading_warnings.append((pno, last_non_ftr[:60]))

        first_lines = " | ".join(lines[:3])
        last_line = (lines or [""])[-1]
        if idx < 13 or "CHAPTER" in first_lines or "Sanity Check" in txt:
            print(f"  PDF p{pno:02d}: top='{first_lines[:80]}' | bottom='{last_line[:30]}'")

        if idx == 0:
            key_pages["cover"] = pno
        if "ACKNOWLEDGMENT" in txt and "ack" not in key_pages and pno <= 5:
            key_pages["ack"] = pno
        if "CERTIFICATE" in txt and "cert" not in key_pages and pno <= 5:
            key_pages["cert"] = pno
        if "DECLARATION" in txt and "decl" not in key_pages and pno <= 5:
            key_pages["decl"] = pno
        if "ABSTRACT" in txt and "abs" not in key_pages:
            key_pages["abs"] = pno
        if "TABLE OF CONTENTS" in txt and "toc" not in key_pages and pno > 4:
            key_pages["toc"] = pno
        if "LIST OF TABLES" in txt and "lot" not in key_pages and pno > 4:
            key_pages["lot"] = pno
        if "LIST OF FIGURES" in txt and "lof" not in key_pages and pno > 4:
            key_pages["lof"] = pno
        if "CHAPTER 1: INTRODUCTION" in txt and "ch1" not in key_pages and pno > 6:
            key_pages["ch1"] = pno
        if "Figure 3.1:" in txt and "Veritas System Architecture" in txt and "diagram" not in key_pages and pno > 12:
            key_pages["diagram"] = pno
        if "4.5 Sanity Check" in txt and "sanity" not in key_pages and pno > 15:
            key_pages["sanity"] = pno

        # Render EVERY page to PNG for contact sheet & full visual audit
        pix = page.get_pixmap(dpi=120)
        p_out = PAGE_IMG_DIR / f"page_{pno:02d}.png"
        pix.save(p_out)
        all_page_imgs.append((pno, p_out))

    # Build contact sheet of ALL rendered pages (6 columns)
    cols = 6
    thumb_w, thumb_h = 260, 368
    pad = 14
    rows = (len(all_page_imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (thumb_w + pad) + pad, rows * (thumb_h + 24 + pad) + pad), (242, 240, 235))
    draw = ImageDraw.Draw(sheet)
    for i, (pno, p_path) in enumerate(all_page_imgs):
        r_idx, c_idx = divmod(i, cols)
        x = pad + c_idx * (thumb_w + pad)
        y = pad + r_idx * (thumb_h + 24 + pad)
        with Image.open(p_path) as im:
            im_resized = im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            sheet.paste(im_resized, (x, y))
        draw.rectangle([x, y, x + thumb_w - 1, y + thumb_h - 1], outline=(160, 155, 145), width=1)
        draw.text((x + 4, y + thumb_h + 4), f"PDF p.{pno:02d}", fill=(30, 30, 30))
    sheet_path = PAGE_IMG_DIR / "contact_sheet_all_pages.png"
    sheet.save(sheet_path)

    for label, pno in key_pages.items():
        pix = pdf[pno - 1].get_pixmap(dpi=150)
        out_img = PAGE_IMG_DIR / f"key_{label}_p{pno:02d}.png"
        pix.save(out_img)

    print(f"PDF page sizes (pt): {sizes} (A4 = 595.3 x 841.9)")
    print(f"PDF embedded fonts: {sorted(pdf_fonts)}")
    print(f"Key pages found: {key_pages}")
    print(f"Near-empty pages (<=2 non-footer lines after p5): {low_content_pages}")
    print(f"Horizontal right-edge overflow warnings: {overflow_warnings}")
    print(f"Orphan heading warnings: {orphan_heading_warnings}")
    print(f"Rendered all {total_pages} pages + contact sheet -> {sheet_path}")


if __name__ == "__main__":
    check_docx()
    check_pdf_and_render()
