#!/usr/bin/env python3
"""
v18 답변서 2종 생성 스크립트:
  1) 순천향대학교 연구 개발에 대한 문의사항 답변서_v18(교수님메모유지).docx
     - 모든 본문 수정 + 6장 ▸ 2 비용 가이드 표 + 그림 2 교체 반영
     - 본문은 기본 검정색 유지, 교수님 기존 메모 6건(Sean Kim)만 유지
  2) 순천향대학교 연구 개발에 대한 문의사항 답변서_v18(수정표시_메모포함).docx
     - 동일한 수정 본문 + 수정/추가 구간 파란색(#0066CC) 글자 강조
     - 교수님 기존 메모 6건(Sean Kim) 유지 + 각각에 '연구진' 답글(Reply) 부착
     - 교수님 메모 외 일괄·파급·신규 수정 위치 전체에 '연구진' 메모 부착
"""

import copy
import os
import re
import zipfile
import xml.etree.ElementTree as ET

BASE_DOCX = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17-교수님피드백(메모).docx"
FIG2_PNG = "/home/winrain/.gemini/antigravity/brain/6264647e-f4f6-460c-b052-6f28be94bc91/scratch/fig2_v18.png"
OUT_V1 = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v18(교수님메모유지).docx"
OUT_V2 = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v18(수정표시_메모포함).docx"

NS_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS_W14 = "http://schemas.microsoft.com/office/word/2010/wordml"
NS_W15 = "http://schemas.microsoft.com/office/word/2012/wordml"
NS_W16CID = "http://schemas.microsoft.com/office/word/2016/wordml/cid"
NS_W16CEX = "http://schemas.microsoft.com/office/word/2018/wordml/cex"
NS_XML = "http://www.w3.org/XML/1998/namespace"

W = "{" + NS_W + "}"
W14 = "{" + NS_W14 + "}"
W15 = "{" + NS_W15 + "}"
W16CID = "{" + NS_W16CID + "}"
W16CEX = "{" + NS_W16CEX + "}"
XML_SPACE = "{" + NS_XML + "}space"

EDIT_BLUE = "0066CC"
COMMENT_DATE_LOCAL = "2026-12-13T12:15:00Z"
COMMENT_DATE_UTC = "2026-12-13T03:15:00Z"
RESEARCHER_AUTHOR = "연구진"
RESEARCHER_INITIALS = "연"

# Existing professor comment paraIds (from word/comments.xml)
PROF_PARA_IDS = {
    "0": "04DBAE5B",
    "1": "7C6E2860",
    "2": "17DF3FFA",
    "3": "2A835696",
    "4": "41BF8157",
    "5": "31C10937",
}


class IdAllocator:
    """Unique 8-hex-digit IDs (< 0x7FFFFFFF) for paraId and durableId."""
    def __init__(self, used_ids):
        self.used = set(u.upper() for u in used_ids)
        self.counter = 0x5A100001

    def next_hex(self):
        while True:
            val = f"{self.counter:08X}"
            self.counter += 1
            if val not in self.used:
                self.used.add(val)
                return val


def register_all_namespaces(xml_bytes):
    text = xml_bytes.decode("utf-8")
    m = re.search(r"<([A-Za-z0-9_:-]+)([^>]*)>", text)
    assert m, "Could not find root element"
    root_tag_full = m.group(0)
    # Register ALL xmlns:prefix="uri" declarations across the ENTIRE document (including child DrawingML a:, pic:, etc.)
    seen_uris = {}
    for pref, uri in re.findall(r'xmlns:([A-Za-z0-9_-]+)="([^"]+)"', text):
        if uri not in seen_uris:
            seen_uris[uri] = pref
            ET.register_namespace(pref, uri)
    return root_tag_full


def serialize_preserving_root(root, orig_root_open_tag):
    raw = ET.tostring(root, encoding="utf-8", xml_declaration=False).decode("utf-8")
    m_gen = re.match(r"^<([A-Za-z0-9_:-]+)([^>]*)>", raw)
    assert m_gen, "Serialized root tag not found"
    gen_attrs = m_gen.group(2)
    # Collect any xmlns declarations ElementTree placed on root that aren't already in orig_root_open_tag
    orig_declared = set(re.findall(r'xmlns:([A-Za-z0-9_-]+)="[^"]+"', orig_root_open_tag))
    extra_ns = []
    for pref, uri in re.findall(r'xmlns:([A-Za-z0-9_-]+)="([^"]+)"', gen_attrs):
        if pref not in orig_declared:
            extra_ns.append(f' xmlns:{pref}="{uri}"')
    merged_open_tag = orig_root_open_tag[:-1] + "".join(extra_ns) + ">"
    replaced = merged_open_tag + raw[m_gen.end():]
    assert not re.search(r"\bns\d+:", replaced), f"Unregistered nsN prefix detected: {re.findall(r'ns\\d+:\\w+', replaced)[:5]}"
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n' + replaced).encode("utf-8")


def make_rPr(sz="19", color="334155", bold=False, rStyle=None):
    rPr = ET.Element(W + "rPr")
    if rStyle:
        rs = ET.SubElement(rPr, W + "rStyle")
        rs.set(W + "val", rStyle)
    rf = ET.SubElement(rPr, W + "rFonts")
    for k in ("ascii", "eastAsia", "hAnsi", "cs"):
        rf.set(W + k, "맑은 고딕")
    if bold:
        ET.SubElement(rPr, W + "b")
        ET.SubElement(rPr, W + "bCs")
    if color:
        c = ET.SubElement(rPr, W + "color")
        c.set(W + "val", color)
    s = ET.SubElement(rPr, W + "sz")
    s.set(W + "val", str(sz))
    scs = ET.SubElement(rPr, W + "szCs")
    scs.set(W + "val", str(sz))
    lang = ET.SubElement(rPr, W + "lang")
    lang.set(W + "eastAsia", "ko-KR")
    return rPr


def make_run(text, sz="19", color="334155", bold=False, br_before=False):
    r = ET.Element(W + "r")
    r.append(make_rPr(sz=sz, color=color, bold=bold))
    if br_before:
        ET.SubElement(r, W + "br")
    t = ET.SubElement(r, W + "t")
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        t.set(XML_SPACE, "preserve")
    t.text = text
    return r


def make_comment_ref_run(cid, sz="19", color=None):
    r = ET.Element(W + "r")
    rPr = ET.SubElement(r, W + "rPr")
    rs = ET.SubElement(rPr, W + "rStyle")
    rs.set(W + "val", "aff1")
    if color:
        c = ET.SubElement(rPr, W + "color")
        c.set(W + "val", color)
    s = ET.SubElement(rPr, W + "sz")
    s.set(W + "val", str(sz))
    scs = ET.SubElement(rPr, W + "szCs")
    scs.set(W + "val", str(sz))
    lang = ET.SubElement(rPr, W + "lang")
    lang.set(W + "eastAsia", "ko-KR")
    cref = ET.SubElement(r, W + "commentReference")
    cref.set(W + "id", str(cid))
    return r


def make_comment_start(cid):
    el = ET.Element(W + "commentRangeStart")
    el.set(W + "id", str(cid))
    return el


def make_comment_end(cid):
    el = ET.Element(W + "commentRangeEnd")
    el.set(W + "id", str(cid))
    return el


def make_p(id_alloc, pPr_elem):
    p = ET.Element(W + "p")
    p.set(W14 + "paraId", id_alloc.next_hex())
    p.set(W14 + "textId", "77777777")
    p.set(W + "rsidR", "002E53E3")
    p.set(W + "rsidRDefault", "009328F9")
    if pPr_elem is not None:
        p.append(copy.deepcopy(pPr_elem))
    return p


def set_p_segments(p, segments, highlight_edits=False, base_sz="19", base_color="334155"):
    """
    Rebuilds paragraph children after w:pPr using a list of segment descriptors:
      - ("text", str, {optional: bold, color, sz, edited, br_before})
      - ("cstart", cid)
      - ("cend", cid)
      - ("cref", cid)
    """
    pPr = p.find(W + "pPr")
    for ch in list(p):
        if ch is not pPr:
            p.remove(ch)
    for seg in segments:
        kind = seg[0]
        if kind == "text":
            txt = seg[1]
            opts = seg[2] if len(seg) > 2 else {}
            sz = opts.get("sz", base_sz)
            bold = opts.get("bold", False)
            edited = opts.get("edited", False)
            br_before = opts.get("br_before", False)
            col = EDIT_BLUE if (highlight_edits and edited) else opts.get("color", base_color)
            p.append(make_run(txt, sz=sz, color=col, bold=bold, br_before=br_before))
        elif kind == "cstart":
            p.append(make_comment_start(seg[1]))
        elif kind == "cend":
            p.append(make_comment_end(seg[1]))
        elif kind == "cref":
            p.append(make_comment_ref_run(seg[1], sz=base_sz))


def wrap_p_with_comment(p, cid, sz="19"):
    """Wrap all runs of a paragraph with a new comment range."""
    pPr = p.find(W + "pPr")
    insert_idx = 1 if pPr is not None else 0
    p.insert(insert_idx, make_comment_start(cid))
    p.append(make_comment_end(cid))
    p.append(make_comment_ref_run(cid, sz=sz))


