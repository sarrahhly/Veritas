"""
Open generated DOCX in Microsoft Word via COM, update all live fields
(TOC, List of Tables, List of Figures, SEQ captions, Page X of N footers),
save the updated DOCX, and export to PDF.
"""
from pathlib import Path
import time
import win32com.client as win32

ROOT = Path(__file__).resolve().parents[1]
DOCX_PATH = (ROOT / "reports" / "Veritas_Major_Project_Report_Sarah_Ali_Dec_2026.docx").resolve()
PDF_PATH = (ROOT / "reports" / "Veritas_Major_Project_Report_Sarah_Ali_Dec_2026.pdf").resolve()

def main():
    word = win32.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    doc = None
    try:
        doc = word.Documents.Open(str(DOCX_PATH))
        doc.Repaginate()

        # Pass 1: update all story fields (including SEQ captions and footers)
        for sr in doc.StoryRanges:
            sr.Fields.Update()
            nxt = sr.NextStoryRange
            while nxt is not None:
                nxt.Fields.Update()
                nxt = nxt.NextStoryRange

        # Pass 2: update TOC and Tables of Figures (LOT / LOF)
        for toc in doc.TablesOfContents:
            toc.Update()
        for tof in doc.TablesOfFigures:
            tof.Update()

        doc.Repaginate()
        # Final TOC/TOF/Footer sync after pagination stabilizes
        for toc in doc.TablesOfContents:
            toc.Update()
        for tof in doc.TablesOfFigures:
            tof.Update()
        for sec in doc.Sections:
            for ftr in sec.Footers:
                ftr.Range.Fields.Update()

        # Ensure TOC/LOT/LOF paragraphs retain Times New Roman 12pt 1.5 line spacing,
        # and make major chapter entries (TOC 1) bold while sub-headings (TOC 2, TOC 3) and TOF remain normal.
        for toc in doc.TablesOfContents:
            toc.Range.Font.Name = "Times New Roman"
            toc.Range.Font.Size = 12
            toc.Range.ParagraphFormat.LineSpacingRule = 1  # 1.5 lines
            for p in toc.Range.Paragraphs:
                st_name = str(p.Style)
                p.Range.Font.Bold = (-1 if "TOC 1" in st_name else 0)
        for tof in doc.TablesOfFigures:
            tof.Range.Font.Name = "Times New Roman"
            tof.Range.Font.Size = 12
            tof.Range.Font.Bold = 0
            tof.Range.ParagraphFormat.LineSpacingRule = 1  # 1.5 lines

        doc.Save()
        # wdExportFormatPDF = 17
        doc.ExportAsFixedFormat(
            OutputFileName=str(PDF_PATH),
            ExportFormat=17,
            OpenAfterExport=False,
            OptimizeFor=0,
            CreateBookmarks=1,
        )
        print(f"Updated DOCX saved: {DOCX_PATH}")
        print(f"Exported PDF saved: {PDF_PATH} ({PDF_PATH.stat().st_size} bytes)")
    finally:
        if doc is not None:
            doc.Close(SaveChanges=0)
        word.Quit()
        time.sleep(0.5)

if __name__ == "__main__":
    main()
