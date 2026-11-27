"""Render the .pptx deck to PDF without Office: each slide's shapes (text,
tables, pictures, rectangles, ovals, lines) are drawn as absolutely
positioned HTML at 96 px/in, then printed by headless Chromium.

Built for the shape types used in build_deck.js; placeholder styling
mirrors the layouts defined there.

    .venv312/bin/python docs/build/deck_to_pdf.py
"""
import base64
import html
from pathlib import Path

from lxml import etree
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.util import Emu

DOCS = Path(__file__).resolve().parent.parent
SRC = DOCS / "Secure_Student_Portal_Presentation.pptx"
OUT = DOCS / "Secure_Student_Portal_Presentation.pdf"
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "p": "http://schemas.openxmlformats.org/presentationml/2006/main"}
SCHEME = {"tx1": "1F2937", "dk1": "1F2937", "tx2": "1B2B4B", "dk2": "1B2B4B", "bg1": "FFFFFF", "lt1": "FFFFFF",
          "bg2": "F3F5F8", "lt2": "F3F5F8", "accent1": "1F5FA8", "accent2": "2E7D32", "accent3": "B3261E",
          "accent4": "6B7280", "accent5": "D6E2F3", "accent6": "E5E7EB"}
PX = 96 / 914400  # EMU -> px

# Placeholder defaults per layout (mirrors build_deck.js)
PH = {
    ("TITLE", "title"): dict(size=32, bold=True, color="FFFFFF", anchor="b"),
    ("TITLE", "body"): dict(size=15, bold=False, color="D6E2F3", anchor="t"),
    ("SECTION", "title"): dict(size=36, bold=True, color="FFFFFF", anchor="b"),
    ("SECTION", "body"): dict(size=16, bold=False, color="D6E2F3", anchor="t"),
    ("CONTENT", "title"): dict(size=26, bold=True, color="1B2B4B", anchor="ctr"),
}


def color_of(el):
    """Return (hex, alpha 0-1) from a fill/solidFill-bearing element, or None."""
    if el is None:
        return None
    srgb = el.find(".//a:srgbClr", NS)
    sch = el.find(".//a:schemeClr", NS)
    node = srgb if srgb is not None else sch
    if node is None:
        return None
    hexv = node.get("val") if node is srgb else SCHEME.get(node.get("val"), "000000")
    alpha = node.find("a:alpha", NS)
    a = int(alpha.get("val")) / 100000 if alpha is not None else 1.0
    return hexv, a


def css_color(c):
    if not c:
        return None
    h, a = c
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{a:.3f})"


def text_html(txBody, defaults):
    out = []
    for p in txBody.findall("a:p", NS):
        pPr = p.find("a:pPr", NS)
        algn = pPr.get("algn") if pPr is not None else None
        bullet = pPr is not None and pPr.find("a:buChar", NS) is not None
        spc_after = 0
        if pPr is not None and pPr.find("a:spcAft/a:spcPts", NS) is not None:
            spc_after = int(pPr.find("a:spcAft/a:spcPts", NS).get("val")) / 100
        runs = []
        for r in p:
            tag = etree.QName(r).localname
            if tag == "br":
                runs.append("<br>")
                continue
            if tag not in ("r", "fld"):
                continue
            t = r.find("a:t", NS)
            if t is None or t.text is None:
                continue
            rPr = r.find("a:rPr", NS)
            size = defaults.get("size", 15)
            bold = defaults.get("bold", False)
            italic = False
            col = defaults.get("color", "1F2937")
            font = None
            spacing = 0
            if rPr is not None:
                if rPr.get("sz"):
                    size = int(rPr.get("sz")) / 100
                if rPr.get("b") is not None:
                    bold = rPr.get("b") == "1"
                italic = rPr.get("i") == "1"
                if rPr.get("spc"):
                    spacing = int(rPr.get("spc")) / 100
                c = color_of(rPr.find("a:solidFill", NS))
                if c:
                    col = c[0]
                lat = rPr.find("a:latin", NS)
                if lat is not None:
                    font = lat.get("typeface")
            style = (f"font-size:{size}pt;font-weight:{700 if bold else 400};color:#{col};"
                     f"{'font-style:italic;' if italic else ''}{'letter-spacing:%spt;' % spacing if spacing else ''}"
                     f"{'font-family:%s,monospace;' % html.escape(font) if font and 'Courier' in font else ''}")
            runs.append(f"<span style='{style}'>{html.escape(t.text)}</span>")
        if not runs:
            out.append("<div class='p'>&nbsp;</div>")
            continue
        cls = "p bul" if bullet else "p"
        out.append(f"<div class='{cls}' style='text-align:{ {'ctr': 'center', 'r': 'right'}.get(algn, 'left') };"
                   f"margin-bottom:{spc_after}pt'>{''.join(runs)}</div>")
    return "".join(out)