def attach_reply_markers(p, parent_cid, reply_cid, sz="19"):
    """Insert reply commentRangeStart/End/Reference alongside existing parent comment."""
    children = list(p)
    # Insert reply commentRangeStart right after parent commentRangeStart
    for i, ch in enumerate(children):
        if ch.tag == W + "commentRangeStart" and ch.attrib.get(W + "id") == str(parent_cid):
            p.insert(i + 1, make_comment_start(reply_cid))
            break
    # Insert reply commentRangeEnd right after parent commentRangeEnd
    children = list(p)
    for i, ch in enumerate(children):
        if ch.tag == W + "commentRangeEnd" and ch.attrib.get(W + "id") == str(parent_cid):
            p.insert(i + 1, make_comment_end(reply_cid))
            break
    # Insert reply commentReference run right after parent commentReference run
    children = list(p)
    for i, ch in enumerate(children):
        if ch.tag == W + "r":
            cr = ch.find(W + "commentReference")
            if cr is not None and cr.attrib.get(W + "id") == str(parent_cid):
                p.insert(i + 1, make_comment_ref_run(reply_cid, sz=sz))
                break


def make_spacer_p(id_alloc, before="35", after="0", line="35"):
    pPr = ET.Element(W + "pPr")
    sp = ET.SubElement(pPr, W + "spacing")
    if before is not None:
        sp.set(W + "before", str(before))
    sp.set(W + "after", str(after))
    sp.set(W + "line", str(line))
    sp.set(W + "lineRule", "auto")
    rPr = ET.SubElement(pPr, W + "rPr")
    lang = ET.SubElement(rPr, W + "lang")
    lang.set(W + "eastAsia", "ko-KR")
    return make_p(id_alloc, pPr)


def make_sensor_cost_table(id_alloc, highlight_edits=False, comment_id=None):
    """Build 6장 ▸ 2 센서 등급별 참고 비용 가이드 표 (4개 구간, 제품명 제외, 문서 표준 표 스타일)."""
    col_widths = [1450, 1950, 1500, 1850, 2898]  # sum = 9648 dxa
    tbl = ET.Element(W + "tbl")

    # tblPr matching TBL[43] / TBL[56] / TBL[66]
    tblPr = ET.SubElement(tbl, W + "tblPr")
    tblW = ET.SubElement(tblPr, W + "tblW")
    tblW.set(W + "w", "9648")
    tblW.set(W + "type", "dxa")
    jc = ET.SubElement(tblPr, W + "jc")
    jc.set(W + "val", "center")
    borders = ET.SubElement(tblPr, W + "tblBorders")
    for side, val, sz, col in [
        ("top", "single", "8", "1B365D"),
        ("bottom", "single", "8", "1B365D"),
        ("insideH", "single", "4", "CBD5E1"),
        ("insideV", "single", "4", "E2E8F0"),
    ]:
        b = ET.SubElement(borders, W + side)
        b.set(W + "val", val)
        b.set(W + "sz", sz)
        b.set(W + "space", "0")
        b.set(W + "color", col)
    tblLook = ET.SubElement(tblPr, W + "tblLook")
    tblLook.set(W + "val", "04A0")
    tblLook.set(W + "firstRow", "1")
    tblLook.set(W + "lastRow", "0")
    tblLook.set(W + "firstColumn", "1")
    tblLook.set(W + "lastColumn", "0")
    tblLook.set(W + "noHBand", "0")
    tblLook.set(W + "noVBand", "1")

    tblGrid = ET.SubElement(tbl, W + "tblGrid")
    for w in col_widths:
        gc = ET.SubElement(tblGrid, W + "gridCol")
        gc.set(W + "w", str(w))

    headers = [
        ["단계 구분"],
        ["센서 등급"],
        ["해상도 (구역 수)"],
        ["참고 가격대", "(1대 기준)"],
        ["특징 및 도입 검토 포인트"],
    ]
    rows_data = [
        (
            "FFFFFF",
            [
                (["현행 시험", "(기준)"], True, "center"),
                (["1D ToF / 8×8 Zone ToF"], False, "left"),
                (["1구역 / 8×8", "(64구역)"], False, "center"),
                (["약 1~5만 원대"], False, "center"),
                (["초저비용·초소형, 현재 2차 테스트 기준선"], False, "left"),
            ],
        ),
        (
            "EFF6FF",
            [
                (["1단계 확장", "(우선 검토)"], True, "center"),
                (["상위 다중 구역 ToF", "(16×16·32×32급 등)"], True, "left"),
                (["16×16 ~ 48×32급", "(256~1,500여 구역)"], False, "center"),
                (["약 10~35만 원대", "(개발·평가 모듈 기준)"], False, "center"),
                (["기존 다중 구역(N×M) 보정 구조에 즉시 연계 가능, 5% 목표 달성 보강 1순위 후보"], False, "left"),
            ],
        ),
        (
            "FFFFFF",
            [
                (["2단계 확장", "(중·고가 3D)"], True, "center"),
                (["고해상도 ToF /", "RGB-D 카메라"], False, "left"),
                (["VGA급 이상", "(수십만 화소)"], False, "center"),
                (["보급형 약 50~80만 원대 /", "산업용 약 200~300만 원대 이상"], False, "center"),
                (["고밀도 깊이 확보 및 3D 형상 재구성 확장에 유리하나 크기·전력·비용 부담 증가"], False, "left"),
            ],
        ),
        (
            "F8FAFC",
            [
                (["3단계 확장", "(고정밀 3D)"], True, "center"),
                (["3D LiDAR /", "산업용 구조광 센서"], False, "left"),
                (["고밀도 3D 점군"], False, "center"),
                (["약 100만 원대 ~", "수백만 원대 이상"], False, "center"),
                (["고정밀·장거리·3D 스캐닝 대응 가능, 단가·장착 부피·연동 부담 최대"], False, "left"),
            ],
        ),
    ]

    # Header row
    tr_h = ET.SubElement(tbl, W + "tr")
    tr_h.set(W + "rsidR", "002E53E3")
    tr_h.set(W14 + "paraId", id_alloc.next_hex())
    tr_h.set(W14 + "textId", "77777777")
    trPr_h = ET.SubElement(tr_h, W + "trPr")
    ET.SubElement(trPr_h, W + "cantSplit")
    ET.SubElement(trPr_h, W + "tblHeader")
    jc_h = ET.SubElement(trPr_h, W + "jc")
    jc_h.set(W + "val", "center")

    for ci, lines in enumerate(headers):
        tc = ET.SubElement(tr_h, W + "tc")
        tcPr = ET.SubElement(tc, W + "tcPr")
        tcW = ET.SubElement(tcPr, W + "tcW")
        tcW.set(W + "w", str(col_widths[ci]))
        tcW.set(W + "type", "dxa")
        shd = ET.SubElement(tcPr, W + "shd")
        shd.set(W + "val", "clear")
        shd.set(W + "color", "auto")
        shd.set(W + "fill", "1B365D")
        tcMar = ET.SubElement(tcPr, W + "tcMar")
        for s, v in [("top", "75"), ("left", "80"), ("bottom", "75"), ("right", "80")]:
            m = ET.SubElement(tcMar, W + s)
            m.set(W + "w", v)
            m.set(W + "type", "dxa")
        va = ET.SubElement(tcPr, W + "vAlign")
        va.set(W + "val", "center")

        pPr = ET.Element(W + "pPr")
        ET.SubElement(pPr, W + "keepNext")
        sp = ET.SubElement(pPr, W + "spacing")
        sp.set(W + "after", "0")
        sp.set(W + "line", "245")
        sp.set(W + "lineRule", "auto")
        pjc = ET.SubElement(pPr, W + "jc")
        pjc.set(W + "val", "center")
        rPr_p = ET.SubElement(pPr, W + "rPr")
        lang = ET.SubElement(rPr_p, W + "lang")
        lang.set(W + "eastAsia", "ko-KR")

        p = make_p(id_alloc, pPr)
        for li, line_txt in enumerate(lines):
            p.append(make_run(line_txt, sz="15", color="FFFFFF", bold=True, br_before=(li > 0)))
        if ci == 0 and comment_id is not None:
            wrap_p_with_comment(p, comment_id, sz="15")
        tc.append(p)

    # Data rows
    for fill, cols in rows_data:
        tr = ET.SubElement(tbl, W + "tr")
        tr.set(W + "rsidR", "002E53E3")
        tr.set(W14 + "paraId", id_alloc.next_hex())
        tr.set(W14 + "textId", "77777777")
        trPr = ET.SubElement(tr, W + "trPr")
        ET.SubElement(trPr, W + "cantSplit")
        jc_r = ET.SubElement(trPr, W + "jc")
        jc_r.set(W + "val", "center")

        for ci, (lines, is_bold, align) in enumerate(cols):
            tc = ET.SubElement(tr, W + "tc")
            tcPr = ET.SubElement(tc, W + "tcPr")
            tcW = ET.SubElement(tcPr, W + "tcW")
            tcW.set(W + "w", str(col_widths[ci]))
            tcW.set(W + "type", "dxa")
            shd = ET.SubElement(tcPr, W + "shd")
            shd.set(W + "val", "clear")
            shd.set(W + "color", "auto")
            shd.set(W + "fill", fill)
            tcMar = ET.SubElement(tcPr, W + "tcMar")
            for s, v in [("top", "65"), ("left", "80"), ("bottom", "65"), ("right", "80")]:
                m = ET.SubElement(tcMar, W + s)
                m.set(W + "w", v)
                m.set(W + "type", "dxa")
            va = ET.SubElement(tcPr, W + "vAlign")
            va.set(W + "val", "center")

            pPr = ET.Element(W + "pPr")
            sp = ET.SubElement(pPr, W + "spacing")
            sp.set(W + "after", "0")
            sp.set(W + "line", "250")
            sp.set(W + "lineRule", "auto")
            if align == "center":
                pjc = ET.SubElement(pPr, W + "jc")
                pjc.set(W + "val", "center")
            rPr_p = ET.SubElement(pPr, W + "rPr")
            lang = ET.SubElement(rPr_p, W + "lang")
            lang.set(W + "eastAsia", "ko-KR")

            p = make_p(id_alloc, pPr)
            default_col = "1B365D" if ci == 0 else "1E293B"
            col = EDIT_BLUE if highlight_edits else default_col
            for li, line_txt in enumerate(lines):
                p.append(make_run(line_txt, sz="15", color=col, bold=is_bold, br_before=(li > 0)))
            tc.append(p)

    return tbl


