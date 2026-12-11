#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build '순천향대학교 연구 개발에 대한 문의사항 답변서_v10.docx'
using v9.docx as the exact visual/style/media/math template.
"""

import copy
import os
import zipfile
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XML_NS = "http://www.w3.org/XML/1998/namespace"
W = f"{{{W_NS}}}"
M = f"{{{M_NS}}}"

SRC_DOCX = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v9.docx"
DST_DOCX = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v10.docx"

FONT = "맑은 고딕"
NAVY = "1B365D"
NAVY_H2 = "1E4073"
BLUE_H1 = "2C5282"
BLUE_ACCENT = "2563EB"
TEXT_DARK = "1E293B"
TEXT_SLATE = "475569"
BORDER_SLATE = "CBD5E1"
BORDER_Q = "64748B"
BORDER_LIGHT = "E2E8F0"
SHD_Q = "F8FAFC"
SHD_ALT = "F8FAFC"
WHITE = "FFFFFF"


def el(tag, attrib=None, ns=W):
    return etree.Element(f"{ns}{tag}", attrib or {})


def sub(parent, tag, attrib=None, ns=W):
    return etree.SubElement(parent, f"{ns}{tag}", attrib or {})


def make_rpr(sz=19, color=TEXT_DARK, bold=False, italic=False):
    rpr = el("rPr")
    sub(rpr, "rFonts", {
        f"{W}ascii": FONT,
        f"{W}eastAsia": FONT,
        f"{W}hAnsi": FONT,
        f"{W}cs": FONT,
    })
    if bold:
        sub(rpr, "b")
    if italic:
        sub(rpr, "i")
    sub(rpr, "color", {f"{W}val": color})
    sub(rpr, "sz", {f"{W}val": str(sz)})
    sub(rpr, "szCs", {f"{W}val": str(sz)})
    sub(rpr, "lang", {f"{W}eastAsia": "ko-KR"})
    return rpr


def make_run(text, sz=19, color=TEXT_DARK, bold=False, italic=False):
    r = el("r")
    r.append(make_rpr(sz=sz, color=color, bold=bold, italic=italic))
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        if idx > 0:
            sub(r, "br")
        t = sub(r, "t")
        t.set(f"{{{XML_NS}}}space", "preserve")
        t.text = line
    return r


def make_empty_p(after=40, before=0):
    p = el("p")
    ppr = sub(p, "pPr")
    sub(ppr, "spacing", {f"{W}before": str(before), f"{W}after": str(after), f"{W}line": "160", f"{W}lineRule": "auto"})
    return p


def make_page_break():
    p = el("p")
    r = sub(p, "r")
    sub(r, "br", {f"{W}type": "page"})
    return p


def make_h1(num_str, title_str, page_break=False):
    p = el("p")
    ppr = sub(p, "pPr")
    if page_break:
        sub(ppr, "pageBreakBefore")
    sub(ppr, "keepNext")
    pbdr = sub(ppr, "pBdr")
    sub(pbdr, "bottom", {f"{W}val": "single", f"{W}sz": "10", f"{W}space": "4", f"{W}color": NAVY})
    sub(ppr, "spacing", {f"{W}before": "280", f"{W}after": "110"})
    if num_str:
        p.append(make_run(f"{num_str}  ", sz=26, color=BLUE_H1, bold=True))
    p.append(make_run(title_str, sz=26, color=NAVY, bold=True))
    return p


def make_h2(title_str):
    p = el("p")
    ppr = sub(p, "pPr")
    sub(ppr, "keepNext")
    sub(ppr, "spacing", {f"{W}before": "200", f"{W}after": "90"})
    p.append(make_run(f"■ {title_str}", sz=21, color=NAVY_H2, bold=True))
    return p


def make_subhead(title_str, tag_str=None, compact=False):
    p = el("p")
    ppr = sub(p, "pPr")
    sub(ppr, "keepNext")
    pbdr = sub(ppr, "pBdr")
    sub(pbdr, "bottom", {f"{W}val": "single", f"{W}sz": "6", f"{W}space": "3", f"{W}color": BORDER_SLATE})
    sub(ppr, "spacing", {
        f"{W}before": "110" if compact else "160",
        f"{W}after": "45" if compact else "60",
        f"{W}line": "260" if compact else "280",
        f"{W}lineRule": "auto",
    })
    p.append(make_run("▸ ", sz=19, color=BLUE_ACCENT, bold=True))
    p.append(make_run(title_str, sz=19, color=NAVY, bold=True))
    if tag_str:
        p.append(make_run(f"   |   {tag_str}", sz=18, color=TEXT_SLATE, bold=True))
    return p


def make_q_box(q_label, q_text):
    tbl = el("tbl")
    tblPr = sub(tbl, "tblPr")
    sub(tblPr, "tblW", {f"{W}w": "0", f"{W}type": "auto"})
    sub(tblPr, "jc", {f"{W}val": "center"})
    sub(tblPr, "tblLook", {
        f"{W}val": "04A0", f"{W}firstRow": "1", f"{W}lastRow": "0",
        f"{W}firstColumn": "1", f"{W}lastColumn": "0", f"{W}noHBand": "0", f"{W}noVBand": "1",
    })
    grid = sub(tbl, "tblGrid")
    sub(grid, "gridCol", {f"{W}w": "9648"})
    tr = sub(tbl, "tr")
    trPr = sub(tr, "trPr")
    sub(trPr, "cantSplit")
    sub(trPr, "jc", {f"{W}val": "center"})
    tc = sub(tr, "tc")
    tcPr = sub(tc, "tcPr")
    sub(tcPr, "tcW", {f"{W}w": "9648", f"{W}type": "dxa"})
    borders = sub(tcPr, "tcBorders")
    sub(borders, "top", {f"{W}val": "single", f"{W}sz": "4", f"{W}space": "0", f"{W}color": BORDER_SLATE})
    sub(borders, "left", {f"{W}val": "single", f"{W}sz": "18", f"{W}space": "0", f"{W}color": BORDER_Q})
    sub(borders, "bottom", {f"{W}val": "single", f"{W}sz": "4", f"{W}space": "0", f"{W}color": BORDER_SLATE})
    sub(borders, "right", {f"{W}val": "single", f"{W}sz": "4", f"{W}space": "0", f"{W}color": BORDER_SLATE})
    sub(tcPr, "shd", {f"{W}val": "clear", f"{W}color": "auto", f"{W}fill": SHD_Q})
    mar = sub(tcPr, "tcMar")
    sub(mar, "top", {f"{W}w": "85", f"{W}type": "dxa"})
    sub(mar, "left", {f"{W}w": "140", f"{W}type": "dxa"})
    sub(mar, "bottom", {f"{W}w": "85", f"{W}type": "dxa"})
    sub(mar, "right", {f"{W}w": "140", f"{W}type": "dxa"})
    p = sub(tc, "p")
    ppr = sub(p, "pPr")
    sub(ppr, "keepNext")
    sub(ppr, "spacing", {f"{W}before": "20", f"{W}after": "20", f"{W}line": "280", f"{W}lineRule": "auto"})
    if q_label:
        p.append(make_run(f"{q_label} ", sz=19, color=NAVY, bold=True))
    p.append(make_run(q_text, sz=19, color=TEXT_DARK, bold=True))
    return tbl


def make_a_lead(a_label, a_text):
    p = el("p")
    ppr = sub(p, "pPr")
    sub(ppr, "spacing", {f"{W}before": "90", f"{W}after": "45", f"{W}line": "290", f"{W}lineRule": "auto"})
    sub(ppr, "ind", {f"{W}left": "320", f"{W}hanging": "320"})
    p.append(make_run(f"{a_label} ", sz=19, color=BLUE_ACCENT, bold=True))
    p.append(make_run(a_text, sz=19, color=TEXT_DARK, bold=True))
    return p


def make_bullet(title, body_text, compact=False):
    p = el("p")
    ppr = sub(p, "pPr")
    sub(ppr, "spacing", {
        f"{W}before": "15" if compact else "25",
        f"{W}after": "25" if compact else "38",
        f"{W}line": "260" if compact else "290",
        f"{W}lineRule": "auto",
    })
    sub(ppr, "ind", {f"{W}left": "440", f"{W}hanging": "160"})
    sz = 18 if compact else 19
    p.append(make_run("• ", sz=sz, color=TEXT_SLATE, bold=True))
    if title:
        p.append(make_run(f"{title}: ", sz=sz, color=NAVY, bold=True))
    p.append(make_run(body_text, sz=sz, color=TEXT_DARK, bold=False))
    return p


def make_sub_bullet(marker, title, body_text, compact=False):
    p = el("p")
    ppr = sub(p, "pPr")
    sub(ppr, "spacing", {
        f"{W}before": "12" if compact else "18",
        f"{W}after": "22" if compact else "32",
        f"{W}line": "255" if compact else "285",
        f"{W}lineRule": "auto",
    })
    sub(ppr, "ind", {f"{W}left": "700", f"{W}hanging": "220"})
    sz = 18 if compact else 19
    p.append(make_run(f"{marker} ", sz=sz, color=BLUE_ACCENT, bold=True))
    if title:
        p.append(make_run(f"{title}: ", sz=sz, color=NAVY, bold=True))
    p.append(make_run(body_text, sz=sz, color=TEXT_DARK, bold=False))
    return p


def make_sub_sub_bullet(marker, title, body_text):
    p = el("p")
    ppr = sub(p, "pPr")
    sub(ppr, "spacing", {f"{W}before": "15", f"{W}after": "25", f"{W}line": "280", f"{W}lineRule": "auto"})
    sub(ppr, "ind", {f"{W}left": "960", f"{W}hanging": "220"})
    p.append(make_run(f"{marker} ", sz=18, color=TEXT_SLATE, bold=True))
    if title:
        p.append(make_run(f"{title}: ", sz=18, color=NAVY, bold=True))
    p.append(make_run(body_text, sz=18, color=TEXT_DARK, bold=False))
    return p


def make_mixed_p(parts, indent_left=440, hanging=160, before=25, after=38):
    """parts is a list of tuples ('text', str, sz, color, bold) or ('xml', etree.Element)"""
    p = el("p")
    ppr = sub(p, "pPr")
    sub(ppr, "spacing", {f"{W}before": str(before), f"{W}after": str(after), f"{W}line": "290", f"{W}lineRule": "auto"})
    sub(ppr, "ind", {f"{W}left": str(indent_left), f"{W}hanging": str(hanging)})
    for item in parts:
        if item[0] == "text":
            _, txt, sz, color, bold = item
            p.append(make_run(txt, sz=sz, color=color, bold=bold))
        elif item[0] == "xml":
            p.append(copy.deepcopy(item[1]))
    return p


def make_table(headers, rows, col_widths, alignments=None, font_sz=17, compact=False):
    """Create a styled data table with total width = sum(col_widths) (typically 9648)."""
    tbl = el("tbl")
    tblPr = sub(tbl, "tblPr")
    sub(tblPr, "tblW", {f"{W}w": "0", f"{W}type": "auto"})
    sub(tblPr, "jc", {f"{W}val": "center"})
    borders = sub(tblPr, "tblBorders")
    sub(borders, "top", {f"{W}val": "single", f"{W}sz": "8", f"{W}space": "0", f"{W}color": NAVY})
    sub(borders, "bottom", {f"{W}val": "single", f"{W}sz": "8", f"{W}space": "0", f"{W}color": NAVY})
    sub(borders, "insideH", {f"{W}val": "single", f"{W}sz": "4", f"{W}space": "0", f"{W}color": BORDER_SLATE})
    sub(borders, "insideV", {f"{W}val": "single", f"{W}sz": "4", f"{W}space": "0", f"{W}color": BORDER_LIGHT})
    sub(tblPr, "tblLook", {
        f"{W}val": "04A0", f"{W}firstRow": "1", f"{W}lastRow": "0",
        f"{W}firstColumn": "1", f"{W}lastColumn": "0", f"{W}noHBand": "0", f"{W}noVBand": "1",
    })
    grid = sub(tbl, "tblGrid")
    for w in col_widths:
        sub(grid, "gridCol", {f"{W}w": str(w)})

    pad_v = "55" if compact else "70"
    pad_h = "75" if compact else "85"

    # Header row
    tr = sub(tbl, "tr")
    trPr = sub(tr, "trPr")
    sub(trPr, "cantSplit")
    sub(trPr, "tblHeader")
    sub(trPr, "jc", {f"{W}val": "center"})
    for idx, h in enumerate(headers):
        tc = sub(tr, "tc")
        tcPr = sub(tc, "tcPr")
        sub(tcPr, "tcW", {f"{W}w": str(col_widths[idx]), f"{W}type": "dxa"})
        sub(tcPr, "shd", {f"{W}val": "clear", f"{W}color": "auto", f"{W}fill": NAVY})
        mar = sub(tcPr, "tcMar")
        sub(mar, "top", {f"{W}w": pad_v, f"{W}type": "dxa"})
        sub(mar, "left", {f"{W}w": pad_h, f"{W}type": "dxa"})
        sub(mar, "bottom", {f"{W}w": pad_v, f"{W}type": "dxa"})
        sub(mar, "right", {f"{W}w": pad_h, f"{W}type": "dxa"})
        sub(tcPr, "vAlign", {f"{W}val": "center"})
        p = sub(tc, "p")
        ppr = sub(p, "pPr")
        sub(ppr, "spacing", {f"{W}after": "0", f"{W}line": "250", f"{W}lineRule": "auto"})
        sub(ppr, "jc", {f"{W}val": "center"})
        p.append(make_run(h, sz=font_sz, color=WHITE, bold=True))

    # Data rows
    for r_idx, row in enumerate(rows):
        tr = sub(tbl, "tr")
        trPr = sub(tr, "trPr")
        sub(trPr, "cantSplit")
        sub(trPr, "jc", {f"{W}val": "center"})
        fill = SHD_ALT if (r_idx % 2 == 1) else WHITE
        for c_idx, cell_val in enumerate(row):
            tc = sub(tr, "tc")
            tcPr = sub(tc, "tcPr")
            sub(tcPr, "tcW", {f"{W}w": str(col_widths[c_idx]), f"{W}type": "dxa"})
            sub(tcPr, "shd", {f"{W}val": "clear", f"{W}color": "auto", f"{W}fill": fill})
            mar = sub(tcPr, "tcMar")
            sub(mar, "top", {f"{W}w": pad_v, f"{W}type": "dxa"})
            sub(mar, "left", {f"{W}w": pad_h, f"{W}type": "dxa"})
            sub(mar, "bottom", {f"{W}w": pad_v, f"{W}type": "dxa"})
            sub(mar, "right", {f"{W}w": pad_h, f"{W}type": "dxa"})
            sub(tcPr, "vAlign", {f"{W}val": "center"})
            p = sub(tc, "p")
            ppr = sub(p, "pPr")
            sub(ppr, "spacing", {f"{W}after": "0", f"{W}line": "260", f"{W}lineRule": "auto"})
            align = alignments[c_idx] if alignments else ("center" if c_idx == 0 else "left")
            sub(ppr, "jc", {f"{W}val": align})
            if isinstance(cell_val, etree._Element):
                p.append(copy.deepcopy(cell_val))
            elif isinstance(cell_val, list):
                for item in cell_val:
                    if isinstance(item, etree._Element):
                        p.append(copy.deepcopy(item))
                    else:
                        p.append(make_run(str(item), sz=font_sz, color=TEXT_DARK, bold=(c_idx == 0)))
            else:
                p.append(make_run(str(cell_val), sz=font_sz, color=NAVY if c_idx == 0 else TEXT_DARK, bold=(c_idx == 0)))
    return tbl


def extract_v9_assets(v9_path):
    """Extract title banner, schedule drawing paragraph, native math objects, and sectPr from v9."""
    with zipfile.ZipFile(v9_path) as z:
        xml_bytes = z.read("word/document.xml")
    root = etree.fromstring(xml_bytes)
    body = root.find(f"{W}body")

    title_banner = copy.deepcopy(body[0])
    # Update subtitle in title banner to avoid abbreviations
    for t in title_banner.findall(f".//{W}t"):
        if t.text and "SW 실용화" in t.text:
            t.text = "단안 깊이 추정 AI 알고리즘 검증 결과, 소프트웨어 실용화 검토, ToF 센서 도입, 하드웨어 확장성 분석"

    drawing_p = None
    for ch in body:
        if ch.find(f".//{W}drawing") is not None:
            drawing_p = copy.deepcopy(ch)
            break

    # Extract math objects from 1-4 A1 (body[84, 85, 86]) and symbol tables (body[88], body[175]) and 3-2 A2 (body[171, 172, 173])
    math_1_4_eq = body[84].findall(f"{M}oMath")  # [Pi=..., Lest=...]
    math_1_4_inv = body[85].findall(f"{M}oMath")  # [Z1≈Z2=Z, Lest/Lgt≈Zest/Zgt, Zest≈..., |Zest-Zgt|/Zgt≈...]
    math_1_4_lim = body[86].findall(f"{M}oMath")  # [Z1≠Z2, ΔZ]

    # Symbol table 1-4 (body[88]) first cell math elements (rows 1..8)
    sym1_maths = []
    for r in body[88].findall(f"{W}tr")[1:9]:
        c0 = r.findall(f"{W}tc")[0]
        m_el = c0.find(f".//{M}oMath")
        sym1_maths.append(copy.deepcopy(m_el) if m_el is not None else "".join(c0.itertext()).strip())

    # 3-2 A2 equations (body[171, 172, 173])
    math_3_2_1 = body[171].findall(f"{M}oMath")  # Pcam = R · Ptof + t
    math_3_2_2 = body[172].findall(f"{M}oMath")  # s = Ztof/dmono, Dcal = s · Dmono
    math_3_2_3 = body[173].findall(f"{M}oMath")  # Dcal = s · Dmono + t

    # Symbol table 3-2 (body[175]) first cell math elements (rows 1..7)
    sym2_maths = []
    for r in body[175].findall(f"{W}tr")[1:8]:
        c0 = r.findall(f"{W}tc")[0]
        m_el = c0.find(f".//{M}oMath")
        sym2_maths.append(copy.deepcopy(m_el) if m_el is not None else "".join(c0.itertext()).strip())

    sectPr = copy.deepcopy(body.find(f"{W}sectPr"))
    return {
        "root_template": root,
        "title_banner": title_banner,
        "drawing_p": drawing_p,
        "math_1_4_eq": math_1_4_eq,
        "math_1_4_inv": math_1_4_inv,
        "math_1_4_lim": math_1_4_lim,
        "sym1_maths": sym1_maths,
        "math_3_2_1": math_3_2_1,
        "math_3_2_2": math_3_2_2,
        "math_3_2_3": math_3_2_3,
        "sym2_maths": sym2_maths,
        "sectPr": sectPr,
    }


def build_body(assets):
    elems = []
    add = elems.append

    # 0. Title Banner
    add(assets["title_banner"])
    add(make_empty_p(after=40))

    # 0-1. 주요 약어 정리
    add(make_h2("주요 약어 정리"))
    add(make_table(
        ["약어 / 기호", "원어 (한글명) 및 해설"],
        [
            ["AI", "Artificial Intelligence (인공지능) — 단안 깊이 추정 알고리즘"],
            ["SW / HW", "Software / Hardware (소프트웨어 / 하드웨어)"],
            ["ToF", "Time of Flight (광비행시간 거리 센서) — 빛의 왕복 시간으로 실제 거리를 측정하는 센서 (1D: 단일 지점, 8×8 Zone: 64개 격자 구역)"],
            ["AbsRel", "Absolute Relative Error (절대 상대 깊이 오차) — 카메라에서 물체까지의 실제 거리 추정 오차율"],
            ["MAPE", "Mean Absolute Percentage Error (평균 절대 백분율 오차) — 추정 거리로 역산한 물체 크기 추정 오차율"],
            ["RMSE", "Root Mean Square Error (평균 제곱근 오차) — 센서와 AI 깊이 간 정합 오차 크기 지표"],
            ["FPS", "Frames Per Second (초당 처리 프레임 수) — 1초당 처리 가능한 영상 프레임 수"],
            ["K", "Camera Intrinsic Matrix (카메라 내부 파라미터) — 렌즈 초점거리 및 중심 좌표 등 렌즈 고유 특성값"],
            ["Extrinsics", "Camera-Sensor Extrinsics (외부 파라미터) — 카메라와 ToF 센서 사이의 물리적 위치(mm) 및 각도(°) 차이"],
            ["FOV", "Field of View (시야각) — 카메라 또는 센서가 한 번에 포착할 수 있는 시야 범위"],
            ["GT", "Ground Truth (실제 기준값) — 오차율 계산의 기준이 되는 실제 거리·물체 길이 값"],
            ["RANSAC", "Random Sample Consensus (이상치 제거 추정 알고리즘) — 배경이 섞여 크게 튀는 측정값을 자동 걸러내는 기법"],
            ["Huber-IRLS", "Iteratively Reweighted Least Squares (반복 가중 최소제곱) — 튀는 값의 영향을 줄여 직선 보정하는 통계 기법"],
            ["ICP", "Iterative Closest Point (반복 최근접점 정렬) — 여러 각도의 3D Point Cloud를 하나로 이어 붙이는 정합 기법"],
            ["VRAM", "Video Random Access Memory (GPU 그래픽 메모리) — 고해상도 AI 추론 시 필요한 그래픽 처리 장치 메모리"],
        ],
        col_widths=[1800, 7848],
        alignments=["center", "left"],
        font_sz=16,
        compact=True,
    ))
    add(make_empty_p(after=30))

    # 0-2. 테스트 단계 명칭 정리
    add(make_h2("테스트 단계 명칭 정리"))
    add(make_table(
        ["테스트 명칭", "단계 정의 및 수행 범위"],
        [
            ["사전 테스트", "과제 협의 전에 단일 AI 알고리즘(Depth Anything V3)으로 절대 거리 추정 가능성을 확인한 사전 점검"],
            ["1차 테스트", "별도 센서 없이 순수 AI 알고리즘 7종만으로 물체 크기 추정 오차율을 분석한 단독 검증 테스트"],
            ["ToF 보정 개발을 위한 샘플 테스트", "ToF 센서 보정 기능을 개발하면서 4장의 샘플 이미지로 보정 효과를 확인한 기초 테스트"],
            ["2차 테스트", "ToF 센서 보정 기능을 적용한 전체 AI 알고리즘 대상 통합 성능 검증 테스트 (현재 진행 중)"],
        ],
        col_widths=[2800, 6848],
        alignments=["left", "left"],
        font_sz=16,
        compact=True,
    ))
    add(make_empty_p(after=60))

    # =========================================================================
    # 1. 기존 논문 및 AI 알고리즘 검증 관련
    # =========================================================================
    add(make_h1("1.", "기존 논문 및 AI 알고리즘 검증 관련"))

    # --- 1-1 ---
    add(make_h2("1-1. 알고리즘 선정 배경 및 예상 결과"))

    # 1-1 Q1
    add(make_q_box("Q1.", "이번에 검증한 7종의 AI 알고리즘은 기존 논문 및 공개 연구자료에서 어느 정도의 거리 추정 정확도를 보여주었는가?"))
    add(make_a_lead("A1.", "검증 대상 7종(세부 버전 포함 8종)의 AI 알고리즘은 기존 논문에서 학습된 환경 기준 3.2~8.7%, 처음 보는 실내 환경 기준 6.3~43.6%의 실제 거리 추정 오차율을 기록함 [1~8]."))
    add(make_bullet("미리 학습한 환경 기준 정확도", "기존 논문에서 AI 알고리즘이 사전에 학습한 공개 데이터셋(NYUv2 실내, KITTI 도로, UnrealStereo4K 등)으로 평가했을 때, 실제 거리 추정 오차율(절대 상대 깊이 오차, AbsRel)은 3.2~8.7% 수준을 기록함 [1~8]."))
    add(make_bullet("처음 보는 실내 환경 기준 정확도", "사전에 학습하지 않은 새로운 실내 공개 데이터셋(SUN RGB-D, iBims-1, DIODE Indoor, ETH3D 등)에 바로 적용했을 때(제로샷, Zero-shot), 실제 거리 추정 오차율은 6.3~43.6% 범위로 크게 넓어짐 [1~8]."))
    add(make_bullet("알고리즘별 논문 정확도와 1차 테스트 결과 비교", "각 AI 알고리즘의 기존 논문 실제 거리 추정 오차율과 산업용 카메라 환경에서 수행한 1차 테스트(순수 AI 알고리즘 단독 검증, 촬영 거리 1.5~3.0m 구간)의 물체 크기 추정 오차율(평균 절대 백분율 오차, MAPE)은 아래 표와 같음."))
    add(make_table(
        ["AI 알고리즘명", "기존 논문: 학습 환경 오차율 (AbsRel)", "기존 논문: 미학습 실내 오차율 (AbsRel)", "1차 테스트: 물체 크기 추정 오차율 (MAPE, 1.5~3.0m)"],
        [
            ["1. UniDepthV2 [1]", "4.68% (NYUv2 추가 학습)", "6.8% (SUN) ~ 22.1% (TUM)", "29.45% (대형 모델, 실측 렌즈 정보+3차원 좌표 결합)"],
            ["2. Metric3D v2 [2]", "4.5~4.7% (NYUv2 추가 학습)", "6.3% (NYUv2) ~ 24.9% (iBims-1)", "41.91% (대형 모델, 실측 렌즈 정보 적용)"],
            ["3. ZoeDepth [3]", "7.5~7.7% (NYUv2)", "11.9% (SUN) ~ 33.1% (DIODE)", "25.88% (실내·실외 통합 모델, 2.0m 구간 16.09%)"],
            ["4. Depth Anything (V2/V3) [4, 5]", "V2: 5.6~7.3% / V3: 7.0%", "V3: 10.5% (SUN) ~ 12.8% (DIODE)", "V3: 31.39% (절대 거리 모델) / V2: 36.45% (실내 소형 모델)"],
            ["5. NDDepth [6]", "8.7% (NYUv2)", "13.7% (SUN RGB-D)", "26.35% (실내 모델, 2.0m 구간 17.14%)"],
            ["6. PatchRefiner V2 [7]", "3.2% (UnrealStereo4K) / 7.6% (Cityscapes)", "43.6% (타 환경 미학습 평가)", "334.14% (실외 전용 모델로 실내 환경과 도메인 불일치)"],
            ["7. MetaDepth (HyDen) [8]", "7.4~8.7% (NYUv2)", "18.1% ~ 29.7% (ETH3D)", "45.96% (단일 모델) / 3.0m 구간 22.39%"],
        ],
        col_widths=[2100, 2200, 2348, 3000],
        alignments=["left", "center", "center", "left"],
        font_sz=16,
    ))
    add(make_bullet("평가 지표 차이로 인한 비교 시 유의사항", "위 표의 기존 논문 수치는 사진 전체 픽셀의 카메라-객체 간 실제 거리 추정 오차율(AbsRel)인 반면, 1차 테스트 수치는 추정 거리를 3차원 좌표로 변환해 계산한 물체 양 끝점 간 크기 추정 오차율(MAPE)임. 두 지표는 카메라와 대상 물체가 정면으로 평행하게 놓이고 경계 번짐이 없는 이상적 조건에서만 같은 비율로 비례하며, 실제 테스트에서는 아래 4가지 요인이 함께 작용하므로 직접 비교가 아닌 개략적인 참고 자료로만 활용해야 함."))
    add(make_sub_bullet("①", "모서리 경계 번짐(Edge Bleeding)", "대상 물체의 테두리(끝점) 거리를 추정할 때 뒤쪽 배경 거리가 섞여 오차가 커지는 현상"))
    add(make_sub_bullet("②", "비수평 촬영 각도", "카메라가 대상 물체를 비스듬히 촬영해 양 끝점의 실제 거리 차이가 발생하는 조건"))
    add(make_sub_bullet("③", "수동 계측 기준값 설정 오차", "1차 테스트 시 보급형 레이저 거리 측정기·줄자·각도기 및 육안 정렬로 발생한 기준값 오차"))
    add(make_sub_bullet("④", "평가 범위 차이", "기존 논문은 이미지 전체 픽셀 평균을 평가하지만, 1차 테스트는 대상 물체 양 끝점 2곳을 기준으로 평가하는 구조적 차이"))
    add(make_empty_p(after=50))

    # 1-1 Q2
    add(make_q_box("Q2.", "기존 논문에서 제시한 성능과 이번 실험에서 기대했던 성능은 어느 정도였는가?"))
    add(make_a_lead("A2.", "기존 논문 수치를 그대로 달성하는 것보다, 실제 산업용 카메라 환경에서의 순수 소프트웨어(SW) 기준 성능(기준선)을 확보하는 데 중점을 두고 1차 테스트를 진행함."))
    add(make_bullet("기존 논문 제시 성능 수준", "7종 AI 알고리즘은 기존 논문에서 미리 학습한 환경 기준 3.2~8.7%, 처음 보는 실내 환경 기준 6.3~43.6%의 실제 거리 추정 오차율을 보고함 [1~8]."))
    add(make_bullet("사전 테스트 결과에 따른 기대치 조정", "과제 협의 전에 단일 AI 알고리즘(Depth Anything V3)으로 절대 거리 추정을 시험한 사전 테스트에서 오차가 매우 크게 나타남. 이에 따라 순수 소프트웨어(SW) 단독만으로는 목표 오차율 5% 이내 달성이 어렵고, 하드웨어(HW) 보조 거리 센서 도입이 필요할 것으로 사전에 예상함."))
    add(make_bullet("1차 테스트의 실질적 목표", "논문 수치 재현에 기대를 걸기보다 실제 산업용 카메라(Hikrobot 글로벌 셔터 카메라, 12mm 렌즈) 환경에서 7종 AI 알고리즘의 실측 오차율과 초당 처리 프레임 수(FPS)를 정량적으로 파악하여, 향후 ToF 센서 보정 전·후 성능 개선 폭을 비교할 기준선을 확보하는 것을 목표로 삼음."))
    add(make_empty_p(after=50))

    # 1-1 Q3
    add(make_q_box("Q3.", "기존 논문의 결과를 검토했을 때 당사가 요구하는 수준의 거리 추정 정확도를 확보할 수 있다고 판단하였는가?"))
    add(make_a_lead("A3.", "사전 테스트 결과와 기존 논문의 미학습 환경 오차 범위를 종합할 때, 순수 소프트웨어(SW) 단독으로는 요구 수준(오차율 5% 이내) 확보가 어려울 것으로 판단함."))
    add(make_bullet("사전 단계 판단 근거", "과제 협의 전 수행한 사전 테스트(단일 AI 알고리즘 절대 거리 추정)에서 이미 오차가 크게 확인되었고, 기존 논문에서도 AI 알고리즘이 처음 보는 실내 환경에서는 6.3~43.6%의 오차를 보임 [1~8]. 따라서 순수 AI 알고리즘만으로 5% 이내 정확도를 일관되게 달성하기 어렵다고 판단함."))
    add(make_bullet("1차 테스트 확인 결과", "7종 AI 알고리즘으로 대상을 넓혀 진행한 1차 테스트에서도 촬영 거리 2.0m 최적 구간의 최저 평균 물체 크기 추정 오차율이 16~17% 수준에 머물러 순수 소프트웨어 단독 적용의 한계를 확인함."))
    add(make_bullet("현재 대응 방향", "순수 소프트웨어 단독의 한계를 보완하기 위해 광비행시간 거리 센서(ToF 센서)의 실제 거리 측정값으로 AI 알고리즘의 깊이 추정 결과를 보정하는 방식을 채택하여 현재 2차 테스트를 진행 중임."))
    add(make_empty_p(after=50))

    # --- 1-2 ---
    add(make_h2("1-2. 기존 논문의 성능이 좋지 않았을 경우"))

    # 1-2 Q1
    add(make_q_box("Q1.", "기존 논문에서도 거리 추정 정확도가 낮았다면 해당 알고리즘을 선정하여 검증한 이유는 무엇인가?"))
    add(make_a_lead("A1.", "기존 논문의 이론적 정확도 수치보다 재학습 없이 즉시 실행하여 산업용 카메라 환경의 실제 성능을 검증할 수 있는 공개 AI 알고리즘을 우선 선정하였기 때문임."))
    add(make_bullet("즉시 검증 가능성 우선 선정", "소스 코드와 사전 학습된 가중치 파일이 공개되어 별도의 대규모 학습 과정 없이 실제 산업용 카메라 영상에 바로 적용해 성능을 측정할 수 있는 최신 단안 깊이 추정 AI 알고리즘 7종을 선정함."))
    add(make_bullet("사전 요청 알고리즘 반영", "7종 중 일부 AI 알고리즘(MetaDepth, Depth Anything 등)은 과제 협의 과정에서의 검토 요청을 반영하여 검증 대상에 포함함."))
    add(make_bullet("보정 대상 후보군 확보 목적", "순수 소프트웨어 단독으로 5% 이내를 달성하지 못하더라도, 추후 ToF 센서 보정 기능을 결합했을 때 가장 빠르고 안정적인 기본 구조를 제공할 AI 알고리즘을 선별하기 위해 다양한 구조의 7종을 폭넓게 비교함."))
    add(make_empty_p(after=50))

    # 1-2 Q2
    add(make_q_box("Q2.", "당사의 산업용 카메라 및 촬영 환경에서는 기존 논문보다 성능이 개선될 가능성이 있다고 판단한 것인가?"))
    add(make_a_lead("A2.", "산업용 카메라 환경에서 기존 논문보다 성능이 좋아질 것이라는 사전 검토나 가정은 두지 않았으며, 오히려 순수 소프트웨어 단독의 한계를 예상하고 검증을 진행함."))
    add(make_bullet("사전 성능 개선 기대 미수행", "알고리즘 선정 시 기존 논문의 정확도가 산업용 카메라 환경에서 더 개선될 수 있는지에 대한 사전 이론 검토는 수행하지 않고, 즉시 실행 가능성 중심으로 7종을 선정함."))
    add(make_bullet("사전 테스트 기반 현실적 판단", "과제 협의 전에 진행한 사전 테스트(단일 AI 알고리즘 절대 거리 추정)에서 이미 낮은 정확도가 확인되었기 때문에, 산업용 카메라 환경에서도 순수 소프트웨어 단독으로는 목표 정확도 달성이 어렵고 하드웨어 보조 센서 결합이 필요할 것으로 예상함."))
    add(make_empty_p(after=50))

    # 1-2 Q3
    add(make_q_box("Q3.", "단순히 기존 알고리즘의 기술적 한계를 확인하기 위한 실험이었는가?"))
    add(make_a_lead("A3.", "단순한 한계 확인을 넘어, 실제 타겟 보드에서의 처리 속도·정확도 균형 파악 및 ToF 센서 보정용 기준선 확보를 목적으로 수행함."))
    add(make_bullet("실제 임베디드 보드 처리 속도 측정", "실제 현장 적용 장비인 Jetson AGX Orin 보드에서 7종 AI 알고리즘별 초당 처리 프레임 수(FPS)와 오차율 간의 균형(속도가 빠른 경량 모델과 정확도가 높은 대형 모델의 차이)을 정량적으로 파악함."))
    add(make_bullet("ToF 센서 보정용 비교 기준선 확보", "현재 진행 중인 2차 테스트(ToF 센서 보정 적용 전체 AI 알고리즘 성능 테스트)에서 보정 전과 보정 후의 오차율 개선 폭을 객관적으로 비교하기 위한 순수 소프트웨어 단독 기준선을 확보함."))
    add(make_bullet("센서 결합 적합 알고리즘 선별", "단독 오차율뿐만 아니라 추론 속도, 카메라 내부 파라미터(K) 반영 효과, 깊이 맵의 형태적 안정성 등을 종합 비교하여 ToF 센서와 결합할 최적의 AI 알고리즘 후보를 추려냄."))
    add(make_empty_p(after=50))

    # --- 1-3 ---
    add(make_h2("1-3. 기존 논문의 성능이 좋았을 경우"))

    # 1-3 Q1
    add(make_q_box("Q1.", "기존 논문에서 제시한 결과와 이번 실험 결과 간에 어느 정도의 차이가 발생하였는가?"))
    add(make_a_lead("A1.", "평가 지표 차이를 고려해 초근접 오차 영향이 적은 2.0~3.0m 구간의 1차 테스트 결과를 기존 논문 미학습 실내 오차율(6.3~33.1%)과 개략적으로 대조한 결과, 유사한 대역의 알고리즘과 큰 차이를 보인 알고리즘이 혼재함."))
    add(make_bullet("평가 지표 차이 및 대조 방식", "기존 논문은 사진 전체 픽셀의 실제 거리 추정 오차율(AbsRel)을 사용하고, 1차 테스트는 물체 양 끝점 간 크기 추정 오차율(MAPE)을 사용하여 1:1 직접 비교는 어려움. 이에 스케일 붕괴 영향이 적은 2.0~3.0m 안정 구간의 물체 크기 추정 오차율을 기존 논문 미학습 실내 오차율과 참고 수준으로 대조함."))
    add(make_bullet("기존 논문과 유사한 오차 대역을 보인 AI 알고리즘", "아래 3종은 기존 논문의 처음 보는 실내 환경 오차 범위(11.9~33.1%)와 비슷한 구간에 위치함 [3, 6, 8]."))
    add(make_sub_bullet("①", "ZoeDepth (실내·실외 통합 모델)", "1차 테스트 2.0m 구간 16.09% (기존 논문 미학습 실내 11.9~33.1%)"))
    add(make_sub_bullet("②", "NDDepth (실내 모델)", "1차 테스트 2.0m 구간 17.14% (기존 논문 미학습 실내 13.7%)"))
    add(make_sub_bullet("③", "MetaDepth (단일 모델)", "1차 테스트 3.0m 구간 22.39% (기존 논문 미학습 실내 18.1~29.7%)"))
    add(make_bullet("기존 논문 대비 큰 차이를 보인 AI 알고리즘", "아래 3종은 기존 논문 수치보다 오차가 크게 나타남 [2, 5, 7]."))
    add(make_sub_bullet("①", "Depth Anything V3", "1차 테스트 1.5~3.0m 구간 31.39%(정면 촬영 전체 30.89%)로 기존 논문 미학습 실내(10.5~12.8%) 대비 20%p 이상 높음"))
    add(make_sub_bullet("②", "Metric3D v2", "1차 테스트 1.5~3.0m 구간 41.91%(일부 모델 버전 발산)로 기존 논문(6.3~24.9%) 대비 큰 차이를 보임"))
    add(make_sub_bullet("③", "PatchRefiner V2", "실외 도로·주행 환경 전용으로 학습된 모델이어서 실내 단색 배경 환경과 맞지 않아 334.14%의 극심한 오차가 발생함"))
    add(make_bullet("해석 시 주의사항", "1차 테스트 결과에는 물체 테두리의 모서리 경계 번짐(Edge Bleeding)과 수동 계측 기준값 오차가 포함되어 있으므로, 위 수치 차이를 순수한 AI 알고리즘 자체의 성능 하락으로만 단정하기는 어려움."))
    add(make_empty_p(after=50))

    # 1-3 Q2
    add(make_q_box("Q2.", "기존 논문과 동일하거나 유사한 실험 환경에서 해당 성능이 재현되는지 검증하였는가?"))
    add(make_a_lead("A2.", "기존 논문에 사용된 공개 벤치마크 데이터셋(NYUv2, KITTI 등)을 그대로 재구동하는 재현 검증은 수행하지 않음."))
    add(make_bullet("미수행 사유 및 진행 범위", "과제 협의 전 사전 테스트에서 순수 소프트웨어 단독의 한계를 확인함에 따라, 공개 데이터셋 논문 수치 재현보다 실제 산업용 카메라 환경에서의 실성능 검증(1차 테스트)을 우선 진행함."))
    add(make_bullet("비교 해석의 한계", "1차 테스트는 산업용 카메라 환경에서 물체 크기 추정 오차율(MAPE)을 측정한 결과이며 모서리 경계 번짐과 수동 계측 세팅 오차가 포함되어 있어, 기존 논문의 실제 거리 추정 오차율(AbsRel)과 동등한 수준으로 재현되었는지 단정하기 어려움."))
    add(make_empty_p(after=50))

    # 1-3 Q3
    add(make_q_box("Q3.", "기존 논문에서는 좋은 성능을 보였으나 당사의 실험에서는 낮은 성능을 보였다면 그 원인은 무엇인가?"))
    add(make_a_lead("A3.", "수동 계측 도구의 기준값 설정 오차, 산업용 카메라·렌즈 특성 차이, 배경 원근 단서 부족, 초근접 촬영 한계 등 4가지 원인이 복합적으로 작용함."))
    add(make_bullet("원인 ① 수동 계측 기준값 설정 오차", "1차 테스트 데이터 수집 시 보급형 레이저 거리 측정기, 줄자, 각도기, 자를 사용하고 카메라 거치대를 육안으로 정렬함에 따라 실제 거리·각도 기준값(GT) 자체에 오차가 유입됨."))
    add(make_bullet("원인 ② 카메라·렌즈 광학 특성 차이", "기존 논문 학습에 주로 쓰인 일반 스마트폰·웹캠·RGB-D 카메라와 달리, 1차 테스트에 사용한 산업용 카메라(Hikrobot 글로벌 셔터 카메라)와 12mm 렌즈의 화각 및 내부 파라미터(K) 특성이 달라 오차가 확대됨."))
    add(make_bullet("원인 ③ 배경 시각 단서 부족", "기존 논문 데이터셋에는 바닥 선, 가구, 벽 모서리 등 AI 알고리즘이 거리감을 파악할 원근 단서가 풍부하지만, 1차 테스트는 단색 흰색 파티션 배경과 무늬가 없는 소형 상자를 사용해 거리 추정 단서가 극히 적었음."))
    add(make_bullet("원인 ④ 초근접 거리 추정 한계", "대부분의 공개 AI 알고리즘은 1.5m 이상의 일반 실내·실외 장면을 위주로 학습되어 있어, 0.3~1.0m 초근접 촬영 구간에서는 거리 감각(절대 스케일)이 급격히 무너지는 특성이 나타남."))
    add(make_empty_p(after=50))

    # 1-3 Q4
    add(make_q_box("Q4.", "기존 논문 대비 카메라, 렌즈, 촬영 거리, 촬영 각도, 대상 물체, 조명 등 어떠한 실험 조건을 변경하여 테스트하였는가?"))
    add(make_a_lead("A4.", "1차 테스트에서는 카메라·렌즈, 촬영 거리, 촬영 각도, 대상 물체 및 배경 등 4개 조건을 산업용 촬영 환경에 맞게 구성하여 테스트하였으며, 조명 변화 비교 실험은 수행하지 않음."))
    add(make_bullet("카메라 및 렌즈 조건", "기존 논문의 일반 소비자용 카메라 대신 산업용 글로벌 셔터 카메라(Hikrobot)와 12mm 렌즈 단일 조합을 고정 사용함."))
    add(make_bullet("촬영 거리 조건", "초근접 구간(0.3m, 0.5m, 0.7m, 1.0m의 4개 구간)과 근거리 구간(1.5m, 2.0m, 2.5m, 3.0m의 4개 구간) 총 8개 거리 구간으로 나누어 측정함."))
    add(make_bullet("촬영 각도 조건", "카메라 상하 기울기(Pitch: -15도, 0도, +15도, +30도의 4종)와 좌우 회전 각도(Yaw: -30도, -15도, 0도, +15도, +30도의 5종)를 조합해 총 20개 각도 조건을 구성함."))
    add(make_bullet("대상 물체 및 배경 조건", "원근 단서가 적은 단색 흰색 파티션 배경 앞에 무늬가 없는 소형 상자를 단일(1개) 또는 다중(3개)으로 배치하여 테스트함."))
    add(make_bullet("조명 조건", "일반 실내 고정 조명 환경에서만 촬영하였으며, 밝기 변화·역광·금속 반사 등 조명 변수별 비교 실험은 수행하지 않음."))
    add(make_empty_p(after=50))

    # 1-3 Q5 (Restructured into sub-sections with dedicated tables as requested!)
    add(make_q_box("Q5.", "각 실험 조건의 변화가 성능에 어떠한 영향을 미쳤는가?"))
    add(make_a_lead("A5.", "1차 테스트에서 실험 조건별로 성능을 분석한 결과, 초근접 촬영 거리(1.0m 이하), 비수평·외곽 촬영 각도, 다중 대상 물체 배치 조건에서 물체 크기 추정 오차율이 크게 증가함."))

    # Sub-item 1: 촬영 거리 변화
    add(make_subhead("1) 촬영 거리 변화에 따른 성능 변화"))
    add(make_table(
        ["촬영 거리 구간", "세부 테스트 거리", "물체 크기 추정 오차율 (MAPE)", "핵심 경향"],
        [
            ["초근접 구간\n(0.3~1.0m)", "0.3m, 0.5m, 0.7m, 1.0m\n(4개 구간)", "대표 모델 평균 64.32% ~ 1,325.49%\n(Depth Anything V3 64.32%가 최선)", "전 AI 알고리즘에서 오차 급증\n(실용화 불가 수준)"],
            ["근거리 구간\n(1.5~3.0m)", "1.5m, 2.0m, 2.5m, 3.0m\n(4개 구간)", "ZoeDepth 2.0m 16.09%\nNDDepth 2.0m 17.14%\n(1.5~3.0m 전체 25.88~45.96%)", "2.0~3.0m 구간에서 가장 안정적이나 목표 기준(5% 이내) 미달"],
        ],
        col_widths=[1600, 2100, 3148, 2800],
        alignments=["center", "center", "left", "left"],
        font_sz=16,
    ))
    add(make_bullet("원인 및 해석", "1.0m 이하 초근접 구간에서는 단안 깊이 추정 AI 알고리즘의 근거리 학습 부족과 카메라 화면 내 배경 단서 감소가 겹치면서 거리 기준(Z축 스케일) 오차가 급격히 확대됨."))
    add(make_empty_p(after=30))

    # Sub-item 2: 촬영 각도 변화
    add(make_subhead("2) 촬영 각도 변화에 따른 성능 변화"))
    add(make_table(
        ["각도 변화 구분", "세부 비교 조건", "물체 크기 추정 오차율 (통합 중앙값 기준)", "참고: 전체 대표 모델 평균 (실외 모델 포함)"],
        [
            ["상하 각도 (Pitch)", "위쪽 올려다봄 (-15도) vs 아래쪽 내려다봄 (+30도)", "상향 -15도: 92.62%  vs  하향 +30도: 58.64%", "상향 -15도: 178.29%  vs  하향 +30도: 137.79%"],
            ["좌우 각도 (Yaw)", "정면 (0도) vs 좌우 외곽 (±30도)", "정면 0도: 79.69%  vs  좌우 ±30도: 81~92%", "좌우 측면으로 벗어날수록 오차 지속 상승"],
        ],
        col_widths=[1700, 2500, 2748, 2700],
        alignments=["center", "left", "left", "left"],
        font_sz=16,
    ))
    add(make_bullet("원인 및 해석", "대상 물체를 비스듬히 올려다보거나 측면에서 촬영하면 원근 왜곡과 양 끝점 사이의 거리 차이가 커져 오차가 증가함. 반면 아래로 내려다보는 각도(Pitch +30도)에서는 바닥면이 화면에 함께 잡혀 원근 단서가 늘어나므로 오차가 상대적으로 감소함."))
    add(make_empty_p(after=30))

    # Sub-item 3: 대상 물체 수 변화
    add(make_subhead("3) 대상 물체 수 변화에 따른 성능 변화"))
    add(make_table(
        ["비교 AI 알고리즘", "단일(1개) → 다중(3개) 변경 시 오차 변화 (1.0~3.0m)", "근거리 구간(1.5~3.0m) 오차 변화", "핵심 경향"],
        [
            ["NDDepth", "+16.31%p 증가", "+5.28%p 증가", "인접 물체 간 경계 간섭 영향 큼"],
            ["ZoeDepth", "+13.35%p 증가", "오차 상승 경향 동일", "물체 수 증가 시 일관된 오차 상승"],
            ["UniDepthV2", "+4.77%p 증가", "+6.38%p 증가", "타 모델 대비 상대적으로 영향 적음"],
        ],
        col_widths=[1800, 2800, 2248, 2800],
        alignments=["center", "center", "center", "left"],
        font_sz=16,
    ))
    add(make_bullet("원인 및 해석", "대상 물체를 여러 개(3개) 인접하게 배치하면 물체끼리 서로 일부를 가리거나(가려짐 현상) 인접 물체의 테두리 거리가 섞이는 경계 깊이 간섭이 발생하여 물체 양 끝점의 거리 추정이 불안정해짐."))
    add(make_empty_p(after=30))

    # Sub-item 4: 카메라·렌즈 및 조명 조건 (고정 조건)
    add(make_subhead("4) 카메라·렌즈 및 조명 조건(고정 조건)에 대한 검토"))
    add(make_table(
        ["실험 조건 항목", "1차 테스트 구성", "성능 변화 검증 결과", "비고 및 향후 과제"],
        [
            ["카메라·렌즈\n(단일 고정)", "산업용 카메라(Hikrobot) +\n12mm 렌즈 고정", "타 카메라·렌즈 교체 비교 미수행.\n실측 카메라 내부 파라미터(K) 제공 시:\n• Depth Anything V3: 63.88% → 41.32%\n• UniDepthV2 (3차원 좌표 결합 시): 130.68% → 67.23%", "실측 렌즈 특성(K) 입력만으로도 오차가 뚜렷하게 감소함"],
            ["조명 조건\n(단일 고정)", "일반 실내 고정 조명\n(밝기·반사 변화 미수행)", "조명 조건 변화에 따른 정량 비교 데이터 없음", "향후 용접 불꽃·금속 반사·그림자 등 현장 조명 변수 추가 검증 필요"],
        ],
        col_widths=[1600, 2100, 3548, 2400],
        alignments=["center", "left", "left", "left"],
        font_sz=16,
    ))
    add(make_empty_p(after=50))

    # --- 1-4 ---
    add(make_h2("1-4. 실험 결과의 유효성"))

    # 1-4 Q1
    add(make_q_box("Q1.", "현재 보고서에서 제시한 물체 크기 추정 오차율이 카메라와 촬영 객체 간 실제 거리 추정 성능을 판단할 수 있는 지표인가?"))
    add(make_a_lead("A1.", "물체 크기 추정 오차율은 카메라와 대상 물체가 정면으로 평행하게 놓인 조건에서 실제 거리 추정 정확도를 간접 반영하지만, 경계 번짐과 각도 오차가 섞이므로 직접 지표로 단정하기는 어려움."))
    add(make_mixed_p([
        ("text", "• ", 19, TEXT_SLATE, True),
        ("text", "물체 크기 계산 수식 (카메라 원근 역투영) [9]: ", 19, NAVY, True),
        ("xml", assets["math_1_4_eq"][0]),
        ("text", "  →  추정 길이 ", 19, TEXT_DARK, False),
        ("xml", assets["math_1_4_eq"][1]),
    ]))
    add(make_mixed_p([
        ("text", "• ", 19, TEXT_SLATE, True),
        ("text", "거리 정확도와의 비례 관계: ", 19, NAVY, True),
        ("text", "카메라와 대상 물체가 정면으로 평행하게 놓인 이상적 조건(", 19, TEXT_DARK, False),
        ("xml", assets["math_1_4_inv"][0]),
        ("text", ")에서는 ", 19, TEXT_DARK, False),
        ("xml", assets["math_1_4_inv"][1]),
        ("text", " 관계가 성립하여 ", 19, TEXT_DARK, False),
        ("xml", assets["math_1_4_inv"][2]),
        ("text", " 및 ", 19, TEXT_DARK, False),
        ("xml", assets["math_1_4_inv"][3]),
        ("text", " 를 간접적으로 추정할 수 있음.", 19, TEXT_DARK, False),
    ]))
    add(make_mixed_p([
        ("text", "• ", 19, TEXT_SLATE, True),
        ("text", "직접 지표로 단정하기 어려운 이유: ", 19, NAVY, True),
        ("text", "실제 촬영에서는 카메라가 비스듬히 기울어지거나(", 19, TEXT_DARK, False),
        ("xml", assets["math_1_4_lim"][0]),
        ("text", ") 대상 물체 끝점에 배경 거리가 섞이는 모서리 경계 번짐(Edge Bleeding)이 발생해 ", 19, TEXT_DARK, False),
        ("xml", assets["math_1_4_lim"][1]),
        ("text", " 오차가 혼입되므로, 물체 크기 추정 오차율과 실제 거리 추정 오차율 사이에 차이가 발생함.", 19, TEXT_DARK, False),
    ]))
    add(make_bullet("비전공자를 위한 수식 해설", "사진 위에서 대상 물체의 시작점과 끝점 위치(픽셀 좌표)를 찍고, 그 지점에서 AI 알고리즘이 추정한 거리(Z)를 카메라 렌즈 정보(K)에 대입하면 3차원 공간 좌표를 구할 수 있음. 이 두 3차원 점 사이의 직선 거리가 곧 추정된 물체 길이임. 따라서 정면 촬영이고 테두리 번짐이 없다면 AI가 거리를 20% 틀릴 때 물체 길이도 똑같이 20% 틀리지만, 실제 현장에서는 각도와 테두리 번짐이 더해져 두 오차가 달라짐."))
    add(make_table(
        ["기호", "명칭", "단위", "비전공자 해설"],
        [
            [assets["sym1_maths"][0], "역투영 3차원 좌표", "m", "카메라를 기준점(원점)으로 했을 때 대상 물체 양 끝점의 실제 3차원 공간 위치 [가로, 세로, 거리]"],
            [assets["sym1_maths"][1], "이미지 픽셀 좌표", "px", "사진 위에서 대상 물체의 시작점(i=1)과 끝점(i=2) 위치 (+0.5는 픽셀 정중앙 보정값)"],
            [assets["sym1_maths"][2], "카메라 초점거리", "px", "카메라 보정(캘리브레이션)으로 구한 렌즈의 가로·세로 확대 배율 특성"],
            [assets["sym1_maths"][3], "카메라 주점 (광학 중심)", "px", "카메라 렌즈의 정중앙이 사진 위에 맺히는 기준 픽셀 좌표"],
            [assets["sym1_maths"][4], "끝점 추정 거리", "m", "AI 알고리즘이 대상 물체 양 끝점 픽셀에서 추정한 카메라로부터의 직선 거리"],
            [assets["sym1_maths"][5], "추정 거리 / 실제 거리", "m", "AI 알고리즘이 추정한 카메라-촬영 객체 간 거리와 실제 기준 거리"],
            [assets["sym1_maths"][6], "추정 길이 / 실제 길이", "m", "수식으로 계산한 대상 물체의 추정 길이와 자로 측정한 실제 물체 길이"],
            [assets["sym1_maths"][7], "양 끝점 거리 차이", "m", "대상 물체 두 끝점의 추정 거리 차이 (촬영 각도가 기울거나 경계 번짐이 생기면 커짐)"],
        ],
        col_widths=[1400, 2100, 900, 5248],
        alignments=["center", "left", "center", "left"],
        font_sz=16,
    ))
    add(make_empty_p(after=50))  # Prevents Word from merging Q2 into symbol table!

    # 1-4 Q2
    add(make_q_box("Q2.", "물체 자체의 크기 추정 오차율과 카메라에서 객체까지의 실제 거리 추정 오차율을 구분하여 검증하였는가?"))
    add(make_a_lead("A2.", "1차 테스트에서는 두 오차율을 별도로 구분해 검증하지 않았으며, 기존 수집 데이터만으로 실제 거리 추정 오차율을 정확히 재계산하기도 어려움."))
    add(make_bullet("구분 검증 미수행 사유", "1차 테스트는 사진 속 대상 물체의 실제 크기를 추정하는 관점으로 데이터를 수집하였으며, 레이저 거리 측정기를 사용했으나 카메라-촬영 객체 간 실제 거리 추정 오차율을 별도 지표로 산출하는 절차는 포함하지 않음."))
    add(make_bullet("기존 데이터 재계산의 한계", "당시 카메라 거치대를 육안으로 정렬하고 보급형 측정기를 수동 배치함에 따라 명목 촬영 거리 자체에 세팅 오차가 존재함. 따라서 정밀 정렬된 계측 환경에서 데이터를 다시 수집하지 않고는 정확한 실제 거리 추정 오차율을 역산하기 어려움."))
    add(make_empty_p(after=50))

    # 1-4 Q3
    add(make_q_box("Q3.", "이번 실험을 통해 확인한 기술적 한계와 개선 가능성은 무엇인가?"))
    add(make_a_lead("A3.", "1차 테스트에서 초근접 거리 기준 붕괴와 모서리 경계 번짐 한계를 확인하였으며, ToF 보정 개발을 위한 샘플 테스트에서 8×8 Zone ToF 센서 결합을 통한 큰 폭의 오차 개선 가능성을 확인함."))
    add(make_bullet("확인된 기술적 한계 3가지", "1차 테스트 및 기초 보정 검토 과정에서 아래 3가지 핵심 한계를 확인함."))
    add(make_sub_bullet("①", "초근접 거리 기준 붕괴", "촬영 거리 1.0m 이하 초근접 구간, 단색·무늬 없는 배경, 비수평 촬영 각도에서 AI 알고리즘의 거리 기준(Z축 절대 스케일) 오차가 급격히 증가함."))
    add(make_sub_bullet("②", "모서리 경계 번짐 (Edge Bleeding)", "대상 물체의 측정 끝점(테두리)에 뒤쪽 배경의 거리 값이 섞이면서 물체 크기 추정 오차율이 증폭됨."))
    add(make_sub_bullet("③", "1D ToF 센서 단일 지점 한계", "1개 지점의 거리만 측정하는 1D ToF 센서는 대상 물체와 배경이 섞인 복잡한 장면에서 보정 정밀도에 한계가 있음."))
    add(make_bullet("확인된 개선 가능성", "ToF 보정 개발을 위한 샘플 테스트(4장, Depth Anything V3)에서 64개 구역을 측정하는 8×8 Zone ToF 센서를 카메라 사진에 정밀 매칭하고, 배경 이상치를 제거한 뒤 물체 앞면 거리만 우선 추출하는 기법을 적용한 결과 평균 물체 크기 추정 오차율이 23.72%에서 6.73%(개별 샘플 최저 3.69%)로 크게 감소함. 현재 전체 거리 구간과 전체 AI 알고리즘을 대상으로 2차 테스트를 진행하여 정식 검증 중임."))
    add(make_empty_p(after=60))

    # =========================================================================
    # 2. SW 기반 거리 추정 기술의 실용화 가능성
    # =========================================================================
    add(make_h1("2.", "소프트웨어(SW) 기반 거리 추정 기술의 실용화 가능성"))

    # 2 Q1
    add(make_q_box("Q1.", "현재까지의 실험 결과를 기반으로 SW만으로 당사가 요구하는 거리 추정 정확도를 확보할 수 있다고 판단하는가?"))
    add(make_a_lead("A1.", "1차 테스트 결과 기준으로 현시점에서 순수 소프트웨어(SW) 단독만으로는 요구 기준인 오차율 5% 이내를 확보하기 어려움."))
    add(make_bullet("1차 테스트 최고 성능 결과", "순수 AI 알고리즘 7종을 단독 검증한 1차 테스트에서 전체 촬영 거리(0.3~3.0m) 기준 최고 성능은 Depth Anything V3의 41.32%였으며, 가장 안정적인 2.0m 단일 구간에서도 ZoeDepth 16.09%, NDDepth 17.14%가 최저 평균 오차율임."))
    add(make_bullet("요구 기준(5% 이내) 대비 격차", "가장 우수한 구간에서도 평균 오차율이 16~17% 수준이며, 개별 촬영 건 중 오차율 5% 이내를 만족한 비율도 전체 구간 최대 14.46%, 근거리(1.5~3.0m) 구간 최대 20.61%에 그쳐 요구 기준에 크게 미달함."))
    add(make_empty_p(after=50))

    # 2 Q2
    add(make_q_box("Q2.", "기존 AI 알고리즘의 추가 학습, 최적화 또는 별도의 거리 보정 알고리즘 개발을 통해 정확도를 개선할 수 있는가?"))
    add(make_a_lead("A2.", "1차 테스트에서 확인된 카메라 내부 파라미터 보정 효과와 기존 연구 논문의 추가 학습 사례를 볼 때, 정확도 개선 여지는 충분히 있음."))
    add(make_bullet("1차 테스트 자체 근거 (카메라 렌즈 정보 보정 효과)", "동일한 산업용 카메라 영상이라도 실측 카메라 내부 파라미터(K, 렌즈 초점거리 및 중심 좌표)를 AI 알고리즘에 정확히 제공하면 오차가 크게 줄어듦."))
    add(make_sub_bullet("①", "Depth Anything V3", "렌즈 정보 미적용 시 평균 오차 63.88% → 실측 렌즈 정보 적용 시 41.32%로 감소"))
    add(make_sub_bullet("②", "UniDepthV2", "단순 깊이 출력 시 평균 오차 130.68% → 실측 렌즈 정보와 3차원 좌표 출력 결합 시 67.23%로 대폭 감소"))
    add(make_bullet("선행 연구 논문 근거 (추가 학습 효과)", "Metric3D v2, ZoeDepth, MetaDepth(HyDen) 등 기존 연구 논문에서 대상 환경에 맞춘 추가 학습(파인튜닝)을 수행했을 때 실제 거리 추정 오차율이 유의미하게 감소한 사례가 보고됨 [2, 3, 8]."))
    add(make_bullet("현 단계 검증 상태", "다만 본 과제에서는 대규모 정밀 데이터를 구축해 AI 알고리즘을 직접 추가 학습(파인튜닝)하는 과정은 아직 수행하지 않았으므로, 실제 작업 환경에서 어느 정도까지 개선될지는 추후 별도 검증이 필요함."))
    add(make_empty_p(after=50))

    # 2 Q3
    add(make_q_box("Q3.", "당사의 산업용 카메라와 실제 작업 환경에 특화된 학습을 진행한다면 어느 정도의 성능 개선을 기대할 수 있는가?"))
    add(make_a_lead("A3.", "기존 논문 사례를 참고하면 기존 오차 대비 상대적으로 약 15~25% 수준의 오차 절감을 기대할 수 있으나, 순수 소프트웨어만으로 5% 이내에 진입할지는 현시점에서 단정하기 어려움."))
    add(make_bullet("기존 논문 기반 참고 수치", "Metric3D v2 논문에서 특정 데이터셋에 특화한 추가 학습(파인튜닝)을 적용한 결과, 추가 학습 전 기준 오차 대비 상대적으로 약 15~25%의 오차 감소가 보고됨 [2]."))
    add(make_bullet("5% 이내 진입 여부의 불확실성", "1차 테스트의 순수 소프트웨어 오차율이 16~40%대인 점을 고려하면 5% 이내로 진입하기 위해서는 기존 오차의 70~85% 이상을 줄여야 함. 따라서 실제 정밀 데이터셋을 구축해 독립적인 평가 데이터로 검증하기 전에는 5% 이내 달성 여부를 정량적으로 단정할 수 없음."))
    add(make_empty_p(after=50))

    # 2 Q4
    add(make_q_box("Q4.", "목표 오차율 5% 이내 및 처리 속도 5 FPS를 동시에 달성할 가능성이 있는가?"))
    add(make_a_lead("A4.", "실제 타겟 보드(Jetson AGX Orin) 기준 순수 소프트웨어(SW) 단독으로는 두 목표를 동시 달성하기 어려우나, ToF 센서를 결합하면 경량 AI 알고리즘을 활용해 5 FPS와 5% 이내 동시 달성을 검토해 볼 수 있음."))
    add(make_bullet("1차 테스트 처리 속도 및 오차율 실측 결과", "Jetson AGX Orin 보드에서 1차 테스트 AI 알고리즘의 초당 처리 프레임 수(FPS)와 물체 크기 추정 오차율을 측정한 결과, 처리 속도가 빠른 경량 모델은 오차가 크고 오차가 작은 모델은 속도가 약 1 FPS 수준에 머무는 뚜렷한 반비례 관계가 확인됨."))
    add(make_table(
        ["AI 알고리즘 및 모델 크기", "Jetson AGX Orin 처리 속도 (1장 추론 시간)", "참고: 일반 PC 처리 속도", "근거리 오차율 1.5~3.0m (전체 구간 오차율)", "목표 기준 (5 FPS / 5% 이내) 평가"],
        [
            ["UniDepthV2 (경량 모델, 실측 K+3차원 좌표)", "5.98 FPS (167.22 ms)", "6.55 FPS", "55.75% (전체 113.91%)", "속도 충족 / 정확도 미달"],
            ["Metric3D v2 (경량 모델, 실측 K)", "4.79 FPS (208.97 ms)", "7.39 FPS", "43.23% (전체 118.68%)", "속도 근접 / 정확도 미달"],
            ["UniDepthV2 (중형 모델, 실측 K+3차원 좌표)", "4.01 FPS (249.54 ms)", "6.17 FPS", "34.32% (전체 83.83%)", "속도·정확도 준실시간 균형점"],
            ["UniDepthV2 (대형 모델, 실측 K+3차원 좌표)", "2.56 FPS (390.06 ms)", "2.86 FPS", "29.45% (전체 67.23%)", "속도·정확도 모두 미달"],
            ["NDDepth (실내 모델, 실측 K)", "1.04 FPS (957.49 ms)", "1.69 FPS", "26.35% (2.0m 17.14%)", "정확도 상위 / 속도·오차 미달"],
            ["ZoeDepth (실내·실외 통합, 실측 K)", "0.99 FPS (1,014.75 ms)", "1.76 FPS", "25.88% (2.0m 16.09%)", "정확도 최상위 / 속도·오차 미달"],
        ],
        col_widths=[2500, 1750, 1250, 2148, 2000],
        alignments=["left", "center", "center", "center", "center"],
        font_sz=16,
    ))
    add(make_bullet("ToF 센서 결합 시 동시 달성 가능성", "ToF 센서 보정 연산 자체는 계산량이 매우 적어 전체 처리 속도에 거의 영향을 주지 않음. 따라서 4~6 FPS 수준으로 빠르게 동작하는 경량·중형 AI 알고리즘(UniDepthV2 경량·중형 모델 등)에 ToF 센서 보정을 결합했을 때 오차율이 5% 이내로 내려온다면 두 목표의 동시 달성을 기대할 수 있으며, 이를 현재 진행 중인 2차 테스트에서 실측 검증하고 있음."))
    add(make_empty_p(after=50))

    # 2 Q5
    add(make_q_box("Q5.", "실험실 환경이 아닌 실제 산업 및 용접 현장에서도 적용 가능한 기술인가?"))
    add(make_a_lead("A5.", "현 단계에서는 통제된 실험실 환경에서도 순수 소프트웨어 단독 오차가 크고 실제 현장 변수 검증이 이루어지지 않아, 즉시 현장 적용은 어려움."))
    add(make_bullet("실험실 환경의 1차 테스트 한계", "조명과 배경이 일정하게 통제된 실험실 환경에서도 초근접 구간(0.3~1.0m) 최고 성능 AI 알고리즘(Depth Anything V3)의 평균 물체 크기 추정 오차율이 64.32%(0.3m 98.03% ~ 1.0m 54.42%)로 높게 나타남."))
    add(make_bullet("실제 산업·용접 현장의 미검증 변수", "실제 산업 및 용접 현장에는 실험실에 없는 아래 5가지 가혹 변수가 존재하므로, 본격 적용 전 현장 조건을 반영한 별도 실증 테스트가 필수임."))
    add(make_sub_bullet("①", "강한 용접 불꽃(아크 빛)", "강렬한 빛 포화로 카메라 영상이 하얗게 날아가 거리 추정이 왜곡되는 현상"))
    add(make_sub_bullet("②", "용접 연기 및 분진(흄)", "공기 중 연기가 시야를 가려 AI 알고리즘 및 광학 센서 측정값을 교란하는 현상"))
    add(make_sub_bullet("③", "금속 표면 난반사", "광택 있는 금속 표면의 빛 반사로 깊이 추정 오차가 급증하는 현상"))
    add(make_sub_bullet("④", "장비 진동", "카메라와 센서 사이의 장착 각도가 미세하게 틀어져 외부 파라미터 정합 오차가 커지는 현상"))
    add(make_sub_bullet("⑤", "작업물·장비에 의한 가려짐", "로봇 팔이나 지그가 대상 물체 일부를 가려 경계 추정이 불안정해지는 현상"))
    add(make_empty_p(after=50))

    # 2 Q6
    add(make_q_box("Q6.", "SW만으로 목표 성능 달성이 어렵다면 그 이유가 추가적인 기술개발로 극복할 수 있는 문제인지, 단안 카메라 방식의 근본적인 기술적 한계인지?"))
    add(make_a_lead("A6.", "추가 개발로 개선 가능한 요인(데이터 정밀도·추가 학습)과 단안 카메라의 근본적 기하 한계가 함께 작용하는 문제이며, 순수 소프트웨어만으로 5% 미만을 상시 유지할 수 있을지는 불확실함."))
    add(make_bullet("추가 기술개발로 개선 가능한 영역", "1차 테스트 데이터 수집 과정에서 보급형 수동 계측 도구와 육안 정렬로 인해 기준값 자체에 오차가 유입됨. 정밀 계측 장비로 데이터를 다시 구축하고 카메라 보정(캘리브레이션)과 환경 특화 추가 학습(파인튜닝)을 적용하면 현재보다 정확도를 개선할 여지는 충분히 있음."))
    add(make_bullet("단안 카메라 방식의 근본적 한계", "카메라 1대로 찍은 2차원 사진에는 실제 크기 기준이 없기 때문에, '가까이 있는 작은 물체'와 '멀리 있는 큰 물체'가 사진상 동일한 크기로 보이는 기하학적 모호성(절대 스케일 모호성)이 근본적으로 존재함 [9]. 따라서 촬영 거리나 배경이 수시로 바뀌는 환경에서 순수 소프트웨어만으로 5% 미만의 오차를 항상 보장하기는 어렵다고 판단함."))
    add(make_empty_p(after=50))

    # 2 Q7
    add(make_q_box("Q7.", "최종적으로 SW 기반 기술의 실용화 가능 여부에 대한 연구진의 기술적 판단과 근거를 요청함."))
    add(make_a_lead("A7.", "촬영 조건이 수시로 변하는 일반 환경에서는 현시점 순수 소프트웨어(SW) 단독 상용화가 불가능하며, 카메라와 대상 물체 거리가 완전히 고정된 환경에서만 조건부 활용 가능성을 검토할 수 있음."))
    add(make_bullet("판단 근거 ① 정확도 기준 미달", "1차 테스트에서 7종 AI 알고리즘의 구간별 최저 평균 물체 크기 추정 오차율이 16~17%(2.0m 구간) 수준으로 요구 기준(5% 이내)을 크게 초과함."))
    add(make_bullet("판단 근거 ② 처리 속도 및 환경 제약", "실제 타겟 보드(Jetson AGX Orin)에서 5 FPS 이상 처리 속도를 내는 경량 AI 알고리즘은 오차율이 43~55%대로 매우 높으며, 1차 테스트 수동 계측 오차와 단안 카메라의 근본적 스케일 모호성이 존재함."))
    add(make_bullet("고정 환경 조건부 활용 가능성", "카메라 설치 위치, 촬영 대상 물체, 작업 거리가 완전히 고정된 제한적 환경이라면 초기 1회 보정으로 기준 거리(앵커)를 고정하여 소프트웨어 기반 거리 추정을 활용하는 방안을 검토해 볼 수 있음(단, 시간 경과 및 조명 변화에 따른 오차 재이탈(드리프트) 여부 검증 선행 필요)."))
    add(make_bullet("현실적 실용화 대안", "일반 작업 환경에서 단기적으로 5% 이내 신뢰성을 확보하기 위해서는 ToF 센서 등 실제 거리를 측정하는 하드웨어 보조 센서와 AI 알고리즘을 실시간으로 결합하는 방식이 가장 현실적인 대안으로 판단됨."))
    add(make_empty_p(after=60))

    # =========================================================================
    # 3. ToF 센서 도입 목적 및 향후 테스트 방향
    # =========================================================================
    add(make_h1("3.", "ToF 센서 도입 목적 및 향후 테스트 방향"))

    # --- 3-1 ---
    add(make_h2("3-1. ToF 센서 도입 목적"))

    # 3-1 Q1
    add(make_q_box("Q1.", "기존 AI 알고리즘의 성능 검증 결과를 기반으로 ToF 센서를 도입하려는 구체적인 이유는 무엇인가?"))
    add(make_a_lead("A1.", "1차 테스트에서 확인된 순수 AI 알고리즘 단독 오차율 초과 문제를 해결하기 위해, 후보 보조 센서 4종 중 비용 효율과 하드웨어 연동성이 가장 우수한 ToF 센서를 선정함."))
    add(make_bullet("도입 배경", "1차 테스트에서 순수 AI 알고리즘만으로는 요구 기준(오차율 5% 이내)을 충족하기 어렵다는 점이 확인되어, 실제 물리적 거리 기준을 제공해 줄 보조 거리 센서 도입이 필요함."))
    add(make_bullet("후보 보조 센서 4종 비교 검토 결과", "적용 가능한 보조 센서 4종을 비교하여 비용과 운용 조건에 맞는 2종을 최종 채택함."))
    add(make_sub_bullet("①", "적외선(IR) 패턴 프로젝터 (제외)", "정밀도는 높으나 장비 단가가 높아 비용 효율성이 떨어져 제외함."))
    add(make_sub_bullet("②", "관성 측정 장치(IMU, 제외)", "카메라가 이동하면서 거리를 추정하는 방식에 적합해 고정형 카메라 환경에는 부적합하여 제외함."))
    add(make_sub_bullet("③", "1D ToF 센서 (단일 지점 측정, 채택)", "저비용으로 1개 지점의 실제 거리를 빠르고 쉽게 연동할 수 있어 기초 비교 대상으로 채택함 [14]."))
    add(make_sub_bullet("④", "8×8 Zone ToF 센서 (64개 구역 측정, 채택)", "저비용·소형이면서 64개 격자 구역의 실제 거리를 동시에 제공해 보정 정밀도와 안정성을 크게 높일 수 있어 주력 검증 센서로 채택함 [14]. (※ 타 사양 센서 장비가 지원될 경우 추가 비교 테스트 가능)"))
    add(make_empty_p(after=50))

    # 3-1 Q2
    add(make_q_box("Q2.", "ToF 센서를 통해 해결하고자 하는 기술적 문제는 무엇인가?"))
    add(make_a_lead("A2.", "단안 깊이 추정 AI 알고리즘의 근본 한계인 절대 거리 기준(절대 스케일) 모호성과 초근접 구간(0.3~1.0m)의 거리 오차 붕괴 문제를 해결하고자 함."))
    add(make_bullet("해결 문제 ① 절대 스케일 모호성 해소", "카메라 1대 사진만으로는 물체의 상대적 원근감(가까움/멀음)은 잘 파악하지만 정확한 미터(m) 단위 절대 거리를 맞추지 못함. ToF 센서가 실제 거리 기준값을 제공해 이 문제를 해결함."))
    add(make_bullet("해결 문제 ② 초근접 구간 거리 오차 붕괴 보완", "1차 테스트에서 1.0m 이하 초근접 구간 오차가 64% 이상으로 급증했던 현상을 ToF 센서의 근거리 실측값으로 실시간 보정하여 억제함."))
    add(make_empty_p(after=50))

    # 3-1 Q3
    add(make_q_box("Q3.", "ToF 센서의 실제 거리 측정값을 활용하여 AI 알고리즘의 거리 추정 정확도를 개선하려는 것인가?"))
    add(make_a_lead("A3.", "ToF 센서가 측정한 실제 거리 값을 절대 기준점(앵커)으로 삼아, AI 알고리즘이 추정한 사진 전체의 깊이 지도를 실제 미터(m) 단위로 보정하는 방식임."))
    add(make_bullet("AI 알고리즘과 ToF 센서의 역할 분담", "두 기술이 서로의 약점을 보완하는 구조로 결합함."))
    add(make_sub_bullet("①", "AI 알고리즘의 역할", "사진 전체 픽셀에 대해 어디가 가깝고 어디가 먼지 촘촘한 상대적 깊이 구조(고밀도 깊이 지도)를 생성함."))
    add(make_sub_bullet("②", "ToF 센서의 역할", "빛의 왕복 시간을 이용해 1개 지점(1D) 또는 64개 구역(8×8)의 정확한 실제 거리(Z축 절대 기준값)를 측정해 제공함."))
    add(make_bullet("정확도 개선 원리", "AI 알고리즘이 추정한 깊이 값과 ToF 센서가 실제로 잰 거리 값의 비율(배율) 및 차이를 계산한 뒤, 이 보정 계수를 사진 전체의 AI 깊이 지도에 적용하여 전체 영역의 거리 추정 정확도를 높임."))
    add(make_empty_p(after=50))

    # 3-1 Q4
    add(make_q_box("Q4.", "ToF 센서를 AI 학습 및 초기 보정 목적으로만 활용하려는 것인가, 아니면 최종 제품에도 상시 장착하여 실시간으로 활용하려는 것인가?"))
    add(make_a_lead("A4.", "현재는 ToF 센서를 상시 장착하여 실시간으로 거리를 보정하는 방식을 우선 검증 중이며, 2차 테스트 완료 후 초기 보정 전용 방식의 적용 효율성도 추가로 비교 검토할 예정임."))
    add(make_bullet("1순위 검증 방식 (상시 장착 실시간 보정)", "촬영 거리나 주변 환경이 변하더라도 매 프레임마다 ToF 센서의 실제 거리로 AI 깊이 지도를 즉시 보정하므로 안정성이 높음. 현재 진행 중인 2차 테스트는 이 상시 장착 실시간 보정 방식을 기준으로 수행함."))
    add(make_bullet("후속 검토 방식 (초기 보정 전용)", "카메라와 대상 물체 거리가 고정된 환경에서는 초기 설치 시에만 ToF 센서로 보정하고 이후에는 소프트웨어만으로 운용할 수 있는지(시간·환경 변화에 따른 오차 재이탈 여부) 2차 테스트 이후 추가로 비교 판단할 예정임."))
    add(make_empty_p(after=50))

    # --- 3-2 ---
    add(make_h2("3-2. ToF 센서 적용 후 기대 성능"))

    # 3-2 Q1
    add(make_q_box("Q1.", "ToF 센서와 AI 알고리즘을 결합할 경우 예상되는 거리 추정 정확도는 어느 정도인가?"))
    add(make_a_lead("A1.", "ToF 보정 개발을 위한 샘플 테스트(4장)에서 평균 물체 크기 추정 오차율이 6~10%대까지 크게 줄었으며, 센서 정합을 고도화하면 2차 테스트에서 목표 기준인 5% 이내 진입을 기대할 수 있음."))
    add(make_bullet("1D ToF 센서 샘플 테스트 결과 (4장, Depth Anything V3)", "보정 전 평균 오차율 21.42%에서 배율 보정 및 물체 앞면 우선 추출 기법을 적용한 결과 평균 10.62%로 감소함(4장 중 2장은 1.92%, 4.04%로 5% 미만 달성)."))
    add(make_bullet("8×8 Zone ToF 센서 샘플 테스트 결과 (4장, Depth Anything V3)", "보정 전 평균 오차율 23.72%에서 64개 구역 다중 보정·이상치 제거·앞면 우선 추출 기법을 적용한 결과 평균 6.73%(최대 9.95%, 개별 최저 3.69%)로 대폭 감소함."))
    add(make_bullet("기대 수준 및 정식 검증 필요성", "현재 수행 중인 카메라-센서 간 외부 파라미터 미세 정합 고도화를 적용하면 5% 이내 진입이 가능할 것으로 기대됨. 다만 위 수치는 4장 소규모 샘플과 단일 AI 알고리즘 결과이므로, 현재 진행 중인 2차 테스트(전체 거리 구간·전체 AI 알고리즘) 완료 후 최종 정확도를 확정할 예정임."))
    add(make_empty_p(after=50))

    # 3-2 Q2
    add(make_q_box("Q2.", "1D ToF 센서와 8×8 Zone ToF 센서를 각각 검증하는 목적은 무엇인가?"))
    add(make_a_lead("A2.", "단일 지점만 측정하는 저비용 1D ToF 센서와 64개 구역을 동시에 측정하는 8×8 Zone ToF 센서 간의 보정 정밀도 및 안정성 차이를 비교 검증하기 위함임."))
    add(make_bullet("1D ToF 센서 (VL53L1X) 검증 목적", "가장 저렴한 단일 지점(1×1) 거리 센서만으로 보정했을 때의 효율을 확인함. 단, 기준점이 1곳뿐이므로 센서 측정점이 배경에 닿거나 AI 알고리즘 출력 특성에 따라 비측정 영역의 정밀도가 떨어질 수 있는 한계를 함께 점검함 [14]."))
    add(make_bullet("8×8 Zone ToF 센서 (VL53L5CX) 검증 목적", "64개 격자 구역의 공간별 거리 분포를 동시에 확보하여, 배경이 섞인 측정 구역을 자동으로 걸러내고 대상 물체 주변에 가중치를 두어 1D ToF 대비 훨씬 높은 보정 정밀도와 안정성을 얻을 수 있는지 검증함 [14]."))
    add(make_bullet("센서 기반 AI 깊이 보정 4단계 동작 원리", "ToF 센서가 측정한 실제 거리 값을 AI 알고리즘의 사진 깊이 지도에 맞추는 구체적인 보정 절차는 아래 4단계로 구성됨."))
    add(make_mixed_p([
        ("text", "◦ ", 19, BLUE_ACCENT, True),
        ("text", "1단계 — 3차원→2차원 좌표 정합 및 측정 구역 매칭 (", 19, NAVY, True),
        ("xml", assets["math_3_2_1"][0]),
        ("text", ") [9]: ", 19, NAVY, True),
        ("text", "유효 거리(0.04~4.0m) 내의 정상 센서 값만 추린 뒤, 카메라와 센서 사이의 장착 위치·각도 차이(외부 파라미터)를 반영해 센서가 잰 3차원 지점을 카메라 사진 위 픽셀 위치로 옮김. 이후 해당 측정 구역 중심부(1D 60%, 8×8 80%)에서 AI 알고리즘이 추정한 깊이 대표값(중앙값)과 센서 실제 거리 값을 1:1로 짝지음.", 19, TEXT_DARK, False),
    ], indent_left=700, hanging=220, before=18, after=32))
    add(make_mixed_p([
        ("text", "◦ ", 19, BLUE_ACCENT, True),
        ("text", "2단계 — 1D ToF 단일 배율 보정 (", 19, NAVY, True),
        ("xml", assets["math_3_2_2"][0]),
        ("text", ") [12]: ", 19, NAVY, True),
        ("text", "측정 지점이 1개이므로 센서가 잰 실제 거리와 AI 추정 거리의 비율(배율)을 구해 사진 전체 AI 깊이 지도에 똑같이 곱해 크기를 맞춤(Depth Anything V2처럼 거리의 역수를 출력하는 알고리즘은 직선 보정 후 역수를 취해 미터 거리로 변환).", 19, TEXT_DARK, False),
    ], indent_left=700, hanging=220, before=18, after=32))
    add(make_mixed_p([
        ("text", "◦ ", 19, BLUE_ACCENT, True),
        ("text", "3단계 — 8×8 Zone ToF 다중 구역 보정 (", 19, NAVY, True),
        ("xml", assets["math_3_2_3"][0]),
        ("text", ") [10~12]: ", 19, NAVY, True),
        ("text", "카메라 시야 안에 들어오는 약 33~36개 유효 측정 구역을 활용해 아래 3가지 기법을 조합하여 정밀 보정함.", 19, TEXT_DARK, False),
    ], indent_left=700, hanging=220, before=18, after=22))
    add(make_sub_sub_bullet("①", "배율 단독 보정 (Scale-only)", "튀는 측정값을 제외한 중간 배율(s)을 구해 전체 AI 깊이 지도에 곱하는 안정적 보정 방식"))
    add(make_sub_sub_bullet("②", "배율+이동 동시 보정 (Huber-IRLS 선형 회귀) [11]", "배율(s)과 전체적으로 일정하게 밀린 거리 오차(t)를 함께 직선으로 맞추되, 보정이 불안정하면 자동으로 배율 단독 보정으로 전환하는 방식"))
    add(make_sub_sub_bullet("③", "배경 이상치 제거 및 근접 가중 보정 (RANSAC ±12%) [10]", "배경이 섞여 오차가 크게 튀는 구역을 자동 제외하고, 측정 대상 물체와 가까운 구역에 더 높은 가중치를 부여해 정밀도를 높이는 방식"))
    add(make_sub_bullet("◦", "4단계 — 모서리 경계 번짐 완화 (전경 우선 추출)", "대상 물체 테두리(측정 끝점) 주변에서 뒤쪽 배경의 먼 거리가 섞이는 현상을 줄이기 위해, 주변 픽셀의 평균이나 중앙값 대신 카메라 쪽에 가까운 앞면 표면 값(하위 20% 백분위수)을 우선 추출하는 방식을 병행함."))
    add(make_table(
        ["기호", "명칭", "단위", "비전공자 해설"],
        [
            [assets["sym2_maths"][0], "센서 / 카메라 3차원 좌표", "m", "ToF 센서 기준으로 측정된 3차원 위치를 카메라 기준 3차원 위치로 변환한 좌표"],
            [assets["sym2_maths"][1], "외부 파라미터 (회전·이동)", "°, mm", "카메라와 ToF 센서 사이의 바라보는 각도 차이(R)와 물리적 장착 거리 차이(t)"],
            [assets["sym2_maths"][2], "ToF 센서 실제 측정 거리", "m", "ToF 센서가 빛의 왕복 시간으로 직접 측정한 실제 물리적 거리"],
            [assets["sym2_maths"][3], "AI 추정 깊이 (구역 대표값)", "m (상대값)", "ToF 측정 구역에 해당하는 카메라 사진 영역에서 AI 알고리즘이 추정한 깊이 중앙값"],
            [assets["sym2_maths"][4], "보정 전 / 보정 후 AI 깊이 지도", "m", "센서 보정 전 AI 알고리즘의 원본 깊이 지도와 센서 값으로 보정한 최종 깊이 지도"],
            [assets["sym2_maths"][5], "스케일 배율 / 거리 오프셋", "무차원, m", "AI 깊이에 곱해 전체 크기를 맞추는 배율(s)과 일정하게 밀린 거리를 보정하는 값(t)"],
            [assets["sym2_maths"][6], "역깊이 선형 보정 계수", "1/m", "거리의 역수(1/거리)를 출력하는 AI 알고리즘을 실제 미터 거리로 직선 정렬하는 계수"],
        ],
        col_widths=[1400, 2200, 1000, 5048],
        alignments=["center", "left", "center", "left"],
        font_sz=16,
    ))
    add(make_empty_p(after=50))  # Prevents Word from merging Q3 into symbol table!

    # 3-2 Q3
    add(make_q_box("Q3.", "ToF 센서가 직접 측정하지 않는 영상 내 다른 영역에 대해서도 정확한 거리 추정이 가능한가?"))
    add(make_a_lead("A3.", "ToF 센서로 산출한 절대 거리 보정 계수를 사진 전체의 AI 깊이 지도에 적용하므로, 센서가 직접 비추지 않는 영상 내 다른 영역에서도 거리 추정이 가능함."))
    add(make_bullet("비측정 영역 추정 원리", "AI 알고리즘은 사진 전체 모든 픽셀의 상대적인 앞뒤 거리 구조를 이미 계산해 두며, ToF 센서는 그중 측정 구역의 실제 거리를 재어 전체 지도의 미터(m) 환산 기준(배율 및 오프셋)을 잡아줌. 이 환산 기준을 영상 전체 픽셀에 적용하면 센서가 닿지 않는 영역의 거리도 함께 산출됨."))
    add(make_bullet("기술적 제약 사항", "현재 적용 중인 보정 방식은 사진 전체에 동일한 직선 비율을 적용하는 방식(전역 선형 보정)이므로, ToF 센서 측정 구역과 실제 거리 차이가 매우 크거나 초근접 구간에서 비선형 왜곡이 심하게 발생하는 외곽 영역에서는 오차가 상대적으로 커질 수 있음."))
    add(make_empty_p(after=50))

    # 3-2 Q4
    add(make_q_box("Q4.", "ToF 센서만 사용하는 방식 대비 AI 알고리즘을 함께 사용함으로써 얻을 수 있는 기술적 이점은 무엇인가?"))
    add(make_a_lead("A4.", "저해상도 ToF 센서의 듬성듬성한 공간 해상도 한계를 AI 알고리즘의 고밀도 픽셀 추정으로 보완하여, 정밀한 물체 경계 인식과 전체 영역 3차원 거리 계측을 동시에 달성할 수 있음."))
    add(make_bullet("현행 ToF 센서 단독 사용의 한계", "현재 검토 중인 1D ToF 센서(1개 지점)와 8×8 Zone ToF 센서(64개 격자 구역)는 해상도가 극히 낮아, 대상 물체의 정확한 테두리 위치나 가로·세로 크기 및 세밀한 표면 거리를 단독으로 파악할 수 없음."))
    add(make_bullet("AI 알고리즘 결합 시 기술적 이점", "AI 알고리즘이 수십만 개 픽셀 단위의 촘촘한(고밀도) 깊이 지도를 만들어 주고 ToF 센서가 정확한 실제 거리 기준을 잡아줌으로써, 저비용 센서 구성만으로도 대상 물체 모서리 치수 계측과 전체 영상 거리 추정을 동시에 수행할 수 있음."))
    add(make_empty_p(after=50))

    # 3-2 Q5
    add(make_q_box("Q5.", "ToF 센서를 적용하더라도 목표 정확도 및 처리 속도를 확보하지 못할 경우 대안은 무엇인가?"))
    add(make_a_lead("A5.", "2차 테스트에서 목표 기준(오차율 5% 미만 및 5 FPS)을 충족하지 못할 경우, 상위 사양 보조 거리 센서 추가 도입 검증과 작업 환경 특화 AI 알고리즘 추가 학습(파인튜닝)을 순차적으로 검토할 예정임."))
    add(make_bullet("대안 ① 상위 사양 보조 거리 센서 도입 및 비교 검증", "현재 8×8 Zone ToF 센서보다 공간 해상도가 높은 고해상도 ToF 센서, LiDAR 센서, 구조광 방식 센서 등 타 사양 하드웨어 센서를 도입해 보정 정밀도를 비교 검증함."))
    add(make_bullet("대안 ② 작업 환경 특화 AI 알고리즘 추가 학습(파인튜닝)", "실제 산업용 카메라와 대상 작업 환경(초근접 구간 포함)에서 정밀 계측 데이터를 수집하여, 경량·고속 AI 알고리즘을 해당 환경에 특화해 추가 학습시킴으로써 정확도와 처리 속도를 동시에 끌어올리는 방안을 검토함."))
    add(make_empty_p(after=50))

    # --- 3-3 ---
    add(make_h2("3-3. 향후 테스트 방식 및 검증 계획"))

    # 3-3 Q1
    add(make_q_box("Q1.", "향후 진행할 테스트는 기존 AI 알고리즘(SW)과 ToF 센서(HW)를 결합하여 진행하는 것인가, 아니면 ToF 센서(HW)만을 단독으로 검증하는 것인가?"))
    add(make_a_lead("A1.", "2차 테스트는 기존 AI 알고리즘(SW)과 ToF 센서(HW)를 실시간으로 결합하는 방식으로 진행하며, 현행 ToF 센서(HW) 단독 검증은 제외함."))
    add(make_bullet("하드웨어 단독 검증 제외 사유", "현재 도입한 1D ToF 센서(1개 지점)와 8×8 Zone ToF 센서(64개 격자 구역)는 저해상도 기준 센서이므로, 사진 속 대상 물체의 경계 인식이나 물체 크기 측정 같은 요구 기능을 센서 단독으로 수행할 수 없음."))
    add(make_bullet("2차 테스트 주력 방향", "동일한 데이터셋에서 AI 알고리즘 단독 결과(1차 테스트 기준선)와 ToF 센서를 실시간 결합한 결과를 나란히 비교하여 보정 효과를 정량적으로 검증함."))
    add(make_empty_p(after=50))

    # 3-3 Q2
    add(make_q_box("Q2.", "HW 단독 테스트라면 센서 자체의 측정 성능을 확인하기 위한 기초 검증인지, SW 기반 거리 추정 기술을 대체하기 위한 검증인지?"))
    add(make_a_lead("A2.", "하드웨어(HW) 단독 테스트는 수행하지 않으며, 현행 ToF 센서는 소프트웨어(SW)를 대체하는 장비가 아니라 AI 알고리즘의 절대 거리 기준을 보정해 주는 보조 센서 역할을 수행함."))
    add(make_bullet("센서의 명확한 역할 정의", "1D 및 8×8 Zone ToF 센서는 고해상도 3D 스캐너처럼 단독으로 거리 지도를 생성하는 대체 장비가 아니라, 단안 깊이 추정 AI 알고리즘의 절대 거리 오차를 실시간으로 교정해 주는 보조 장치로 활용함."))
    add(make_empty_p(after=50))

    # 3-3 Q3
    add(make_q_box("Q3.", "SW와 HW를 결합하는 테스트라면 구체적으로 어떠한 방식으로 AI 알고리즘과 센서 데이터를 결합할 계획인가?"))
    add(make_a_lead("A3.", "카메라와 센서 사이의 외부 파라미터를 이용해 ToF 측정 지점을 카메라 사진 위에 정확히 투영한 뒤, AI 깊이 대표값과 센서 실제 거리를 매칭해 배율·선형 보정 및 이상치 제거·앞면 우선 추출을 결합함."))
    add(make_bullet("외부 파라미터(Extrinsics)의 의미", "카메라 렌즈 중심과 ToF 센서 중심은 물리적으로 서로 떨어져 나란히 장착되므로, 두 장비 사이의 물리적 위치 차이(가로 dx, 세로 dy, 앞뒤 dz — 밀리미터 단위)와 바라보는 방향 차이(상하 pitch, 좌우 yaw, 기울기 roll — 도 단위)를 수치로 나타낸 값임. 이 값을 정확히 알아야 센서가 측정한 3차원 지점을 카메라 사진 위의 정확한 픽셀 위치로 옮겨 짝지을 수 있음(근거리 시차 보정) [9]."))
    add(make_bullet("구체적 4단계 결합 절차", "2차 테스트에 적용하는 소프트웨어-하드웨어 결합 파이프라인은 아래 순서로 동작함."))
    add(make_sub_bullet("①", "좌표 투영 및 매칭", "외부 파라미터로 ToF 센서의 3차원 측정 구역을 카메라 사진 위에 투영하고, 해당 구역 내 AI 추정 깊이 대표값(중앙값)과 센서 실제 거리 값을 짝지음."))
    add(make_sub_bullet("②", "배경 이상치 제거 (RANSAC)", "8×8 Zone ToF의 64개 구역 중 배경이 섞여 오차가 크게 튀는 구역을 자동으로 걸러냄 [10]."))
    add(make_sub_bullet("③", "전체 깊이 지도 스케일 보정", "유효 구역의 센서 실제 거리와 AI 추정 깊이를 비교해 배율 및 이동 오차 보정 계수(Scale / Huber-IRLS Affine)를 계산하고, 이를 사진 전체 AI 깊이 지도에 적용함 [11, 12]."))
    add(make_sub_bullet("④", "모서리 경계 번짐 완화", "물체 양 끝점 측정 시 뒤쪽 배경 거리가 섞이지 않도록 주변 픽셀 중 카메라에 가까운 앞면 값(하위 20% 백분위수)을 우선 추출해 최종 크기를 계산함."))
    add(make_empty_p(after=50))

    # 3-3 Q4
    add(make_q_box("Q4.", "기존 SW 단독 방식, HW 단독 방식, SW·HW 결합 방식에 대해 동일한 실험 조건 및 평가 기준으로 성능을 비교할 계획이 있는가?"))
    add(make_a_lead("A4.", "카메라 영상과 ToF 센서 데이터를 동시에 수집한 동일 데이터셋에서 소프트웨어(SW) 단독 방식과 소프트웨어·하드웨어(SW·HW) 결합 방식을 동일 기준으로 비교 검증하며, 하드웨어(HW) 단독 방식은 제외함."))
    add(make_table(
        ["비교 방식 구분", "2차 테스트 포함 여부", "기술적 판단 및 비교 검증 방향"],
        [
            ["소프트웨어(SW) 단독 방식", "포함 (비교 기준선)", "이미지와 센서 데이터를 함께 수집한 동일 데이터셋에서 이미지만 입력해 순수 AI 알고리즘으로 추론한 결과를 기준선으로 산출함."],
            ["소프트웨어·하드웨어\n(SW·HW) 결합 방식", "포함 (주력 검증)", "동일 데이터셋에서 이미지와 ToF 센서 데이터를 함께 입력해 보정 추론을 수행하고, 소프트웨어 단독 결과와 동일한 기준으로 정확도·속도·측정 범위를 비교 분석함."],
            ["하드웨어(HW) 단독 방식", "제외 (단독 적용 불가)", "현행 저해상도(1D, 8×8) ToF 센서만으로는 대상 물체 영역 인식 및 모서리 길이 측정 등 요구 기능을 단독 수행하기 어려워 제외함."],
        ],
        col_widths=[2100, 1750, 5798],
        alignments=["center", "center", "left"],
        font_sz=16,
    ))
    add(make_empty_p(after=50))

    # 3-3 Q5
    add(make_q_box("Q5.", "각 방식에 대한 거리 추정 정확도, 처리 속도, 측정 가능 범위 및 실제 산업 현장 적용 가능성을 비교할 수 있는가?"))
    add(make_a_lead("A5.", "동일 데이터셋 기반으로 소프트웨어(SW) 단독과 소프트웨어·하드웨어(SW·HW) 결합 방식의 정확도·처리 속도·측정 범위를 정량 비교할 수 있으며, 산업 현장 적용 여부는 2차 테스트 완료 후 판단해야 함."))
    add(make_bullet("정량 비교 가능 항목", "동일한 실험 조건에서 물체 크기 및 거리 추정 오차율(MAPE), 초당 처리 프레임 수(FPS), 안정적 측정 가능 거리 범위(0.3~3.0m 구간별 오차)를 같은 기준으로 비교 산출함."))
    add(make_bullet("실제 산업 현장 적용 가능성 판단", "목표 오차율 5% 미만 기준으로 현 단계에서 즉시 산업 현장에 적용하기는 어려우며, 2차 테스트에서 5% 미만 달성 여부를 확인한 뒤 용접 불꽃·연기·금속 반사 등 현장 변수를 반영한 추가 실증을 거쳐 적용 가능성을 최종 판단해야 함."))
    add(make_empty_p(after=50))

    # 3-3 Q6
    add(make_q_box("Q6.", "HW 단독 방식으로 목표 성능을 충족할 경우에도 AI 알고리즘을 결합해야 하는 기술적 이유가 있는가?"))
    add(make_a_lead("A6.", "현재 도입한 저해상도 ToF 센서 단독으로는 물체의 정밀한 경계와 수십만 픽셀 단위의 촘촘한 거리 정보를 얻을 수 없으므로, AI 알고리즘 결합이 필수적임."))
    add(make_bullet("저해상도 센서의 구조적 한계", "1D ToF 센서(1개 지점)나 8×8 Zone ToF 센서(64개 격자 구역)는 특정 지점까지의 거리 정확도는 높을 수 있으나, 카메라 영상 속 어느 픽셀이 대상 물체의 시작점과 끝점인지 구분하고 물체 표면 전체의 3차원 형태를 그려낼 해상도가 없음."))
    add(make_bullet("결합을 통한 상호 보완 가치", "AI 알고리즘이 고밀도 픽셀별 거리 구조와 경계 정보를 제공하고 ToF 센서가 정확한 실제 거리 기준을 보정해 줌으로써, 고가의 3D 스캐너 없이도 정밀한 치수 계측 및 향후 3D 형상 재구성으로 확장할 수 있음."))
    add(make_empty_p(after=50))

    # 3-3 Q7
    add(make_q_box("Q7.", "향후 테스트별 목적, 예상 결과, 성능 평가 기준 및 세부 일정을 어떻게 수립하고 있는가?"))
    add(make_a_lead("A7.", "1월 초까지 2차 테스트(3개 세부 검증 병행)를 완료하고, 절대 거리 추정 오차율 5% 미만 달성 여부에 따라 후속 단계를 분기하여 추진할 계획임."))
    if assets["drawing_p"] is not None:
        add(assets["drawing_p"])
    add(make_bullet("세부 검증 단계 및 일정 (위 일정표 참조)", "12월 중순부터 1월 초까지 2차 테스트를 통합 병행 수행하고, 1월 초 판정 결과에 따라 1월 하순까지 후속 단계를 분기 추진함."))
    add(make_sub_bullet("①", "2차 테스트 통합 병행 검증 (12월 중순 ~ 1월 초)", "아래 3가지 항목을 동일 데이터셋에서 병행 검증함."))
    add(make_sub_sub_bullet("-", "전체 AI 알고리즘 보정 정확도 검증", "기존 절대 깊이 추정 7종 및 상대 깊이 모델 포함 총 8종 AI 알고리즘의 ToF 보정 전·후 거리별 오차율 비교"))
    add(make_sub_sub_bullet("-", "경량·대형 모델 보정 성능 차이 비교", "모델 크기에 따른 ToF 보정 오차 개선 폭 및 깊이 구조 안정성 분석"))
    add(make_sub_sub_bullet("-", "Jetson AGX Orin 처리 속도 실측", "실제 타겟 보드에서의 초당 처리 프레임 수(FPS) 측정 및 정확도-속도 균형 분석"))
    add(make_sub_bullet("②", "1월 초 판정 및 후속 단계 분기 (1월 초 ~ 1월 하순)", "오차율 5% 미만 달성 시 '코드 최적화 및 최종 모델 선정'으로 전환하고, 미달 시 '대체 보정 기법 및 신규 상위 센서 도입 검토'로 전환해 원인을 분석하고 대안을 도출함."))
    add(make_bullet("예상 결과", "ToF 보정 개발을 위한 샘플 테스트(4장, Depth Anything V3)에서 평균 오차가 23.72%에서 6.73%(개별 3.69%)로 감소한 점을 고려하면, 외부 파라미터 정합 고도화를 병행할 경우 5% 이내 달성 가능성이 있을 것으로 기대됨. 또한 보정 연산 부하가 매우 작아 4~6 FPS 대역 경량 모델(UniDepthV2 경량·중형 모델 등)의 속도 유지와 정확도 개선 여부를 중점 확인할 예정임."))
    add(make_bullet("최종 성능 평가 기준", "절대 거리 추정 오차율 5% 미만을 1차 통과 기준으로 설정하고, 해당 기준을 통과한 구성 중 Jetson AGX Orin 보드에서 가장 높은 초당 처리 프레임 수(FPS)를 보이는 AI 알고리즘을 최종 선정함."))
    add(make_empty_p(after=60))

    # =========================================================================
    # 4. HW 센서 기반 기술의 확장 가능성
    # =========================================================================
    add(make_h1("4.", "하드웨어(HW) 센서 기반 기술의 확장 가능성"))

    # 4 Q1
    add(make_q_box("Q1.", "HW 센서를 활용하는 최종 목적이 단순한 절대 거리 측정인가?"))
    add(make_a_lead("A1.", "1차 핵심 목적은 목표 기준(오차율 5% 이내)을 만족하는 절대 거리 추정 정확도 확보이며, 이를 기반으로 향후 물체 치수 측정 및 3D 형상 재구성까지 확장할 수 있는 가능성을 함께 검토 중임."))
    add(make_bullet("단기 목표 (1차 목적)", "단안 깊이 추정 AI 알고리즘의 절대 거리 오차를 ToF 센서로 보정하여 실용화 가능한 5% 이내 거리 정확도와 실시간 처리 속도를 확보하는 것임."))
    add(make_bullet("중장기 확장 목표", "절대 거리가 정확히 보정된 깊이 지도가 확보되면, 각 픽셀을 3차원 좌표로 변환해 물체의 가로·세로·높이 치수 측정 및 3D Point Cloud(3차원 점군 데이터) 생성까지 단계적으로 확장할 수 있음."))
    add(make_empty_p(after=50))

    # 4 Q2
    add(make_q_box("Q2.", "영상 내 여러 지점의 거리 정보를 산출하여 객체의 표면 형상 및 3차원 좌표를 생성할 수 있는가?"))
    add(make_a_lead("A2.", "ToF 센서로 보정된 AI 깊이 지도와 카메라 내부 파라미터(K)를 결합하면 영상 내 다수 지점의 3차원 좌표(X, Y, Z)와 카메라가 바라보는 전면 표면 형상을 생성할 수 있으나, 입력 해상도와 단일 시점 제약이 존재함."))
    add(make_bullet("3차원 좌표 생성 원리", "보정된 깊이 지도의 각 픽셀 위치와 해당 픽셀의 거리(Z) 값을 카메라 렌즈 정보(K)에 대입해 역투영(Back-projection)하면, 카메라 시야에 보이는 물체 표면의 모든 지점을 3차원 공간 좌표(X, Y, Z)로 변환할 수 있음 [9]."))
    add(make_bullet("존재하는 제약 사항", "AI 알고리즘 내부 처리 시 원본 고해상도 영상을 축소(다운스케일)해 추론하는 구조적 한계와, 카메라 1대가 정면에서 바라보는 앞면만 촬영할 수 있는 단일 시점 제약이 존재함."))
    add(make_empty_p(after=50))

    # 4 Q3
    add(make_q_box("Q3.", "거리 정보를 기반으로 객체의 가로, 세로, 높이, 굴곡 및 표면 형상 등을 재구성할 수 있는가?"))
    add(make_a_lead("A3.", "다지점 3차원 좌표를 활용해 대상 물체의 가로·세로·높이 치수와 개략적인 외형은 재구성할 수 있으나, 미세한 굴곡이나 밀리미터(mm) 이하급 초정밀 표면 복원에는 한계가 있음."))
    add(make_bullet("가로·세로·높이 치수 재구성", "보정된 3차원 좌표를 이용하면 대상 물체의 주요 끝점 간 거리를 계산해 가로·세로·높이 치수를 산출할 수 있음."))
    add(make_bullet("미세 굴곡 및 표면 기울기 복원 한계", "일부 AI 알고리즘(Metric3D v2, NDDepth 등)은 표면의 기울기 방향(표면 법선, Surface Normal) 추정 기능을 지원하지만 [2, 6], 본 과제에서는 아직 정량 검증하지 않아 미세 굴곡 정밀도를 단정하기 어려움."))
    add(make_bullet("입력 해상도 축소로 인한 정밀도 제약", "AI 알고리즘이 원본 고해상도 사진(2448×2048)을 내부적으로 낮은 해상도(약 500×500~600×500 수준)로 줄여 처리한 뒤 다시 키우는 구조이므로, 미세한 흠집이나 정밀 굴곡을 복원하는 데 한계가 있음."))
    add(make_empty_p(after=50))

    # 4 Q4
    add(make_q_box("Q4.", "ToF 센서와 AI 알고리즘을 결합하여 3D Point Cloud 또는 3D 형상 데이터를 생성할 수 있는가?"))
    add(make_a_lead("A4.", "보정된 깊이 지도를 3차원 공간으로 역투영하여 3D Point Cloud(3차원 점군 데이터)와 기본 3D 형상 데이터를 생성할 수 있으나, 고해상도 초정밀 복원 시 그래픽 처리 장치(GPU) 메모리 비용 제약이 발생함."))
    add(make_bullet("3D Point Cloud 생성 가능 여부", "ToF 센서로 절대 거리가 보정된 AI 깊이 지도의 모든 픽셀을 3차원 좌표(X, Y, Z)로 변환하면 대상 물체 전면의 3D Point Cloud 및 기본 형상 데이터를 생성할 수 있음 [9]."))
    add(make_bullet("고해상도 추론 시 하드웨어 비용 제약", "초정밀 형상 복원을 위해 AI 알고리즘 입력 해상도를 1024×1024급 이상으로 높이면 요구되는 그래픽 처리 장치(GPU) 메모리(VRAM)와 연산량이 급증하므로, 장비 투자 대비 경제성을 사전에 반드시 검토해야 함."))
    add(make_empty_p(after=50))

    # 4 Q5
    add(make_q_box("Q5.", "현재 검토 중인 ToF 센서의 해상도와 정확도로 어느 정도 수준의 3D 형상 재구성이 가능한가?"))
    add(make_a_lead("A5.", "단일 시점 전면 표면 기준으로 약 500×500~600×500급(약 20만~30만 개 점)의 밀도와 근거리(1.0~1.5m) 기준 수 센티미터(약 1~5cm급) 정밀도의 개략적 3D 형상 재구성이 가능할 것으로 판단됨."))
    add(make_bullet("예상 형상 해상도 (점군 밀도)", "8×8 Zone ToF 센서 자체는 64개 구역의 저해상도이지만, AI 알고리즘의 깊이 지도와 결합하면 모델 유효 추론 해상도 기준 약 500×500~600×500급(약 20만~30만 개 3차원 점)의 전면 표면 3D Point Cloud를 생성할 수 있음."))
    add(make_bullet("예상 형상 정밀도 (오차 수준)", "ToF 보정 개발을 위한 샘플 테스트(4장, 1.0~1.5m 근거리, 8×8 Zone ToF + Depth Anything V3)에서 평균 치수 오차 약 1.1cm(6.73%), 센서 정합 평균 제곱근 오차(RMSE) 약 2.7~7.8cm 수준을 확인함. 이를 토대로 근거리 기준 약 1~5cm급의 개략적 외형 및 치수 재구성이 현실적 기대 수준임."))
    add(make_bullet("미검증 사항 및 한계", "3D 형상 표면 정밀도 자체는 아직 정량 검증하지 않았으며, 촬영 거리가 멀어지거나 복잡한 굴곡이 있는 물체에서는 오차가 더 커질 수 있음. 밀리미터(mm) 이하급 초정밀 3D 복원은 현 구성만으로 어려움."))
    add(make_empty_p(after=50))

    # 4 Q6
    add(make_q_box("Q6.", "카메라에서 보이는 객체의 표면만 재구성할 수 있는 것인지, 여러 시점의 데이터를 활용하여 객체 전체의 3D 형상 재구성까지 가능한 것인지?"))
    add(make_a_lead("A6.", "현재 구성은 카메라 1대가 정면에서 바라보는 객체의 전면 표면만 재구성 가능하며, 측면과 후면까지 포함한 전체 3D 형상 재구성을 위해서는 다중 시점 정합 기술 추가 개발이 필요함."))
    add(make_bullet("현재 구성의 복원 범위", "단일 카메라 시야에 직접 촬영되는 대상 물체의 앞면(전면 표면)에 대해서만 3차원 좌표를 생성함."))
    add(make_bullet("전체 3D 형상 재구성을 위한 추가 요건", "물체의 옆면과 뒷면까지 모두 복원하려면 여러 각도에서 촬영한 3D Point Cloud를 하나의 3차원 좌표계로 이어 붙이는 다중 시점 정합 알고리즘(예: 반복 최근접점 정렬, ICP 등) [13] 또는 별도의 전체 형상 복원 AI 알고리즘을 추가로 구축해야 함."))
    add(make_empty_p(after=50))

    # 4 Q7
    add(make_q_box("Q7.", "3D 형상 재구성을 위해 현재 검토 중인 ToF 센서 외에 추가적인 HW 센서가 필요한가?"))
    add(make_a_lead("A7.", "현재 도입한 1D 및 8×8 Zone ToF 센서의 2차 테스트가 진행 중이므로, 추가 하드웨어(HW) 센서 도입이 필요한지 여부는 2차 테스트 완료 후 판단해야 함."))
    add(make_bullet("현 단계 판단 유보 사유", "현재 검토 중인 8×8 Zone ToF 센서의 전체 거리 구간·다중 AI 알고리즘 결합 성능이 아직 최종 확정되지 않음. 우선 진행 중인 2차 테스트를 완료하여 현재 센서의 한계 정밀도를 확인한 뒤, 요구 정밀도에 미달할 경우 고해상도 ToF·LiDAR·구조광 센서 등 추가 도입을 검토할 예정임."))
    add(make_empty_p(after=50))

    # 4 Q8
    add(make_q_box("Q8.", "향후 당사의 3D 스캐닝 및 로봇 용접 관련 제품에 적용할 수 있는 수준으로 기술 확장이 가능한가?"))
    add(make_a_lead("A8.", "절대 거리 보정 기술을 바탕으로 3D 스캐닝 및 로봇 용접 보조 분야로 기술적 확장은 가능하나, 고사양 그래픽 처리 장치(GPU) 구축 비용과 기존 상용 3D 스캐너 구매 비용 간의 투자 대비 경제성 검토가 선행되어야 함."))
    add(make_bullet("기술적 확장 가능성", "절대 거리가 보정된 3D Point Cloud 생성 및 다중 시점 정합 기술을 단계적으로 고도화하면 개략적인 3D 스캐닝 및 로봇 작업 위치 안내 등 응용 분야로 확장할 수 있음."))
    add(make_bullet("경제성 및 정밀도 고려사항", "로봇 용접 수준의 밀리미터(mm) 이하 초정밀 3D 스캐닝을 AI 고해상도 추론으로 구현하려면 고가의 고성능 GPU 장비가 필요해, 오히려 검증된 상용 3D 스캐너를 구매하는 비용보다 높아질 수 있음. 따라서 본격적인 확장 개발 전 투자 대비 경제성 비교가 반드시 선행되어야 함."))
    add(make_empty_p(after=60))

    # =========================================================================
    # 5. 향후 연구개발 방향에 대한 종합 의견 요청
    # =========================================================================
    add(make_h1("5.", "향후 연구개발 방향에 대한 종합 의견 요청"))
    add(make_q_box(
        "[질의 원문]",
        "현재까지의 실험 결과를 바탕으로 아래 5가지 개발 방향별 기술적 실현 가능성, 예상 성능, 한계점, 추가 개발 기간 및 필요사항, 구체적 검증 계획과 연구진의 권고안을 제시해 주기 바람.\n"
        "① 카메라 영상 및 SW 알고리즘만을 활용한 거리 추정\n"
        "② HW 센서를 학습 및 초기 보정용으로 활용한 SW 기반 거리 추정\n"
        "③ HW 센서만을 활용한 단독 거리 측정\n"
        "④ HW 센서와 AI 알고리즘을 실시간으로 결합한 거리 추정\n"
        "⑤ HW 센서와 AI 알고리즘을 활용한 3D 형상 재구성"
    ))
    add(make_empty_p(after=30))

    # 5-1
    add(make_subhead("① 카메라 영상 및 소프트웨어(SW) 알고리즘만을 활용한 거리 추정 (1차 테스트 종료)", "실현 가능성: 낮음 · 현시점 5% 이내 확보 어려움"))
    add(make_bullet("현황 및 예상 성능", "순수 AI 알고리즘 7종을 검증한 1차 테스트 결과, 근거리(1.5~3.0m) 최저 평균 오차율 25.88%(2.0m 단일 구간 16.09%), 초근접(0.3~1.0m) 64.32% 이상으로 목표 기준(5% 이내)에 크게 미달함."))
    add(make_bullet("한계점", "단안 카메라의 근본적인 절대 거리 기준(스케일) 모호성과 초근접 구간 오차 급증으로 인해, 순수 소프트웨어 단독만으로는 목표 정확도를 일관되게 달성하기 어려움."))
    add(make_bullet("추가 필요사항 및 개발 기간 판단", "정밀 계측 인프라로 대규모 데이터를 재구축하고 환경 특화 추가 학습(파인튜닝)을 진행하면 개선 여지는 있으나, 순수 소프트웨어만으로 5% 이내 오차를 상시 보장할 수 있을지는 불확실함."))
    add(make_bullet("구체적 검증 계획", "1차 테스트에서 단독 5% 달성이 어려움이 확인되었으므로 추가 단독 검증은 진행하지 않으며, 현재 수행 중인 2차 테스트(센서 결합 방식)의 성능 개선 폭을 비교하는 기준선으로 활용함."))

    # 5-2
    add(make_subhead("② 하드웨어(HW) 센서를 학습 및 초기 보정용으로 활용한 소프트웨어(SW) 기반 거리 추정", "실현 가능성: 조건부 가능 · 고정 환경 한정"))
    add(make_bullet("현황 및 예상 성능", "카메라 위치, 작업 거리, 조명, 대상 물체가 완전히 고정된 환경이라면 설치 초기에 ToF 센서로 실제 거리 기준점(앵커)을 잡아 소프트웨어 기반 거리 추정을 운용할 가능성이 있음. 단, 초기 보정 성능이 장시간 유지되는지는 아직 검증되지 않음."))
    add(make_bullet("한계점", "작업 거리나 주변 환경이 수시로 변하는 조건에서는 보정된 거리 기준이 다시 틀어지는 드리프트(오차 재이탈) 위험이 높아 주기적인 재보정이 필요함."))
    add(make_bullet("추가 필요사항 및 개발 기간 판단", "실제 적용할 고정 환경의 샘플 데이터(카메라 고정 여부, 대상 물체 종류, 이동 조건별 이미지 및 센서 데이터)가 필요함. 2차 테스트가 종료된 뒤 해당 환경 데이터가 확보되면 약 1주일 내에 초기 보정 유지(드리프트) 성능 검증이 가능함."))
    add(make_bullet("구체적 검증 계획", "고정 환경 적용이 요구될 경우, 초기 1회 보정 이후 시간 경과·조명·작업 조건 변화에 따른 오차 재이탈(드리프트) 발생 여부를 집중 검증함(현 단계에서는 ④번 2차 테스트가 우선)."))

    # 5-3
    add(make_subhead("③ 하드웨어(HW) 센서만을 활용한 단독 거리 측정", "실현 가능성: 현행 ToF 센서 기준 적용 어려움"))
    add(make_bullet("현황 및 예상 성능", "현재 도입해 검토 중인 1D ToF 센서(1개 지점) 및 8×8 Zone ToF 센서(64개 격자 구역)는 저해상도 기준 센서이므로 단독 거리·치수 계측 기능을 수행하기 어려움."))
    add(make_bullet("한계점", "공간 해상도가 극히 낮아 대상 물체의 정밀한 경계 위치 인식이나 가로·세로 크기 측정을 센서 단독으로 처리할 수 없음."))
    add(make_bullet("추가 필요사항 및 개발 기간 판단", "하드웨어 단독으로 목표 기능을 충족하려면 고해상도 3D 스캐너, LiDAR, 구조광 센서 등으로 하드웨어를 전면 교체해야 하며, 센서 사양 선정 및 장비 단가 검토가 선행되어야 함."))
    add(make_bullet("구체적 검증 계획", "현행 저해상도 ToF 센서 단독 검증은 제외하며, 향후 고해상도 3D 센서 도입 및 장비 지원이 결정될 경우 별도 비교 검증을 검토함."))

    # 5-4
    add(make_subhead("④ 하드웨어(HW) 센서와 AI 알고리즘을 실시간으로 결합한 거리 추정 (2차 테스트 진행 중 · 권고 1순위)", "실현 가능성: 높음"))
    add(make_bullet("현황 및 예상 성능", "ToF 보정 개발을 위한 샘플 테스트(4장, 8×8 Zone ToF + Depth Anything V3)에서 평균 물체 크기 추정 오차율을 23.72%에서 6.73%(개별 샘플 3.69%)로 대폭 줄이며 실현 가능성을 확인함."))
    add(make_bullet("한계 및 미검증 사항", "전체 촬영 거리(0.3~3.0m)와 다양한 물체 조건에서의 보정 안정성, 그리고 5 FPS급 경량 AI 알고리즘 결합 시 5% 미만 정확도와 5 FPS 속도의 동시 달성 여부에 대한 정식 실측 검증이 필요함."))
    add(make_bullet("추가 필요사항 및 개발 기간 판단", "외부 파라미터 정밀 정합 고도화와 전체 AI 알고리즘(경량·대형 모델 포함) 결합 2차 테스트를 현재 수행 중이며, 1월 초(1월 6일 예정)까지 2차 테스트를 완료할 계획임."))
    add(make_bullet("구체적 검증 계획", "8×8 Zone ToF 센서 정합 고도화 후 전체 거리(0.3~3.0m)·다중 물체·경량 AI 알고리즘을 대상으로 오차율 5% 이내 및 처리 속도 5 FPS 달성 여부를 최우선으로 정량 검증함."))

    # 5-5
    add(make_subhead("⑤ 하드웨어(HW) 센서와 AI 알고리즘을 활용한 3D 형상 재구성", "실현 가능성: 중장기 검토 과제"))
    add(make_bullet("현황 및 예상 성능", "ToF 보정 개발을 위한 샘플 테스트 결과(근거리 치수 오차 약 1.1cm, 정합 오차 RMSE 2.7~7.8cm)와 AI 유효 추론 해상도(약 500×500~600×500급, 약 20~30만 개 점)를 고려할 때, 단일 시점 근거리 기준 수 센티미터(약 1~5cm급) 수준의 개략적 전면 표면 3D 형상 재구성이 기대됨. 전체 3D 형상 재구성은 아래 3단계 구조로 확장할 수 있음."))
    add(make_sub_bullet("①", "1단계 (절대 스케일 보정 깊이 지도 생성)", "단안 AI 깊이 추정 지도에 8×8 Zone ToF 센서의 실제 거리를 결합해 미터(m) 단위 절대 거리가 보정된 깊이 지도를 생성함."))
    add(make_sub_bullet("②", "2단계 (단일 시점 3D Point Cloud 추출)", "보정된 깊이 지도의 각 픽셀과 카메라 내부 파라미터(K)를 이용해 3차원 좌표(X, Y, Z)로 역투영하여 전면 표면 3D Point Cloud를 도출함 [9]."))
    add(make_sub_bullet("③", "3단계 (다중 시점 정합 및 전체 형상 복원)", "측면·후면 포함 전체 복원이 필요할 경우 여러 각도에서 수집한 3D Point Cloud를 정합 알고리즘(예: ICP 등)으로 하나의 좌표계에 병합하고 노이즈 제거 및 표면 메쉬를 구성함 [13](일부 AI 알고리즘의 표면 법선 정보 보조 활용 가능 [2, 6])."))
    add(make_bullet("한계점", "AI 알고리즘의 입력 해상도 축소 구조와 모서리 경계 번짐으로 인해 로봇 용접·정밀 스캐닝 수준의 밀리미터(mm) 이하 미세 굴곡 복원은 현 구성만으로 어려움. 또한 다중 시점 정합 시 누적 정합 오차가 발생할 수 있으며, 촬영 거리가 멀어지거나 무늬 없는 표면·금속 반사 표면에서는 형상 왜곡이 커질 수 있음."))
    add(make_bullet("추가 필요사항 및 예상 개발 기간 (총 약 6개월)", "④번 2차 테스트 완료 후 다중 시점 촬영 환경, 3D Point Cloud 정합·노이즈 제거 파이프라인 구축 및 고사양 GPU 비용 대비 상용 3D 스캐너 경제성 비교가 필요함."))
    add(make_sub_bullet("①", "단일 시점 3D Point Cloud 추출 및 표면 형상 오차 정량 측정", "약 2주 소요 예상"))
    add(make_sub_bullet("②", "다중 각도 3D Point Cloud 정합 및 전체 3D 형상 재구성 검증", "약 4.5개월 소요 예상"))
    add(make_sub_bullet("③", "상용 3D 스캐너 대비 정밀도 및 투자 대비 경제성 비교 검증", "약 1개월 소요 예상"))
    add(make_bullet("구체적 검증 계획", "④번 2차 테스트에서 절대 거리 오차율 5% 이내를 먼저 확보한 뒤, 단일 시점 형상 오차 측정 → 다중 각도 정합 기초 검증 → 상용 3D 스캐너 대비 경제성 비교 순으로 단계적 검증을 수행함."))
    add(make_empty_p(after=30))

    # 5 Summary Table
    add(make_table(
        ["개발 방향 구분", "실현 가능성", "예상 성능 및 주요 한계점", "추가 필요사항 및 예상 기간"],
        [
            ["① 소프트웨어(SW) 단독 거리 추정\n(1차 테스트 종료)", "낮음\n(단독 5% 어려움)", "근거리 최저 25.88%(2.0m 16.09%) / 절대 스케일 모호성 및 초근접 오차 급증", "정밀 데이터 재구축·추가 학습으로 개선 여지는 있으나 5% 상시 유지 불확실"],
            ["② 하드웨어 초기 보정 +\n소프트웨어 운용", "조건부 가능\n(고정 환경 한정)", "고정 환경 초기 보정 가능성 존재 / 환경·시간 변화 시 오차 재이탈(드리프트) 미검증", "고정 환경 샘플 데이터 확보 시 2차 테스트 종료 후 약 1주일 내 검증 가능"],
            ["③ 하드웨어(HW) 단독 거리 측정", "적용 어려움\n(현행 ToF 기준)", "현행 저해상도(1D, 8×8) ToF 센서만으로는 물체 경계·크기 계측 불가", "고해상도 3D 스캐너·LiDAR 등으로 하드웨어 전면 교체 및 단가 검토 필요"],
            ["④ 하드웨어(HW) + AI 실시간 결합\n(2차 테스트 진행 중 · 1순위)", "높음\n(최우선 권고)", "ToF 샘플 테스트(4장) 평균 6.73%(최저 3.69%) / 전체 거리·경량 모델 정식 검증 중", "외부 파라미터 정합 고도화 및 전체 알고리즘 2차 테스트 (1월 초 완료 예정)"],
            ["⑤ 하드웨어(HW) + AI\n3D 형상 재구성", "중장기 검토", "단일 시점 전면 표면(약 500×500급, 근거리 약 1~5cm급) 기대 / 초정밀 복원·GPU 비용 제약", "2차 테스트 후 다중 시점 정합·표면 복원 구축 및 경제성 비교 (총 약 6개월)"],
        ],
        col_widths=[2150, 1450, 3148, 2900],
        alignments=["left", "center", "left", "left"],
        font_sz=15,
        compact=True,
    ))

    # =========================================================================
    # 6. 연구개발 수행 경과 및 향후 계획 요약 (1-PAGE SUMMARY!)
    # =========================================================================
    add(make_h1("6.", "연구개발 수행 경과 및 향후 계획 요약", page_break=True))

    add(make_subhead("1. 단계별 연구개발 수행 경과 (수행 순서 기준)", compact=True))
    add(make_table(
        ["수행 단계", "추진 시기 / 상태", "주요 수행 내용 및 핵심 결과"],
        [
            ["1단계\n사전 테스트", "과제 협의 전\n(완료)", "단일 AI 알고리즘(Depth Anything V3)으로 사진 내 두 지점 간 절대 거리 추정 가능성을 사전 점검함. 순수 소프트웨어 단독 오차가 매우 크게 나타나 초기부터 하드웨어 보조 거리 센서 도입 필요성을 확인함."],
            ["2단계\n1차 테스트", "과제 착수 후\n(완료)", "별도 센서 없이 공개 단안 깊이 추정 AI 알고리즘 7종을 산업용 카메라(Hikrobot, 12mm 렌즈) 환경에서 단독 검증함. 2.0m 최적 구간 최저 평균 오차 16~17%, 1.0m 이하 초근접 64% 이상으로 목표 기준(5% 이내) 미달을 확인하고, Jetson AGX Orin 처리 속도(FPS) 및 보정 비교 기준선을 확보함."],
            ["3단계\nToF 보정 개발을 위한 샘플 테스트", "보정 기능 개발\n(완료)", "후보 보조 센서 4종 중 비용·연동성이 우수한 1D ToF 센서(1지점)와 8×8 Zone ToF 센서(64구역)를 선정하여 실시간 보정 기능을 구현함. 4장 샘플 이미지 테스트(Depth Anything V3)에서 8×8 Zone ToF 결합 시 평균 오차가 23.72%에서 6.73%(개별 3.69%)로 감소함을 확인함."],
            ["4단계\n2차 테스트", "12월 중순 ~ 1월 초\n(현재 진행 중)", "ToF 센서 보정 기능을 적용한 전체 AI 알고리즘(8종, 경량·대형 모델 포함)을 대상으로 전체 거리(0.3~3.0m) 정확도, 보정 전·후 개선 폭, Jetson AGX Orin 처리 속도(FPS)를 동일 데이터셋에서 통합 검증 중임."],
        ],
        col_widths=[1900, 1550, 6198],
        alignments=["center", "center", "left"],
        font_sz=16,
        compact=True,
    ))
    add(make_empty_p(after=35))

    add(make_subhead("2. 앞으로의 수행사항 및 단계적 로드맵", compact=True))
    add(make_bullet("단기 수행사항 — 2차 테스트 완료 및 판정 분기 (1월 초 ~ 1월 하순)", "현재 진행 중인 2차 테스트를 1월 초까지 완료하고, 절대 거리 추정 오차율 5% 미만 달성 여부에 따라 후속 작업을 즉시 분기함.", compact=True))
    add(make_sub_bullet("①", "오차율 5% 미만 달성 시", "5% 미만 통과 구성 중 Jetson AGX Orin 기준 최고 처리 속도(FPS) AI 알고리즘을 최종 선정하고, 실시간 운용을 위한 코드 최적화에 착수함.", compact=True))
    add(make_sub_bullet("②", "오차율 5% 미만 미달 시", "미달 구간(초근접·외곽 각도·경계 번짐 등)의 원인을 정밀 분석하고, 대체 보정 기법 적용 및 상위 사양 보조 거리 센서 도입 검토로 전환함.", compact=True))
    add(make_bullet("단기 선택 수행사항 — 고정 환경 초기 보정 유지(드리프트) 검증 (약 1주일)", "카메라와 대상 물체 거리가 고정된 환경 적용이 필요할 경우, 2차 테스트 완료 후 해당 환경 샘플 데이터를 확보하여 초기 1회 보정 이후 시간·조명 변화에 따른 오차 재이탈(드리프트) 여부를 검증함.", compact=True))
    add(make_bullet("선행 기반 구축 — 정밀 데이터 수집 환경 및 고정 지그 구축", "1차 테스트에서 확인된 수동 계측 오차를 제거하기 위해, 향후 모든 고도화 연구에 앞서 3D 프린터 기반 정밀 카메라-센서 고정 마운트와 정량 계측 인프라(광학 레일·각도 스테이지·고정밀 레이저 거리계) 구축을 추진함.", compact=True))
    add(make_bullet("중장기 확장 로드맵 — 3D Point Cloud 및 전체 3D 형상 재구성 (총 약 6개월)", "2차 테스트에서 절대 거리 정확도(5% 이내)를 확보한 뒤, 아래 3단계 순서로 3D 형상 재구성 기술 확장을 검토함.", compact=True))
    add(make_sub_bullet("①", "1단계 (약 2주)", "단일 시점 보정 깊이 지도 기반 전면 표면 3D Point Cloud 추출 및 기준 물체 대비 표면 오차 정량 측정", compact=True))
    add(make_sub_bullet("②", "2단계 (약 4.5개월)", "다중 각도 촬영 3D Point Cloud 정합(ICP 등) 및 대상 물체 전체 3D 형상 재구성 검증", compact=True))
    add(make_sub_bullet("③", "3단계 (약 1개월)", "고해상도 GPU 인프라 비용 대비 상용 3D 스캐너 정밀도·투자 대비 경제성 비교 및 사업화 방향 결정", compact=True))

    # =========================================================================
    # 7. 의사결정 필요사항 (1번 삭제 + 센서 내용 신규 추가!)
    # =========================================================================
    add(make_h1("7.", "의사결정 필요사항", page_break=True))

    add(make_subhead("1. 연구 추진 방향 결정 (하드웨어·소프트웨어 실시간 결합 vs 고정 환경 소프트웨어 단독 재검증)"))
    add(make_bullet("현재 추진 현황", "현재는 8×8 Zone ToF 센서와 AI 알고리즘을 실시간으로 결합하는 방식(2차 테스트)을 최우선으로 검증하고 있음."))
    add(make_bullet("추가 검토 가능 범위", "만약 추가 개발 기간과 카메라·물체 거리가 고정된 구체적 환경 데이터가 주어진다면, 정밀 데이터셋 재구축을 바탕으로 한 소프트웨어 단독(파인튜닝·고정 기준점 보정) 방식의 5% 미만 달성 가능성도 병행 검토할 수 있음."))
    add(make_bullet("의사결정 필요사항", "단기적으로 하드웨어·소프트웨어 실시간 결합 방식에 집중할지, 아니면 특정 고정 환경을 대상으로 한 소프트웨어 단독 재검증을 병행 추진할지에 대한 방향 결정이 필요함."))

    add(make_subhead("2. 보조 거리 센서 사양 및 추가 하드웨어 도입 검토"))
    add(make_bullet("현재 센서 구성 및 한계", "현재 검증 중인 1D ToF 센서(1지점)와 8×8 Zone ToF 센서(64구역)는 저비용·고효율 보정용으로 선정되었으나, 2차 테스트 결과에 따라 초근접 비선형 구간이나 복잡한 형상에서 해상도·측정 범위의 한계가 나타날 수 있음."))
    add(make_bullet("상위 사양 센서 검토 필요성", "2차 테스트에서 목표 정확도(5% 미만)에 미달하거나, 향후 3D 형상 재구성·로봇 용접 등 고정밀 응용 분야로 확장하고자 할 경우, 더 높은 해상도의 ToF 센서, LiDAR 센서, 구조광 방식 센서, 또는 상용 3D 스캐너 도입과의 성능·비용 비교가 필수적임."))
    add(make_bullet("의사결정 필요사항", "2차 테스트 결과 판정 시 목표 기준 미달 또는 3D 형상 재구성 확장을 대비하여, 대체·상위 사양 보조 거리 센서의 허용 단가 범위, 장비 지원 가능 여부, 그리고 상용 3D 스캐너 대비 투자 대비 경제성 기준에 대한 사전 협의가 필요함."))

    add(make_subhead("3. 정밀 데이터 수집 환경 및 계측 도구·고정 지그 구축 (선행 필수)"))
    add(make_bullet("선행 구축 필요성", "1차 테스트에서 보급형 수동 계측 도구와 수작업 절단 마운트를 사용함에 따라 기준값(GT) 세팅 오차가 크게 발생함. 향후 하드웨어·소프트웨어 결합 고도화든 소프트웨어 단독 연구든 깊이 추정 연구를 지속하려면 정밀한 데이터 수집 환경 구축이 최우선으로 선행되어야 함."))
    add(make_bullet("카메라–센서 정밀 고정 마운트(지그) 제작", "기존 수작업 절단·조립 방식의 장착 오차를 없애기 위해, 3차원 설계(CAD) 기반 3D 프린터로 정밀 마운트를 제작하여 카메라와 ToF 센서 사이의 위치 차이(dx, dy, dz)와 평행도를 정밀 고정하는 방안의 검토가 필요함."))
    add(make_bullet("정량 평가용 정밀 계측 인프라 확보 협의", "정확한 거리·각도 기준값(GT)을 확보하기 위해 광학 레일/슬라이더, 정밀 각도 조절 스테이지, 고정밀 레이저 거리계, 치수 검증용 표준 기준 타깃 등 정량 평가 계측 도구 확보 방안에 대한 논의가 필요함."))
    add(make_empty_p(after=60))

    # =========================================================================
    # 참고문헌
    # =========================================================================
    add(make_h1("", "참고문헌 (외부 논문 정확도·수식·센서 사양 출처)", page_break=True))
    refs = [
        ("[1]", "Piccinelli, L., Sakaridis, C., Yang, Y.-H., Segu, M., Li, S., Abbeloos, W., & Van Gool, L. (2025). UniDepthV2: Universal Monocular Metric Depth Estimation Made Simpler. arXiv preprint arXiv:2502.20110. (UniDepthV2 기존 논문 정확도)"),
        ("[2]", "Hu, M., Yin, W., Zhang, C., Cai, Z., Long, X., Wang, K., Chen, H., Yu, G., Shen, C., & Shen, S. (2024). Metric3Dv2: A Versatile Monocular Geometric Foundation Model for Zero-shot Metric Depth and Surface Normal Estimation. IEEE TPAMI / arXiv:2404.15506. (Metric3D v2 기존 논문 정확도, 파인튜닝 개선폭 및 표면 법선 추정)"),
        ("[3]", "Bhat, S. F., Birkl, R., Wofk, D., Wonka, P., & Müller, M. (2023). ZoeDepth: Zero-shot Transfer by Combining Relative and Metric Depth. arXiv preprint arXiv:2302.12288. (ZoeDepth 기존 논문 정확도 및 파인튜닝 사례)"),
        ("[4]", "Yang, L., Kang, B., Huang, Z., Zhao, Z., Xu, X., Feng, J., & Zhao, H. (2024). Depth Anything V2. Advances in Neural Information Processing Systems (NeurIPS 2024). (Depth Anything V2 기존 논문 정확도)"),
        ("[5]", "Lin, H., Chen, S., Liew, J. H., Chen, D. Y., Li, Z., Zhao, Y., Peng, S., Guo, H., Zhou, X., Shi, G., Feng, J., & Kang, B. (2025/2026). Depth Anything 3: Recovering the Visual Space from Any Views. ICLR 2026. (Depth Anything V3 기존 논문 정확도)"),
        ("[6]", "Shao, S., Pei, Z., Chen, W., Wu, X., & Li, Z. (2023). NDDepth: Normal-Distance Assisted Monocular Depth Estimation. Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV 2023). (NDDepth 기존 논문 정확도 및 표면 법선 활용)"),
        ("[7]", "Li, Z., Cui, W., Bhat, S. F., & Wonka, P. (2025). PatchRefiner V2: Fast and Lightweight Real-Domain High-Resolution Metric Depth Estimation. arXiv preprint arXiv:2501.01121 (ICLR 2026). (PatchRefiner V2 기존 논문 정확도)"),
        ("[8]", "Zhang, Z., et al. (2026). HyDen: A Hybrid Dual-Path Encoder for Monocular Geometry of High-resolution Images (MetaDepth Framework). ICLR 2026. (MetaDepth / HyDen 기존 논문 정확도 및 파인튜닝 사례)"),
        ("[9]", "Hartley, R., & Zisserman, A. (2004). Multiple View Geometry in Computer Vision (2nd ed.). Cambridge University Press. (핀홀 카메라 원근 역투영 3차원 좌표 계산 수식, 단안 스케일 모호성 및 외부 파라미터 3D→2D 좌표 변환 수식)"),
        ("[10]", "Fischler, M. A., & Bolles, R. C. (1981). Random Sample Consensus: A Paradigm for Model Fitting with Applications to Image Analysis and Automated Cartography. Communications of the ACM, 24(6), 381–395. (센서 보정 이상치 제거 알고리즘 RANSAC)"),
        ("[11]", "Huber, P. J. (1964). Robust Estimation of a Location Parameter. The Annals of Mathematical Statistics, 35(1), 73–101. / Holland, P. W., & Welsch, R. E. (1977). Robust regression using iteratively reweighted least-squares. Communications in Statistics - Theory and Methods, 6(9), 813–827. (강건 선형 회귀 보정 수식 Huber-IRLS)"),
        ("[12]", "Ranftl, R., Lasinger, K., Hafner, D., Schindler, K., & Koltun, V. (2020). Towards Robust Monocular Depth Estimation: Mixing Datasets for Zero-shot Cross-dataset Transfer. IEEE TPAMI, 44(3), 1623–1637. (단안 깊이·역깊이 지도의 스케일 및 시프트 선형 정렬 보정 수식)"),
        ("[13]", "Besl, P. J., & McKay, N. D. (1992). A Method for Registration of 3-D Shapes. IEEE TPAMI, 14(2), 239–256. (다중 시점 3D Point Cloud 정합 알고리즘 ICP)"),
        ("[14]", "STMicroelectronics. VL53L1X Time-of-Flight Ranging Sensor Datasheet (DS12385) & VL53L5CX Time-of-Flight 8×8 Multizone Ranging Sensor Datasheet (DS13754). (1D ToF 및 8×8 Zone ToF 센서 사양)"),
    ]
    for idx_label, ref_txt in refs:
        p = el("p")
        ppr = sub(p, "pPr")
        sub(ppr, "spacing", {f"{W}before": "20", f"{W}after": "45", f"{W}line": "265", f"{W}lineRule": "auto"})
        sub(ppr, "ind", {f"{W}left": "1100", f"{W}hanging": "1100"})
        p.append(make_run(f"{idx_label} ", sz=17, color=NAVY, bold=True))
        p.append(make_run(ref_txt, sz=17, color=TEXT_DARK, bold=False))
        add(p)

    # Append sectPr at the very end
    add(assets["sectPr"])
    return elems


def main():
    assets = extract_v9_assets(SRC_DOCX)
    root = copy.deepcopy(assets["root_template"])
    body = root.find(f"{W}body")
    body.clear()

    for elem in build_body(assets):
        body.append(elem)

    new_doc_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    with zipfile.ZipFile(SRC_DOCX, "r") as zin, zipfile.ZipFile(DST_DOCX, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == "word/document.xml":
                zout.writestr(item, new_doc_xml)
            else:
                zout.writestr(item, zin.read(item.filename))

    print("Successfully built:", DST_DOCX, f"({os.path.getsize(DST_DOCX):,} bytes)")


if __name__ == "__main__":
    main()