def box(x, y, w, h, inner="", style=""):
    return (f"<div class='shape' style='left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px;height:{h:.1f}px;{style}'>"
            f"{inner}</div>")


def render_shape(shp, layout_name, slide_no):
    el = shp._element
    x, y, w, h = (shp.left or 0) * PX, (shp.top or 0) * PX, (shp.width or 0) * PX, (shp.height or 0) * PX
    tag = etree.QName(el).localname

    if tag == "pic":
        blob = shp.image.blob
        src = f"data:{shp.image.content_type};base64,{base64.b64encode(blob).decode()}"
        return box(x, y, w, h, f"<img src='{src}' style='width:100%;height:100%;display:block'>")

    if tag == "graphicFrame" and shp.has_table:
        rows = []
        for tr in el.findall(".//a:tr", NS):
            rh = int(tr.get("h")) * PX
            cells = []
            for tc in tr.findall("a:tc", NS):
                tcPr = tc.find("a:tcPr", NS)
                bg = css_color(color_of(tcPr.find("a:solidFill", NS))) if tcPr is not None else None
                cells.append(f"<td style='{'background:%s;' % bg if bg else ''}'>"
                             f"{text_html(tc.find('a:txBody', NS), {'size': 12})}</td>")
            rows.append(f"<tr style='height:{rh:.1f}px'>{''.join(cells)}</tr>")
        cols = "".join(f"<col style='width:{int(g.get('w')) * PX:.1f}px'>" for g in el.findall('.//a:gridCol', NS))
        return box(x, y, w, h, f"<table><colgroup>{cols}</colgroup>{''.join(rows)}</table>", "height:auto")

    if tag in ("sp", "cxnSp"):
        spPr = el.find("p:spPr", NS)
        geom = spPr.find("a:prstGeom", NS) if spPr is not None else None
        prst = geom.get("prst") if geom is not None else "rect"
        style = ""
        fill = spPr.find("a:solidFill", NS) if spPr is not None else None
        if fill is not None:
            style += f"background:{css_color(color_of(fill))};"
        ln = spPr.find("a:ln", NS) if spPr is not None else None
        ln_c = None
        if ln is not None and ln.find("a:noFill", NS) is None:
            ln_c = css_color(color_of(ln.find("a:solidFill", NS)))
            lw = max(1, int(ln.get("w", "9525")) * PX)
        if prst == "line":
            col = ln_c or "#1B2B4B"
            arrow = ln is not None and ln.find("a:tailEnd", NS) is not None
            svg = (f"<svg width='{max(w, 1):.1f}' height='{max(h, 1) + 10:.1f}' style='overflow:visible'>"
                   f"<line x1='0' y1='0' x2='{w:.1f}' y2='{h:.1f}' stroke='{col}' stroke-width='{lw:.1f}'/>"
                   + (f"<polygon points='{w:.1f},0 {w - 7:.1f},-4 {w - 7:.1f},4' fill='{col}'/>" if arrow else "")
                   + "</svg>")
            return box(x, y, w, h, svg, "overflow:visible")
        if ln_c:
            style += f"border:{lw:.1f}px solid {ln_c};box-sizing:border-box;"
        if prst == "ellipse":
            style += "border-radius:50%;"
        elif prst == "roundRect":
            style += "border-radius:8px;"

        inner = ""
        txBody = el.find("p:txBody", NS)
        ph = shp.placeholder_format.type if shp.is_placeholder else None
        defaults = {"size": 15, "color": "1F2937"}
        anchor = "t"
        if shp.is_placeholder:
            key = (layout_name, "title" if "TITLE" in str(ph) else "body")
            defaults = PH.get(key, defaults)
            anchor = defaults.get("anchor", "t")
        if txBody is not None:
            bodyPr = txBody.find("a:bodyPr", NS)
            if bodyPr is not None and bodyPr.get("anchor"):
                anchor = bodyPr.get("anchor")
            ins = [int(bodyPr.get(k, d)) * PX for k, d in (("lIns", 91440), ("tIns", 45720), ("rIns", 91440), ("bIns", 45720))] \
                if bodyPr is not None else [0, 0, 0, 0]
            body = text_html(txBody, defaults)
            if el.find(".//a:fld[@type='slidenum']", NS) is not None:
                body = f"<div class='p' style='text-align:right;font-size:9pt;color:#6B7280'>{slide_no}</div>"
            jc = {"t": "flex-start", "ctr": "center", "b": "flex-end"}.get(anchor, "flex-start")
            inner = (f"<div style='display:flex;flex-direction:column;justify-content:{jc};height:100%;"
                     f"padding:{ins[1]:.1f}px {ins[2]:.1f}px {ins[3]:.1f}px {ins[0]:.1f}px;box-sizing:border-box'>{body}</div>")
        return box(x, y, w, h, inner, style)
    return ""


