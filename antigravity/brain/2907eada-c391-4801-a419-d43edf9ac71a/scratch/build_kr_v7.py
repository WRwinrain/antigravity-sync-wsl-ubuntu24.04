"""
Build TSN_GCL_D3QN_Sensors_Draft_kr_v7.docx from TSN_GCL_D3QN_Sensors_Draft_kr_v5.docx.
1:1 synchronized with TSN_GCL_D3QN_Sensors_Draft_en_v7.docx (resolves all Major 1-7 & Minor 1-8 items
from v6_MDPI_Sensors_Review.md under Strategy A + Option A, with improved v7 Fig 1 & Fig 5).
"""
from __future__ import annotations

import json
from pathlib import Path
import zipfile

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path("/home/winrain/projects/mynetsim")
SRC_DOCX = ROOT / "paper_old/TSN_GCL_D3QN_Sensors_Draft_kr_v5.docx"
OUT_DOCX = ROOT / "TSN_GCL_D3QN_Sensors_Draft_kr_v7.docx"
FIG_DIR = ROOT / "paper_figures/out_v7"
V6_JSON = ROOT / "result_scenarios/20261228_v6_validation/v6_validation_report.json"
V7_JSON = ROOT / "result_scenarios/20261228_v7_validation/v7_validation_report.json"

FONT_NAME = "Calibri"


def clear_para(p) -> None:
    p_el = p._p
    for child in list(p_el):
        if child.tag != qn("w:pPr"):
            p_el.remove(child)


def set_para_text(p, parts, font_pt: float | None = None, bold_all: bool = False, italic_all: bool = False) -> None:
    clear_para(p)
    if isinstance(parts, str):
        parts = [parts]
    for item in parts:
        if isinstance(item, str):
            r = p.add_run(item)
            if bold_all:
                r.bold = True
            if italic_all:
                r.italic = True
        else:
            flag, txt = item
            r = p.add_run(txt)
            if "b" in flag or bold_all:
                r.bold = True
            if "i" in flag or italic_all:
                r.italic = True
            if flag == "sub":
                r.font.subscript = True
            elif flag == "sup":
                r.font.superscript = True
        r.font.name = FONT_NAME
        if font_pt is not None:
            r.font.size = Pt(font_pt)


def insert_para_after(anchor_el, doc: Document, style_name: str, parts, font_pt: float = 9.0, bold_all: bool = False, italic_all: bool = False):
    new_p_el = OxmlElement("w:p")
    anchor_el.addnext(new_p_el)
    from docx.text.paragraph import Paragraph
    p = Paragraph(new_p_el, doc._body)
    p.style = style_name
    set_para_text(p, parts, font_pt=font_pt, bold_all=bold_all, italic_all=italic_all)
    return p


def _set_cell_margins(cell, top=40, bottom=40, left=55, right=55):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def _set_cell_borders(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for side, spec in [("top", top), ("bottom", bottom), ("left", ("none", "0", "auto")), ("right", ("none", "0", "auto"))]:
        if spec is not None:
            val, sz, color = spec
            b = OxmlElement(f"w:{side}")
            b.set(qn("w:val"), val)
            b.set(qn("w:sz"), sz)
            b.set(qn("w:space"), "0")
            b.set(qn("w:color"), color)
            tcBorders.append(b)
    tcPr.append(tcBorders)


def _format_cell_text(cell, text: str, font_pt: float = 7.0, bold: bool = False, align=WD_ALIGN_PARAGRAPH.LEFT):
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.06
    clear_para(p)
    r = p.add_run(text)
    r.font.name = FONT_NAME
    r.font.size = Pt(font_pt)
    r.bold = bold


def build_mdpi_table_after(
    anchor_el,
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_in: list[float] | None = None,
    font_pt: float = 7.0,
    bold_rows: set[int] | None = None,
    subhdr_rows: set[int] | None = None,
    center_cols: set[int] | None = None,
):
    bold_rows = bold_rows or set()
    subhdr_rows = subhdr_rows or set()
    center_cols = center_cols or set()

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    anchor_el.addnext(tbl._tbl)

    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="10282" w:type="dxa"/>'))
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="autofit"/>'))
    tblBorders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="1F2937"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="1F2937"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D1D5DB"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(tblBorders)

    hdr_tr = tbl.rows[0]._tr
    trPr = hdr_tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for ci, h_txt in enumerate(headers):
        cell = tbl.rows[0].cells[ci]
        if col_widths_in:
            cell.width = Inches(col_widths_in[ci])
        _set_cell_margins(cell, top=32, bottom=32, left=46, right=46)
        _set_cell_shading(cell, "EBF1F6")
        _set_cell_borders(cell, top=("single", "12", "1F2937"), bottom=("single", "8", "1F2937"))
        align = WD_ALIGN_PARAGRAPH.CENTER if ci in center_cols else WD_ALIGN_PARAGRAPH.LEFT
        _format_cell_text(cell, h_txt, font_pt=font_pt, bold=True, align=align)

    for ri, row_vals in enumerate(rows):
        is_bold = ri in bold_rows
        is_sub = ri in subhdr_rows
        is_last = ri == len(rows) - 1
        row_tr = tbl.rows[ri + 1]._tr
        row_tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        if is_sub:
            merged = tbl.rows[ri + 1].cells[0]
            for ci in range(1, len(headers)):
                merged = merged.merge(tbl.rows[ri + 1].cells[ci])
            _set_cell_margins(merged, top=26, bottom=26, left=46, right=46)
            _set_cell_shading(merged, "F3F4F6")
            if is_last:
                _set_cell_borders(merged, bottom=("single", "12", "1F2937"))
            _format_cell_text(merged, row_vals[0], font_pt=font_pt, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)
            merged.paragraphs[0].paragraph_format.keep_with_next = True
            continue
        for ci, val in enumerate(row_vals):
            cell = tbl.rows[ri + 1].cells[ci]
            if col_widths_in:
                cell.width = Inches(col_widths_in[ci])
            _set_cell_margins(cell, top=18, bottom=18, left=42, right=42)
            if is_bold:
                _set_cell_shading(cell, "FDF2F2")
            if is_last:
                _set_cell_borders(cell, bottom=("single", "12", "1F2937"))
            align = WD_ALIGN_PARAGRAPH.CENTER if ci in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            _format_cell_text(cell, val, font_pt=font_pt, bold=is_bold, align=align)
    return tbl


def replace_existing_table(
    tbl,
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_in: list[float] | None = None,
    font_pt: float = 7.0,
    bold_rows: set[int] | None = None,
    subhdr_rows: set[int] | None = None,
    center_cols: set[int] | None = None,
):
    prev = tbl._tbl.getprevious()
    parent = tbl._tbl.getparent()
    parent.remove(tbl._tbl)
    return build_mdpi_table_after(
        prev,
        doc,
        headers,
        rows,
        col_widths_in=col_widths_in,
        font_pt=font_pt,
        bold_rows=bold_rows,
        subhdr_rows=subhdr_rows,
        center_cols=center_cols,
    )


def replace_omml_text(tbl, old: str, new: str) -> int:
    count = 0
    for el in tbl._tbl.iter():
        if el.tag == "{http://schemas.openxmlformats.org/officeDocument/2006/math}t" and el.text and old in el.text:
            el.text = el.text.replace(old, new)
            count += 1
    return count


def fix_equation_tables(doc: Document, total_w: int = 10282, num_w: int = 700) -> int:
    """Fix <w:tblGrid>, <w:tcW>, OMML base font size, and empty nary supHide on all equation tables."""
    formula_w = total_w - num_w
    fixed = 0
    M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
    M_NS = f"{{{M}}}oMath"
    for tbl in doc.tables:
        t_el = tbl._tbl
        om = t_el.find(".//" + M_NS)
        if om is None:
            continue
        for nary in t_el.findall(f".//{{{M}}}nary"):
            sup = nary.find(f"{{{M}}}sup")
            if sup is not None and not "".join(sup.itertext()).strip():
                naryPr = nary.find(f"{{{M}}}naryPr")
                if naryPr is not None and naryPr.find(f"{{{M}}}supHide") is None:
                    sh = OxmlElement("m:supHide")
                    sh.set(f"{{{M}}}val", "1")
                    naryPr.append(sh)
        # Uniform 9pt (sz=18) OMML font size fits cleanly across KR 9582 dxa formula column in MS Word
        sz_val = "18"
        for rpr in om.findall(".//" + qn("w:rPr")):
            for tag in ("w:sz", "w:szCs"):
                el = rpr.find(qn(tag))
                if el is None:
                    el = OxmlElement(tag)
                    rpr.append(el)
                el.set(qn("w:val"), sz_val)
        for tr in t_el.findall(qn("w:tr")):
            tcs = tr.findall(qn("w:tc"))
            if len(tcs) >= 1:
                for p_el in tcs[0].findall(qn("w:p")):
                    pPr = p_el.find(qn("w:pPr"))
                    if pPr is None:
                        pPr = OxmlElement("w:pPr")
                        p_el.insert(0, pPr)
                    rPr = pPr.find(qn("w:rPr"))
                    if rPr is None:
                        rPr = OxmlElement("w:rPr")
                        pPr.append(rPr)
                    for tag in ("w:sz", "w:szCs"):
                        el = rPr.find(qn(tag))
                        if el is None:
                            el = OxmlElement(tag)
                            rPr.append(el)
                        el.set(qn("w:val"), sz_val)

        tblPr = t_el.tblPr
        for tag in ("w:tblW", "w:tblLayout"):
            for old in list(tblPr.findall(qn(tag))):
                tblPr.remove(old)
        tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_w}" w:type="dxa"/>'))
        tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
        tblGrid = t_el.find(qn("w:tblGrid"))
        if tblGrid is not None:
            cols = tblGrid.findall(qn("w:gridCol"))
            if len(cols) == 2:
                cols[0].set(qn("w:w"), str(formula_w))
                cols[1].set(qn("w:w"), str(num_w))
        for tr in t_el.findall(qn("w:tr")):
            tcs = tr.findall(qn("w:tc"))
            if len(tcs) == 2:
                for tc, w in zip(tcs, (formula_w, num_w)):
                    tcPr = tc.find(qn("w:tcPr"))
                    if tcPr is None:
                        tcPr = OxmlElement("w:tcPr")
                        tc.insert(0, tcPr)
                    for old in list(tcPr.findall(qn("w:tcW"))):
                        tcPr.remove(old)
                    tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{w}" w:type="dxa"/>'))
        fixed += 1
    return fixed


def widen_col0_table(tbl, add_dxa: int = 300) -> None:
    t_el = tbl._tbl
    tblGrid = t_el.find(qn("w:tblGrid"))
    if tblGrid is None:
        return
    cols = tblGrid.findall(qn("w:gridCol"))
    if len(cols) < 4:
        return
    widths = [int(c.get(qn("w:w"))) for c in cols]
    donor_idxs = list(range(2, len(widths)))
    sub_each = add_dxa // len(donor_idxs)
    widths[0] += sub_each * len(donor_idxs)
    for di in donor_idxs:
        widths[di] = max(380, widths[di] - sub_each)
    for c, w in zip(cols, widths):
        c.set(qn("w:w"), str(w))
    for tr in t_el.findall(qn("w:tr")):
        tcs = tr.findall(qn("w:tc"))
        if len(tcs) == len(widths):
            for tc, w in zip(tcs, widths):
                tcPr = tc.find(qn("w:tcPr"))
                if tcPr is not None:
                    for old in list(tcPr.findall(qn("w:tcW"))):
                        old.set(qn("w:w"), str(w))


