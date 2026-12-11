"""Clean OOXML Word (.docx) builder inheriting v12-1 styling with high-DPI image & table support."""

import os
import re
import zipfile
import xml.etree.ElementTree as ET
from PIL import Image
from omml_helpers import build_equation, M_NS

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
XML_NS = "http://www.w3.org/XML/1998/namespace"

ET.register_namespace("w", W_NS)
ET.register_namespace("m", M_NS)
ET.register_namespace("r", R_NS)
ET.register_namespace("wp", WP_NS)
ET.register_namespace("a", A_NS)
ET.register_namespace("pic", PIC_NS)

EQ_TOKEN_RE = re.compile(r"\[\[([A-Za-z0-9_]+)\]\]")

FONT_MAIN = "맑은 고딕"
CONTENT_W = 9648  # twips (A4 11906 - 2*1134 margins ≈ 170mm)


def w_el(tag, attrib=None):
    el = ET.Element(f"{{{W_NS}}}{tag}")
    if attrib:
        for k, v in attrib.items():
            el.set(f"{{{W_NS}}}{k}", str(v))
    return el


def _append_text_run(p, text, sz=19, color="1E293B", bold=False, italic=False, font=FONT_MAIN):
    if not text:
        return None
    r = w_el("r")
    rPr = w_el("rPr")
    rFonts = w_el("rFonts", {"ascii": font, "eastAsia": font, "hAnsi": font, "cs": font})
    rPr.append(rFonts)
    if bold:
        rPr.append(w_el("b"))
    if italic:
        rPr.append(w_el("i"))
    rPr.append(w_el("color", {"val": color}))
    rPr.append(w_el("sz", {"val": sz}))
    rPr.append(w_el("szCs", {"val": sz}))
    rPr.append(w_el("lang", {"eastAsia": "ko-KR"}))
    r.append(rPr)
    parts = text.split("\n")
    for idx, part in enumerate(parts):
        if idx > 0:
            r.append(w_el("br"))
        t = w_el("t")
        if part.startswith(" ") or part.endswith(" ") or "  " in part:
            t.set(f"{{{XML_NS}}}space", "preserve")
        t.text = part
        r.append(t)
    p.append(r)
    return r


def add_run(p, text, sz=19, color="1E293B", bold=False, italic=False, font=FONT_MAIN):
    """Append text runs, automatically converting [[EQ_KEY]] tokens into native Word <m:oMath> equations."""
    if "[[" not in text:
        return _append_text_run(p, text, sz=sz, color=color, bold=bold, italic=italic, font=font)
    pos = 0
    last = None
    for m in EQ_TOKEN_RE.finditer(text):
        if m.start() > pos:
            last = _append_text_run(p, text[pos:m.start()], sz=sz, color=color, bold=bold, italic=italic, font=font)
        eq_color = "1B365D" if color == "1B365D" else "1E293B"
        om = build_equation(m.group(1), sz=sz, color=eq_color)
        p.append(om)
        last = om
        pos = m.end()
    if pos < len(text):
        last = _append_text_run(p, text[pos:], sz=sz, color=color, bold=bold, italic=italic, font=font)
    return last


def make_p(before=0, after=40, line=290, align=None, left=None, hanging=None,
           keep_next=False, keep_lines=False, page_break_before=False, bottom_border=None):
    p = w_el("p")
    pPr = w_el("pPr")
    if page_break_before:
        pPr.append(w_el("pageBreakBefore"))
    if keep_next:
        pPr.append(w_el("keepNext"))
    if keep_lines:
        pPr.append(w_el("keepLines"))
    if bottom_border:
        pBdr = w_el("pBdr")
        pBdr.append(w_el("bottom", {"val": "single", "sz": bottom_border[0], "space": "4", "color": bottom_border[1]}))
        pPr.append(pBdr)
    sp = {"before": before, "after": after, "line": line, "lineRule": "auto"}
    pPr.append(w_el("spacing", sp))
    if left is not None or hanging is not None:
        ind_a = {}
        if left is not None:
            ind_a["left"] = left
        if hanging is not None:
            ind_a["hanging"] = hanging
        pPr.append(w_el("ind", ind_a))
    if align:
        pPr.append(w_el("jc", {"val": align}))
    rPr = w_el("rPr")
    rPr.append(w_el("lang", {"eastAsia": "ko-KR"}))
    pPr.append(rPr)
    p.append(pPr)
    return p