def render_layout_static(layout, slide_no):
    parts = []
    for shp in layout.shapes:
        if shp.is_placeholder:
            continue
        parts.append(render_shape(shp, layout.name, slide_no))
    # slide number placeholder on layout
    for shp in layout.placeholders:
        if shp._element.find(".//a:fld[@type='slidenum']", NS) is not None:
            parts.append(render_shape(shp, layout.name, slide_no))
    return "".join(parts)


prs = Presentation(str(SRC))
W, H = prs.slide_width * PX, prs.slide_height * PX
pages = []
for i, slide in enumerate(prs.slides, 1):
    layout = slide.slide_layout
    bg = "#1B2B4B" if layout.name in ("TITLE", "SECTION") else "#FFFFFF"
    content = render_layout_static(layout, i) + "".join(render_shape(s, layout.name, i) for s in slide.shapes)
    pages.append(f"<section class='slide' style='background:{bg}'>{content}</section>")

doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: {W:.0f}px {H:.0f}px; margin: 0; }}
html, body {{ margin: 0; padding: 0; }}
body {{ font-family: Calibri, Carlito, "Helvetica Neue", Arial, sans-serif; -webkit-print-color-adjust: exact; }}
.slide {{ position: relative; width: {W:.0f}px; height: {H:.0f}px; overflow: hidden; break-after: page; }}
.shape {{ position: absolute; overflow: visible; }}
.p {{ line-height: 1.15; }}
.bul {{ padding-left: 1.1em; text-indent: -0.8em; }}
.bul::before {{ content: "\\2022"; display: inline-block; width: 0.8em; color: #1F5FA8; }}
table {{ border-collapse: collapse; width: 100%; table-layout: fixed; }}
td {{ border: 0.7px solid #D1D5DB; padding: 3px 7px; vertical-align: middle; }}
</style></head><body>{''.join(pages)}</body></html>"""

tmp = DOCS / "build" / "_deck.html"
tmp.write_text(doc, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": int(W), "height": int(H)})
    pg.goto(tmp.as_uri())
    pg.wait_for_timeout(800)
    pg.pdf(path=str(OUT), width=f"{W:.0f}px", height=f"{H:.0f}px", print_background=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
    b.close()
tmp.unlink()
print("Wrote", OUT, len(pages), "slides")