def main() -> None:
    v6 = json.loads(V6_JSON.read_text(encoding="utf-8"))
    v7 = json.loads(V7_JSON.read_text(encoding="utf-8"))
    doc = Document(str(SRC_DOCX))
    eq_fixed = fix_equation_tables(doc, total_w=10282, num_w=760)
    print(f"KR fixed equation table grids: {eq_fixed}")
    P = list(doc.paragraphs)
    T = list(doc.tables)

    # 0. OMML Equations (10) [T11] and (14) [T15]: IPDV -> ICDV
    c10 = replace_omml_text(T[11], "IPDV", "ICDV")
    c14 = replace_omml_text(T[15], "IPDV", "ICDV")
    print(f"KR OMML IPDV->ICDV replacements: Eq(10)={c10}, Eq(14)={c14}")

    # 1. Abstract & Keywords (P5, P6, P7)
    set_para_text(
        P[5],
        [
            ("b", "[국문 요약] "),
            "산업용 사물인터넷(IIoT) 네트워크에서는 경성 실시간 제어(Type 1), 버스트 비전 AI(Type 2), 상태감시 센서(Type 3)가 공유 유선 결정론적 링크를 사용한다. 로컬 단독 처리는 비전 지연을 폭증시키고, Best-Effort MEC는 제어 루프를 붕괴시키며, 근시안적 CNC-Only는 MEC 외부효과와 사이클 간 이월 큐를 간과한다. 본 논문은 상위 오프로딩 학습과 하위 결정론적 TSN-MEC 제어를 분리한 계층적 협력 공동 설계 프레임워크 GCL-D3QN을 제안한다: 간결한 13차원 정책 입력(9차원 MDP 상태 + 3차원 클래스 문맥 + 노드 인덱스) 기반 Dueling Double DQN은 노드별 5단계 오프로딩 비율 um만 학습(노드당 70→5, 14배 축소; 분해 공동 공간 70^M → 5^M)하고, 하위 결정론적 CNC가 Type 1 안전 쉴드, IEEE 802.1Qbv 송출 슬롯 매핑, 병렬 슬랙 DVFS 및 결정론적 IEEE 802.3az EEE를 수행한다. 단일 홉 시뮬레이션에서 M별 독립 학습된 5종 시나리오(M = 15–30) × 10개 독립 시드로 7종 온라인 비교군 및 소규모 제약 단일 사이클 MINLP Oracle(M = 10)과 대조한 결과, Proposition 1의 유계 운용 영역 내 전 정상 프리셋 Type 1 마감 미스 0.00%, CNC-Only 대비 49/50 시드–시나리오 쌍 승리 및 비전 미스 22.2–44.0% 감축(pW ≤ 0.0039), CNC-2Pass 대비 비전 미스 47/50 쌍 승리(보상 42/50 쌍 승리, 2/5 프리셋 pW 유의·strict_deadline 동률), 워크스테이션 CPU 1.62–2.24 ms 추론(M = 10 제약 단일 사이클 MINLP 대비 240배 고속)을 달성하였다. 결정론적 EEE는 no-EEE 대비 모델링된 센서 NIC 유휴 에너지를 81.9–90.7%(정밀 5GBASE-T LPI 79.2–85.8%) 절감하며, 오프로딩 절제로 인한 전체 센서 에너지는 CNC-Only 대비 +2.2–20.5% 증가(Local-Only 대비 −77.6%)하는 트레이드오프를 수반한다. 10-시드 프레임 MTU·가드밴드, 인과적 DVFS, WC-MEC, 물리적 Lindley 단말 큐, 병합 오버헤드 및 2×2 역할 분리 검증으로 단일 홉 적용 범위 내 강건성을 입증하였다.",
        ],
        font_pt=9.0,
    )
    set_para_text(
        P[6],
        [
            ("b", "[English Abstract] "),
            "Industrial Internet of Things (IIoT) networks concurrently carry hard real-time control, bursty vision, and condition-monitoring sensor traffic over shared wired deterministic links. Local execution overwhelms vision sensors, best-effort mobile edge computing (MEC) disrupts control loops, and myopic centralized network controllers (CNC-Only) neglect MEC contention externalities and inter-cycle queues. We propose GCL-D3QN, a hierarchical Time-Sensitive Networking (TSN) Gate Control List (GCL)-aware co-design framework that decouples upper-layer offloading learning from deterministic lower-layer TSN-MEC enforcement: a compact 13-dimensional policy network (encoding a 9-dimensional Markov state plus 3-dimensional class context and node index) uses Dueling Double DQN to select only five discrete offloading ratios per node (14× per-node reduction from 70; factored joint space 70^M → 5^M), while a deterministic CNC layer enforces a Type 1 safety shield, IEEE 802.1Qbv egress slot mapping, parallel-slack dynamic voltage and frequency scaling (DVFS), and deterministic IEEE 802.3az Energy-Efficient Ethernet (EEE) dispatch. Evaluated in a single-hop simulation across five per-M independently trained scenarios (M = 15–30) over ten seeds against seven online baselines and a small-scale restricted single-cycle MINLP oracle (M = 10), GCL-D3QN achieves 0.00% observed Type 1 deadline misses across all nominal scenarios within the bounded operating envelope characterized in Proposition 1, outperforms CNC-Only on 49/50 seed–scenario pairs with 22.2–44.0% fewer vision misses (exact Wilcoxon pW ≤ 0.0039), beats 2-pass CNC on 47/50 pairs in vision misses (42/50 in reward; statistically significant on 2/5 presets in pW and tied on strict_deadline), and runs in 1.62–2.24 ms on a workstation CPU (240× faster than the M = 10 restricted MINLP oracle). Relative to the no-EEE baseline, deterministic EEE sustains 81.9–90.7% modeled sensor-NIC idle-energy savings (79.2–85.8% under detailed 5GBASE-T LPI transitions), while moderating offloading trades +2.2–20.5% higher total sensor energy versus CNC-Only (−77.6% vs. Local-Only). Ten-seed frame-level MTU/guard-band, causal-DVFS, work-conserving MEC, physical Lindley device-queue, merge-overhead, and 2×2 role-separation checks confirm co-design robustness within the modeled single-hop scope.",
        ],
        font_pt=9.0,
    )
    set_para_text(
        P[7],
        [
            ("b", "Keywords: "),
            "Industrial Internet of Things (IIoT); sensor networks; Time-Sensitive Networking (TSN); IEEE 802.1Qbv; vision sensors; hierarchical cross-layer co-design; Energy-Efficient Ethernet (EEE); mobile edge computing (MEC); Dueling Double DQN (D3QN)",
        ],
        font_pt=9.0,
    )

    # 2. Section 1: Introduction (P10–P15) — compressed cleanly
    set_para_text(
        P[10],
        "기존 단일 계층·오프라인·근시안적 기법은 이러한 결합 제약을 동시에 만족하지 못한다. 2.0 GHz 로컬 단독 실행은 비전 99.8% 미스(35.0 ms)와 0.389 J/cycle 소모를 유발하고, Best-Effort MEC(Decoupled)[10,11]는 FIFO 경합으로 Type 1 위반율 100%를 초래한다. 오프라인 TSN/TSN-MEC 최적화기[12–22]는 10 ms 하이퍼사이클 적응이 불가하며(M = 10 제약 단일 사이클 Oracle도 ~359 ms), 평면 70-행동 DRL(Vanilla D3QN)[23–27]은 TSN 준수율이 71.1–90.4%로 떨어지고 최신 TSN-DRL[28–31]도 유선 DVFS·802.3az EEE·Lindley 큐·유계 안전 쉴드를 통합하지 못한다. 규칙 기반 CNC-Only·CNC-2Pass조차 MEC 이월 큐(Bedge)를 간과해 비전 미스율(20.7–61.5%, CNC-Only)이 급증한다.",
        font_pt=9.0,
    )
    set_para_text(
        P[11],
        "본 논문은 유선 IIoT 센서 네트워크용 계층적 협력 공동 설계 프레임워크 GCL-D3QN을 제안한다. '공동 스케줄링 및 오프로딩'은 단일 DRL이 GCL 슬롯·DVFS·EEE를 직접 학습하는 구조가 아니라, 상위 학습형 오프로딩 계획기(5-행동 D3QN이 um만 선택)와 하위 결정론적 CNC 제어기(Type 1 쉴드·송출 슬롯 매핑·DVFS·EEE)의 역할 분리 및 다중 충실도 물리 검증에 핵심 기여가 있다:",
        font_pt=9.0,
    )
    set_para_text(
        P[12],
        [
            ("b", "•  명시적 모델 경계를 갖춘 통합 9차원 교차 계층 MDP: "),
            "2-상태 마르코프 비전 버스트, 물리적 Lindley MEC 이월 큐(Bedge), 가상 잔류 혼잡·재시도 백로그 상태(Qm), 병렬 슬랙 DVFS, 센서 측 5GBASE-T EEE LPI(NIC 유휴 절감과 전체 센서 에너지 구분) 및 RFC 3393 착안 사이클 간 지연 변동(ICDV)[32]을 9차원 MDP 상태로 통합하고 (P1)과 Rep를 연결하였다.",
        ],
        font_pt=9.0,
    )
    set_para_text(
        P[13],
        [
            ("b", "•  계층적 역할 분리 및 유계 영역 안전 쉴드(Proposition 1): "),
            "상위 5-행동 협력 Shielded Double-Q(13차원 정책 입력, 136,966 파라미터, 노드당 14배 축소 70→5, 분해 공간 70^M → 5^M, αcoop = 0.15)와 하위 결정론적 CNC(Proposition 1 유계 무위반 조건 (i)–(iv) 형식 증명, 소프트 패킹 슬롯 매퍼 s*(um), 결정론적 EEE em* = 1, 슬랙 DVFS)를 결합해 O(M log M + M(|Sshared| + dh²)) 복잡도와 워크스테이션 1.62–2.24 ms(P99 2.08–2.83 ms) 추론을 달성하였다.",
        ],
        font_pt=9.0,
    )
    set_para_text(
        P[14],
        [
            ("b", "•  균일 10-시드 통계 검증 및 강화 비교군: "),
            "M별 독립 학습된 5종 프리셋(M = 15–30) × 10개 독립 시드에서 쌍체 t-검정(n = 10, df = 9), Holm 보정 및 정확한 Wilcoxon 검정(pW 최소 0.00195), 2-레짐 10-시드 Ablation(개별 비유의 결과 투명 보고), CNC-2Pass, 10-시드 1,000-ep GCL-PPO[33,34] 및 M = 10 제약 단일 사이클 MINLP Oracle을 대조하였다.",
        ],
        font_pt=9.0,
    )
    set_para_text(
        P[15],
        [
            ("b", "•  ICDV 함정 규명 및 다중 충실도 검증: "),
            "식 (5) 하 10/10 전 시드 GCL-PPO Type 3 고착 원인을 규명하고, 10-시드 재학습 WC-MEC(표 14)와 프레임 MTU·가드밴드, 정밀 5GBASE-T LPI, 인과적 DVFS, 복합 안전성, 물리적 Lindley 단말 큐, 병합 오버헤드 및 2×2 역할 분리 검증(표 15)을 완결하였다.",
        ],
        font_pt=9.0,
    )

    # 3. Section 2: Related Work (P25, T0 -> Table 1, P27)
    set_para_text(
        P[25],
        "제안 범위와 가장 근접한 최신 DRL 연구 3편과 직접 대비하면 차별점이 명확해진다. 첫째, Xu 등[27](D3QN-MPCOS)은 간섭 제한 산업용 무선 네트워크의 다중 우선순위 오프로딩에 평면 D3QN을 적용했으나 유선 IEEE 802.1Qbv TAS 송출 슬롯 패킹, Lindley 이월 큐, 유선 IEEE 802.3az EEE 및 유계 안전 쉴드를 다루지 않는다. 둘째, Huang 등[30]은 TSN-5G 결정론적 연산·네트워킹 스케줄링에 D3QN을 적용했으나 유선 5GBASE-T GCL 서브슬롯 직렬화, 병렬 슬랙 로컬 DVFS, EEE LPI 및 다중 사이클 MEC 이월 큐가 부재하다. 셋째, Yao 등[31](FA-DORS)은 TSN 엣지 환경의 공정성 인지 계층적 MADDPG를 제안했으나 단일 사이클 공정성에 초점을 두어 Lindley 이월 백로그, 유선 DVFS/EEE 공동 설계 및 유계 무위반 CNC 쉴드를 통합하지 않는다. 한편 형식적 쉴드 강화학습[53]을 토대로 무선 O-RAN에서 Riel 등[54]은 DRL 계획과 제약 재귀최소제곱(RLS) 안전망(H-RLS) 분리로 URLLC SLA 무위반·절전을 입증하였다. 이를 유선 결정론적 IIoT로 확장한 표 1은 제안 GCL-D3QN의 차별성을 요약한다.",
        font_pt=9.0,
    )
    replace_existing_table(
        T[0],
        doc,
        headers=[
            "선행 연구 / 범주",
            "유선 802.1Qbv GCL",
            "부분 오프로딩·MEC 큐",
            "안전 쉴드·슬롯 매퍼",
            "병렬 DVFS & 802.3az EEE",
            "온라인 실행 (≤10 ms)",
        ],
        rows=[
            ["오프라인 TSN ILP/SMT & GA [15,16,18,36]", "○ (정적/GA)", "×", "○ / △ (오프라인)", "×", "× (수백 ms~수 분)"],
            ["모델·게임·메타휴리스틱 TSN-MEC [19–22,39]", "○ (GCL/No-Wait)", "△ (이진/주기적)", "△ (정적/분해)", "×", "× / △ (오프라인·반복)"],
            ["네트워크 전용 TSN/TAS DRL [28,29,51,52]", "○ (동적/MH-DQN)", "×", "△ (액션 마스크)", "×", "○ (온라인)"],
            ["TSN-5G / TSN-MEC DRL [30,31]", "△ (TSN-5G/큐 매핑)", "○ (Lindley 미포함)", "△ (계층/공정성)", "×", "○ (온라인)"],
            ["산업 무선·인더스트리 5.0 오프로딩 [4,25,27]", "× (무선/IEC)", "○ (단일 스텝)", "× (평면/그래프)", "△ (RF/가중 에너지)", "○ (<1 ms)"],
            ["MEC 부분 오프로딩 & DVFS [26,42–44]", "× (무선/BE)", "○ (부분/멀티태스크)", "×", "△ (DVFS만)", "○ / △"],
            ["계층·안전망·FL DRL [45,49,50,54]", "× (V2X/FL/O-RAN)", "△ (응용 특화)", "△ ([54] RLS 안전망)", "△ (RF/RU 전력)", "○"],
            ["셰이핑·예측 IEEE 802.3az EEE [7,8]", "× (실시간 이더넷)", "×", "×", "△ (EEE만)", "○"],
            ["GCL-D3QN (제안 기법, 13-dim / 5-행동)", "○ (송출 포트 GCL)", "○ (Lindley 이월 큐)", "○ (Prop. 1 + CNC)", "○ (DVFS + Det. EEE)", "○ (1.62–2.24 ms)"],
        ],
        col_widths_in=[1.85, 0.95, 1.00, 1.00, 0.95, 0.95],
        font_pt=6.7,
        bold_rows={8},
        center_cols={1, 2, 3, 4, 5},
    )
    set_para_text(
        P[27],
        "*열별 판정 기준: ○ = 유선 TSN-MEC 관점에서 명시적 정식화·검증; △ = 부분 지원, 무선/5G 결합, 단일 스텝 또는 하위 기능 일부(DVFS·EEE 단독)만 포함; × = 인용 원문에서 명시적으로 다루지 않음(비호환을 의미하지 않음). 통제 비교군 및 제약 MINLP Oracle은 5.1절(표 7)에 정리.",
        font_pt=8.0,
    )

    # 4. Section 3: System Model (P30–P46)
    set_para_text(
        P[30],
        "그림 1의 단일 홉 스타 집계형 유선 결정론적 IIoT 네트워크는 M대 이종 산업 센서 단말(iED, 로컬 SoC flocal = 2.0 GHz), IEEE 802.1Qbv TSN 스위치[12], IEEE 802.1Qcc CNC 및 로컬 산업용 MEC 서버(Fedge ∈ [38, 90] GHz)로 구성된다. 링크 경합과 게이트 적용 위치를 명확히 하기 위해 물리 토폴로지는 두 구간으로 분리된다: (i) 각 센서 NIC와 TSN 스위치 개별 수신 포트를 점대점으로 연결하는 M개 전용 IEEE 802.3bz 5GBASE-T 액세스 링크[6](양단 EEE 지원, 센서 간 링크 경합 없음), (ii) TSN 스위치에서 MEC 서버로 향하는 단일 공유 5GBASE-T 송출 포트(B = 5.0 Gbps, SI 십진 1 KB = 1,000 B = 8,000 bits 기준 Rlink = 625,000 B/ms = 625 KB/ms, Dprop = 0.05 ms)로, IEEE 802.1Qbv TAS/GCL이 우선순위 큐(Type 1: PCP 7, Type 2: PCP 3–5, Type 3: PCP 0–1)별로 적용된다. 10.0 ms 하이퍼사이클(Tcycle)은 1.0 ms 서브슬롯 10개(Slot 0–1: Type 1 전용 Protected Window, Slot 2–8: Type 2/3 동적 공유 창, Slot 9: 차기 사이클 Slot 0 침범을 차단하는 하이퍼사이클 간 가드/유지 창)로 분할된다.",
        font_pt=9.0,
    )
    set_para_text(
        P[31],
        "Type 1의 2.0 ms 경성 마감과 인과성을 유지하기 위해 CNC는 사이클 t − 1 말미에 차기 사이클 t 예약 메타데이터(<64 B/노드, 5 Gbps의 <0.01%)로 스위치 송출 GCL과 단말 제어 명령(um*, em*, feff,m)을 선행 합성하고 t = 0 이전에 배포한다(그림 1(b)). Type 2/3 작업은 단일 10 ms 하이퍼사이클을 초과해 완료될 수 있으므로(비전 마감 10–20 ms), 사이클 t의 Bedge(t)·Qm(t)·직전 지연 τtot,m(t − 1) 상태 갱신은 물리적 완료 대기가 아닌 사이클 t − 1 배정 기반 CNC 결정론적 해석 상태 추정치를 사용한다. 단독 4-스레드 워크스테이션 추론 시간 Δinfer는 1.62–2.24 ms(P99 2.08–2.83 ms, 10 ms 대비 70% 이상 P99 여유)이며, 이상적 선행 예측·시각 동기·잡음 환경 인과적 DVFS·준정적 GCL 동결은 5.6절에서 완화 검증한다.",
        font_pt=9.0,
    )
    set_para_text(
        P[33],
        "그림 1. (a) M개 전용 EEE 지원 5GBASE-T 액세스 링크와 공유 스위치–MEC 송출 포트(실선: 데이터 평면, 파선: 제어·상태, 점선: MEC 이월 피드백)를 분리한 토폴로지 및 계층적 GCL-D3QN 공동 설계(상위 5-행동 D3QN은 13차원 정책 입력으로 um만 선택, 하위 결정론적 CNC가 쉴드·슬롯 매퍼·EEE·DVFS 수행), (b) 선행 추론 파이프라인(Δinfer = 1.62–2.24 ms ≪ 10 ms) 및 10 ms 송출 GCL 하이퍼사이클.",
        font_pt=8.2,
    )
    set_para_text(
        P[35],
        "표준 시간 엄격성[55,56]과 대표적 가정 시뮬레이션 파라미터를 명확히 구분하여(표 2) M대 센서를 ℳ1, ℳ2, ℳ3로 분할한다(Wm = Tm · Cm Mcycles). (1) Type 1(m ∈ ℳ1, w1 = 2.0 ms 표준 고정[55,56], 가정 16–44 KB, Cm = 0.12 Mcycles/KB)은 개별 축 제어 패킷이 아니라 다축 서보·힘-토크·고속 진단 데이터를 단일 결정론적 전송 단위로 집계하는 셀 단위 PLC 게이트웨이(로컬 0.96–2.64 ms)이다. (2) Type 2(m ∈ ℳ2, 가정 정상 180–480 KB, 2-상태 마르코프 1.25× 버스트 상한 600 KB [penter = 0.20, pstay = 0.65, 정상상태 36.4%, 평균 ~2.86 사이클], 마감 10–20 ms)는 독립 공간 ROI 타일/멀티크롭 단위 결함 검사 CNN을 수행하는 GigE Vision으로, 독립 ROI 타일을 5단계 비율 um ∈ {0, 0.25, 0.50, 0.75, 1.0}로 데이터 병렬 분할함으로써 식 (7)의 로컬–MEC 병렬 실행이 성립한다. 모델링 가정: ROI 분할 비용, 소형 판정 회신(<256 B, 5 Gbps <1 μs) 및 최종 결과 병합 지연은 식 (7) 기본 모델에서 0으로 이상화하였으며, 5.6절(표 15E)에서 비영 분할·병합 오버헤드 τmerge ∈ {0.5, 1.0, 1.5} ms를 직접 검증한다. (3) Type 3(m ∈ ℳ3, 가정 50–200 KB, 마감 50–100 ms)은 진동·음향·온도 상태감시(로컬 평균 3.12 ms)이다.",
        font_pt=9.0,
    )
    set_para_text(P[36], "표 2. IIoT 이종 센서 트래픽 클래스: 표준 시간 요구사항과 대표 가정 시뮬레이션 워크로드·분할 범위 구분", font_pt=8.5, bold_all=True)
    replace_existing_table(
        T[1],
        doc,
        headers=["클래스", "응용 단위 (PCP 큐)", "비율", "Tm (KB)", "Cm (Mc/KB)", "wm (ms)", "vm", "am (ms)", "표준 vs. 가정 범위"],
        rows=[
            ["Type 1 (Hard RT)", "집계형 다축 PLC 게이트웨이 (PCP 7)", "20%", "16–44", "0.12", "2.0 (고정)", "300", "0.0–1.0", "표준: wm [55,56]. 가정: 게이트웨이 페이로드·Cm·am"],
            ["Type 2 (Bounded)", "GigE Vision ROI-타일 병렬 AI (PCP 3–5)", "50%", "180–480 (1.25×, ≤600)", "0.18", "10.0–20.0", "200", "0.0–6.0", "표준/산업: wm. 가정: ROI 타일·Cm·버스트·τmerge=0(표 15E)"],
            ["Type 3 (Soft RT)", "진동·음향·온도 감시 (PCP 0–1)", "30%", "50–200", "0.05", "50.0–100.0", "100", "0.0–8.0", "표준: 연성 wm [55]. 가정: Tm·Cm·am"],
        ],
        col_widths_in=[0.80, 1.10, 0.34, 0.78, 0.46, 0.56, 0.28, 0.48, 1.90],
        font_pt=6.3,
        center_cols={2, 4, 6},
    )

    set_para_text(P[38], "3.3. TSN GCL 지연, 가상 단말 백로그 vs. Lindley MEC 큐, 인과적 DVFS 및 ICDV", font_pt=10.5, bold_all=True)
    set_para_text(
        P[39],
        "데이터 병렬 부분 오프로딩 um ∈ {0, 0.25, 0.50, 0.75, 1.0}과 공유 송출 슬롯 sm ∈ {2, …, 8}(Type 1은 연속 Protected Window Slot 0–1 [0, 2.0] ms 격리·75% 부하 분산) 선택 시 총 네트워크 지연 τnet,m = DGCL,wait,m + τtx,m + Dprop(um = 0이면 0)는 식 (1)을 따른다. 5GBASE-T 송출 포트(Rlink = 625,000 B/ms, SI 1 KB = 1,000 B)에서 600 KB 버스트는 페이로드 기준 0.9600 ms, 1,500 B L2 400프레임 0.9869 ms(가드밴드 포함 0.9894 ms < 1 ms), 9,000 B 점보 67프레임 0.9684 ms, 1,500 B UDP/IPv4 410프레임 1.0112 ms(+11.2 μs)이므로 식 (1)의 1.5·Om은 802.1Qbu 프레임 선점 없는 해석적 근사이며 표 15A에서 와이어 단위 검증을 수행한다. 핵심적으로 본 모델은 두 가지 사이클 간 큐 변수를 명확히 구분한다: (a) 식 (3)의 Bedge(t)는 물리적 도착–서비스 차감형 Lindley MEC 연산 큐(Mcycles)인 반면, (b) 식 (2)의 Qm(t)는 물리적 FIFO 패킷 큐가 아니라 단말의 마감 위반·재시도 압력을 추적하는 지수감쇠 가상 잔류 혼잡 백로그 프록시(KB 등가, 버퍼 드롭 상한 5,000 KB; 미스 시 20% 유입·0.50 유지, 준수 시 0.20 감쇠)이다. 특히 Qm(t)는 양 분기에 모두 작용한다: um > 0이면 10% 페이싱 전송(0.10 Qm / Rlink)이 식 (1) 전송 지연에, um = 0(또는 um < 0.25)이면 무시되지 않고 식 (7) 로컬 재처리 스톨 τstall,m = 0.04 Qm / flocal(0.04 Mcycles/KB 직렬화 오버헤드)에 반영된다. 5.6절(표 15E)에서 식 (2)를 교과서적 도착–서비스 물리적 Lindley 단말 큐 Qm(t + 1) = clip(Qm(t) + Tm − (wm/τtot,m)Tm, 0, 5000), 비영 초기 백로그 Qm(0) ∈ {100, 300} KB 및 고지속 계수와 직접 대조한다. 결정론적 1-사이클 실행 순서(재현성 명세): (1) 사이클 초 9차원 상태 St 관측(Bedge(t), Qm(t), 직전 τtot,m(t − 1)) → (2) D3QN+CNC 배정(um*, sm*, em*) → (3) TSN 송출 GCL 시뮬레이션(식 1) → (4) MEC 용량 분배(식 4–5) → (5) 병렬 슬랙 DVFS(식 6) → (6) τtot,m·EEE 에너지·ICDV·마감 미스 판정 및 보상 산출(식 7–15) → (7) Qm(t + 1)(식 2)·Bedge(t + 1)(식 3) 갱신 → (8) 차기 2-상태 마르코프 버스트 전이.",
        font_pt=9.0,
    )
    set_para_text(
        P[40],
        "MEC 서버 변수는 물리 단위(Wm, Bedge: Mcycles; Fedge, fedge,m: GHz = Mcycles/ms; 지연: ms)와 갱신 순서((i) 사이클 초 Bedge(t) 관측 → (ii) 사이클 t 오프로딩 서비스 → (iii) 식 (3) Lindley 갱신, ηedge = 0.92, 상한 1.5·Fedge·Tcycle)를 따른다. 우선순위 가중치 ρm ∈ {48.0, 2.5, 1.0}(Type 1/2/3)은 Type 1 < 2.0 ms 분리를 위한 RT/CFS 가중 비율을 근사한다. 기본 모델(식 (4)–(5))에서는 활성 오프로딩 노드가 ωm = um Wm ρm 비례로 Fedge를 분할하고 Type 1은 선점 스레드로 이월 큐 대기 0(𝕀(m ∉ ℳ1) = 0)을 적용하며, Type 1의 평균 0.5–1.5%(최악 3.17%) 연산 점유는 식 (3)의 8% 여유(1 − ηedge)에 흡수된다. 식 (5)는 비작업보존(non-work-conserving) 작업량 상쇄 모델이므로, 표 3(Part B)에서 작업보존형 비상쇄 대안 모델(WC-MEC: Type 1이 Fedge 전체를 선점해 t1,pre = W_T1/Fedge를 먼저 소비하고 잔여 용량을 순수 ρm GPS로 활성 Type 2/3에 분배하며 식 (3)에서 W_T1을 명시 차감)과 대조하고 5.6절(표 14)에서 10-시드 재학습 검증을 수행한다.",
        font_pt=9.0,
    )
    set_para_text(
        P[41],
        "식 (5)의 um Wm 소거는 비전 혼잡 외부효과와 Type 3 오프로딩 지연(~24–41 ms vs. 로컬 3.12 ms)을 유발한다. 병렬 실행 하에서 τloc,base,m < τoff,m이면 DVFS가 feff,m을 0.45 flocal까지 낮추며(식 (6): 0.2 ms 하한, 0.96 wm 상한), 로컬 스톨 τstall,m = 𝕀(um < 0.25)·(0.04 Qm/flocal) 및 PHY 웨이크업 0.02 ms가 식 (7)에 반영된다. 정상 조건(δ = 0, σsync = 0)에서는 CNC가 t = 0 이전에 feff,m을 100% 인과 산출하나, 잡음·드리프트 환경에서는 표 15C에서 배포 가능 인과적 DVFS와 대조한다. IETF RFC 3393[32]의 패킷 쌍 단방향 네트워크 지연 차분과 구분하기 위해, 본 논문 고유 사이클 단위 지표인 사이클 간 지연 변동 ICDVm(t) = |τtot,m(t) − τtot,m(t − 1)| (t ≥ 2, RFC 3393 착안)을 정의하고 클래스별 풀링 표본(시드당 1,200 사이클) 기준 P99 및 PDV(P99 − P50)와 구분 보고한다.",
        font_pt=9.0,
    )
    set_para_text(
        P[43],
        "총 센서 에너지 Etot,m = Elocal,m + Etx,m + Ewait,m은 센서 SoC DVFS 연산·스톨(식 (8), κ = 0.125 W/GHz³, Plocal = 1.0 W), 센서 NIC 송신(Ptx = 1.5 W), 센서 측 5GBASE-T 액세스 링크 NIC/PHY 유휴/LPI 에너지(식 (9), Psleep = 0.05 W, Pidle = 0.60 W, Pqueue = 1.10 W)의 합이며[6–8], 스위치 PHY와 MEC 서버 에너지(Eedge, 별도 로깅)는 제외된다(표 3 Part A). IEEE 802.3-2022 Clause 78/126 5GBASE-T LPI[6](Ts ≈ 5.76 μs, Tw = 20 μs, 리프레시 ~3.13%, Tmin,LPI ≈ 25.8 μs) 대비 단일 슬롯 전송의 Tinact,m ≥ 9,000 μs는 340배 이상이다. 핵심적으로 모델링된 NIC 유휴 에너지 절감률 (1 − Σm Ewait,m / Σm Ewait,m(0))×100%는 no-EEE NIC 유휴 분모 기준이며 전체 센서·네트워크 에너지 절감과 구분된다. 예컨대 default(M = 15, seed 42)에서 Local-Only는 0.3895 J(Elocal 0.2995, Ewait 0.0900 J, EEE 0%), CNC-Only는 0.0725 J(Elocal 0.0570, Etx 0.0056, Ewait 0.0098 J vs. 분모 0.0897 J → NIC 유휴 89.1% 절감), GCL-D3QN은 0.0870 J(Elocal 0.0720 [82.8%], Etx 0.0051, Ewait 0.0099 J → 89.1% 절감)으로, MEC 혼잡 완화를 위한 로컬 분담 확대 때문에 전체 센서 에너지는 CNC-Only 대비 +20.5% 높다(반면 별도 기록된 MEC 에너지는 3.625 → 3.405 J/cycle로 감소; 정밀 LPI는 표 15B).",
        font_pt=9.0,
    )

    p_t3_cap = insert_para_after(
        T[10]._tbl,
        doc,
        "Normal",
        "표 3. (Part A) 센서 노드 에너지 측정 경계 및 IEEE 802.3az 5GBASE-T EEE 적용 범위; (Part B) 기본 MEC 공유 모델(식 (3)–(5))과 10-시드 작업보존형 비상쇄 MEC(WC-MEC, 표 14) 가정 비교",
        font_pt=8.4,
        bold_all=True,
    )
    build_mdpi_table_after(
        p_t3_cap._p,
        doc,
        headers=["항목 / 모델링 관점", "기본 모델 명세 (Primary)", "경계 / 대안 모델 명세 (WC-MEC)"],
        rows=[
            ["Part A: 센서 노드 에너지 측정 경계 및 IEEE 802.3az 5GBASE-T EEE 적용 범위", "", ""],
            ["센서 SoC 연산·지연 (Elocal,m)", "Etot,m 포함: κ feff,m³ τloc,eff,m + Plocal τstall,m", "CMOS DVFS [0.9, 2.0] GHz; 센서 단말 측 한정"],
            ["센서 NIC 송신 (Etx,m)", "Etot,m 포함: Ptx · τtx,m (1.5 W, 액세스 링크)", "센서 측 5GBASE-T NIC 송신 전력"],
            ["센서 NIC 유휴/LPI (Ewait,m)", "Etot,m 및 EEE% 분모 Ewait,m(0) 포함", "센서 측 액세스 링크 PHY(5GBASE-T; 정밀 LPI 표 15B 검증)"],
            ["스위치 PHY 및 MEC 서버 전력", "Etot,m 제외 (MEC Eedge는 별도 로깅)", "공유 스위치–MEC 송출 포트는 EEE 슬립 대상 제외"],
            ["Part B: 기본 MEC 공유(식 3–5) vs. 작업보존형 비상쇄 MEC (WC-MEC)", "", ""],
            ["Type 1 CPU 용량 회계", "식 (4) ρ1 = 48.0 공유; 0.5–3.17% 부하는 식 (3) 1−ηedge = 8% 흡수", "Fedge 전체 선점(t1,pre = W_T1/Fedge); 식 (3)에서 W_T1 명시 차감"],
            ["Type 2/3 분배·작업보존성", "ωm = um Wm ρm: 비작업보존, um Wm 소거, 혼잡 외부효과 유발", "잔여 F_rem을 활성 Type 2/3에 순수 ρm GPS 분배: 작업보존·비상쇄"],
            ["근사 대상 실제 MEC 스케줄러", "가중 쿼터 기반 가상화 / 우선순위 스케일링 컨테이너 공유", "선점형 RT 스레드 + 작업보존형 Linux CFS/GPS 풀 (표 14 10-시드 검증)"],
        ],
        col_widths_in=[1.80, 2.45, 2.45],
        font_pt=6.6,
        subhdr_rows={0, 5},
    )

    set_para_text(
        P[45],
        "문제 (P1)은 할인 종단간 지연, 센서 에너지 Etot,m, ICDV, 마감 페널티 Φmiss,m을 최소화하고 TSN 준수 Ψtsn,m, 마감 연동 NIC LPI 셰이핑 Ψeee,m, 슬롯 여유 Ψidle,m을 극대화한다(식 (10)–(13); α = 140 ms/J, vm ∈ {300, 200, 100}, ccomp = 6, cviol = 25, weee = 18, β = 8). Etot,m은 로컬 SoC 연산(전체의 ~83%) 중심의 절대 에너지(J) 억제 항이며, Ψeee,m은 무충돌 LPI 슬롯 진입을 유도하는 [0, 1] 정규화 셰이핑 보너스이다(Ewait,m이 두 항에 상이한 스케일로 관여함: αEwait ~1.4 ms-eq vs. Ψeee 최대 16 ms-eq).",
        font_pt=9.0,
    )
    set_para_text(
        P[46],
        "제약 조건 (C1) Proposition 1 유계 영역 내 Pr[τtot,m > wm | m ∈ ℳ1] = 0, (C2) um ∈ {0, 0.25, 0.50, 0.75, 1.0}, (C3) sm ∈ {2, …, 8}(Type 1: {0, 1}), (C4) em ∈ {0, 1}, (C5) Σm fedge,m ≤ Fedge 하에서 (P1)은 분해 공동 행동 공간 70^M(|Am| = 70/노드)의 NP-hard 확률적 MINLP이다.",
        font_pt=9.0,
    )

    # 5. Section 4: Proposed Method (P48–P55, T19)
    set_para_text(P[48], "4.1. 9차원 MDP 상태, 제어 역할 분리 및 P1–보상 변환 관계", font_pt=10.5, bold_all=True)
    set_para_text(
        P[49],
        "노드별 9차원 물리/MDP 상태 벡터 st,m = [Tm, Cm, wm, vm, Qm, τrem,m, τtot,m(t − 1), Dedge,q(t), bburst(t)](St ∈ ℝ^{M×9}, 정규화 [800, 0.25, 100, 300, 1000, 10, 30, 10, 1]; 표 4 Part A)에 3차원 클래스 문맥과 1차원 위치 인덱스를 결합해 13차원 정책 입력 xt,m을 구성한다(4.2절). 제어 역할 분리(표 4 Part B): GCL-D3QN은 GCL 슬롯·DVFS·EEE를 DRL로 학습하지 않고, (1) 상위 D3QN은 노드별 5단계 오프로딩 비율 um만 학습(노드당 70→5, 14배 축소; 분해 공간 70^M → 5^M)하며, (2) 하위 결정론적 CNC가 Type 1 쉴드·송출 슬롯 매퍼 s*(um)·결정론적 EEE em* = 1·병렬 슬랙 DVFS feff,m을 수행한다. 문제 (P1)과 보상 변환(식 (14)–(15)): γ = 0.98 할인 비용 최소화 (P1)은 부호 반전·0.01 스케일 스텝 보상 rm(t) = −0.01·Jm(t) 최대화와 동치(클래스 상대 가중치 보존)이며, D3QN 학습은 협력 보상 rcoop,m(t)(αcoop = 0.15)에 γ = 0.98을 적용하고 5절 평가는 전 기법 공정 대조용 비할인 40-사이클 평균 Rep = Σ_{t=1}^{40} (1/M) Σ_m rm(t)를 보고한다.",
        font_pt=9.0,
    )

    p_t4_cap = insert_para_after(
        T[16]._tbl,
        doc,
        "Normal",
        "표 4. (Part A) 9차원 MDP 상태 vs. 13차원 정책 입력 벡터 명세; (Part B) 상위 D3QN과 하위 결정론적 CNC 간 제어 변수 소유권",
        font_pt=8.4,
        bold_all=True,
    )
    build_mdpi_table_after(
        p_t4_cap._p,
        doc,
        headers=["상태 특징 / 결정 변수", "주체 / 차원", "단위 및 정규화", "관측 시점·결정 규칙 및 인과성"],
        rows=[
            ["Part A: 9차원 물리/MDP 상태 st,m → 확장 13차원 정책 입력 xt,m = [st,m (9), cctx(t) (3), m/(M−1) (1)]", "", "", ""],
            ["Tm, Cm, wm, vm (작업 명세)", "s[0..3] (4)", "KB/800, Mc/0.25, ms/100, /300", "사이클 t−1 선행 예약 메타데이터 (인과적; 잡음 T̂m 5.6절 검증)"],
            ["Qm(t), τrem,m(t) (가상 Q·GCL)", "s[4..5] (2)", "KB-eq/1000, ms/10", "가상 잔류 혼잡·재시도 프록시(식 2) 및 잔여 게이트 개방 시간"],
            ["τtot,m(t−1), Dedge,q(t), bburst(t)", "s[6..8] (3)", "ms/30, ms/10, {0,1}/1", "CNC 해석 추정 직전 지연, 물리적 Lindley Bedge(t)/Fedge, 버스트 플래그"],
            ["cctx(t) = [T̄T2, w̄T2, 18·T̄T1]", "ctx (3)", "정규화 [0, 1]", "동일 사이클 ℳ2·ℳ1 클래스 인지 부하 요약 (예약 시점 관측)"],
            ["정규화 노드 위치 m/(M−1)", "pos (1)", "무차원 [0, 1]", "정적 위치 인덱스 (M별 학습; cross-M Zero-Shot 표 15E 검증)"],
            ["Part B: 계층적 공동 설계 제어 소유권 (노드당 70→5 [14배 축소]; 분해 공동 공간 70^M → 5^M)", "", "", ""],
            ["오프로딩 비율 um (Type 2/3)", "상위 D3QN", "5단계 {0..1.0}", "D3QN이 유일하게 학습하는 변수 (argmax Q[m, c], λQ = 1.0)"],
            ["Type 1 오프로딩 um (제어)", "하위 CNC", "{0.00, 0.50}", "결정론적 안전 쉴드 (Prop. 1: τloc > θctrl wm 또는 Qm > 1 KB 시 0.50)"],
            ["송출 GCL 슬롯 sm", "하위 CNC", "Slot {0,1}/{2..8}", "결정론적 lexsort + 식 (17) 소프트 패킹 (DRL 미학습); argmin 동률 처리"],
            ["EEE 슬립 플래그 em", "하위 CNC", "em* = 1", "결정론적 LPI 활성화 (Tinact ≫ Tmin,LPI 시 지배; 10-행동과 대조)"],
            ["로컬 CPU 클록 feff,m (DVFS)", "하위 CNC", "[0.9, 2.0] GHz", "식 (6) 병렬 슬랙 산출 (정상 완전 인과; 추정기 표 15C 검증)"],
        ],
        col_widths_in=[1.65, 0.80, 1.15, 3.10],
        font_pt=6.3,
        subhdr_rows={0, 6},
    )

    set_para_text(P[50], "4.2. 13차원 클래스 인지 정책 입력 인코더 및 Shielded Double-Q 타깃", font_pt=10.5, bold_all=True)
    set_para_text(
        P[51],
        "9차원 상태 st,m의 Dedge,q(t)·bburst(t)는 직전 사이클 혼잡만 나타내므로, 3차원 클래스 문맥 cctx(t) = [meank∈ℳ₂(Tk/800), meank∈ℳ₂(wk/20), meank∈ℳ₁(18·Tk/800)]과 위치 m/(M − 1)을 결합한 13차원 정책 입력 xt,m ∈ ℝ13을 공유 인코더(13→256→256, LN+ReLU, 136,966 파라미터)와 Dueling 헤드(256→128→1 또는 5)에 입력한다. 모든 DRL 비교군은 동일 13차원 인코더를 공유하며 5.4절에서 10차원·19차원을 대조하고, 5.6절에서 동결 슬롯 미관측에 따른 K ≥ 50 ms 마르코프 약화를 진단한다.",
        font_pt=9.0,
    )
    set_para_text(
        P[53],
        "On-Policy GCL-PPO 대비 Off-Policy Bellman 최적성은 50 에피소드 내 CNC-Only 돌파 효율과 식 (5) ICDV 국소 최적 면역을 제공한다: Type 3가 로컬(3.12 ms)을 탐색할 때 발생하는 1-스텝 ICDV 급등이 On-Policy Advantage를 음수로 붕괴시키나, 식 (16) max 연산자는 로컬 지속 실행 가치를 직접 부트스트랩한다.",
        font_pt=9.0,
    )
    set_para_text(
        P[55],
        "하위 CNC는 (−vm, wm, am) 순으로 노드를 순회한다. (1) Type 1 안전 쉴드는 (τ̂loc,full,m, wm, Qm)에 따라 τ̂loc,full,m > θctrl·wm(기본 0.85 → 1.70 ms) 또는 Qm > 1.0 KB 시 um* = 0.50, em* = 1을 연속 Protected Window Slot 0–1(arr_slot = clip(⌊am/Tslot⌋, 0, 1) 부하 < 75% 우선, 초과 시 최소 부하; tclose = 2.0 ms)에 배정하고 그 외 um* = 0.00, em* = 1을 선택한다. Proposition 1(완결 조건 (i)–(iv) 및 순수 대수 증명 부록 A; 실험 검증과 엄격 분리)은 다음 하에서 Type 1 마감 미스 0%를 보장한다: (i) θctrl ≤ 1 − δmax 및 Qm(0) = 0, (ii) am ∈ [0, 1.0] ms 및 N1 τtx,1,max < 0.75 Tslot, (iii) 최악 오프로딩 지연 τoff,1,max = τnet,1,max + τedge,1,max ≤ w1 − Tw(5종 프리셋 1.231–1.570 ms < 1.98 ms, WC-MEC 0.261–0.578 ms), (iv) 정상 δmax = 0, Type 1 로컬 DVFS 비활성화(feff,m = flocal), 또는 (1 − δmax)(w1 − Tw) 슬랙 상한 적용. 이 유계 영역 외부에서는 0% 보장이 성립하지 않으며 u = 0.50·최소 부하 보호 슬롯 폴백으로 동작한다. (2) Type 2/3은 순수 Q 모드(λQ = 1.0)에서 um* = 0.25·argmax Q[m, c], em* = 1, 식 (17) 최소비용 슬롯 매핑(NumPy argmin 최선 슬롯 동률 처리, O(M log M + M(|Sshared| + dh²)), Algorithm 1)을 수행한다.",
        font_pt=9.0,
    )
    for ri_a, row in enumerate(T[19].rows):
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell in row.cells:
            for p_a in cell.paragraphs:
                if ri_a == 0:
                    p_a.paragraph_format.keep_with_next = True
                for r in p_a.runs:
                    if "0.00% Drop Guarantee" in r.text:
                        r.text = r.text.replace("0.00% Drop Guarantee", "Prop. 1 유계 운용 영역")
                    if "Hard Safety Shield" in r.text:
                        r.text = r.text.replace("Hard Safety Shield", "Type 1 안전 쉴드")

    # 6. Section 5: Experimental Evaluation
    set_para_text(
        P[59],
        "실험은 Intel Xeon Gold 6230(2.10 GHz, 40 논리 스레드, 62 GiB RAM), NVIDIA RTX 3060(12 GB), Python 3.12.3, PyTorch 2.15.0+cu132(CUDA 13.2), Gymnasium 1.4.0, NumPy 2.5.4 환경에서 수행하였다. 모든 추론 시간(평균·P99·실측 최대 추론 시간; 인증된 임베디드 RTOS WCET가 아닌 비교용 실측치)은 워밍업 후 단독 4-스레드 CPU 미러 패스로 측정하였다. 5종 시나리오(표 5)는 시나리오·M별 독립 학습(확장성 평가이며 cross-M Zero-Shot 전이는 표 15E 별도 검증)하였고, 10개 독립 시드(42, 100, 2024, 7, 123, 2025, 314, 999, 512, 77; 250 ep × 40 사이클)에서 별도 검증 선별 없이 고정 최종 에피소드(ep = 250) 가중치를 시드당 30 비중복 CRN 테스트 에피소드(10000+100i+ep, 시나리오당 12,000 사이클)로 평가하였다. 독립 시드 쌍체 t-검정(n = 10, df = 9, 95% CI), Holm 보정 및 양측 정확한 Wilcoxon 검정 pW(최소 0.00195)를 보고한다(표 6, 부록 B).",
        font_pt=9.0,
    )
    set_para_text(P[60], "표 5. 5종 IIoT 네트워크 평가 시나리오 프리셋 명세 (시나리오별 독립 학습, 10개 독립 시드 × 30 평가 에피소드)", font_pt=8.5, bold_all=True)
    set_para_text(P[62], "표 6. 시스템 물리 파라미터 및 DRL(13-dim 5-행동 GCL-D3QN / GCL-PPO 비교군) 전체 학습 하이퍼파라미터", font_pt=8.5, bold_all=True)
    set_para_text(
        P[64],
        "8종 온라인 정책과 소규모 제약 단일 사이클 MINLP Oracle(5.5절)을 비교하며, 공정성 투명성을 위해 표 7에 전 비교군의 정보 접근성·제어 계층·행동 공간·복잡도를 대조하였다: (1) Local-Only, (2) Decoupled (BE)(비격리 FIFO, u = 0.50/1.00/0.00, 무가중 MEC, DVFS/EEE 끔), (3) Greedy-Slot, (4) Vanilla D3QN(평면 70-행동 13-dim), (5) GCL-PPO(PPO 비교군; 동일 13-dim 인코더·5-행동·CNC 쉴드·매퍼·αcoop = 0.15, CleanRL 분리 Actor/Critic·GAE·KL 제약[33,34]; 5.4절에서 10-시드 1,000-ep 4배 예산 확장 검증), (6) CNC-Only(No RL, λQ = 0.0, 고정 사전치 uinit = 0.35/0.65/0.00), (7) CNC-2Pass(Iter. BR; 2차 최적반응으로 사전치 오차 제거), (8) GCL-D3QN(Proposed, 13-dim, 5-행동, λQ = 1.0).",
        font_pt=9.0,
    )

    p_t7_cap = insert_para_after(
        P[64]._p,
        doc,
        "Normal",
        "표 7. 전체 8종 온라인 비교 정책 및 소규모 제약 단일 사이클 MINLP Oracle의 정보·기능·복잡도 공정성 대조표",
        font_pt=8.4,
        bold_all=True,
    )
    build_mdpi_table_after(
        p_t7_cap._p,
        doc,
        headers=["정책", "GCL", "MEC 큐", "T1 쉴드", "부분 u", "DVFS", "EEE", "다중 사이클", "노드 행동 공간", "복잡도"],
        rows=[
            ["Local-Only", "없음", "없음", "없음", "u=0", "없음", "없음", "없음", "고정 (1)", "O(M)"],
            ["Decoupled (BE)", "FIFO", "없음", "없음", "고정", "없음", "없음", "없음", "고정 (1)", "O(M log M)"],
            ["Greedy-Slot", "슬롯", "없음", "없음", "0.75 고정", "적용", "T3만", "없음", "휴리스틱", "O(M|S|)"],
            ["Vanilla D3QN", "관측", "관측", "없음", "학습", "적용", "학습", "학습", "평면 70", "O(M dh²)"],
            ["GCL-PPO (비교군)", "CNC", "관측", "적용", "학습", "적용", "결정 e=1", "학습", "5 (14배 축소)", "O(M log M + M dh²)"],
            ["CNC-Only (No RL)", "CNC", "1-스텝", "적용", "근시안", "적용", "1-스텝", "없음", "10 (열거)", "O(M|S|·10)"],
            ["CNC-2Pass (Iter. BR)", "CNC", "1-스텝", "적용", "2-패스", "적용", "1-스텝", "없음", "10 (2-패스)", "O(2M|S|·10)"],
            ["제약 MINLP Oracle*", "Hung.", "1-스텝", "고정", "4^{N2} 열거", "적용", "정확", "없음", "4^{N2}×Hung.", "O(4^{N2} N2³)"],
            ["GCL-D3QN (제안)", "CNC", "관측", "적용", "학습", "적용", "결정 e=1", "학습", "5 (14배 축소)", "O(M log M + M dh²)"],
        ],
        col_widths_in=[1.15, 0.42, 0.48, 0.54, 0.66, 0.40, 0.52, 0.62, 0.85, 1.06],
        font_pt=6.3,
        bold_rows={8},
        center_cols={1, 2, 3, 4, 5, 6, 7},
    )

    # Sec 5.2 (P66–P70, T22 -> Table 8)
    set_para_text(
        P[66],
        "표 8·그림 2에서 GCL-D3QN은 Type 1 제어 마감 미스 0.00%(12,000 사이클 실측 최대 Type 1 지연 1.6999 ms < 2.0 ms, Proposition 1 일치; 학습 중 탐색 위반도 0.00% vs. Vanilla D3QN 1.54–1.56%), Type 3 지연 3.12 ms, Rep = -3.36±0.92, T2M = 11.58±2.05%, 모델링된 센서 NIC 유휴 에너지 절감률 89.0%를 달성하였다. CNC-Only 대비 T2M −9.11%p(−44.0%, pseed = 1.8×10⁻⁷, pW = 0.0020, 10/10 승), EdgeQ −67.9%, 추론 1.41배 고속(1.70 vs. 2.41 ms)이며, CNC-2Pass(Rep = -4.10, T2M = 15.77%, 4.64 ms) 대비로도 T2M −4.19%p(pW = 0.0039, 9/10 승) 및 2.73배 고속을 달성하였다. 센서 총 에너지는 CNC-Only 대비 +20.5%이나 Local-Only 대비 77.6%, Vanilla D3QN 대비 2.7% 절감하며, GCL-PPO 비교군 대비 보상 +7.35(pW = 0.0020) 우위 및 Type 3 ICDV 함정(25.07 ms)을 회피하였다.",
        font_pt=9.0,
    )
    set_para_text(P[67], "표 8. 기본 시나리오(default, M = 15, 50 GHz) 전체 8종 온라인 비교 기법 10-시드 통합 성능 (Mean ± Std, n = 10)", font_pt=8.5, bold_all=True)
    for cell in T[22].rows[0].cells:
        if "IPDV" in cell.text:
            _format_cell_text(cell, cell.text.replace("IPDV", "ICDV"), font_pt=6.8, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    for row in T[22].rows[1:]:
        if "SOTA PG" in row.cells[0].text:
            _format_cell_text(row.cells[0], "GCL-PPO (Baseline)", font_pt=6.8, bold=False)
    set_para_text(
        P[68],
        "*T1M%/T2M%: Type 1/2 마감 미스율(%); T2Lat/T2P99/ICDV/EdgeQ: Type 2 평균, 풀링 P99, 사이클 간 지연 변동, MEC 이월 큐 대기(ms); E: 센서 단말 에너지/사이클(J); EEE%: 모델링된 센서 NIC 유휴 에너지 절감률; TSN%: GCL 준수율. Type 3 지연: GCL-PPO(25.07 ms) 제외 전원 3.12 ms; Type 2 PDV(P99−P50, 시드당 1,200 사이클 풀링): GCL-D3QN 6.83, CNC-2Pass 6.16, CNC-Only 6.27, GCL-PPO 7.02, Vanilla D3QN 6.02, Greedy-Slot 7.35, Decoupled 5.84, Local-Only 21.21 ms. †단독 4-스레드 워크스테이션 CPU 12,000-사이클 평균(P99) ms (실측 최대 추론 시간: GCL-D3QN 3.02, CNC-Only 5.11, CNC-2Pass 9.11 ms).",
        font_pt=8.0,
    )
    set_para_text(
        P[70],
        "그림 2. 기본 시나리오 전체 8종 온라인 정책(CNC-2Pass 포함, 10-시드 Mean ± Std): (a) Type 2 마감 미스율(CNC-Only 대비 −44.0%, CNC-2Pass 대비 −26.6%, pseed = 1.8×10⁻⁷, 10/10 승), (b) 클래스별 지연·P99 및 GCL-PPO의 Type 3 ICDV 함정, (c) MEC 이월 큐(−67.9%)·TSN 준수율, (d) 센서 에너지·모델링된 NIC EEE 절감률.",
        font_pt=8.2,
    )

    # Sec 5.3 (P71–P78, T23 -> Table 9, T24 -> Table 10)
    set_para_text(P[71], "5.3. 5종 IIoT 시나리오 교차 평가(Cross-Scenario Evaluation) 및 10-시드 통계 검정", font_pt=10.5, bold_all=True)
    set_para_text(
        P[72],
        "표 9–10·그림 3은 시나리오별로 독립 학습된 5종 프리셋 교차 평가를 제시한다. CNC-Only 대비 GCL-D3QN은 49/50 시드–시나리오 쌍에서 Rep 및 T2M 우위(전 프리셋 정확한 pW ≤ 0.0039; Type 1 마감 미스 0.00%, 전 프리셋 실측 최대 Type 1 지연 ≤1.7000 ms; T3 3.11–3.13 ms)를 달성하며 모델링된 NIC EEE 절감률 81.9–90.7%(CNC-Only 81.6–90.6% 이상)를 유지하였다. 강화된 CNC-2Pass 대비로는 비전 미스율과 보상 유의성을 구분해 해석해야 한다: T2M은 47/50 시드–시나리오 쌍 승리(−9.3~−26.6%, 5종 전 프리셋 pW ≤ 0.0039 유의)인 반면, Rep는 42/50 쌍 승리로 paired t-검정은 4/5 프리셋에서 pt ≤ 0.049이지만 정확한 Wilcoxon은 heavy_vision·congested_edge에서만 pW = 0.0039 유의, default·large_scale은 단일 이상치 seed = 123 때문에 pW = 0.0840(9/10 승), strict_deadline은 통계적 동률(pt = 0.6714, pW = 0.6250, T2M 10/10 승)이다. 특히 표 9·그림 3(d)에서 CNC-2Pass는 4개 고부하 프리셋 모두에서 실측 최대 추론 시간이 10.0 ms를 초과(10.17–14.60 ms, M = 30 P99 = 10.99 ms)하는 반면, GCL-D3QN은 2.73–3.96배 고속(M = 30 평균 2.24 ms, P99 2.73 ms, 실측 최대 3.48 ms)을 유지한다.",
        font_pt=9.0,
    )
    set_para_text(P[73], "표 9. 4종 고부하 시나리오별 6종 핵심 비교 기법(CNC-2Pass 포함) 10-시드 교차 평가 (default는 표 8 참조; ±Std는 그림 3)", font_pt=8.5, bold_all=True)
    for cell in T[23].rows[0].cells:
        if "IPDV" in cell.text:
            _format_cell_text(cell, cell.text.replace("IPDV", "ICDV"), font_pt=6.4, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    for row in T[23].rows[1:]:
        if "SOTA PG" in row.cells[1].text:
            _format_cell_text(row.cells[1], "GCL-PPO (Baseline)", font_pt=6.4, bold=False)
    widen_col0_table(T[23], add_dxa=300)
    set_para_text(
        P[74],
        "*Type 3 지연: GCL-D3QN/CNC-Only/CNC-2Pass 3.11–3.13 ms vs. GCL-PPO 23.8–42.2 ms. †단독 4-스레드 워크스테이션 CPU 실측 최대 추론 시간(ms, 각 12,000 사이클): GCL-D3QN [default 3.02, heavy_vision 6.16, strict_deadline 3.48, congested_edge 2.62, large_scale 3.48]; CNC-2Pass는 4개 고부하 프리셋 모두 10.0 ms 초과(10.17–14.60 ms, large_scale P99 = 10.99 ms). 하한 기법: Local-Only T1M 43.70–44.41%, T2M 99.8–100.0%; Decoupled (BE) T1M 100.00%.",
        font_pt=8.0,
    )
    set_para_text(P[75], "표 10. GCL-D3QN 대 상위 3종 비교군 쌍체 통계 검정 (독립 시드 n = 10, df = 9 기준 paired t-검정 pt 및 양측 정확한 Wilcoxon pW)", font_pt=8.5, bold_all=True)
    set_para_text(
        P[76],
        "*Δ = GCL-D3QN − 비교군. n = 10 정확한 Wilcoxon 최소값 pW = 0.00195(10/10 전승). CNC-Only 대비 49/50 시드–시나리오 쌍 Rep 승(pseed,Holm ≤ 0.0023), 49/50 T2M 승(pseed,Holm ≤ 0.0003). CNC-2Pass 대비 42/50 쌍 Rep 승(4/5 프리셋 pt ≤ 0.049, 2/5 pW ≤ 0.0039), 47/50 쌍 T2M 승(5/5 pW ≤ 0.0039).",
        font_pt=8.0,
    )
    set_para_text(
        P[78],
        "그림 3. 5종 시나리오 6종 활성 정책(CNC-2Pass 포함) 교차 평가(10-시드 Mean ± Std): (a) Rep, (b) Type 2 마감 미스율(% vs. CNC-Only), (c) 통합 P99, (d) 단독 4-스레드 워크스테이션 추론 시간 vs. 10 ms 한계(M = 30에서 GCL-D3QN은 P99 10.99 ms인 CNC-2Pass 대비 3.96배, CNC-Only 대비 2.03배 고속).",
        font_pt=8.2,
    )

    # Sec 5.4 (P82–P88, T25 -> Table 11 with uniform n=10 1,000-ep PPO!)
    set_para_text(
        P[82],
        "그림 4. 4개 대표 시나리오 10-시드 학습 곡선(w = 11, Mean ± 95% CI) 및 최종 탐욕 평균(점선; strict_deadline 최종 수치는 표 9–10 수록). (a) 탐욕 체크포인트(±Std)가 50 에피소드 만에 CNC-Only(-5.91)를 돌파(-4.43).",
        font_pt=8.2,
    )
    ppo_def_10 = v6["ppo_extended_1000ep_10seed"]["default"]["summary_1000ep"]
    ppo_def_t3 = v6["ppo_extended_1000ep_10seed"]["default"]["summary_t3_local_fixed"]
    ppo_cng_10 = v6["ppo_extended_1000ep_10seed"]["congested_edge"]["summary_1000ep"]
    ppo_cng_t3 = v6["ppo_extended_1000ep_10seed"]["congested_edge"]["summary_t3_local_fixed"]

    set_para_text(
        P[83],
        f"표 11·그림 5(a)–(b)는 균일 10-시드(전 행 n = 10) 완전 Ablation과 4배 예산(1,000 ep) 튜닝 GCL-PPO 비교군 결과를 제시한다(중앙값·95% CI·Cohen's d·정확한 pW 전체는 부록 B 표 A1). 네 가지 핵심 결론이 도출된다: (1) 계층적 5-행동 분해+CNC 매핑이 지배적인 통계적 주동력이다(Vanilla D3QN -11.70 → 제안 -3.36, pW = 0.0020, d = +4.14, 10/10 승); (2) 결정론적 EEE(5-행동 vs. 10-행동)는 불필요한 탐색 잡음을 제거해 모델링된 NIC EEE 절감률을 default +2.48%p(86.6% → 89.0%), congested_edge +13.52%p(75.5% → 89.0%) 높인다(양 레짐 EEE% 10/10 승, pW = 0.0020); (3) 간결한 13-dim 문맥·Shielded Mask·αcoop = 0.15는 저경합 default에서 통계적 동등(개별 pt ≥ 0.36; 제안 기법 중앙값 -2.96은 모든 제거 변형 중앙값 -3.00~-3.38 이상)이며, 병목 congested_edge에서는 전 구성요소가 평균·중앙값을 단조 개선하나(제안 중앙값 -16.37 vs. 제거 변형 -17.82~-19.60, d = +0.19~+0.45, 6–8/10 승) n = 10에서 개별 구성요소 단독으로는 p < 0.05에 미달하므로(pt = 0.19–0.56, 표 A1) 확정적 인과가 아닌 일관된 방향성 경향으로 해석한다; (4) 균일 10-시드 1,000-ep GCL-PPO는 10/10 전 시드 Type 3 ICDV 함정에 고착된다(default R = {ppo_def_10['reward']['mean']:.2f}±{ppo_def_10['reward']['std']:.2f}, T3 = {ppo_def_10['t3_mean_lat_ms']['mean']:.2f} ms; congested_edge R = {ppo_cng_10['reward']['mean']:.2f}±{ppo_cng_10['reward']['std']:.2f}, T3 = {ppo_cng_10['t3_mean_lat_ms']['mean']:.2f} ms). 10-시드 Type 3 로컬 수동 고정 진단(250 ep)에서도 default는 R = {ppo_def_t3['reward']['mean']:.2f}±{ppo_def_t3['reward']['std']:.2f}(T2M {ppo_def_t3['miss_rate_type2']['mean']:.2f}%, 자율 GCL-D3QN 하회), congested_edge는 R = {ppo_cng_t3['reward']['mean']:.2f}±{ppo_cng_t3['reward']['std']:.2f}(T2M {ppo_cng_t3['miss_rate_type2']['mean']:.2f}%)로 붕괴해, On-Policy PPO가 식 (5) ICDV 함정과 Lindley 큐 포화 불안정성을 동시에 겪음을 확인하였다.",
        font_pt=9.0,
    )
    set_para_text(P[84], "표 11. 균일 10-시드 완전 비교란 Ablation(default & congested_edge), CNC-2Pass 및 4배 예산(1,000 ep) GCL-PPO 비교군 (전 행 n = 10 독립 시드, Mean ± Std; 상세 효과 크기·중앙값은 부록 B 표 A1)", font_pt=8.5, bold_all=True)
    for ri, row in enumerate(T[25].rows[1:]):
        if "GCL-PPO (1,000 ep" in row.cells[1].text:
            sd = ppo_def_10 if ri < 12 else ppo_cng_10
            vals = [
                "10",
                f"{sd['reward']['mean']:.2f}±{sd['reward']['std']:.2f}",
                f"{sd['miss_rate_type2']['mean']:.2f}±{sd['miss_rate_type2']['std']:.2f}%",
                f"{sd['t2_p99_lat_ms']['mean']:.2f}",
                f"{sd['t3_mean_lat_ms']['mean']:.2f}",
                f"{sd['eee_power_saving_pct']['mean']:.1f}%",
                f"{sd['tsn_compliance_rate']['mean']:.1f}%",
            ]
            for offset, v_str in enumerate(vals):
                _format_cell_text(row.cells[3 + offset], v_str, font_pt=6.7, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_para_text(
        P[85],
        "*1,000 ep 튜닝 GCL-PPO 비교군(균일 n = 10 시드, 40k 스텝, LR/엔트로피 어닐링·리턴 정규화); 250 ep 10-시드 GCL-PPO = default -10.71(T2M 14.65%), congested_edge -65.63(T2M 85.71%). 개별 구성요소 Ablation 상세 통계(95% CI·Cohen's d·중앙값·pW)는 부록 B 표 A1 참조.",
        font_pt=8.0,
    )
    set_para_text(
        P[88],
        "그림 5. 2×2 10-시드 Ablation 및 하이퍼파라미터 민감도: (a) default Ablation, (b) congested_edge Ablation(전 구성요소 단조 평균 개선 경향, 통계 상세 표 A1), (c) λQ 파레토 스윕(λQ = 0.40 최고 보상 vs. λQ = 1.0 2.8배 고속), (d) θctrl 안전 스윕(0.95까지 T1M 0.00%, 1.00 초과 붕괴).",
        font_pt=8.2,
    )

    # Sec 5.5 (P90–P94, T26 -> Table 12)
    set_para_text(
        P[90],
        "소규모 토폴로지(M = 10, Fedge = 32.0 GHz)의 제약 단일 사이클 정확 분해 MINLP Oracle(Type 1은 쉴드 고정, Type 3는 u = 0, e = 1 고정 후 동일 식 (1)–(14) 하에서 Type 2 4⁵ = 1,024 조합 + 무충돌 Hungarian 매칭을 1-스텝 풀이; 전체 문제 (P1)의 전역 최적해가 아닌 제한된 단일 사이클 최적해) 대조(표 12, 그림 6)에서 GCL-D3QN은 1-스텝 +0.1384(제약 Oracle +0.1656 대비 ΔR = 0.0272)로 CNC-Only(+0.1348)·CNC-2Pass(+0.1370)를 상회하고, 40-스텝 폐루프에서 실시간 1위(-0.88, EdgeQ 0.10 ms < Oracle 0.14 ms; T2M CNC-Only 대비 −48.2%, CNC-2Pass 대비 −35.6%) 및 해당 M = 10 제약 MINLP 대비 240배 고속(1.50 vs. 359.0 ms)을 달성하였다.",
        font_pt=9.0,
    )
    set_para_text(P[91], "표 12. 소규모 제약 단일 사이클 MINLP Oracle 대조 (M = 10, 32 GHz; Type 1 쉴드·Type 3 로컬 고정; 단독 4-스레드 워크스테이션 측정)", font_pt=8.5, bold_all=True)
    _format_cell_text(T[26].rows[1].cells[0], "제약 1-Step MINLP*", font_pt=6.8, bold=False)
    set_para_text(
        P[92],
        "*제약 1-Step MINLP: Type 1(쉴드)·Type 3(로컬) 고정 후 Type 2 u ∈ {0.25..1.0}⁵ + Hungarian 매칭 (O(4^{N2}·N2³); 전체 (P1) 전역 최적해가 아닌 제한 문제; 1-스텝 353.8 ms vs. GCL-D3QN 1.61 ms).",
        font_pt=8.0,
    )
    set_para_text(
        P[94],
        "그림 6. 소규모 제약 단일 사이클 MINLP Oracle 비교(M = 10, 32 GHz): (a) 40-스텝 T2M(CNC-Only 대비 −48.2%, CNC-2Pass 대비 −35.6%) 및 EdgeQ, (b) 로그 워크스테이션 실행 시간 대 40-스텝 보상(M = 10 제약 MINLP 대비 240배 고속).",
        font_pt=8.2,
    )

    # Sec 5.6 (P95–P103, T27 -> Table 13, T28 -> Table 14 [10-seed WC-MEC!], NEW Table 15!)
    set_para_text(P[95], "5.6. 배포 비이상성 강건성(CRN), 10-시드 Work-Conserving MEC 및 물리 모델 충실도 검증", font_pt=10.5, bold_all=True)
    set_para_text(
        P[96],
        "먼저 10개 시드 Zero-Shot CRN 검증(표 13, 그림 7)을 통해 세 가지 배포 비이상성을 평가하였다. ±20% 페이로드 오차(식 (6) 기본 DVFS)에서 CNC-Only(ΔR = -1.78) 대비 GCL-D3QN(ΔR = -0.96)이 1.86배 강건하며, Proposition 1 조건 θctrl ≤ 1 − δmax(θctrl = 0.80)로 10/10 전 시드 T1M 0.00%를 복원하였다(T2M 13.14%). 100 μs 802.1AS 드리프트에서도 T1M 0.00%를 유지하며 이상적 CNC-Only를 상회하였다(-4.24 vs. -5.91). 준정적 GCL 동결에서 전 주기 최저 T2M(K = 100: 31.95% vs. 34.78%)을 지키며, 동결 슬롯 벡터가 상태에 미포함된 탓에 Zero-Shot 보상은 K = 50 ms 동률, K = 100 ms에서 역전된다.",
        font_pt=9.0,
    )

    wc_def = v6["work_conserving_mec_10seed"]["default"]
    wc_cng = v6["work_conserving_mec_10seed"]["congested_edge"]
    set_para_text(
        P[97],
        f"이어 다섯 가지 구조적 모델 충실도·인과성 검증을 전 10-시드로 수행하였다(표 14–15). 첫째, 식 (1) 오버플로우 계수 {{1.0, 1.5, 2.0, 2.5}} 스윕에서 완전한 순위 불변성이 확인되었다(default 변동 0.03, heavy_vision 0.29). 둘째, 표 14는 10-시드 재학습 Work-Conserving 비상쇄 MEC(WC-MEC, 표 3 Part B) 결과를 제시한다. 양 레짐 모두 완전한 보상 1위 불변성이 성립한다: default에서 GCL-D3QN({wc_def['summary']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}±{wc_def['summary']['GCL-D3QN (Proposed)']['reward']['std']:.2f})은 CNC-Only(10/10 승, pt < 0.0001, pW = 0.0020), CNC-2Pass(보상 8/10 승, pt = 0.0147, pW = 0.0137; T2M 10/10 승, pW = 0.0020) 및 GCL-PPO 보상(9/10 승, pt = 0.0041, pW = 0.0098, d = +1.21)을 통계적으로 유의하게 상회한다(단 경부하 WC-MEC에서는 PPO의 Type 3 지연이 3.00 ms로 정상화되어 T2M은 12.18% vs. 11.34% 통계적 동등 pt = 0.250, pW = 0.557). 병목 congested_edge에서는 GCL-D3QN({wc_cng['summary']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}±{wc_cng['summary']['GCL-D3QN (Proposed)']['reward']['std']:.2f}, T2M {wc_cng['summary']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}%)이 3종 비교군 전원을 보상·T2M 모두에서 압도한다(CNC-Only·CNC-2Pass 10/10 승 pW = 0.0020, GCL-PPO 9/10 승 pW = 0.0039/0.0059 및 7.9배 낮은 편차; Type 3 CPU 점유 1.8% vs. PPO 4.8%, EdgeQ −41.9%).",
        font_pt=9.0,
    )
    set_para_text(P[98], "표 13. 10-시드 CRN Zero-Shot 배포 비이상성 강건성 요약 (default, Mean; 기본 식 (6) DVFS 기준, 인과적 DVFS는 표 15C)", font_pt=8.5, bold_all=True)
    set_para_text(P[102], "표 14. 10-시드 재학습 Work-Conserving 비상쇄 MEC 공유(WC-MEC) 검증 (default & congested_edge, Mean ± Std, n = 10, df = 9; 클래스별 CPU 점유율 및 정확한 pW)", font_pt=8.5, bold_all=True)

    def _wc_row(sc_lbl, sc_dict, m_key, m_disp):
        s = sc_dict["summary"][m_key]
        sh = f"{s['t1_edge_share_pct']['mean']:.0f}/{s['t2_edge_share_pct']['mean']:.0f}/{s['t3_edge_share_pct']['mean']:.0f}"
        if m_key == "GCL-D3QN (Proposed)":
            p_str = "기준 (Ref.)"
        else:
            st = sc_dict["paired_stats"][f"GCL-D3QN vs {m_key}"]
            rt, rw = st["reward"]["p_t_seed"], st["reward"]["p_w_seed"]
            tw = st["miss_rate_type2"]["p_w_seed"]
            fmt = lambda p: "<0.001" if p < 0.001 else f"{p:.4f}"
            p_str = f"R:{fmt(rt)}/{fmt(rw)}; T2:{fmt(tw)}"
        return [
            sc_lbl,
            m_disp,
            f"{s['reward']['mean']:.2f}±{s['reward']['std']:.2f}",
            f"{s['miss_rate_type2']['mean']:.2f}±{s['miss_rate_type2']['std']:.2f}%",
            f"{s['t2_p99_lat_ms']['mean']:.2f}",
            f"{s['mean_edge_queue_ms']['mean']:.2f}",
            f"{s['t3_mean_lat_ms']['mean']:.2f}",
            sh,
            p_str,
        ]

    wc_rows = [
        _wc_row("default", wc_def, "GCL-PPO (SOTA PG)", "GCL-PPO (Baseline)"),
        _wc_row("", wc_def, "CNC-Only (No RL)", "CNC-Only (No RL)"),
        _wc_row("", wc_def, "CNC-2Pass (Iter. BR)", "CNC-2Pass (Iter. BR)"),
        _wc_row("", wc_def, "GCL-D3QN (Proposed)", "GCL-D3QN (Proposed)"),
        _wc_row("congested_edge", wc_cng, "GCL-PPO (SOTA PG)", "GCL-PPO (Baseline)"),
        _wc_row("", wc_cng, "CNC-Only (No RL)", "CNC-Only (No RL)"),
        _wc_row("", wc_cng, "CNC-2Pass (Iter. BR)", "CNC-2Pass (Iter. BR)"),
        _wc_row("", wc_cng, "GCL-D3QN (Proposed)", "GCL-D3QN (Proposed)"),
    ]
    replace_existing_table(
        T[28],
        doc,
        headers=["시나리오", "기법", "Rep ↑", "T2 Miss ↓", "T2P99", "EdgeQ", "T3Lat", "CPU% (1/2/3)", "pt / pW (Rep; T2 pW)†"],
        rows=wc_rows,
        col_widths_in=[0.78, 1.05, 0.72, 0.78, 0.44, 0.44, 0.44, 0.65, 1.40],
        font_pt=6.3,
        bold_rows={3, 7},
        center_cols={2, 3, 4, 5, 6, 7},
    )
    set_para_text(
        P[103],
        "*WC-MEC(표 3 Part B): Type 1 선점 실행(전 기법 T1M 0.00%, 실측 최대 1.700 ms) 후 잔여 용량을 작업보존형 순수 ρm GPS로 Type 2/3에 분배하고 식 (3)에서 W_T1 명시 차감. CPU% (1/2/3)은 클래스별 할당 MEC GHz 비중, 모델링된 NIC EEE% = 87.7–88.7%. †독립 시드 쌍체 t-검정 pt 및 양측 정확한 Wilcoxon pW (n = 10, df = 9; 최소 pW = 0.00195).",
        font_pt=8.0,
    )

    fl_def = v6["frame_level_validation"]["default"]
    fl_hv = v6["frame_level_validation"]["heavy_vision"]
    eee_def = v6["eee_lpi_sensitivity"]["default"]
    eee_hv = v6["eee_lpi_sensitivity"]["heavy_vision"]
    q_def = v7["queue_fidelity_10seed"]["default"]
    q_cng = v7["queue_fidelity_10seed"]["congested_edge"]
    mg_def = v7["merge_overhead_10seed"]["default"]
    mg_hv = v7["merge_overhead_10seed"]["heavy_vision"]
    rl_def = v7["role_separation_2x2_10seed"]["default"]
    rl_cng = v7["role_separation_2x2_10seed"]["congested_edge"]
    zs_hv = v7["cross_m_zero_shot_10seed"]["heavy_vision"]
    zs_ls = v7["cross_m_zero_shot_10seed"]["large_scale"]

    p_m15 = insert_para_after(
        P[103]._p,
        doc,
        "Normal",
        "셋째, 표 15는 저장된 v5 체크포인트에 대한 5종 10-시드 무재학습 검증을 요약한다: (A) 프레임 MTU·가드밴드·게이트 폐쇄—전 구간 T1M 0.00% 유지 및 CNC-2Pass 대비 우위 확대(엄격 9 ms default +1.66/−5.38%p, heavy_vision +6.92/−11.24%p, pW = 0.0039/0.0020); (B) 정밀 5GBASE-T LPI—전환·리프레시·Tmin,LPI 반영 시 NIC 유휴 절감률 변화는 −2.7~−3.2%p(79.2–85.8%; Tmin = 5 ms에서도 76.2–77.5%), 1위 불변; (C) 인과적 DVFS—δ = 0% 차이 0.000(완전 인과), 100 μs 드리프트 무영향(-4.25 vs. -4.24), ±10/20% 잡음 시 +1.53/+4.02%p T2M 비용이나 T1M 0.00%(θ = 0.80) 및 인과적 CNC-Only 대비 +3.01/+3.16 R 유지; (D) 복합 안전성 스트레스(36,000 사이클)—θ = 0.85는 0.44–0.49% 미스(최대 2.119 ms vs. Prop. 1 2.125 ms), θ = 0.80은 전 구간 T1M 0.00%(최대 1.994–1.995 ms; congested_edge Type 1 DVFS 비활성화 시 보상 무손실 R = -20.90, maxT1 = 1.9946 ms); (E) 큐 충실도·병합 오버헤드·2×2 역할 분리·Cross-M Zero-Shot—(i) 식 (2)를 물리적 도착–서비스 Lindley 단말 큐로 교체해도 default는 사실상 불변(-3.37/11.62% vs. -3.36/11.58%, T1M 0.00%)이며 Q0 = 300 KB·고지속 계수에서도 양 프리셋 1위 불변; 단 병목 congested_edge의 무재학습 물리적 Lindley 큐에서는 T2M −6.92%p(51.85% vs. 58.77%, T1M 0.00%) 우위를 지키면서도 u = 0 로컬 실행 노드의 비감쇠 큐 누적으로 Zero-Shot 보상(-23.12 vs. -22.36)이 소폭 하락함; (ii) Type 2 ROI 병합 오버헤드 τmerge ∈ {0.5, 1.0, 1.5} ms 추가 시 1.0–1.5 ms에서 CNC-2Pass 대비 10/10 전승(pW = 0.0020/0.0020)으로 우위 확대; (iii) 2×2 역할 분리 검증에서 CNC 소프트 패킹을 라운드로빈으로 교체하면 TSN 98.7% → 83.5%·T2M 3배 악화(33.37%), D3QN을 CNC-Only로 교체하면 T2M 약 2배 악화(20.69%, pW = 0.0020)로 양 계층의 필수 시너지 입증; (iv) default(M = 15) 가중치 Zero-Shot 전이는 전 구간 T1M 0.00%를 지키며 클래스 비율이 동일한 M = 30에서는 강한 확장성(-8.13/19.85% vs. 네이티브 -7.68/18.65%, CNC-Only -10.41 상회 pW = 0.0039)을 보이나, 클래스 비율이 급변한 M = 20 heavy_vision에서는 -21.34/33.77%(vs. 네이티브 -15.31, CNC-Only -21.61 동등)로 저하되어 현행 시나리오별 학습의 필요성을 실증함.",
        font_pt=9.0,
    )
    p_t15_cap = insert_para_after(
        p_m15._p,
        doc,
        "Normal",
        "표 15. 10-시드 물리 충실도(MTU·LPI), 인과적 DVFS, 복합 안전성, 큐/병합 민감도, 2×2 역할 분리 및 Cross-M Zero-Shot 검증 (저장 v5 체크포인트, n = 10)",
        font_pt=8.4,
        bold_all=True,
    )
    t15_rows = [
        ["Block A: 프레임 단위 이더넷 MTU + 비선점 가드밴드 + 게이트 폐쇄 (전 행 T1M = 0.00%)", "", "", "", "", ""],
        [
            "default | 페이로드(식 1) / 9000 B 점보",
            f"{fl_def['payload']['GCL-D3QN (Proposed)']['reward']['mean']:.2f} ({fl_def['jumbo9000_udp']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}) / {fl_def['payload']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}%",
            f"{fl_def['payload']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f} ({fl_def['jumbo9000_udp']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}) / 15.8%",
            f"{fl_def['payload']['CNC-Only (No RL)']['reward']['mean']:.2f} ({fl_def['jumbo9000_udp']['CNC-Only (No RL)']['reward']['mean']:.2f})",
            "98.7% / 97.0%",
            "0.0840 / 0.0039",
        ],
        [
            "default | 1500 B L2 / 1500 B UDP+GB",
            f"{fl_def['mtu1500_l2']['GCL-D3QN (Proposed)']['reward']['mean']:.2f} ({fl_def['mtu1500_udp']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}) / {fl_def['mtu1500_udp']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}%",
            f"{fl_def['mtu1500_l2']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f} ({fl_def['mtu1500_udp']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}) / 17.1%",
            f"{fl_def['mtu1500_l2']['CNC-Only (No RL)']['reward']['mean']:.2f} ({fl_def['mtu1500_udp']['CNC-Only (No RL)']['reward']['mean']:.2f})",
            "96.8% / 95.4%",
            "0.0273 / 0.0039",
        ],
        [
            "default | 1500 B UDP + 엄격 9 ms 폐쇄",
            f"{fl_def['mtu1500_udp_strict9ms']['GCL-D3QN (Proposed)']['reward']['mean']:.2f} / {fl_def['mtu1500_udp_strict9ms']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}%",
            f"{fl_def['mtu1500_udp_strict9ms']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f} / {fl_def['mtu1500_udp_strict9ms']['CNC-2Pass (Iter. BR)']['miss_rate_type2']['mean']:.2f}%",
            f"{fl_def['mtu1500_udp_strict9ms']['CNC-Only (No RL)']['reward']['mean']:.2f} / {fl_def['mtu1500_udp_strict9ms']['CNC-Only (No RL)']['miss_rate_type2']['mean']:.2f}%",
            f"{fl_def['mtu1500_udp_strict9ms']['GCL-D3QN (Proposed)']['tsn_compliance_rate']['mean']:.1f}%",
            "0.0039 / 0.0020",
        ],
        [
            "heavy_vision | 1500 B UDP / 엄격 9 ms",
            f"{fl_hv['mtu1500_udp']['GCL-D3QN (Proposed)']['reward']['mean']:.2f} ({fl_hv['mtu1500_udp_strict9ms']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}) / 35.2%",
            f"{fl_hv['mtu1500_udp']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f} ({fl_hv['mtu1500_udp_strict9ms']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}) / 46.4%",
            f"{fl_hv['mtu1500_udp']['CNC-Only (No RL)']['reward']['mean']:.2f} ({fl_hv['mtu1500_udp_strict9ms']['CNC-Only (No RL)']['reward']['mean']:.2f})",
            "74.3% / 85.0%",
            "0.0039 / 0.0020",
        ],
        ["Block B: 정밀 IEEE 802.3-2022 5GBASE-T EEE LPI 민감도 (모델링된 NIC 유휴 절감률 / 에너지 E)", "", "", "", "", ""],
        [
            "default | 5G 표준(3.1%) / Tmin=5.0 ms",
            f"85.8% / 77.5% ({eee_def['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['total_energy_j']['mean']:.4f} J)",
            f"85.8% / 77.0% (R:{eee_def['lpi_5g_spec_ref3.1pct']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f})",
            f"85.8% / 76.9% (R:{eee_def['lpi_5g_spec_ref3.1pct']['CNC-Only (No RL)']['reward']['mean']:.2f})",
            f"{eee_def['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['tsn_compliance_rate']['mean']:.1f}% / 0.00%",
            f"R:{eee_def['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}; 1위",
        ],
        [
            "heavy_vision | 5G 표준 / Tmin=5.0 ms",
            f"79.2% / 76.2% ({eee_hv['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['total_energy_j']['mean']:.4f} J)",
            f"78.9% / 75.9% (R:{eee_hv['lpi_5g_spec_ref3.1pct']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f})",
            f"78.9% / 75.9% (R:{eee_hv['lpi_5g_spec_ref3.1pct']['CNC-Only (No RL)']['reward']['mean']:.2f})",
            f"{eee_hv['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['tsn_compliance_rate']['mean']:.1f}% / 0.00%",
            f"R:{eee_hv['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}; 1위",
        ],
        ["Block C: 배포 가능 인과적 DVFS (CNC 추정기) vs. 오라클 DVFS (default; Rep / T2M%)", "", "", "", "", ""],
        ["δ=0% / σsync=100 μs | 오라클 vs. 인과적", "-3.36 / -4.24 vs -3.36 / -4.25", "차이 0.000 / -0.01", "-5.91 / -6.97 (인과)", "T1M 0.00%", "완전인과 / 강건"],
        ["δ=±10% / ±20%(θ=0.80) | 오라클 vs. 인과적", "-3.71 / -4.43 vs -4.27 / -6.05", "ΔT2M +1.53 / +4.02%p", "-7.28 / -9.21 (인과)", "T1M 0.00%", "GCL +3.01/+3.16 R"],
        ["Block D: 복합 안전성 스트레스 (±20% 오차 + 100 μs 드리프트 + 인과적 DVFS; 36,000 사이클; θctrl = 0.85 → 0.80)", "", "", "", "", ""],
        ["default | θctrl = 0.85 → 0.80", "-6.43/17.16% → -6.59/17.81%", "-8.34/23.35% → -8.47/24.12%", "-9.61 → -9.80 (CNC1)", "0.44%→0.00%", "maxT1 1.995 ms"],
        ["congested_edge | θ=0.85→0.80 (T1-noDVFS)", "-20.57/51.21% → -20.90/52.31%", "-25.44/63.67% → -25.55/64.23%", "-26.67 → -26.63 (CNC1)", "0.44%→0.00%", "maxT1 1.995 ms*"],
        ["strict_deadline | θctrl = 0.85 → 0.80", "-5.00/30.28% → -5.40/32.72%", "-5.67/33.50% → -5.98/35.72%", "-6.27 → -6.63 (CNC1)", "0.49%→0.00%", "maxT1 1.994 ms"],
        ["Block E: 큐 충실도(Lindley/Q0), 병합 지연(τmerge), 2×2 역할 분리 및 Cross-M Zero-Shot (n = 10)", "", "", "", "", ""],
        [
            "default | 물리 Lindley Qm / Q0=300 KB",
            f"{q_def['lindley_physical']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}/{q_def['lindley_physical']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}% ({q_def['virtual_initQ300']['GCL-D3QN (Proposed)']['reward']['mean']:.2f})",
            f"{q_def['lindley_physical']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}/{q_def['lindley_physical']['CNC-2Pass (Iter. BR)']['miss_rate_type2']['mean']:.2f}% ({q_def['virtual_initQ300']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f})",
            f"{q_def['lindley_physical']['CNC-Only (No RL)']['reward']['mean']:.2f}/{q_def['lindley_physical']['CNC-Only (No RL)']['miss_rate_type2']['mean']:.2f}%",
            "T1M 0.00%",
            "0.0840 / 0.0039",
        ],
        [
            "congested | Lindley Qm (ZS) / Q0=300 KB",
            f"{q_cng['lindley_physical']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}/{q_cng['lindley_physical']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}% ({q_cng['virtual_initQ300']['GCL-D3QN (Proposed)']['reward']['mean']:.2f})",
            f"{q_cng['lindley_physical']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}/{q_cng['lindley_physical']['CNC-2Pass (Iter. BR)']['miss_rate_type2']['mean']:.2f}% ({q_cng['virtual_initQ300']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f})",
            f"{q_cng['lindley_physical']['CNC-Only (No RL)']['reward']['mean']:.2f}/{q_cng['lindley_physical']['CNC-Only (No RL)']['miss_rate_type2']['mean']:.2f}%",
            "T1M 0.00%",
            "Q0:0.0098/0.0020",
        ],
        [
            "병합 지연 τmerge=1.0 ms | def / HV",
            f"{mg_def['merge_1.0ms']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}/{mg_def['merge_1.0ms']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}% | {mg_hv['merge_1.0ms']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}/{mg_hv['merge_1.0ms']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}%",
            f"{mg_def['merge_1.0ms']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}/{mg_def['merge_1.0ms']['CNC-2Pass (Iter. BR)']['miss_rate_type2']['mean']:.2f}% | {mg_hv['merge_1.0ms']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}/{mg_hv['merge_1.0ms']['CNC-2Pass (Iter. BR)']['miss_rate_type2']['mean']:.2f}%",
            f"{mg_def['merge_1.0ms']['CNC-Only (No RL)']['reward']['mean']:.2f} | {mg_hv['merge_1.0ms']['CNC-Only (No RL)']['reward']['mean']:.2f}",
            "T1M 0.00%",
            "0.0020 / 0.0020",
        ],
        [
            "2×2 역할 | def: D3QN+Soft vs D3QN+RR",
            f"{rl_def['GCL-D3QN (Proposed)']['reward']['mean']:.2f}/{rl_def['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}% (TSN 98.7%)",
            f"D3QN+RR: {rl_def['D3QN + RR-Slot']['reward']['mean']:.2f}/{rl_def['D3QN + RR-Slot']['miss_rate_type2']['mean']:.2f}% (83.5%)",
            f"CNC+RR: {rl_def['CNC-Only + RR-Slot']['reward']['mean']:.2f}/36.4%",
            "병목:-17.8 vs -30.5",
            "pW 0.0020/0.0020",
        ],
        [
            "Zero-Shot (M=15→30 / M=15→20 HV)",
            f"LS: {zs_ls['Zero-Shot (from M=15)']['reward']['mean']:.2f}/{zs_ls['Zero-Shot (from M=15)']['miss_rate_type2']['mean']:.2f}% | HV: {zs_hv['Zero-Shot (from M=15)']['reward']['mean']:.2f}/{zs_hv['Zero-Shot (from M=15)']['miss_rate_type2']['mean']:.2f}%",
            f"네이티브: {zs_ls['GCL-D3QN (Proposed)']['reward']['mean']:.2f} | {zs_hv['GCL-D3QN (Proposed)']['reward']['mean']:.2f}",
            f"CNC1: {zs_ls['CNC-Only (No RL)']['reward']['mean']:.2f} | {zs_hv['CNC-Only (No RL)']['reward']['mean']:.2f}",
            "T1M 0.00%",
            "LS pW=0.0039 vsC1",
        ],
    ]
    t15_new = build_mdpi_table_after(
        p_t15_cap._p,
        doc,
        headers=["검증 조건", "GCL-D3QN (제안)", "CNC-2Pass / 대조", "CNC-Only (No RL)", "TSN% / T1M%", "pW (vs 2Pass) / 비고"],
        rows=t15_rows,
        col_widths_in=[1.62, 1.30, 1.20, 1.00, 0.72, 0.86],
        font_pt=5.95,
        subhdr_rows={0, 5, 8, 11, 15},
        center_cols={4, 5},
    )
    insert_para_after(
        t15_new._tbl,
        doc,
        "Normal",
        "*Block A pW: 10-시드 정확한 Wilcoxon(Rep / T2M, vs. CNC-2Pass; vs. CNC-Only 전 행 0.0020/0.0020). Block B: 5G 표준 Ts = 5.76 μs, Tw = 20 μs, refresh 3.13%, Tmin = 25.8 μs. Block D: congested_edge Type 1 DVFS 비활성화 시 동일 R = -20.90, T1M = 0.00%, maxT1 = 1.9946 ms(Prop. 1 조건 iv). Block E: 고지속 가상 Qm은 default -3.83/12.17% vs -4.72/16.55%(2P), congested -20.92/50.20% vs -24.83/60.81%(2P); 병합 0.5/1.5 ms도 10/10 1위 유지(pW ≤ 0.0039).",
        font_pt=8.0,
    )

    # 7. Section 6: Discussion (P105–P107) — tightened, zero repetition
    set_para_text(
        P[105],
        "계층 시너지, MEC 공유 및 에너지 트레이드오프: 2×2 역할 분리 검증(표 15E)은 상위 D3QN 오프로딩과 하위 CNC 소프트 패킹 어느 한쪽만으로는 불충분함을 입증한다(CNC 매퍼 제거 시 TSN −15%p·T2M 3배 악화, D3QN 제거 시 T2M 약 2배 악화). 표 11·14 대조는 GCL-PPO Type 3 정체가 식 (5) 작업량 상쇄에 특이적임을 보이며, WC-MEC에서도 GCL-D3QN이 default 보상(pW = 0.0098) 및 병목 congested_edge 보상·T2M(7.9배 낮은 편차)을 압도한다. 에너지 측면에서 제안 기법의 핵심 성과는 전체 센서 에너지 절감이 아닌 비전 마감 신뢰성과 MEC 큐 완화이다: 결정론적 EEE가 모델링된 NIC 유휴 에너지를 81.9–90.7%(정밀 LPI 79.2–85.8%) 절감하는 한편, 오프로딩 절제로 로컬 SoC 연산이 증가해 전체 센서 에너지는 CNC-Only 대비 +2.2–20.5% 높다(Local-Only 대비 −77.6%; 별도 기록 MEC 에너지는 default 3.625 → 3.405 J/cycle 감소).",
        font_pt=9.0,
    )
    set_para_text(
        P[106],
        "물리 충실도, 인과성, 실시간성 및 큐 동역학: 표 15는 네 가지 공학적 시사점을 제공한다. 첫째, 1,500 B UDP/IPv4 프레임 분할·가드밴드·엄격 9 ms 폐쇄 및 Type 2 ROI 병합 지연(τmerge = 0.5–1.5 ms)을 반영할수록 GCL-D3QN의 CNC-2Pass 대비 우위가 오히려 확대(최대 10/10 전승, pW = 0.0020)된다. 둘째, 정상 DVFS는 완전 인과적(0.000 차이)이나 ±10–20% 잡음 하 배포 가능 인과적 DVFS는 +1.53~+4.02%p T2M 비용을 수반하며, 적대적 교차 노드 잡음에 대한 형식 보장을 위해서는 Type 1 DVFS 비활성화 또는 (1 − δmax) 슬랙 상한이 필요하다(Prop. 1 조건 (iv), congested_edge 보상 손실 0). 셋째, 물리적 도착–서비스 Lindley 단말 큐 적용 시 default는 완전 1위 불변(-3.37 vs. -4.11)이고 congested_edge도 T2M −6.92%p 우위를 지키나, 새 동역학 재학습 없는 Zero-Shot 보상은 비감쇠 로컬 큐 포화로 소폭 하락(-23.12 vs. -22.36)한다. 넷째, 워크스테이션 4-스레드 타이밍은 CNC-2Pass(4개 고부하 프리셋 최대 >10 ms, M = 30 P99 = 10.99 ms) 대비 결정적 속도 우위를 보이나 임베디드 RTOS WCET 인증과는 구분된다.",
        font_pt=9.0,
    )
    set_para_text(
        P[107],
        "한계 및 향후 연구: 본 연구의 모든 결과는 단일 홉 해석적 시뮬레이션 범위에 한정된다: (i) 단일 홉 스타 토폴로지, (ii) 하드웨어 실측 PHY 트레이스·스위치/MEC 에너지 목적함수 통합·802.1Qbu 프레임 선점 미포함, (iii) 공장 패킷 캡처가 아닌 대표 가정 워크로드(표 2), (iv) M별 독립 학습(클래스 비율 고정 M = 15 → 30 Zero-Shot은 강건하나 비율 급변 M = 20 heavy_vision에서는 CNC-Only 수준 저하) 및 K = 100 ms 동결 GCL 보상 역전, (v) 가정이 상이한 외부 TSN-MEC DRL 대신 동일 환경 10-시드 CleanRL GCL-PPO·CNC-2Pass·제약 MINLP 대조, (vi) Proposition 1 유계 영역 외 링크 단절·과도 잡음 미보장. 향후 OMNeT++/INET/NeSTiNg 다중 홉 802.1Qbu 검증[28,29], 순열 불변 GNN, 동결 슬롯 조건화, 센서+스위치+MEC 통합 에너지 최적화 및 C++/ONNX RTOS HIL WCET 인증을 추진한다.",
        font_pt=9.0,
    )

    # 8. Section 7: Conclusions (P109) — strictly aligned with Reviewer Sec 5.3
    set_para_text(
        P[109],
        "본 논문은 상위 5-행동 Dueling Double DQN 오프로딩 계획기(9차원 MDP 상태 기반 13차원 정책 입력, 노드당 14배 축소 70→5, αcoop = 0.15)와 하위 결정론적 CNC 제어기(Type 1 안전 쉴드, IEEE 802.1Qbv 송출 슬롯 매퍼, 병렬 슬랙 DVFS, 결정론적 IEEE 802.3az EEE)를 분리 통합한 GCL-D3QN을 제안하였다. 단일 홉 시뮬레이션에서 M별 독립 학습된 5종 시나리오(M = 15–30) × 10개 시드 평가 결과, Proposition 1(조건 (i)–(iv))의 유계 운용 영역 내 전 정상 프리셋 Type 1 마감 미스 0.00%, CNC-Only 대비 49/50 시드–시나리오 쌍 승리 및 비전 미스 22.2–44.0% 감축(pW ≤ 0.0039), CNC-2Pass 대비 비전 미스 47/50 쌍 승리(5/5 프리셋 pW ≤ 0.0039) 및 보상 42/50 쌍 승리(congested_edge·heavy_vision pW ≤ 0.0039, strict_deadline 동률), 워크스테이션 CPU 1.62–2.24 ms 추론(M = 10 제약 단일 사이클 MINLP Oracle 대비 240배 고속)을 달성하였다. 결정론적 EEE는 모델링된 센서 NIC 유휴 에너지를 81.9–90.7%(정밀 5GBASE-T LPI 79.2–85.8%) 절감하며, 비전 마감 신뢰성·MEC 큐 완화의 대가로 전체 센서 에너지는 CNC-Only 대비 +2.2–20.5% 증가(Local-Only 대비 −77.6%)한다. 10-시드 WC-MEC·프레임 MTU·인과적 DVFS·물리적 Lindley 단말 큐·병합 오버헤드·2×2 역할 분리 검증은 단일 홉 시뮬레이션 범위 내 강건성을 입증하며, 다중 홉 TSN·공장 실측 트레이스·GNN Zero-Shot 전이·임베디드 RTOS HIL WCET 인증이 핵심 향후 과제이다.",
        font_pt=9.0,
    )

    # 9. Data Availability (relaxed MDPI-standard "available upon reasonable academic request")
    da_idx = next(i for i, p in enumerate(P) if "Data Availability Statement" in p.text)
    coi_idx = next(i for i, p in enumerate(P) if "Conflicts of Interest" in p.text)
    set_para_text(
        P[da_idx],
        [
            ("b", "Data Availability Statement: "),
            "본 연구의 시뮬레이션 코드, 설정 파일, 평가 스크립트 및 시드별 집계 요약 통계는 합리적 학술 요청 시 교신저자를 통해 제공될 수 있다(후속 연구 진행 및 기관 지식재산권 검토로 공개 저장소 배포는 보류). 독립적 방법론 재현을 위한 모든 수학적 정식화, 결정론적 1-사이클 실행 순서, 신경망 구조, 학습 하이퍼파라미터, 고정 체크포인트 선택 기준 및 난수 시드 규칙은 3–5절과 부록 A–B에 완전 수록되어 있다.",
        ],
        font_pt=9.0,
    )

    # Slim Appendix A & Appendix B (Option A — no new appendices!)
    p_app_a = insert_para_after(P[coi_idx]._p, doc, "Heading 1", "부록 A. Proposition 1 (Type 1 유계 영역 안전 쉴드) 형식 증명", font_pt=11.0, bold_all=True)
    p_a1 = insert_para_after(
        p_app_a._p,
        doc,
        "Normal",
        [
            ("b", "Proposition 1 (유계 운용 영역 내 Type 1 마감 미스 0% 충분조건). "),
            "N1 = |ℳ1|대 Type 1 집계형 PLC 게이트웨이(Tm ∈ [16, 44] KB, Cm = 0.12 Mcycles/KB, W1,max = 5.28 Mcycles, flocal = 2.0 GHz, am ∈ [0, 1.0] ms, w1 = 2.0 ms)가 5 Gbps 송출 링크(Rlink = 625 KB/ms, Dprop = 0.05 ms)의 연속 Protected Window Slot 0–1([0, 2.0] ms, tclose = 2.0 ms)과 MEC Fedge(ρ1 = 48.0)를 공유하고 |T̂m − Tm| ≤ δmax Tm(δmax ∈ [0, 1)), εsync = 0이라 하자. CNC 안전 쉴드(τ̂loc,full,m > θctrl w1 또는 Qm > 1.0 KB 시 um* = 0.50, em* = 1을 arr_slot = clip(⌊am/Tslot⌋, 0, 1) [부하 < 0.75 Tslot 우선, 초과 시 최소 부하]에 배정; 그 외 um* = 0.00, em* = 1) 하에서 다음 4가지 조건이 모두 성립하면 모든 t ≥ 1에서 τtot,m ≤ w1 = 2.0 ms 및 Qm(t) = 0이 귀납적으로 보장된다: ",
            "(i) θctrl ≤ 1 − δmax 및 Qm(0) = 0; ",
            "(ii) N1 τtx,1,max < 0.75 Tslot (τtx,1,max = 0.5 T1,max/Rlink = 0.0352 ms); ",
            "(iii) τoff,1,max := N1 τtx,1,max + Dprop + τedge,1,max ≤ w1 − Tw = 1.98 ms (기본 식 (5) τedge,1,max = (Σk ωk,max)/(Fedge ρ1), WC-MEC (N1·0.5 W1,max)/Fedge; Σk ωk,max = N1(0.5 W1,max ρ1) + N2(W2,max ρ2) + N3(W3,max ρ3), W2,max = 108, W3,max = 10 Mcycles); ",
            "(iv) Type 1 DVFS 안전 마진: (a) 정상 δmax = 0(식 (6) 슬랙 상한 0.96 w1 = 1.92 ms), (b) Type 1 로컬 DVFS 비활성화(feff,m = flocal = 2.0 GHz), 또는 (c) (1 − δmax)(w1 − Tw) 슬랙 상한 적용.",
        ],
        font_pt=8.7,
    )
    p_a2 = insert_para_after(
        p_a1._p,
        doc,
        "Normal",
        [
            ("b", "증명 (순수 대수 증명; 실험 가정 미사용). "),
            "Qm(t) = 0을 귀납 가정한다(기저 Qm(0) = 0, 조건 (i)). (Case 1: um* = 0.00) 쉴드 규칙 τ̂loc,full,m ≤ θctrl w1과 T̂m ≥ (1 − δmax) Tm으로부터 τtot,m = (Tm Cm)/flocal ≤ (θctrl/(1 − δmax)) w1 ≤ w1 (조건 (i)). (Case 2: um* = 0.50) (a) 로컬 분기: 비조정 시간은 1.32 ms이며, (iv-a)는 0.96 w1 = 1.92 ms, (iv-b)는 1.32 ms, (iv-c)는 feff,m ≥ 0.5 Ŵm/((1 − δmax)(w1 − Tw)) ⇒ τloc,eff,m ≤ (Wm/Ŵm)(1 − δmax)(w1 − Tw) ≤ w1 − Tw이므로 모든 (iv) 하위 조건에서 τloc,eff,m + Tw ≤ w1이다. (b) 네트워크 분기: Type 1 전원 PCP 7, am ∈ [0, 1.0] ms, 조건 (ii)로 누적 부하 < 0.75 ms이므로 전원 am = 1.0 ms(Slot 1) 동시 도착 시에도 1.0 + N1 τtx,1,max < 1.75 ms < tclose = 2.0 ms 내 완료되어 Dbase = 0, Om = 0, τnet,1 ≤ N1 τtx,1,max + Dprop이다. (c) 오프로딩 분기: 조건 (iii)에 의해 τoff,1 + Tw ≤ w1이다. 따라서 양 분기 모두 τtot,m ≤ w1이며 식 (2)(및 물리적 Lindley 큐)가 Qm(t + 1) = 0을 보존해 귀납이 완결된다. □ ",
            ("b", "재현 가능 프리셋별 해석 상한: "),
            "default(3/8/4, 50 GHz): Σωmax = 2580.16, τnet,1,max = 0.1556, τedge,1,max = 1.0751 → τoff,1,max = 1.2307 ms(WC-MEC 0.3140); heavy_vision(3/14/3, 75 GHz): 4190.16 → 1.3195 ms(0.2612); strict_deadline(6/6/3, 50 GHz): 2410.32, τnet,1,max = 0.2612 → 1.2655 ms(0.5780); congested_edge(3/8/4, 38 GHz): 2580.16 → 1.5702 ms(0.3640); large_scale(6/15/9, 90 GHz): 4900.32 → 1.3955 ms(0.4372)—전원 w1 − Tw = 1.98 ms 미만.",
        ],
        font_pt=8.7,
    )
    p_a3 = insert_para_after(
        p_a2._p,
        doc,
        "Normal",
        [
            ("b", "참고 (형식 증명과 경험적 검증의 분리 및 실패 경계). "),
            "5.6절 실측치는 위 증명과 별개의 경험 검증이다: 정상 60,000 사이클(δmax = 0, θctrl = 0.85) 실측 최대 1.6998–1.7000 ms는 Case 1 해석 상한 θctrl w1 = 1.7000 ms와 일치한다. 조건 (i) 위반(δmax = 0.20, θctrl = 0.85) 시 이론 위반치 (0.85/0.80)×2.0 = 2.125 ms(표 15D 실측 2.119 ms, 0.44–0.49% 미스)가 발생한다. 또한 미보정 식 (6) 인과적 DVFS(조건 (iv) 위반, δmax = 0.20)에서는 적대적 교차 노드 잡음(자기 −20% + 타 노드 +20%) 시 이론 최악 로컬 지연이 0.96 w1/0.80 + Tw = 2.42 ms > w1에 달할 수 있으므로(표 15D 무작위 36,000 사이클 실측 ≤1.995 ms와 구분), 형식 보장을 위해서는 조건 (iv-b)(Type 1 DVFS 비활성화: congested_edge 보상 손실 0, R = −20.90, maxT1 = 1.9946 ms) 또는 (iv-c)가 필수적이다. 조건 (i)–(iv) 외부에서는 0% 보장이 불가하며 초과폭 최소화 폴백으로 동작한다.",
        ],
        font_pt=8.7,
    )

    p_app_b = insert_para_after(p_a3._p, doc, "Heading 1", "부록 B. 재현 프로토콜 및 전체 10-시드 Ablation 통계 (표 A1)", font_pt=11.0, bold_all=True)
    p_b1 = insert_para_after(
        p_app_b._p,
        doc,
        "Normal",
        [
            ("b", "구현 및 평가 프로토콜: "),
            "(1) 환경: Python 3.12.3, PyTorch 2.15.0+cu132(CUDA 13.2), Gymnasium 1.4.0, NumPy 2.5.4; Xeon Gold 6230(2.10 GHz, 40 스레드, 62 GiB), RTX 3060(12 GB); 1-스텝 워밍업 후 torch.set_num_threads(4) 단독 타이밍. (2) 인코딩: 9차원 상태를 STATE_NORM = [800, 0.25, 100, 300, 1000, 10, 30, 10, 1]로 정규화 후 클래스 마스크(vnorm > 0.85 T1, 0.50 < vnorm ≤ 0.85 T2) 기반 3차원 cctx(t)와 m/(M − 1) 결합 → 13차원 입력. (3) 신경망: D3QN 13→256→256(LN+ReLU), Value 256→128→1, Advantage 256→128→5(136,966 파라미터), SmoothL1, Adam(lr = 5×10⁻⁴, clip 5.0), 버퍼 20,000, 배치 64(매 2스텝), 매 8 ep 타깃 동기화, ε 1.0→0.02(0.980/ep). GCL-PPO는 분리 Actor(lr = 3×10⁻⁴, 최종 가중치 ×0.1·편향 0)·Critic(5×10⁻⁴), 4 ep 롤아웃(4 epochs, mb 32, clip 0.20, GAE 0.95, KL 0.03; 1,000-ep는 선형 LR 5% 감쇠·엔트로피 0.05→0.005·리턴 정규화 추가). (4) 시드·체크포인트: 10개 시드 {42, 100, 2024, 7, 123, 2025, 314, 999, 512, 77}, 학습 시드 = seed×1000+ep, 평가는 검증 선별 없는 고정 최종 ep = 250 가중치로 30 CRN 에피소드(10000+100i+ep) 수행; 식 (17) 동률 = NumPy argmin 최소 인덱스. 표 A1은 10-시드 Ablation 쌍체 통계를 수록한다.",
        ],
        font_pt=8.7,
    )
    p_ta1_cap = insert_para_after(
        p_b1._p,
        doc,
        "Normal",
        "표 A1. 10-시드 완전 Ablation 쌍체 통계 상세 (GCL-D3QN Proposed 13d/5a vs. 각 변형, default 및 congested_edge; n = 10, df = 9)",
        font_pt=8.4,
        bold_all=True,
    )
    ta1_rows = [
        ["default (제안 기법 중앙값 Rep = -2.96; 평균 = -3.36±0.92)", "", "", "", "", "", ""],
        ["vs. Vanilla D3QN (평면 70)", "-11.64", "+8.33 [+6.89, +9.77]", "<0.0001 / 0.0020", "+4.14", "10/10", "-16.58%p (<0.0001)"],
        ["vs. DQN (평면 70)", "-11.91", "+8.90 [+5.67, +12.12]", "0.0002 / 0.0020", "+1.97", "10/10", "-15.91%p (0.0011)"],
        ["vs. DDQN (평면 70)", "-11.82", "+9.28 [+6.72, +11.84]", "<0.0001 / 0.0020", "+2.59", "10/10", "-18.30%p (0.0001)"],
        ["vs. GCL-PPO (250 ep)", "-10.81", "+7.35 [+6.73, +7.97]", "<0.0001 / 0.0020", "+8.45", "10/10", "-3.08%p (0.0004)"],
        ["vs. CNC-Only (No RL)", "-5.97", "+2.55 [+1.88, +3.22]", "<0.0001 / 0.0020", "+2.73", "10/10", "-9.11%p (<0.0001)"],
        ["vs. CNC-2Pass (Iter. BR)", "-4.11", "+0.74 [+0.12, +1.36]", "0.0247 / 0.0840", "+0.85", "9/10", "-4.19%p (<0.0001)"],
        ["vs. +Global Mean (19-dim)", "-3.03", "-0.22 [-0.80, +0.37]", "0.4237 / 1.0000", "-0.27", "5/10", "+0.54%p (0.3541)"],
        ["vs. w/o Class Ctx (10-dim)", "-3.00", "-0.09 [-0.70, +0.53]", "0.7589 / 0.4316", "-0.10", "7/10", "+0.31%p (0.5979)"],
        ["vs. w/o Det. EEE (10-act)", "-3.38", "-0.01 [-0.60, +0.59]", "0.9832 / 0.1602", "-0.01", "8/10*", "+0.06%p (0.9108)"],
        ["vs. w/o Shielded Mask", "-3.17", "-0.13 [-0.65, +0.40]", "0.5943 / 0.1934", "-0.17", "8/10", "+0.22%p (0.6590)"],
        ["vs. w/o Coop (α = 0)", "-3.03", "-0.26 [-0.88, +0.36]", "0.3609 / 0.4922", "-0.30", "4/10", "+0.48%p (0.4310)"],
        ["congested_edge (제안 기법 중앙값 Rep = -16.37; 평균 = -17.77±3.25)", "", "", "", "", "", ""],
        ["vs. CNC-Only (No RL)", "-23.29", "+5.49 [+3.31, +7.66]", "0.0003 / 0.0020", "+1.80", "10/10", "-15.11%p (<0.0001)"],
        ["vs. CNC-2Pass (Iter. BR)", "-22.17", "+4.30 [+2.13, +6.47]", "0.0015 / 0.0039", "+1.42", "9/10", "-11.95%p (0.0003)"],
        ["vs. GCL-PPO (250 ep)", "-62.56", "+47.86 [+29.27, +66.45]", "0.0003 / 0.0020", "+1.84", "10/10", "-39.32%p (0.0003)"],
        ["vs. +Global Mean (19-dim)", "-17.82", "+0.31 [-0.86, +1.47]", "0.5627 / 0.4922", "+0.19", "6/10", "-0.34%p (0.8016)"],
        ["vs. w/o Class Ctx (10-dim)", "-18.08", "+0.57 [-1.08, +2.22]", "0.4544 / 0.3223", "+0.25", "7/10", "-0.98%p (0.5585)"],
        ["vs. w/o Det. EEE (10-act)", "-18.74", "+1.19 [-0.95, +3.32]", "0.2395 / 0.1602", "+0.40", "8/10*", "-1.49%p (0.4624)"],
        ["vs. w/o Shielded Mask", "-18.44", "+0.97 [-0.58, +2.51]", "0.1898 / 0.1602", "+0.45", "7/10", "-1.85%p (0.1215)"],
        ["vs. w/o Coop (α = 0)", "-19.60", "+1.52 [-1.19, +4.22]", "0.2373 / 0.2754", "+0.40", "7/10", "-3.07%p (0.2013)"],
    ]
    ta1_new = build_mdpi_table_after(
        p_ta1_cap._p,
        doc,
        headers=["Ablation 비교 (제안 vs.)", "변형 중앙값", "Rep Δ [95% CI]", "pt / 정확한 pW", "Cohen's d", "Rep 승수", "T2M Δ (pt)"],
        rows=ta1_rows,
        col_widths_in=[1.55, 0.58, 1.32, 1.05, 0.58, 0.55, 1.07],
        font_pt=6.3,
        subhdr_rows={0, 12},
        center_cols={1, 2, 3, 4, 5, 6},
    )
    insert_para_after(
        ta1_new._tbl,
        doc,
        "Normal",
        "*vs. w/o Det. EEE(10-act): 모델링된 NIC EEE% 기준 default(+2.48%p) 및 congested_edge(+13.52%p) 모두 10/10 전승(pW = 0.0020). 개별 구성요소 Ablation(7–11행, 16–20행)은 n = 10에서 단독 α = 0.05 미달이므로 불확실성과 함께 보고함.",
        font_pt=8.0,
    )

    # 10. Abbreviations Table [T29]
    for row in T[29].rows:
        for ci in (0, 2):
            k = row.cells[ci].text.strip()
            if k == "IPDV":
                _format_cell_text(row.cells[ci], "ICDV", font_pt=7.0, bold=False)
                _format_cell_text(row.cells[ci + 1], "Inter-Cycle Delay Variation (RFC 3393-Inspired)", font_pt=7.0, bold=False)
            elif k == "SOTA":
                _format_cell_text(row.cells[ci], "GPS", font_pt=7.0, bold=False)
                _format_cell_text(row.cells[ci + 1], "Generalized Processor Sharing", font_pt=7.0, bold=False)
            elif k == "WCET":
                _format_cell_text(row.cells[ci], "WC-MEC", font_pt=7.0, bold=False)
                _format_cell_text(row.cells[ci + 1], "Work-Conserving Mobile Edge Computing", font_pt=7.0, bold=False)
            elif k == "":
                _format_cell_text(row.cells[ci], "WCET", font_pt=7.0, bold=False)
                _format_cell_text(row.cells[ci + 1], "Worst-Case Execution Time (RTOS Certification)", font_pt=7.0, bold=False)

    tmp_path = OUT_DOCX.with_suffix(".tmp.docx")
    doc.save(str(tmp_path))

    img_swap = {
        "word/media/image1.png": FIG_DIR / "fig1_system_architecture_gcl.png",
        "word/media/image2.png": FIG_DIR / "fig2_default_multimetric.png",
        "word/media/image3.png": FIG_DIR / "fig3_cross_scenario_performance.png",
        "word/media/image4.png": FIG_DIR / "fig4_training_convergence.png",
        "word/media/image5.png": FIG_DIR / "fig5_ablation_and_sensitivity.png",
        "word/media/image6.png": FIG_DIR / "fig6_s4_minlp_oracle.png",
        "word/media/image7.png": FIG_DIR / "fig7_s6_robustness.png",
    }
    with zipfile.ZipFile(tmp_path, "r") as zin, zipfile.ZipFile(OUT_DOCX, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename in img_swap:
                zout.writestr(item, img_swap[item.filename].read_bytes())
            else:
                zout.writestr(item, zin.read(item.filename))
    tmp_path.unlink()
    print(f"[OK] Built Korean v7 manuscript -> {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
