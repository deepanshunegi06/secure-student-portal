"""Convert the Word report to PDF (no Office needed): docx -> HTML (mammoth)
-> print with headless Chromium (Playwright).

    .venv312/bin/python docs/build/report_to_pdf.py
"""
import re
from pathlib import Path

import mammoth
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parent.parent
SRC = DOCS / "Secure_Student_Portal_Project_Report.docx"
OUT = DOCS / "Secure_Student_Portal_Project_Report.pdf"
FONT = (DOCS.parent / "app" / "static" / "fonts" / "InterVariable.woff2").as_uri()

with SRC.open("rb") as f:
    html = mammoth.convert_to_html(f, style_map="p[style-name='Code Block'] => pre:separator('\\n')").value
html = re.sub(r'<a id="[^"]*"></a>', "", html)  # Word bookmark anchors inside headings

# Cover page = everything before the "Abstract" heading.
cut = html.find("<h1>Abstract</h1>")
cover, body = html[:cut], html[cut:]

# The Word TOC is a field Chromium can't compute; replace it with a chapter list.
body = re.sub(r"<h1>Table of Contents</h1>.*?(?=<h1>1\. Introduction)", "", body, flags=re.S)
toc_items = re.findall(r"<h1>(\d+\.\s[^<]+|References|Appendix[^<]*)</h1>", body)
toc = "<h1 class='toc-h'>Table of Contents</h1><ul class='toc'>" + "".join(
    f"<li>{t}</li>" for t in toc_items) + "</ul>"
abstract_end = body.find("<h1>1. Introduction")
body = body[:abstract_end] + toc + body[abstract_end:]

# Figure / table captions written as italic or bold-grey paragraphs -> style hooks
body = re.sub(r"<p><em>(Figure \d+:[^<]*)</em></p>", r"<p class='cap'>\1</p>", body)
body = re.sub(r"<p><strong>(Table \d+:[^<]*)</strong></p>", r"<p class='tcap'>\1</p>", body)

doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face {{ font-family: Inter; src: url("{FONT}"); font-weight: 100 900; }}
@page {{ size: A4; margin: 20mm 18mm 20mm 18mm; }}
body {{ font-family: Calibri, Inter, sans-serif; font-size: 11pt; line-height: 1.5; color: #1f2937; }}
h1 {{ font-size: 18pt; color: #12234A; break-before: page; margin: 0 0 10pt; }}
h2 {{ font-size: 13.5pt; color: #2A78D6; margin: 16pt 0 6pt; break-after: avoid; }}
h3 {{ font-size: 11.5pt; color: #12234A; margin: 12pt 0 4pt; break-after: avoid; }}
p {{ margin: 0 0 7pt; text-align: justify; }}
ul, ol {{ margin: 0 0 8pt; padding-left: 22pt; }}
li {{ margin-bottom: 3pt; }}
table {{ border-collapse: collapse; width: 100%; margin: 4pt 0 12pt; font-size: 9.5pt; break-inside: auto; }}
tr {{ break-inside: avoid; }}
td, th {{ border: 1px solid #D5DCE6; padding: 4pt 6pt; vertical-align: top; text-align: left; }}
th {{ background: #12234A; color: #fff; font-weight: 700; }}
th p {{ margin: 0; text-align: left; }}
thead {{ display: table-header-group; }}
.cover tr:first-child td {{ background: #12234A; color: #fff; font-weight: 700; }}
table tr:nth-child(even) td {{ background: #F7F9FC; }}
td p {{ margin: 0; text-align: left; }}
img {{ display: block; max-width: 100%; margin: 8pt auto 3pt; border: 1px solid #D5DCE6; }}
p:has(> img) {{ break-inside: avoid; break-after: avoid; }}
.cap {{ text-align: center; font-style: italic; font-size: 9.5pt; color: #5B6577; margin-bottom: 14pt; }}
.tcap {{ font-weight: 700; font-size: 9.5pt; color: #5B6577; margin: 10pt 0 3pt; break-after: avoid; }}
.toc {{ list-style: none; padding-left: 0; }}
.toc li {{ font-size: 12.5pt; margin-bottom: 8pt; border-bottom: 1px dotted #CBD5E1; padding-bottom: 4pt; }}
.cover {{ text-align: center; padding-top: 50mm; height: 250mm; }}
.cover p {{ text-align: center; }}
.cover > p:nth-of-type(1) {{ font-weight: 700; letter-spacing: 3px; color: #2A78D6; font-size: 12pt; }}
.cover > p:nth-of-type(2) {{ font-size: 25pt; font-weight: 700; color: #12234A; line-height: 1.2; margin: 6pt 0 10pt; }}
.cover > p:nth-of-type(3) {{ font-style: italic; color: #5B6577; font-size: 12pt; margin-bottom: 30pt; }}
.cover > p:nth-of-type(4) {{ font-weight: 700; color: #12234A; font-size: 13pt; margin-bottom: 8pt; }}
.cover table {{ width: 75%; margin: 0 auto 30pt; font-size: 11pt; }}
.cover td, .cover th, .cover td p, .cover th p {{ text-align: center; }}
.cover td:nth-child(2) p, .cover th:nth-child(2) p {{ text-align: left; }}
.cover > p:nth-of-type(n+5) {{ font-size: 11.5pt; margin-bottom: 4pt; }}
pre {{ font-family: Menlo, monospace; font-size: 8.3pt; background: #F3F5F9; border: 1px solid #E2E8F0;
       border-radius: 4px; padding: 6pt 8pt; white-space: pre-wrap; word-break: break-word; margin: 4pt 0 10pt; break-inside: avoid; }}
</style></head><body><div class="cover">{cover}</div>{body}</body></html>"""

tmp = DOCS / "build" / "_report.html"
tmp.write_text(doc, encoding="utf-8")
footer = ("<div style='font-size:8px;color:#8a94a6;width:100%;text-align:center;font-family:sans-serif'>"
          "Secure Student Registration and Login Portal &middot; Page <span class='pageNumber'></span></div>")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    pg.goto(tmp.as_uri())
    pg.wait_for_timeout(800)
    pg.pdf(path=str(OUT), format="A4", print_background=True, display_header_footer=True,
           header_template="<div></div>", footer_template=footer,
           margin={"top": "18mm", "bottom": "18mm", "left": "17mm", "right": "17mm"})
    b.close()
tmp.unlink()
print("Wrote", OUT)