class DocxBuilder:
    def __init__(self, template_docx):
        self.template_docx = template_docx
        self.doc = ET.Element(f"{{{W_NS}}}document")
        self.body = w_el("body")
        self.doc.append(self.body)
        self.images = []  # list of (rId, media_name, src_path)
        self._img_counter = 0

        # Extract sectPr from template so page margins & footer link are identical
        with zipfile.ZipFile(template_docx) as z:
            tmpl_doc = ET.fromstring(z.read("word/document.xml"))
            tmpl_body = tmpl_doc.find(f"{{{W_NS}}}body")
            self.sectPr = tmpl_body.find(f"{{{W_NS}}}sectPr")

    def spacer(self, after=50):
        self.body.append(make_p(before=0, after=after, line=160))

    def add_banner(self, title, subtitle, meta):
        tbl = w_el("tbl")
        tblPr = w_el("tblPr")
        tblPr.append(w_el("tblW", {"w": CONTENT_W, "type": "dxa"}))
        tblPr.append(w_el("jc", {"val": "center"}))
        tbl.append(tblPr)
        grid = w_el("tblGrid")
        grid.append(w_el("gridCol", {"w": CONTENT_W}))
        tbl.append(grid)

        tr = w_el("tr")
        trPr = w_el("trPr")
        trPr.append(w_el("cantSplit"))
        tr.append(trPr)
        tc = w_el("tc")
        tcPr = w_el("tcPr")
        tcPr.append(w_el("tcW", {"w": CONTENT_W, "type": "dxa"}))
        tcPr.append(w_el("shd", {"val": "clear", "color": "auto", "fill": "1B365D"}))
        tcMar = w_el("tcMar")
        for side, val in [("top", 180), ("left", 210), ("bottom", 170), ("right", 210)]:
            tcMar.append(w_el(side, {"w": val, "type": "dxa"}))
        tcPr.append(tcMar)
        tc.append(tcPr)

        p1 = make_p(before=0, after=75, line=270, keep_next=True)
        add_run(p1, title, sz=31, color="FFFFFF", bold=True)
        tc.append(p1)

        p2 = make_p(before=0, after=85, line=260, keep_next=True)
        add_run(p2, subtitle, sz=19, color="DCE6F2", bold=False)
        tc.append(p2)

        p3 = make_p(before=40, after=0, line=240, bottom_border=None)
        pPr = p3.find(f"{{{W_NS}}}pPr")
        pBdr = w_el("pBdr")
        pBdr.append(w_el("top", {"val": "single", "sz": "4", "space": "5", "color": "4A6FA5"}))
        pPr.append(pBdr)
        add_run(p3, meta, sz=17, color="CBD5E1", bold=False)
        tc.append(p3)

        tr.append(tc)
        tbl.append(tr)
        self.body.append(tbl)

    def add_chapter(self, num_str, title, page_break=False):
        p = make_p(before=260 if not page_break else 40, after=115, line=280,
                   keep_next=True, page_break_before=page_break, bottom_border=(10, "1B365D"))
        sep = " " if title.startswith("(") else "  "
        add_run(p, f"{num_str}{sep}", sz=26, color="2C5282", bold=True)
        add_run(p, title, sz=26 if not title.startswith("(") else 20, color="1B365D" if not title.startswith("(") else "475569", bold=not title.startswith("("))
        self.body.append(p)

    def add_subsec(self, title, before=200):
        p = make_p(before=before, after=85, line=270, keep_next=True)
        add_run(p, f"■ {title}", sz=21, color="1E4073", bold=True)
        self.body.append(p)

    def add_minor(self, title, badge=None, badge_color="1B365D", before=140):
        p = make_p(before=before, after=55, line=270, keep_next=True)
        add_run(p, f"▸ {title}", sz=19, color="1B365D", bold=True)
        if badge:
            add_run(p, "   |   ", sz=18, color="94A3B8", bold=False)
            add_run(p, badge, sz=18, color=badge_color, bold=True)
        self.body.append(p)

    def add_qbox(self, q_label, q_text, extra_lines=None):
        tbl = w_el("tbl")
        tblPr = w_el("tblPr")
        tblPr.append(w_el("tblW", {"w": CONTENT_W, "type": "dxa"}))
        tblPr.append(w_el("jc", {"val": "center"}))
        tbl.append(tblPr)
        grid = w_el("tblGrid")
        grid.append(w_el("gridCol", {"w": CONTENT_W}))
        tbl.append(grid)

        tr = w_el("tr")
        trPr = w_el("trPr")
        trPr.append(w_el("cantSplit"))
        tr.append(trPr)

        tc = w_el("tc")
        tcPr = w_el("tcPr")
        tcPr.append(w_el("tcW", {"w": CONTENT_W, "type": "dxa"}))
        tcBdr = w_el("tcBorders")
        tcBdr.append(w_el("left", {"val": "single", "sz": "24", "space": "0", "color": "1B365D"}))
        for side in ("top", "right", "bottom"):
            tcBdr.append(w_el(side, {"val": "single", "sz": "4", "space": "0", "color": "CBD5E1"}))
        tcPr.append(tcBdr)
        tcPr.append(w_el("shd", {"val": "clear", "color": "auto", "fill": "F8FAFC"}))
        tcMar = w_el("tcMar")
        for side, val in [("top", 85), ("left", 145), ("bottom", 85), ("right", 140)]:
            tcMar.append(w_el(side, {"w": val, "type": "dxa"}))
        tcPr.append(tcMar)
        tc.append(tcPr)

        p = make_p(before=10, after=10 if not extra_lines else 40, line=280, keep_next=True)
        add_run(p, f"{q_label} ", sz=19, color="1B365D", bold=True)
        add_run(p, q_text, sz=19, color="1E293B", bold=True)
        tc.append(p)

        if extra_lines:
            for idx, ln in enumerate(extra_lines):
                pe = make_p(before=10, after=10 if idx < len(extra_lines) - 1 else 0,
                            line=265, left=220, keep_next=True)
                add_run(pe, ln, sz=18, color="334155", bold=False)
                tc.append(pe)

        tr.append(tc)
        tbl.append(tr)
        # Small top margin before Q-box
        self.body.append(make_p(before=65, after=0, line=60, keep_next=True))
        self.body.append(tbl)

    def add_answer(self, a_label, text):
        p = make_p(before=85, after=50, line=295, left=340, hanging=340)
        add_run(p, f"{a_label} ", sz=19, color="2563EB", bold=True)
        add_run(p, text, sz=19, color="1E293B", bold=True)
        self.body.append(p)

    def add_bullet(self, label, text, after=40):
        p = make_p(before=22, after=after, line=290, left=440, hanging=170)
        if label:
            add_run(p, f"• {label}: ", sz=19, color="1E293B", bold=True)
            add_run(p, text, sz=19, color="334155", bold=False)
        else:
            add_run(p, "• ", sz=19, color="1E4073", bold=True)
            add_run(p, text, sz=19, color="334155", bold=False)
        self.body.append(p)

    def add_subbullet(self, marker, label, text, after=32):
        p = make_p(before=16, after=after, line=285, left=660, hanging=200)
        if label:
            add_run(p, f"{marker} {label}: ", sz=18, color="1E4073", bold=True)
            add_run(p, text, sz=18, color="334155", bold=False)
        else:
            add_run(p, f"{marker} ", sz=18, color="1E4073", bold=True)
            add_run(p, text, sz=18, color="334155", bold=False)
        self.body.append(p)

    def add_note(self, text, before=20, after=55):
        p = make_p(before=before, after=after, line=265, left=200)
        add_run(p, text, sz=17, color="64748B", bold=False)
        self.body.append(p)

    def add_callout(self, title, items, fill="EFF6FF", accent="2563EB", border="BFDBFE"):
        tbl = w_el("tbl")
        tblPr = w_el("tblPr")
        tblPr.append(w_el("tblW", {"w": CONTENT_W, "type": "dxa"}))
        tblPr.append(w_el("jc", {"val": "center"}))
        tbl.append(tblPr)
        grid = w_el("tblGrid")
        grid.append(w_el("gridCol", {"w": CONTENT_W}))
        tbl.append(grid)

        tr = w_el("tr")
        trPr = w_el("trPr")
        trPr.append(w_el("cantSplit"))
        tr.append(trPr)

        tc = w_el("tc")
        tcPr = w_el("tcPr")
        tcPr.append(w_el("tcW", {"w": CONTENT_W, "type": "dxa"}))
        tcBdr = w_el("tcBorders")
        tcBdr.append(w_el("left", {"val": "single", "sz": "24", "space": "0", "color": accent}))
        for side in ("top", "right", "bottom"):
            tcBdr.append(w_el(side, {"val": "single", "sz": "4", "space": "0", "color": border}))
        tcPr.append(tcBdr)
        tcPr.append(w_el("shd", {"val": "clear", "color": "auto", "fill": fill}))
        tcMar = w_el("tcMar")
        for side, val in [("top", 95), ("left", 160), ("bottom", 95), ("right", 150)]:
            tcMar.append(w_el(side, {"w": val, "type": "dxa"}))
        tcPr.append(tcMar)
        tc.append(tcPr)

        pt = make_p(before=0, after=55, line=270, keep_next=True)
        add_run(pt, title, sz=19, color="1B365D", bold=True)
        tc.append(pt)

        for idx, it in enumerate(items):
            is_last = idx == len(items) - 1
            pi = make_p(before=12, after=0 if is_last else 32, line=280, left=200, hanging=160)
            if isinstance(it, tuple):
                lbl, body = it
                add_run(pi, f"• {lbl}: ", sz=18, color="1E293B", bold=True)
                add_run(pi, body, sz=18, color="334155", bold=False)
            else:
                add_run(pi, it, sz=18, color="334155", bold=False)
            tc.append(pi)

        tr.append(tc)
        tbl.append(tr)
        self.body.append(make_p(before=40, after=0, line=40))
        self.body.append(tbl)
        self.body.append(make_p(before=0, after=50, line=40))

    def add_table(self, headers, rows, col_widths, alignments=None, highlight_rows=None, sz=16):
        assert len(headers) == len(col_widths)
        assert abs(sum(col_widths) - CONTENT_W) <= 40, f"Width sum {sum(col_widths)} != {CONTENT_W}"
        highlight_rows = highlight_rows or set()

        tbl = w_el("tbl")
        tblPr = w_el("tblPr")
        tblPr.append(w_el("tblW", {"w": sum(col_widths), "type": "dxa"}))
        tblPr.append(w_el("jc", {"val": "center"}))
        tblBdr = w_el("tblBorders")
        tblBdr.append(w_el("top", {"val": "single", "sz": "8", "space": "0", "color": "1B365D"}))
        tblBdr.append(w_el("bottom", {"val": "single", "sz": "8", "space": "0", "color": "1B365D"}))
        tblBdr.append(w_el("insideH", {"val": "single", "sz": "4", "space": "0", "color": "CBD5E1"}))
        tblBdr.append(w_el("insideV", {"val": "single", "sz": "4", "space": "0", "color": "E2E8F0"}))
        tblBdr.append(w_el("left", {"val": "none"}))
        tblBdr.append(w_el("right", {"val": "none"}))
        tblPr.append(tblBdr)
        tbl.append(tblPr)

        grid = w_el("tblGrid")
        for cw in col_widths:
            grid.append(w_el("gridCol", {"w": cw}))
        tbl.append(grid)

        # Header row
        tr_h = w_el("tr")
        trPr = w_el("trPr")
        trPr.append(w_el("cantSplit"))
        trPr.append(w_el("tblHeader"))
        tr_h.append(trPr)
        for j, htxt in enumerate(headers):
            tc = w_el("tc")
            tcPr = w_el("tcPr")
            tcPr.append(w_el("tcW", {"w": col_widths[j], "type": "dxa"}))
            tcPr.append(w_el("shd", {"val": "clear", "color": "auto", "fill": "1B365D"}))
            tcMar = w_el("tcMar")
            for side, val in [("top", 75), ("left", 85), ("bottom", 75), ("right", 85)]:
                tcMar.append(w_el(side, {"w": val, "type": "dxa"}))
            tcPr.append(tcMar)
            tcPr.append(w_el("vAlign", {"val": "center"}))
            tc.append(tcPr)
            p = make_p(before=0, after=0, line=245, align="center", keep_next=True)
            add_run(p, htxt, sz=sz, color="FFFFFF", bold=True)
            tc.append(p)
            tr_h.append(tc)
        tbl.append(tr_h)

        # Data rows
        for r_idx, rdata in enumerate(rows):
            tr = w_el("tr")
            trPr = w_el("trPr")
            trPr.append(w_el("cantSplit"))
            tr.append(trPr)
            is_hi = r_idx in highlight_rows
            fill = "EFF6FF" if is_hi else ("F8FAFC" if r_idx % 2 == 1 else "FFFFFF")
            for j, cell in enumerate(rdata):
                tc = w_el("tc")
                tcPr = w_el("tcPr")
                tcPr.append(w_el("tcW", {"w": col_widths[j], "type": "dxa"}))
                tcPr.append(w_el("shd", {"val": "clear", "color": "auto", "fill": fill}))
                tcMar = w_el("tcMar")
                for side, val in [("top", 65), ("left", 85), ("bottom", 65), ("right", 85)]:
                    tcMar.append(w_el(side, {"w": val, "type": "dxa"}))
                tcPr.append(tcMar)
                tcPr.append(w_el("vAlign", {"val": "center"}))
                tc.append(tcPr)

                al = alignments[j] if alignments and j < len(alignments) else "left"
                p = make_p(before=0, after=0, line=255, align=al)
                # Cell can be str or (bold_prefix, rest) or dict
                if isinstance(cell, tuple):
                    b_txt, r_txt = cell
                    add_run(p, b_txt, sz=sz, color="1B365D" if is_hi or j == 0 else "1E293B", bold=True)
                    if r_txt:
                        add_run(p, r_txt, sz=sz, color="334155", bold=False)
                else:
                    add_run(p, str(cell), sz=sz,
                            color="1B365D" if (j == 0 and is_hi) else "1E293B",
                            bold=(j == 0))
                tc.append(p)
                tr.append(tc)
            tbl.append(tr)

        self.body.append(make_p(before=35, after=0, line=35))
        self.body.append(tbl)
        self.body.append(make_p(before=0, after=55, line=40))

    def add_image(self, img_path, caption, width_mm=168):
        self._img_counter += 1
        rId = f"rIdImg{self._img_counter}"
        media_name = f"chart_{self._img_counter}.png"
        self.images.append((rId, media_name, img_path))

        with Image.open(img_path) as im:
            px_w, px_h = im.size
        cx = int(width_mm * 36000)  # 1 mm = 36000 EMU
        cy = int(cx * (px_h / px_w))

        p = make_p(before=60, after=25, line=240, align="center", keep_next=True)
        r = w_el("r")
        drawing = w_el("drawing")
        inline = ET.SubElement(drawing, f"{{{WP_NS}}}inline",
                               {"distT": "0", "distB": "0", "distL": "0", "distR": "0"})
        ET.SubElement(inline, f"{{{WP_NS}}}extent", {"cx": str(cx), "cy": str(cy)})
        ET.SubElement(inline, f"{{{WP_NS}}}effectExtent", {"l": "0", "t": "0", "r": "0", "b": "0"})
        ET.SubElement(inline, f"{{{WP_NS}}}docPr",
                      {"id": str(100 + self._img_counter), "name": f"Chart {self._img_counter}"})
        cNvPr = ET.SubElement(inline, f"{{{WP_NS}}}cNvGraphicFramePr")
        ET.SubElement(cNvPr, f"{{{A_NS}}}graphicFrameLocks", {"noChangeAspect": "1"})

        graphic = ET.SubElement(inline, f"{{{A_NS}}}graphic")
        gdata = ET.SubElement(graphic, f"{{{A_NS}}}graphicData",
                              {"uri": "http://schemas.openxmlformats.org/drawingml/2006/picture"})
        pic = ET.SubElement(gdata, f"{{{PIC_NS}}}pic")
        nvPicPr = ET.SubElement(pic, f"{{{PIC_NS}}}nvPicPr")
        ET.SubElement(nvPicPr, f"{{{PIC_NS}}}cNvPr",
                      {"id": str(200 + self._img_counter), "name": media_name})
        ET.SubElement(nvPicPr, f"{{{PIC_NS}}}cNvPicPr")

        blipFill = ET.SubElement(pic, f"{{{PIC_NS}}}blipFill")
        ET.SubElement(blipFill, f"{{{A_NS}}}blip", {f"{{{R_NS}}}embed": rId})
        stretch = ET.SubElement(blipFill, f"{{{A_NS}}}stretch")
        ET.SubElement(stretch, f"{{{A_NS}}}fillRect")

        spPr = ET.SubElement(pic, f"{{{PIC_NS}}}spPr")
        xfrm = ET.SubElement(spPr, f"{{{A_NS}}}xfrm")
        ET.SubElement(xfrm, f"{{{A_NS}}}off", {"x": "0", "y": "0"})
        ET.SubElement(xfrm, f"{{{A_NS}}}ext", {"cx": str(cx), "cy": str(cy)})
        prstGeom = ET.SubElement(spPr, f"{{{A_NS}}}prstGeom", {"prst": "rect"})
        ET.SubElement(prstGeom, f"{{{A_NS}}}avLst")

        r.append(drawing)
        p.append(r)
        self.body.append(p)

        if caption:
            pc = make_p(before=0, after=75, line=245, align="center")
            add_run(pc, caption, sz=16, color="475569", bold=False)
            self.body.append(pc)

    def add_ref(self, num, text):
        p = make_p(before=18, after=32, line=265, left=380, hanging=380)
        add_run(p, f"[{num}] ", sz=17, color="1B365D", bold=True)
        add_run(p, text, sz=17, color="334155", bold=False)
        self.body.append(p)

    def save(self, out_path):
        # Append sectPr at end of body
        if self.sectPr is not None:
            self.body.append(self.sectPr)

        doc_bytes = ET.tostring(self.doc, encoding="utf-8", xml_declaration=True)

        with zipfile.ZipFile(self.template_docx, "r") as zin, \
             zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                name = item.filename
                data = zin.read(name)
                if name == "word/document.xml":
                    zout.writestr(name, doc_bytes)
                elif name == "[Content_Types].xml":
                    txt = data.decode("utf-8")
                    if 'Extension="png"' not in txt:
                        txt = txt.replace(
                            "</Types>",
                            '<Default Extension="png" ContentType="image/png"/></Types>'
                        )
                    zout.writestr(name, txt.encode("utf-8"))
                elif name == "word/_rels/document.xml.rels":
                    txt = data.decode("utf-8")
                    extra = "".join(
                        f'<Relationship Id="{rId}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{mname}"/>'
                        for rId, mname, _ in self.images
                    )
                    txt = txt.replace("</Relationships>", f"{extra}</Relationships>")
                    zout.writestr(name, txt.encode("utf-8"))
                else:
                    zout.writestr(item, data)

            for _, mname, src_path in self.images:
                with open(src_path, "rb") as imgf:
                    zout.writestr(f"word/media/{mname}", imgf.read())

        print(f"Saved DOCX: {out_path} ({os.path.getsize(out_path):,} bytes)")
