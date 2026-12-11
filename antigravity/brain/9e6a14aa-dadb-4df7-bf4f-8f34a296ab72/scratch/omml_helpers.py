"""Native Microsoft Word OMML (<m:oMath>) equation constructors (ISO/IEC 29500-1 compliant)."""

import xml.etree.ElementTree as ET

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XML_NS = "http://www.w3.org/XML/1998/namespace"

ET.register_namespace("m", M_NS)


def _m(tag, attrib=None):
    el = ET.Element(f"{{{M_NS}}}{tag}")
    if attrib:
        for k, v in attrib.items():
            el.set(f"{{{M_NS}}}{k}", str(v))
    return el


def _w(tag, attrib=None):
    el = ET.Element(f"{{{W_NS}}}{tag}")
    if attrib:
        for k, v in attrib.items():
            el.set(f"{{{W_NS}}}{k}", str(v))
    return el


def _math_w_rPr(sz=19, color="1E293B", italic_ctrl=False):
    rPr = _w("rPr")
    rPr.append(_w("rFonts", {
        "ascii": "Cambria Math",
        "eastAsia": "맑은 고딕",
        "hAnsi": "Cambria Math",
        "cs": "맑은 고딕",
    }))
    if italic_ctrl:
        rPr.append(_w("i"))
    rPr.append(_w("color", {"val": color}))
    rPr.append(_w("sz", {"val": sz}))
    rPr.append(_w("szCs", {"val": sz}))
    rPr.append(_w("lang", {"eastAsia": "ko-KR"}))
    return rPr


def _ctrlPr(sz=19, color="1E293B"):
    cp = _m("ctrlPr")
    cp.append(_math_w_rPr(sz=sz, color=color, italic_ctrl=True))
    return cp


def mr(text, plain=False, sz=19, color="1E293B"):
    """Create an <m:r> math run. plain=True -> upright roman; plain=False -> math italic."""
    r = _m("r")
    if plain:
        mrPr = _m("rPr")
        mrPr.append(_m("sty", {"val": "p"}))
        r.append(mrPr)
    r.append(_math_w_rPr(sz=sz, color=color))
    t = _m("t")
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        t.set(f"{{{XML_NS}}}space", "preserve")
    t.text = text
    r.append(t)
    return r


def msub(base_els, sub_els, sz=19, color="1E293B"):
    """Create <m:sSub> (subscript)."""
    s = _m("sSub")
    pr = _m("sSubPr")
    pr.append(_ctrlPr(sz, color))
    s.append(pr)
    e = _m("e")
    for el in base_els:
        e.append(el)
    s.append(e)
    sub = _m("sub")
    for el in sub_els:
        sub.append(el)
    s.append(sub)
    return s


def msup(base_els, sup_els, sz=19, color="1E293B"):
    """Create <m:sSup> (superscript)."""
    s = _m("sSup")
    pr = _m("sSupPr")
    pr.append(_ctrlPr(sz, color))
    s.append(pr)
    e = _m("e")
    for el in base_els:
        e.append(el)
    s.append(e)
    sup = _m("sup")
    for el in sup_els:
        sup.append(el)
    s.append(sup)
    return s


def mdelim(inner_els, beg="(", end=")", sz=19, color="1E293B"):
    """Create <m:d> delimiter group (parentheses, brackets, norm bars)."""
    d = _m("d")
    pr = _m("dPr")
    if beg != "(":
        pr.append(_m("begChr", {"val": beg}))
    if end != ")":
        pr.append(_m("endChr", {"val": end}))
    pr.append(_ctrlPr(sz, color))
    d.append(pr)
    e = _m("e")
    for el in inner_els:
        e.append(el)
    d.append(e)
    return d


def omath(children):
    om = _m("oMath")
    for ch in children:
        om.append(ch)
    return om


def build_equation(key, sz=19, color="1E293B"):
    """Return a validated native Word <m:oMath> element for the given equation key."""
    r = lambda txt, plain=False: mr(txt, plain=plain, sz=sz, color=color)
    sub = lambda b, s: msub(b, s, sz=sz, color=color)
    sup = lambda b, s: msup(b, s, sz=sz, color=color)
    dl = lambda inner, beg="(", end=")": mdelim(inner, beg=beg, end=end, sz=sz, color=color)

    if key == "delta1":
        return omath([sub([r("δ")], [r("1", plain=True)])])

    if key == "uv_paren":
        return omath([dl([r("u"), r(", ", plain=True), r("v")])])

    if key == "uv":
        return omath([r("u"), r(", ", plain=True), r("v")])

    if key == "XYZ_paren":
        return omath([dl([r("X"), r(", ", plain=True), r("Y"), r(", ", plain=True), r("Z")])])

    if key == "Z":
        return omath([r("Z")])

    if key == "K":
        return omath([r("K")])

    if key == "L":
        return omath([r("L")])

    if key == "R":
        return omath([r("R")])

    if key == "t":
        return omath([r("t")])

    if key == "dx":
        return omath([sub([r("d")], [r("x")])])

    if key == "dy":
        return omath([sub([r("d")], [r("y")])])

    if key == "dz":
        return omath([sub([r("d")], [r("z")])])

    if key == "dZ":
        return omath([r("Δ", plain=True), r("Z")])

    if key == "P1_P2":
        return omath([
            sub([r("P")], [r("1", plain=True)]),
            r(", ", plain=True),
            sub([r("P")], [r("2", plain=True)]),
        ])

    if key == "fx_fy":
        return omath([
            sub([r("f")], [r("x")]),
            r(", ", plain=True),
            sub([r("f")], [r("y")]),
        ])

    if key == "cx_cy":
        return omath([
            sub([r("c")], [r("x")]),
            r(", ", plain=True),
            sub([r("c")], [r("y")]),
        ])

    if key == "norm_P":
        return omath([
            sub([dl([r("P")], beg="‖", end="‖")], [r("2", plain=True)])
        ])

    if key == "backproj":
        # P = Z · K^{-1} [u, v, 1]^T
        vec_t = sup(
            [dl([r("u"), r(", ", plain=True), r("v"), r(", ", plain=True), r("1", plain=True)], beg="[", end="]")],
            [r("T", plain=True)]
        )
        return omath([
            r("P"),
            r("=", plain=True),
            r("Z"),
            r("·", plain=True),
            sup([r("K")], [r("−1", plain=True)]),
            vec_t,
        ])

    if key == "dist_L":
        # L = ||P_2 - P_1||_2
        inner = [
            sub([r("P")], [r("2", plain=True)]),
            r("−", plain=True),
            sub([r("P")], [r("1", plain=True)]),
        ]
        return omath([
            r("L"),
            r("=", plain=True),
            sub([dl(inner, beg="‖", end="‖")], [r("2", plain=True)]),
        ])

    raise ValueError(f"Unknown equation key: {key}")