class CommentBuilder:
    """Manages appending new comments/replies to OOXML comments*.xml & people.xml."""
    def __init__(self, zip_obj, id_alloc):
        self.id_alloc = id_alloc
        self.next_cid = 6  # 0..5 belong to Sean Kim

        self.c_bytes = zip_obj.read("word/comments.xml")
        self.ce_bytes = zip_obj.read("word/commentsExtended.xml")
        self.ci_bytes = zip_obj.read("word/commentsIds.xml")
        self.cx_bytes = zip_obj.read("word/commentsExtensible.xml")
        self.pp_bytes = zip_obj.read("word/people.xml")

        self.c_open = register_all_namespaces(self.c_bytes)
        self.ce_open = register_all_namespaces(self.ce_bytes)
        self.ci_open = register_all_namespaces(self.ci_bytes)
        self.cx_open = register_all_namespaces(self.cx_bytes)
        self.pp_open = register_all_namespaces(self.pp_bytes)

        self.c_root = ET.fromstring(self.c_bytes)
        self.ce_root = ET.fromstring(self.ce_bytes)
        self.ci_root = ET.fromstring(self.ci_bytes)
        self.cx_root = ET.fromstring(self.cx_bytes)
        self.pp_root = ET.fromstring(self.pp_bytes)

        # Add '연구진' person entry if not present
        existing_authors = {p.attrib.get(W15 + "author") for p in self.pp_root.findall(W15 + "person")}
        if RESEARCHER_AUTHOR not in existing_authors:
            person = ET.SubElement(self.pp_root, W15 + "person")
            person.set(W15 + "author", RESEARCHER_AUTHOR)

    def add_comment(self, text, parent_prof_cid=None):
        cid = str(self.next_cid)
        self.next_cid += 1
        para_id = self.id_alloc.next_hex()
        durable_id = self.id_alloc.next_hex()

        # 1. word/comments.xml
        c_el = ET.SubElement(self.c_root, W + "comment")
        c_el.set(W + "id", cid)
        c_el.set(W + "author", RESEARCHER_AUTHOR)
        c_el.set(W + "date", COMMENT_DATE_LOCAL)
        c_el.set(W + "initials", RESEARCHER_INITIALS)

        p = ET.SubElement(c_el, W + "p")
        p.set(W14 + "paraId", para_id)
        p.set(W14 + "textId", self.id_alloc.next_hex())
        p.set(W + "rsidR", "00000000")
        p.set(W + "rsidRDefault", "00000000")

        r_ref = ET.SubElement(p, W + "r")
        ET.SubElement(r_ref, W + "annotationRef")

        r_txt = ET.SubElement(p, W + "r")
        rPr = ET.SubElement(r_txt, W + "rPr")
        rf = ET.SubElement(rPr, W + "rFonts")
        for k in ("ascii", "eastAsia", "hAnsi", "cs"):
            rf.set(W + k, "맑은 고딕")
        lang = ET.SubElement(rPr, W + "lang")
        lang.set(W + "eastAsia", "ko-KR")
        t = ET.SubElement(r_txt, W + "t")
        if text.startswith(" ") or text.endswith(" "):
            t.set(XML_SPACE, "preserve")
        t.text = text

        # 2. word/commentsExtended.xml
        ce_el = ET.SubElement(self.ce_root, W15 + "commentEx")
        ce_el.set(W15 + "paraId", para_id)
        if parent_prof_cid is not None:
            ce_el.set(W15 + "paraIdParent", PROF_PARA_IDS[str(parent_prof_cid)])
        ce_el.set(W15 + "done", "0")

        # 3. word/commentsIds.xml
        ci_el = ET.SubElement(self.ci_root, W16CID + "commentId")
        ci_el.set(W16CID + "paraId", para_id)
        ci_el.set(W16CID + "durableId", durable_id)

        # 4. word/commentsExtensible.xml
        cx_el = ET.SubElement(self.cx_root, W16CEX + "commentExtensible")
        cx_el.set(W16CEX + "durableId", durable_id)
        cx_el.set(W16CEX + "dateUtc", COMMENT_DATE_UTC)

        return cid

    def serialize_all(self):
        return {
            "word/comments.xml": serialize_preserving_root(self.c_root, self.c_open),
            "word/commentsExtended.xml": serialize_preserving_root(self.ce_root, self.ce_open),
            "word/commentsIds.xml": serialize_preserving_root(self.ci_root, self.ci_open),
            "word/commentsExtensible.xml": serialize_preserving_root(self.cx_root, self.cx_open),
            "word/people.xml": serialize_preserving_root(self.pp_root, self.pp_open),
        }


def build_version(out_path, highlight_edits, add_researcher_comments):
    with zipfile.ZipFile(BASE_DOCX, "r") as zin:
        doc_bytes = zin.read("word/document.xml")
        doc_open = register_all_namespaces(doc_bytes)
        root = ET.fromstring(doc_bytes)

        # Collect existing paraIds / durableIds to guarantee uniqueness
        used_ids = set(re.findall(r'(?:paraId|durableId)="([0-9A-Fa-f]{8})"', doc_bytes.decode("utf-8")))
        for fn in ("word/comments.xml", "word/commentsExtended.xml", "word/commentsIds.xml", "word/commentsExtensible.xml"):
            used_ids.update(re.findall(r'(?:paraId|durableId)="([0-9A-Fa-f]{8})"', zin.read(fn).decode("utf-8")))
        id_alloc = IdAllocator(used_ids)

        cb = CommentBuilder(zin, id_alloc) if add_researcher_comments else None

        body = root.find(W + "body")
        blocks = list(body)  # snapshot original block references BEFORE insertions!

        def add_note(text, parent_prof_cid=None):
            if cb is None:
                return None
            return cb.add_comment(text, parent_prof_cid=parent_prof_cid)

        # Reusable pPr templates from original document
        bullet_pPr = blocks[27].find(W + "pPr")    # Standard • bullet
        subitem_pPr = blocks[24].find(W + "pPr")   # Standard ①②③ indented sub-item
        note_pPr = blocks[114].find(W + "pPr")     # Standard ※ note

        # =====================================================================
        # 1. B[8]: ■ 테스트 단계 명칭 정리 표 — R4C1 (2차 테스트)
        # =====================================================================
        p_b8_r4c1 = blocks[8].findall(W + "tr")[4].findall(W + "tc")[1].find(W + "p")
        c_b8 = add_note("[연계 수정] 메모 2(5% 목표 달성을 위한 상위 다중 구역 ToF(16×16·32×32급 등) 추가 센서 보정 연계)에 맞춰 2차 테스트 단계 정의를 동기화함.")
        segs = [
            ("text", "1차 7종 알고리즘(상대 깊이 버전을 지원하는 Depth Anything V2/V3·MetaDepth의 실행 가능 모델 포함)에 상대 깊이 전용 모델 Marigold [15]를 추가한 총 8종과 1D·8×8 Zone ToF를 동일 조건에서 비교하여 보정 전·후 절대거리 오차율, 깊이 오차율 및 Jetson AGX Orin 최종 산출 FPS를 ", {"sz": "16", "color": "1E293B"}),
        ]
        if c_b8:
            segs.append(("cstart", c_b8))
        segs.append(("text", "검증하며, 절대거리 5% 목표 달성을 위해 필요 시 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 검증을 연계 검토함(비용 및 구매·배송 협의 전제; 2026.12.10~2027.01.06 진행 중, 01.07~01.24 후속 최적화·추가 검증).", {"sz": "16", "color": "1E293B", "edited": True}))
        if c_b8:
            segs.extend([("cend", c_b8), ("cref", c_b8)])
        set_p_segments(p_b8_r4c1, segs, highlight_edits, base_sz="16", base_color="1E293B")

        # =====================================================================
        # 2. B[16]: 0장 핵심 요약 박스 — p[3] (2차 테스트 불릿)
        # =====================================================================
        p_b16_3 = blocks[16].findall(".//" + W + "p")[3]
        c_b16 = add_note("[연계 수정] 메모 2·3을 반영하여 '대안 도출' 표현을 제거하고, 5% 목표 달성을 위한 16×16·32×32급 등 추가 센서 보정 연계 및 허용 비용 조기 협의 이슈를 핵심 요약에 반영함.")
        segs = [
            ("text", "• 2차 테스트(2026.12.10~2027.01.06 진행 중): ", {"sz": "18", "color": "1E293B", "bold": True}),
            ("text", "1차 7종(상대 깊이 지원 세부 모델 포함)에 확산 기반 상대 깊이 전용 모델 Marigold를 더한 총 8종과 1D·8×8 Zone ToF를 동일 조건에서 비교 검증 중임. 2027년 1월 6일까지 절대거리 오차율 5% 이내 충족 구간(권장 작업 거리)과 Jetson AGX Orin 최종 산출 5 FPS 이상 달성 여부를 판정하고, ", {"sz": "18", "color": "334155"}),
        ]
        if c_b16:
            segs.append(("cstart", c_b16))
        segs.append(("text", "1월 24일까지 최종 모델 선정·최적화 또는 5% 목표 달성을 위한 보정 고도화 및 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 검증을 연계 추진할 계획임(추가 센서 도입 비용 선 및 구매·배송 일정은 조기 협의 필요).", {"sz": "18", "color": "334155", "edited": True}))
        if c_b16:
            segs.extend([("cend", c_b16), ("cref", c_b16)])
        set_p_segments(p_b16_3, segs, highlight_edits, base_sz="18", base_color="334155")

        # =====================================================================
        # 3. B[20]: 0장 ▸ 1. 단계별 수행 경과 표
        #    - R2C2: 2단계 1차 테스트 (메모 0 + 오타/범위 교정)
        #    - R4C2: 4단계 2차 테스트 (추가 센서 보정 연계)
        #    - R5C2: 5단계 후속 최적화·정리 (메모 1 직접 반영)
        # =====================================================================
        trs_b20 = blocks[20].findall(W + "tr")

        # R2C2 (메모 0)
        p_b20_r2c2 = trs_b20[2].findall(W + "tc")[2].find(W + "p")
        r_m0 = add_note("[반영 완료] 초근접 구간 범위를 명시하고, 중복 괄호 오타('((0.3~0.7m)')를 실제 1차 테스트 기준(0.3m·0.5m·0.7m·1.0m, 64.32% 산출 기준) 및 문서 타 섹션과 일치하도록 '(0.3~1.0m)'으로 정정함. 문서 내 범위 누락 4곳(1-4 Q3, 3-1 Q1·Q2, 5장 요약표)도 일괄 통일함.", parent_prof_cid="0")
        segs = [
            ("text", "산업용 카메라와 12mm 렌즈를 사용한 시험 환경(8개 거리 × 20개 각도)을 구축하고 절대 깊이를 지원하는 AI 모델 7종을 비교함. 1.5~3.0m 구간에서 가장 낮은 평균 절대거리 오차율은 25.88%(2.0m 단일 거리 기준 16.09%)였으며, ", {"sz": "16", "color": "1E293B"}),
            ("cstart", "0"),
        ]
        if r_m0:
            segs.append(("cstart", r_m0))
        segs.append(("text", "초근접 구간", {"sz": "16", "color": "1E293B"}))
        segs.append(("text", "(0.3~1.0m)", {"sz": "16", "color": "1E293B", "edited": True}))
        segs.append(("cend", "0"))
        if r_m0:
            segs.append(("cend", r_m0))
        segs.append(("cref", "0"))
        if r_m0:
            segs.append(("cref", r_m0))
        segs.append(("text", "에서는 64.32% 이상의 오차율을 확인함. 실측 K·3차원 좌표 결합 효과(실측 K+깊이 대비 최대 63.45%p, 기본 설정 대비 37.55%p 개선)와 PC·Jetson AGX Orin 추론 속도(최고 5.98 FPS)를 측정함.", {"sz": "16", "color": "1E293B"}))
        set_p_segments(p_b20_r2c2, segs, highlight_edits, base_sz="16", base_color="1E293B")

        # R4C2 (4단계 2차 테스트)
        p_b20_r4c2 = trs_b20[4].findall(W + "tc")[2].find(W + "p")
        c_b20_r4 = add_note("[연계 수정] 메모 2를 반영하여 현재 진행 중인 2차 테스트 단계에 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 검증 연계를 명시함.")
        segs = [
            ("text", "동일 장면 매칭 데이터 기반 8종 AI(1차 7종 알고리즘—상대 깊이 지원 세부 모델 포함—에 Marigold를 추가한 구성)와 1D·8×8 Zone ToF 비교. 절대거리 오차율 5% 이내 구간(권장 작업 거리), 고정 배경 벽면을 기준으로 한 깊이 오차율, Jetson AGX Orin 최종 산출 5 FPS 이상 달성 여부를 병행 검증.", {"sz": "16", "color": "1E293B"}),
        ]
        if c_b20_r4:
            segs.append(("cstart", c_b20_r4))
        segs.append(("text", " 아울러 5% 목표 달성을 위해 필요 시 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 검증을 연계 검토(허용 비용 및 구매·배송 협의 전제).", {"sz": "16", "color": "1E293B", "edited": True}))
        if c_b20_r4:
            segs.extend([("cend", c_b20_r4), ("cref", c_b20_r4)])
        set_p_segments(p_b20_r4c2, segs, highlight_edits, base_sz="16", base_color="1E293B")

        # R5C2 (5단계 — 메모 1)
        p_b20_r5c2 = trs_b20[5].findall(W + "tc")[2].find(W + "p")
        r_m1 = add_note("[반영 완료] 단순 '방안 도출' 표현을 제거하고, 5% 목표 달성을 위해 16×16·32×32급 등 상위 다중 구역 ToF 추가 보정 검증을 현재 2차 테스트 및 후속 구간에 연계하도록 수정함. 추가 센서 도입 이슈 및 허용 비용 선 논의는 6장 ▸ 2(센서 등급별 참고 비용 가이드 표 포함)에 별도 추가하여 정리함.", parent_prof_cid="1")
        segs = [
            ("text", "2027년 1월 6일 판정 결과에 따라 목표 달성 시 최종 모델 선정 및 추론·보정 코드 최적화 수행, 미달 시 오차 원인 분석과 함께 ", {"sz": "16", "color": "1E293B"}),
            ("cstart", "1"),
        ]
        if r_m1:
            segs.append(("cstart", r_m1))
        segs.append(("text", "보정 알고리즘 고도화 및 상위 다중 구역 ToF(16×16·32×32급 등) 추가 센서 보정 검증 연계 수행(※ 추가 센서 허용 비용 선 및 구매·배송 일정 조기 협의 필요)", {"sz": "16", "color": "1E293B", "edited": True}))
        segs.append(("cend", "1"))
        if r_m1:
            segs.append(("cend", r_m1))
        segs.append(("cref", "1"))
        if r_m1:
            segs.append(("cref", r_m1))
        segs.append(("text", ".", {"sz": "16", "color": "1E293B"}))
        set_p_segments(p_b20_r5c2, segs, highlight_edits, base_sz="16", base_color="1E293B")

        # =====================================================================
        # 4. B[25]: 0장 ▸ 2 ② 목표 미달 시 (메모 2 직접 반영, 6장 ▸ 2 연계)
        # =====================================================================
        r_m2 = add_note("[반영 완료] 상단 메모(메모 2) 방향에 맞춰 단순 방안 도출 대신 보정 알고리즘 고도화와 16×16·32×32급 등 상위 다중 구역 ToF 추가 보정 검증을 연계 추진하도록 수정하고, 세부 추가 센서 도입 이슈 및 비용 가이드는 6장 ▸ 2에 별도 추가하여 연결함.", parent_prof_cid="2")
        segs = [
            ("text", "② ", {"sz": "18", "color": "1E4073", "bold": True}),
            ("cstart", "2"),
        ]
        if r_m2:
            segs.append(("cstart", r_m2))
        segs.append(("text", "목표 미달 시: ", {"sz": "18", "color": "1E4073", "bold": True}))
        segs.append(("text", "거리·각도별 오차 원인을 분석하고, 보정 알고리즘 고도화와 함께 5% 목표 달성을 위한 상위 다중 구역 ToF(16×16·32×32급 등) 추가 센서 보정 검증을 현재 테스트 체계에 연계하여 추진함(기존 일반 다중 구역 보정 구조 활용 가능). 추가 센서 허용 비용 선 및 구매·배송 일정은 조기 논의가 필요하며(세부 내용 및 센서별 참고 비용 가이드 6장 ▸ 2 참조), 이후에도 미달하거나 고정밀 요구가 확대될 경우 고해상도 ToF·LiDAR·구조광 등 상위 센서를 단계적으로 검토함.", {"sz": "18", "color": "334155", "edited": True}))
        segs.append(("cend", "2"))
        if r_m2:
            segs.append(("cend", r_m2))
        segs.append(("cref", "2"))
        if r_m2:
            segs.append(("cref", r_m2))
        set_p_segments(blocks[25], segs, highlight_edits, base_sz="18", base_color="334155")

        # =====================================================================
        # 5. B[27]: 0장 ▸ 2 정밀 평가 환경 구축 협의 (메모 3 직접 반영)
        # =====================================================================
        r_m3 = add_note("[반영 완료] 6장 ▸ 3과 동일하게 향후 협의가 필요한 사항임을 명확히 하기 위해 '방안에 대한 협의가 필요함.'으로 수정함. 문서 내 유사 표현(3-1 Q4 3순위, 5장 ③)도 함께 시제를 정비함.", parent_prof_cid="3")
        segs = [
            ("text", "• 정밀 평가 환경 구축 협의: ", {"sz": "19", "color": "1E293B", "bold": True}),
            ("text", "카메라–센서 CAD 고정 지그와 정밀 거리·각도 계측 도구를 도입하여 기준값(GT), 위치 정합 및 반복 측정의 신뢰도를 높이는 ", {"sz": "19", "color": "334155"}),
            ("cstart", "3"),
        ]
        if r_m3:
            segs.append(("cstart", r_m3))
        segs.append(("text", "방안에 대한 협의가 필요함.", {"sz": "19", "color": "334155", "edited": True}))
        segs.append(("cend", "3"))
        if r_m3:
            segs.append(("cend", r_m3))
        segs.append(("cref", "3"))
        if r_m3:
            segs.append(("cref", r_m3))
        set_p_segments(blocks[27], segs, highlight_edits, base_sz="19", base_color="334155")

        # =====================================================================
        # 6. B[51]: 1-1 Q3 A3 (확보 → 달성 일괄 통일)
        # =====================================================================
        c_b51 = add_note("[일괄 수정] 0장 핵심 요약의 교수님 수정('확보→달성')에 맞춰 목표 오차율 5% 이내 관련 표현을 '달성'으로 통일함.")
        segs = [
            ("text", "A3. ", {"sz": "19", "color": "2563EB", "bold": True}),
            ("text", "기존 논문의 미학습 편차와 사전 테스트 결과(오차율 9.16% vs 58.83%)를 종합할 때, SW 단독으로는 주토스가 요구하는 오차율 5% 이내를 안정적으로 ", {"sz": "19", "color": "1E293B", "bold": True}),
        ]
        if c_b51:
            segs.append(("cstart", c_b51))
        segs.append(("text", "달성", {"sz": "19", "color": "1E293B", "bold": True, "edited": True}))
        if c_b51:
            segs.extend([("cend", c_b51), ("cref", c_b51)])
        segs.append(("text", "하기 어렵다고 판단함. 이에 따라 실제 거리 기준을 제공하는 HW 센서(ToF)를 결합해 목표 달성 가능성을 검증하는 방향을 초기부터 함께 검토함.", {"sz": "19", "color": "1E293B", "bold": True}))
        set_p_segments(blocks[51], segs, highlight_edits, base_sz="19", base_color="1E293B")

        # =====================================================================
        # 7. B[92] (메모 4 답글) + B[97] 직후 신규 불릿 (1-3 Q4 A4 동영상 제공 예정)
        # =====================================================================
        if add_researcher_comments:
            p_b92 = blocks[92].find(".//" + W + "p")
            r_m4 = add_note("[반영 완료] A4 하단에 2차 테스트의 실제 측정 및 ToF 보정 시연 과정 동영상 촬영과 '2차 테스트 결과 공유 전 별도 제공 예정' 내용을 추가하고, 3-3 Q7에도 1줄로 연계 반영함.", parent_prof_cid="4")
            attach_reply_markers(p_b92, "4", r_m4, sz="20")

        p_video_q4 = make_p(id_alloc, bullet_pPr)
        c_vid1 = add_note("[신규 추가] 메모 5를 반영하여 2차 테스트 실제 측정·보정 시연 동영상 촬영 및 결과 공유 전 제공 예정 안내를 추가함.")
        segs = []
        if c_vid1:
            segs.append(("cstart", c_vid1))
        segs.append(("text", "• 2차 테스트 수행 동영상 제공 예정: ", {"sz": "19", "color": "1E293B", "bold": True, "edited": True}))
        segs.append(("text", "현재 진행 중인 2차 테스트의 실제 측정 및 ToF 보정 시연 과정을 촬영하여, 해당 동영상 자료를 2차 테스트 결과 공유 전 별도로 제공할 예정임.", {"sz": "19", "color": "334155", "edited": True}))
        if c_vid1:
            segs.extend([("cend", c_vid1), ("cref", c_vid1)])
        set_p_segments(p_video_q4, segs, highlight_edits, base_sz="19", base_color="334155")

        # =====================================================================
        # 8. B[138]: 1-4 Q3 A3 (초근접 범위 명시)
        # =====================================================================
        c_b138 = add_note("[일괄 수정] 메모 1에 맞춰 초근접 구간 범위(0.3~1.0m)를 일괄 명시함.")
        segs = [
            ("text", "A3. ", {"sz": "19", "color": "2563EB", "bold": True}),
            ("text", "1차 테스트를 통해 SW 단독 방식의 초근접", {"sz": "19", "color": "1E293B", "bold": True}),
        ]
        if c_b138:
            segs.append(("cstart", c_b138))
        segs.append(("text", "(0.3~1.0m)", {"sz": "19", "color": "1E293B", "bold": True, "edited": True}))
        if c_b138:
            segs.extend([("cend", c_b138), ("cref", c_b138)])
        segs.append(("text", " 오차 급증(64.32% 이상), 경계 번짐, 각도·다중 물체 편차라는 기술적 한계와 실측 카메라 내부 파라미터(K) 적용 효과를 확인했으며, 이어진 ToF 보정 샘플 테스트를 통해 ToF 센서 보정으로 절대거리 오차를 크게 줄일 수 있음을 파악함.", {"sz": "19", "color": "1E293B", "bold": True}))
        set_p_segments(blocks[138], segs, highlight_edits, base_sz="19", base_color="1E293B")

        # =====================================================================
        # 9. B[145]: 2 Q1 A1 (확보 → 달성)
        # =====================================================================
        c_b145 = add_note("[일괄 수정] 0장 핵심 요약의 교수님 수정('확보→달성')에 맞춰 '달성'으로 통일함.")
        segs = [
            ("text", "A1. ", {"sz": "19", "color": "2563EB", "bold": True}),
            ("text", "현재까지의 1차 테스트 결과를 기준으로 볼 때, SW 단독으로는 주토스가 요구하는 절대거리 오차율 5% 이내를 안정적으로 ", {"sz": "19", "color": "1E293B", "bold": True}),
        ]
        if c_b145:
            segs.append(("cstart", c_b145))
        segs.append(("text", "달성", {"sz": "19", "color": "1E293B", "bold": True, "edited": True}))
        if c_b145:
            segs.extend([("cend", c_b145), ("cref", c_b145)])
        segs.append(("text", "하기 어렵다고 판단함. 1.5~3.0m 근거리 구간에서 대표 모델 중 가장 낮은 평균 오차율은 25.88%(2.0m 단일 거리 기준 16.09%)였고, 초근접(0.3~1.0m) 구간에서는 64.32% 이상으로 나타나 일반 산업 환경에서는 HW(ToF) 보정 결합이 필수적임.", {"sz": "19", "color": "1E293B", "bold": True}))
        set_p_segments(blocks[145], segs, highlight_edits, base_sz="19", base_color="1E293B")

        # =====================================================================
        # 10. B[193]: 3-1 Q1 A1 (초근접 범위 명시)
        # =====================================================================
        c_b193 = add_note("[일괄 수정] 메모 1에 맞춰 초근접 구간 범위(0.3~1.0m)를 일괄 명시함.")
        segs = [
            ("text", "A1. ", {"sz": "19", "color": "2563EB", "bold": True}),
            ("text", "1차 테스트에서 SW 단독 방식의 절대거리 오차율은 1.5~3.0m 근거리 구간에서 가장 낮은 값도 25.88%였으며, 초근접 구간", {"sz": "19", "color": "1E293B", "bold": True}),
        ]
        if c_b193:
            segs.append(("cstart", c_b193))
        segs.append(("text", "(0.3~1.0m)", {"sz": "19", "color": "1E293B", "bold": True, "edited": True}))
        if c_b193:
            segs.extend([("cend", c_b193), ("cref", c_b193)])
        segs.append(("text", "에서는 64.32% 이상으로 나타나 실제 거리 기준을 보완할 보조 센서가 필요했음. 비용, 소형화 수준, 장착·연동의 편의성 및 측정 범위를 비교하여 1D 및 8×8 Zone ToF 센서 2종을 선정함.", {"sz": "19", "color": "1E293B", "bold": True}))
        set_p_segments(blocks[193], segs, highlight_edits, base_sz="19", base_color="1E293B")

        # =====================================================================
        # 11. B[202]: 3-1 Q2 A2 두 번째 불릿 (초근접 범위 명시)
        # =====================================================================
        c_b202 = add_note("[일괄 수정] 메모 1에 맞춰 초근접 구간 범위(0.3~1.0m)를 일괄 명시함.")
        segs = [
            ("text", "• 전 구간 오차 개선 및 상대 깊이 모델 활용 확대: ", {"sz": "19", "color": "1E293B", "bold": True}),
            ("text", "1차 테스트에서 오차가 컸던 초근접 구간(", {"sz": "19", "color": "334155"}),
        ]
        if c_b202:
            segs.append(("cstart", c_b202))
        segs.append(("text", "0.3~1.0m, ", {"sz": "19", "color": "334155", "edited": True}))
        if c_b202:
            segs.extend([("cend", c_b202), ("cref", c_b202)])
        segs.append(("text", "64.32% 이상)과 근거리 구간(25.88%~45.96%)의 오차를 함께 줄이며, ToF 보정으로 상대 깊이 전용 AI 모델(Marigold 등)까지 실제 거리 추정에 활용할 수 있는 기반을 마련함.", {"sz": "19", "color": "334155"}))
        set_p_segments(blocks[202], segs, highlight_edits, base_sz="19", base_color="334155")

        # =====================================================================
        # 12. B[214]: 3-1 Q4 A4 3순위 (협의 시제 명확화)
        # =====================================================================
        c_b214 = add_note("[일괄 수정] 메모 4(향후 협의 시제 명확화)에 맞춰 '추가로 협의하여 추진 여부를 결정함.'을 '추후 협의하여 추진 여부를 결정할 예정임.'으로 정비함.")
        segs = [
            ("text", "• 3순위(중장기): AI 추가 학습용 활용: ", {"sz": "19", "color": "1E293B", "bold": True}),
            ("text", "ToF·정밀 계측 데이터를 학습용 기준값으로 쌓아 모델을 재학습하는 방식도 기술적으로 가능하나 대량의 정밀 데이터 구축이 수반되므로, 2차 테스트 결과를 확인한 뒤 ", {"sz": "19", "color": "334155"}),
        ]
        if c_b214:
            segs.append(("cstart", c_b214))
        segs.append(("text", "추후 협의하여 추진 여부를 결정할 예정임.", {"sz": "19", "color": "334155", "edited": True}))
        if c_b214:
            segs.extend([("cend", c_b214), ("cref", c_b214)])
        set_p_segments(blocks[214], segs, highlight_edits, base_sz="19", base_color="334155")

        # =====================================================================
        # 13. B[239] (메모 5 답글) + B[240] (A5) + B[241] (정확도 미달 시 대안)
        # =====================================================================
        if add_researcher_comments:
            p_b239 = blocks[239].find(".//" + W + "p")
            r_m5 = add_note("[반영 완료] A5와 '정확도 미달 시 대안'을 3단계 구조로 재정비하여, 현행 1D·8×8 구역 밀도 한계 시 16×16·32×32급 등 상위 다중 구역 ToF 추가 보정 검증(허용 비용 선 사전 협의 전제, 6장 ▸ 2 참조)을 우선 대안으로 명시함.", parent_prof_cid="5")
            attach_reply_markers(p_b239, "5", r_m5, sz="20")

        # B[240] A5
        segs = [
            ("text", "A5. ", {"sz": "19", "color": "2563EB", "bold": True}),
            ("text", "정확도 미달 시에는 위치·각도 정합 고도화와 보정 기법 개선에 더해, ", {"sz": "19", "color": "1E293B", "bold": True}),
            ("text", "상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 검증을 우선 연계하고 필요 시 고해상도 ToF·LiDAR·구조광 및 추가 학습으로 단계적 대응함. ", {"sz": "19", "color": "1E293B", "bold": True, "edited": True}),
            ("text", "속도 미달 시에는 경량 모델 선정과 추론 가속(FP16·TensorRT 등)·코드 최적화로 대응함.", {"sz": "19", "color": "1E293B", "bold": True}),
        ]
        set_p_segments(blocks[240], segs, highlight_edits, base_sz="19", base_color="1E293B")

        # B[241] 정확도 미달 시 대안 — 개조식(①·②·③) 3단계 분리
        c_b241 = add_note("[메모 6 반영] 정확도 미달 시 대안을 ① 기구·보정 고도화 → ② 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 우선 추진 → ③ 고해상도 VGA급 ToF·LiDAR·구조광 또는 추가 학습의 3단계 개조식으로 구조화함.")
        segs = [
            ("text", "• 정확도 미달 시 대안: ", {"sz": "19", "color": "1E293B", "bold": True}),
        ]
        if c_b241:
            segs.append(("cstart", c_b241))
        segs.append(("text", "절대거리 오차율 목표(5% 이내)에 미달할 경우 아래 3단계로 순차 대응함.", {"sz": "19", "color": "334155", "edited": True}))
        if c_b241:
            segs.extend([("cend", c_b241), ("cref", c_b241)])
        set_p_segments(blocks[241], segs, highlight_edits, base_sz="19", base_color="334155")

        p_q5_sub1 = make_p(id_alloc, subitem_pPr)
        set_p_segments(
            p_q5_sub1,
            [
                ("text", "① 1단계(기구·보정 알고리즘 고도화): ", {"sz": "18", "color": "1E4073", "bold": True, "edited": True}),
                ("text", "CAD 기반 고정 지그로 카메라–센서 장착 오차를 제거하고, 유효 구역 선별 및 경계 후처리를 고도화함.", {"sz": "18", "color": "334155", "edited": True}),
            ],
            highlight_edits,
            base_sz="18",
            base_color="334155",
        )
        p_q5_sub2 = make_p(id_alloc, subitem_pPr)
        set_p_segments(
            p_q5_sub2,
            [
                ("text", "② 2단계(상위 다중 구역 ToF 추가 보정 — 우선 추진): ", {"sz": "18", "color": "1E4073", "bold": True, "edited": True}),
                ("text", "현행 1D 및 8×8 Zone ToF의 구역 밀도 한계가 원인으로 확인되면, 상위 다중 구역 ToF(16×16·32×32급 등) 센서를 추가 도입해 기존 다중 구역 보정 파이프라인에 연계 검증함(허용 비용 선 사전 협의 필요, 센서 등급별 참고 비용은 6장 ▸ 2 참조).", {"sz": "18", "color": "334155", "edited": True}),
            ],
            highlight_edits,
            base_sz="18",
            base_color="334155",
        )
        p_q5_sub3 = make_p(id_alloc, subitem_pPr)
        set_p_segments(
            p_q5_sub3,
            [
                ("text", "③ 3단계(고정밀 상위 센서 / 추가 학습): ", {"sz": "18", "color": "1E4073", "bold": True, "edited": True}),
                ("text", "이후에도 목표 충족이 어렵거나 밀리미터급 정밀도가 요구되면 고해상도 ToF 카메라(VGA급 이상)·3D LiDAR·구조광 센서 도입 또는 현장 데이터 기반 모델 추가 학습을 검토함.", {"sz": "18", "color": "334155", "edited": True}),
            ],
            highlight_edits,
            base_sz="18",
            base_color="334155",
        )

        # =====================================================================
        # 14. B[278] (3-3 Q7 A7) + B[280] (그림 2 캡션) + B[282] (TBL[56])
        #     + B[285] 직후 동영상 연계 불릿
        # =====================================================================
        c_b278 = add_note("[연계 수정] 메모 2·3 방향에 맞춰 '대안 도출' 표현을 제거하고, 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 연계를 2차 테스트 계획에 동기화함.")
        segs = [
            ("text", "A7. ", {"sz": "19", "color": "2563EB", "bold": True}),
            ("text", "2026년 12월 10일부터 2027년 1월 6일까지 총 8종 AI(1차 7종—상대 깊이 지원 세부 모델 포함—및 Marigold)와 1D·8×8 Zone ToF의 세 가지 세부 검증을 통합하여 병행 수행하고, 1월 6일 판정 결과에 따라 1월 24일까지 최종 모델 선정·코드 최적화 또는 ", {"sz": "19", "color": "1E293B", "bold": True}),
        ]
        if c_b278:
            segs.append(("cstart", c_b278))
        segs.append(("text", "오차 원인 분석·보정 고도화 및 추가 센서 보정 검증을 연계 추진할 계획임. 아울러 5% 목표 달성을 위해 필요 시 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 검증도 비용 및 구매·배송 협의를 전제로 함께 검토함.", {"sz": "19", "color": "1E293B", "bold": True, "edited": True}))
        if c_b278:
            segs.extend([("cend", c_b278), ("cref", c_b278)])
        set_p_segments(blocks[278], segs, highlight_edits, base_sz="19", base_color="1E293B")

        # B[280] 그림 2 캡션 + 그림 2 교체 안내 메모
        c_fig2 = add_note("[그림 2 교체 및 캡션 수정] 기존 1D·8×8 ToF 표기는 유지하고, ① 행 부제(추가 상위 센서 보정 연계 검토), 하단 미달 행('방안 도출' 제거 → '보정 고도화·추가 센서 검증' 및 비용·구매·배송 협의), 하단 각주(구매·배송 일정 안내)를 본문 수정 방향에 맞춰 교체함.")
        segs = [
            ("text", "그림 2. 2차 테스트(2026.12.10~2027.01.06) 및 후속 최적화·", {"sz": "16", "color": "475569"}),
        ]
        if c_fig2:
            segs.append(("cstart", c_fig2))
        segs.append(("text", "추가 센서 검증", {"sz": "16", "color": "475569", "edited": True}))
        if c_fig2:
            segs.extend([("cend", c_fig2), ("cref", c_fig2)])
        segs.append(("text", "(2027.01.07~2027.01.24) 세부 추진 일정", {"sz": "16", "color": "475569"}))
        set_p_segments(blocks[280], segs, highlight_edits, base_sz="16", base_color="475569")

        # B[282] TBL[56]: R1C2, R4C0, R4C2 (native sz="15")
        trs_b282 = blocks[282].findall(W + "tr")
        p_t56_r1c2 = trs_b282[1].findall(W + "tc")[2].find(W + "p")
        segs = [
            ("text", "1차 7종 알고리즘(절대 깊이 모델 및 상대 깊이 지원 세부 모델 포함)에 확산(Diffusion) 기반 상대 깊이 전용 모델 Marigold를 추가한 총 8종 검증. 동일 조건에서 SW 단독 vs 1D·8×8 보정 후 절대거리 오차율 및 독립 기준 깊이 오차율 비교.", {"sz": "15", "color": "1E293B"}),
            ("text", " 아울러 5% 목표 달성을 위해 필요 시 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 검증을 연계 검토(비용 및 구매·배송 협의 전제).", {"sz": "15", "color": "1E293B", "edited": True}),
        ]
        set_p_segments(p_t56_r1c2, segs, highlight_edits, base_sz="15", base_color="1E293B")

        p_t56_r4c0 = trs_b282[4].findall(W + "tc")[0].find(W + "p")
        segs = [
            ("text", "판정 및 후속 개발", {"sz": "15", "color": "1B365D", "bold": True}),
            ("text", "(최적화 또는 보정·추가 센서 검증)", {"sz": "15", "color": "1B365D", "bold": True, "edited": True, "br_before": True}),
        ]
        set_p_segments(p_t56_r4c0, segs, highlight_edits, base_sz="15", base_color="1B365D")

        p_t56_r4c2 = trs_b282[4].findall(W + "tc")[2].find(W + "p")
        c_t56 = add_note("[연계 수정] 메모 2·3을 반영하여 세부 추진 일정 표의 ① 행 및 판정·후속 개발 행을 추가 센서 보정 검증 연계 방향으로 동기화함.")
        segs = [
            ("text", "1월 6일 종합 판정 결과 목표 충족 시 최종 조합 선정 및 코드 최적화(FP16·TensorRT 등) 수행, 미달 시 오차 원인 분석과 함께 ", {"sz": "15", "color": "1E293B"}),
        ]
        if c_t56:
            segs.append(("cstart", c_t56))
        segs.append(("text", "보정 기법 고도화 및 상위 다중 구역 ToF(16×16·32×32급 등) 추가 센서 보정 검증을 연계 수행(비용 및 구매·배송 일정 사전 협의 전제).", {"sz": "15", "color": "1E293B", "edited": True}))
        if c_t56:
            segs.extend([("cend", c_t56), ("cref", c_t56)])
        set_p_segments(p_t56_r4c2, segs, highlight_edits, base_sz="15", base_color="1E293B")

        # B[285] 직후 동영상 연계 불릿 (3-3 Q7)
        p_video_q7 = make_p(id_alloc, bullet_pPr)
        c_vid2 = add_note("[연계 추가] 메모 5(동영상 제공 예정) 내용을 2차 테스트 계획(3-3 Q7)에도 연계 반영함.")
        segs = []
        if c_vid2:
            segs.append(("cstart", c_vid2))
        segs.append(("text", "• 2차 테스트 시연 동영상 제공 예정: ", {"sz": "19", "color": "1E293B", "bold": True, "edited": True}))
        segs.append(("text", "2차 테스트의 실제 측정 및 ToF 보정 시연 과정을 촬영하여, 2차 테스트 결과 공유 전 별도로 제공할 예정임.", {"sz": "19", "color": "334155", "edited": True}))
        if c_vid2:
            segs.extend([("cend", c_vid2), ("cref", c_vid2)])
        set_p_segments(p_video_q7, segs, highlight_edits, base_sz="19", base_color="334155")

        # =====================================================================
        # 15. B[289]: 4 Q1 A1 (확보 → 달성)
        # =====================================================================
        c_b289 = add_note("[일괄 수정] 목표 5%·5 FPS 관련 표현을 '달성'으로 통일함.")
        segs = [
            ("text", "A1. ", {"sz": "19", "color": "2563EB", "bold": True}),
            ("text", "HW 센서의 활용 목적은 단순한 절대거리 측정에 한정되지 않으며, 단기적으로는 ToF 센서로 AI 깊이 지도의 거리 기준을 보정해 절대거리 오차율 5% 이내(권장 작업 거리 기준)와 최종 산출 5 FPS 이상을 ", {"sz": "19", "color": "1E293B", "bold": True}),
        ]
        if c_b289:
            segs.append(("cstart", c_b289))
        segs.append(("text", "달성", {"sz": "19", "color": "1E293B", "bold": True, "edited": True}))
        if c_b289:
            segs.extend([("cend", c_b289), ("cref", c_b289)])
        segs.append(("text", "하는 데 우선 초점을 둠. 나아가 보정된 깊이와 카메라 내부 파라미터를 결합해 3차원 좌표, 관측 표면의 3D Point Cloud 및 다중 시점 3D 형상 재구성까지 단계적으로 확장하는 기반 기술로 활용함.", {"sz": "19", "color": "1E293B", "bold": True}))
        set_p_segments(blocks[289], segs, highlight_edits, base_sz="19", base_color="1E293B")

        # =====================================================================
        # 16. B[327]: 5장 ① 제목 (확보 → 달성)
        # =====================================================================
        c_b327 = add_note("[일괄 수정] 목표 5% 관련 표현을 '달성'으로 통일함.")
        # Preserve original runs/colors in B[327] — let's inspect exact runs of B[327] dynamically!
        for r in blocks[327].findall(W + "r"):
            t = r.find(W + "t")
            if t is not None and t.text and "확보" in t.text:
                orig_txt = t.text
                idx_pos = orig_txt.index("확보")
                before_s = orig_txt[:idx_pos]
                after_s = orig_txt[idx_pos + 2:]
                rPr_orig = r.find(W + "rPr")
                r_idx = list(blocks[327]).index(r)
                blocks[327].remove(r)

                new_elems = []
                if before_s:
                    r1 = ET.Element(W + "r")
                    if rPr_orig is not None:
                        r1.append(copy.deepcopy(rPr_orig))
                    t1 = ET.SubElement(r1, W + "t")
                    if before_s.startswith(" ") or before_s.endswith(" "):
                        t1.set(XML_SPACE, "preserve")
                    t1.text = before_s
                    new_elems.append(r1)
                if c_b327:
                    new_elems.append(make_comment_start(c_b327))
                r2 = ET.Element(W + "r")
                rPr2 = copy.deepcopy(rPr_orig) if rPr_orig is not None else make_rPr(sz="19", color="1B365D", bold=True)
                if highlight_edits:
                    col_el = rPr2.find(W + "color")
                    if col_el is None:
                        col_el = ET.SubElement(rPr2, W + "color")
                    col_el.set(W + "val", EDIT_BLUE)
                r2.append(rPr2)
                t2 = ET.SubElement(r2, W + "t")
                t2.text = "달성"
                new_elems.append(r2)
                if c_b327:
                    new_elems.append(make_comment_end(c_b327))
                    new_elems.append(make_comment_ref_run(c_b327, sz="19"))
                if after_s:
                    r3 = ET.Element(W + "r")
                    if rPr_orig is not None:
                        r3.append(copy.deepcopy(rPr_orig))
                    t3 = ET.SubElement(r3, W + "t")
                    if after_s.startswith(" ") or after_s.endswith(" "):
                        t3.set(XML_SPACE, "preserve")
                    t3.text = after_s
                    new_elems.append(r3)
                for offset, ne in enumerate(new_elems):
                    blocks[327].insert(r_idx + offset, ne)
                break

        # =====================================================================
        # 17. B[341]: 5장 ③ HW 단독 (협의함 → 협의가 필요함)
        # =====================================================================
        c_b341 = add_note("[일괄 수정] 메모 4(향후 협의 시제 명확화)에 맞춰 '추가 협의함.'을 '추가 협의가 필요함.'으로 수정함.")
        segs = [
            ("text", "• 검증 계획 및 권고: ", {"sz": "19", "color": "1E293B", "bold": True}),
            ("text", "2차 테스트에서는 ToF 실측값을 AI 깊이 보정 입력 및 참고 비교 지표로 활용하고, HW 단독 전용 운용은 주토스의 최종 기능 요구에 따라 추가 ", {"sz": "19", "color": "334155"}),
        ]
        if c_b341:
            segs.append(("cstart", c_b341))
        segs.append(("text", "협의가 필요함.", {"sz": "19", "color": "334155", "edited": True}))
        if c_b341:
            segs.extend([("cend", c_b341), ("cref", c_b341)])
        set_p_segments(blocks[341], segs, highlight_edits, base_sz="19", base_color="334155")

        # =====================================================================
        # 18. B[345]: 5장 ④ SW·HW 결합 (대안 도출 → 보정 고도화·추가 센서 검증)
        # =====================================================================
        c_b345 = add_note("[연계 수정] 메모 2·3을 반영하여 '대안 도출' 표현을 보정 고도화 및 상위 다중 구역 ToF(16×16·32×32급 등) 추가 센서 보정 검증 연계로 동기화함.")
        segs = [
            ("text", "• 필요 사항 및 기간: ", {"sz": "19", "color": "1E293B", "bold": True}),
            ("text", "2026년 12월 10일~2027년 1월 6일 동안 8종 AI × 1D·8×8 Zone ToF 2차 테스트를 병행 완료하고, 2027년 1월 7일~1월 24일 동안 최종 모델 선정·코드 최적화", {"sz": "19", "color": "334155"}),
        ]
        if c_b345:
            segs.append(("cstart", c_b345))
        segs.append(("text", "(미달 시 오차 원인 분석·보정 고도화 및 추가 센서 보정 검증)", {"sz": "19", "color": "334155", "edited": True}))
        segs.append(("text", "를 수행할 예정임. ", {"sz": "19", "color": "334155"}))
        segs.append(("text", "아울러 5% 목표 달성을 위해 필요 시 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 연계도 비용 및 구매·배송 협의를 전제로 함께 검토함.", {"sz": "19", "color": "334155", "edited": True}))
        if c_b345:
            segs.extend([("cend", c_b345), ("cref", c_b345)])
        set_p_segments(blocks[345], segs, highlight_edits, base_sz="19", base_color="334155")

        # =====================================================================
        # 19. B[357]: 5장 종합 요약표 (TBL[66]) — R1C2 & R4C3
        # =====================================================================
        trs_b357 = blocks[357].findall(W + "tr")

        p_t66_r1c2 = trs_b357[1].findall(W + "tc")[2].find(W + "p")
        c_t66_1 = add_note("[일괄 수정] 메모 1에 맞춰 초근접 구간 범위(0.3~1.0m)를 일괄 명시함.")
        segs = [
            ("text", "1차 테스트의 근거리 구간에서 대표 모델 중 가장 낮은 평균 절대거리 오차율은 25.88%(2.0m 단일 거리 기준 16.09%)였으며, 초근접 구간", {"sz": "15", "color": "1E293B"}),
        ]
        if c_t66_1:
            segs.append(("cstart", c_t66_1))
        segs.append(("text", "(0.3~1.0m)", {"sz": "15", "color": "1E293B", "edited": True}))
        if c_t66_1:
            segs.extend([("cend", c_t66_1), ("cref", c_t66_1)])
        segs.append(("text", "에서는 64.32% 이상으로 나타남. 단안 거리 기준의 모호성이 존재함.", {"sz": "15", "color": "1E293B"}))
        set_p_segments(p_t66_r1c2, segs, highlight_edits, base_sz="15", base_color="1E293B")

        p_t66_r4c3 = trs_b357[4].findall(W + "tc")[3].find(W + "p")
        c_t66_4 = add_note("[연계 수정] 메모 2·3에 맞춰 5장 종합 요약표의 ④번 후속 개발 문구를 동기화함.")
        segs = [
            ("text", "2차 테스트 2027.01.06 판정 → 후속 최적화·", {"sz": "15", "color": "1E293B"}),
        ]
        if c_t66_4:
            segs.append(("cstart", c_t66_4))
        segs.append(("text", "추가 센서 보정 검증 연계(비용·구매·배송 협의 전제)", {"sz": "15", "color": "1E293B", "edited": True}))
        if c_t66_4:
            segs.extend([("cend", c_t66_4), ("cref", c_t66_4)])
        segs.append(("text", " 2027.01.24 완료", {"sz": "15", "color": "1E293B"}))
        set_p_segments(p_t66_r4c3, segs, highlight_edits, base_sz="15", base_color="1E293B")

        # =====================================================================
        # 20. 6장 ▸ 2 보조 거리 센서 사양 및 추가 하드웨어 도입 검토
        #     - B[369] (• 현재 센서 구성) 기존 유지
        #     - B[369] 직후 신규 삽입: [주요 이슈 / 추가 도입 논의] + 4개 구간 표 + 면책 주석
        #     - B[370] (• 대체·상위 센서 검토) 기존 3D·상용 스캐너 내용 보존
        #     - B[371] (• 결정 필요 사항) + 개조식 ①·② 분리
        # =====================================================================
        p_62_issue = make_p(id_alloc, bullet_pPr)
        c_62_issue = add_note("[신규 추가·이슈 정리] 메모 2 요청에 따라 6장 ▸ 2(센서 관련 의사결정)에 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 도입 및 허용 비용 선 조기 논의 이슈와 4개 구간 참고 비용 가이드 표·면책 문구를 추가함(기존 대체·상위 센서 검토 항목은 하단에 그대로 보존).")
        segs = []
        if c_62_issue:
            segs.append(("cstart", c_62_issue))
        segs.append(("text", "• [주요 이슈 / 추가 도입 논의] 5% 달성을 위한 상위 다중 구역 ToF(16×16·32×32급 등) 추가 보정 검토: ", {"sz": "19", "color": "1E293B", "bold": True, "edited": True}))
        segs.append(("text", "현행 1D·8×8 Zone ToF만으로 절대거리 오차 5% 이내 달성이 불충분할 경우에 대비하여, 상위 다중 구역 ToF(16×16·32×32급 등) 센서의 추가 보정 검증을 현재 2차 테스트 및 후속 검증 체계에 연계할 필요가 있음. 이를 위해 추가 센서 도입 시 허용 가능한 비용(예산) 선과 조기 구매·배송 일정에 대한 논의가 필요하며, 센서 등급별 참고 가격대는 아래 표와 같음.", {"sz": "19", "color": "334155", "edited": True}))
        if c_62_issue:
            segs.extend([("cend", c_62_issue), ("cref", c_62_issue)])
        set_p_segments(p_62_issue, segs, highlight_edits, base_sz="19", base_color="334155")

        # 신규 4개 구간 센서 참고 비용 가이드 표 + 면책 주석
        c_62_tbl = add_note("[신규 추가] 센서 등급·해상도별 4개 구간 참고 비용 가이드 표(제품명 제외) 및 단순 검색 기반 실구매가 변동 가능 면책 문구.")
        sp_before_tbl = make_spacer_p(id_alloc, before="35", after="0", line="35")
        cost_tbl = make_sensor_cost_table(id_alloc, highlight_edits=highlight_edits, comment_id=c_62_tbl)
        p_disclaimer = make_p(id_alloc, note_pPr)
        set_p_segments(
            p_disclaimer,
            [
                ("text", "※ 위 비용은 단순 웹 검색을 바탕으로 산정한 개략적 참고치이며, 유통 경로·환율·모듈/산업용 하우징 옵션·구매 시점 등에 따라 실제 구매가는 추후 달라질 수 있음.", {"sz": "17", "color": "64748B", "edited": True}),
            ],
            highlight_edits,
            base_sz="17",
            base_color="64748B",
        )

        # B[370]: 기존 대체·상위 센서 검토 보존 (앞부분만 자연스럽게 연결)
        c_62_alt = add_note("[연계 수정] 상단에 16×16·32×32급 추가 도입 논의 항목을 신설함에 따라 기존 '대체·상위 센서 검토' 문단의 도입부만 자연스럽게 연결하고, 밀리미터급 3D 형상 재구성·상용 3D 스캐너 검토 내용은 그대로 보존함.")
        segs = [
            ("text", "• 대체·상위 센서 검토: ", {"sz": "19", "color": "1E293B", "bold": True}),
        ]
        if c_62_alt:
            segs.append(("cstart", c_62_alt))
        segs.append(("text", "상위 다중 구역 ToF 추가 보정 이후에도", {"sz": "19", "color": "334155", "edited": True}))
        if c_62_alt:
            segs.extend([("cend", c_62_alt), ("cref", c_62_alt)])
        segs.append(("text", " 목표 성능에 미달하거나 밀리미터급 정밀 3D 형상 재구성 요구가 확대될 경우, 고해상도 ToF·LiDAR·구조광 및 상용 3D 스캐너의 기술 성능과 도입 비용을 함께 비교 검토할 예정임.", {"sz": "19", "color": "334155"}))
        set_p_segments(blocks[370], segs, highlight_edits, base_sz="19", base_color="334155")

        # B[371]: 결정 필요 사항 — 6장 ▸ 1과 동일한 개조식(①·②) 적용
        c_62_dec = add_note("[수정 반영] 추가 센서 허용 비용 선 및 도입·지원 여부는 센서 구매·배송 기간을 고려해 2차 테스트 진행 중 조기 논의가 필요함을 개조식(①·②)으로 구분해 명시함.")
        segs = [
            ("text", "• 결정 필요 사항: ", {"sz": "19", "color": "1E293B", "bold": True}),
        ]
        if c_62_dec:
            segs.append(("cstart", c_62_dec))
        segs.append(("text", "추가 센서 도입 및 최종 제품 사양 확정을 위해 아래 두 가지 사항을 시기에 맞추어 협의·결정할 필요가 있음.", {"sz": "19", "color": "334155", "edited": True}))
        if c_62_dec:
            segs.extend([("cend", c_62_dec), ("cref", c_62_dec)])
        set_p_segments(blocks[371], segs, highlight_edits, base_sz="19", base_color="334155")

        p_62_dec1 = make_p(id_alloc, subitem_pPr)
        set_p_segments(
            p_62_dec1,
            [
                ("text", "① 추가 센서 조기 도입·비용 협의(2차 테스트 진행 중): ", {"sz": "18", "color": "1E4073", "bold": True, "edited": True}),
                ("text", "상위 다중 구역 ToF(16×16·32×32급 등) 추가 도입 시 허용 가능한 비용(예산) 선 및 장비 도입·지원 가능 여부를 조기 논의(센서 구매·배송 기간 고려).", {"sz": "18", "color": "334155", "edited": True}),
            ],
            highlight_edits,
            base_sz="18",
            base_color="334155",
        )
        p_62_dec2 = make_p(id_alloc, subitem_pPr)
        set_p_segments(
            p_62_dec2,
            [
                ("text", "② 최종 제품 적용 기준 협의(2027년 1월 초): ", {"sz": "18", "color": "1E4073", "bold": True, "edited": True}),
                ("text", "2차 테스트 판정 결과 공유 시점에 최종 제품 적용에 필요한 목표 정확도·작업 거리 범위·용접 현장 환경 조건 및 3D 표면 정밀도 기준을 함께 협의.", {"sz": "18", "color": "334155"}),
            ],
            highlight_edits,
            base_sz="18",
            base_color="334155",
        )

        # =====================================================================
        # Insert new elements in REVERSE order of position so indices stay exact
        # =====================================================================
        def insert_after(ref_elem, new_elems):
            pos = list(body).index(ref_elem)
            for idx_off, ne in enumerate(new_elems, 1):
                body.insert(pos + idx_off, ne)

        insert_after(blocks[371], [p_62_dec1, p_62_dec2])
        insert_after(blocks[369], [p_62_issue, sp_before_tbl, cost_tbl, p_disclaimer])
        insert_after(blocks[285], [p_video_q7])
        insert_after(blocks[241], [p_q5_sub1, p_q5_sub2, p_q5_sub3])
        insert_after(blocks[97], [p_video_q4])

        # Serialize modified document.xml
        new_doc_bytes = serialize_preserving_root(root, doc_open)

        # Serialize updated comments files (only for Version 2)
        updated_comment_files = cb.serialize_all() if cb is not None else {}

        # Update core.xml modified timestamp cleanly
        core_bytes = zin.read("docProps/core.xml").decode("utf-8")
        core_bytes = re.sub(
            r"<dcterms:modified[^>]*>[^<]+</dcterms:modified>",
            f'<dcterms:modified xsi:type="dcterms:W3CDTF">{COMMENT_DATE_UTC}</dcterms:modified>',
            core_bytes,
        )
        core_bytes = re.sub(
            r"<cp:lastModifiedBy>[^<]*</cp:lastModifiedBy>",
            "<cp:lastModifiedBy>연구진</cp:lastModifiedBy>",
            core_bytes,
        ).encode("utf-8")

        # Read updated 그림 2 PNG
        with open(FIG2_PNG, "rb") as f:
            new_fig2_bytes = f.read()

        # Write new docx zip
        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                fn = item.filename
                if fn == "word/document.xml":
                    data = new_doc_bytes
                elif fn == "word/media/image2.png":
                    data = new_fig2_bytes
                elif fn == "docProps/core.xml":
                    data = core_bytes
                elif fn in updated_comment_files:
                    data = updated_comment_files[fn]
                else:
                    data = zin.read(fn)
                zout.writestr(item, data)

        print(f"Built: {out_path} ({os.path.getsize(out_path):,} bytes)")
        if cb is not None:
            print(f"  Total comments: {cb.next_cid} (0..5 Sean Kim, 6..11 연구진 답글, 12..{cb.next_cid-1} 연구진 수정 메모)")


if __name__ == "__main__":
    build_version(OUT_V1, highlight_edits=False, add_researcher_comments=False)
    build_version(OUT_V2, highlight_edits=True, add_researcher_comments=True)
