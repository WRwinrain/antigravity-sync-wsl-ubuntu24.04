"""
Build TSN_GCL_D3QN_Sensors_Draft_en_v7.docx from TSN_GCL_D3QN_Sensors_Draft_en_v5.docx.
Resolves all Major (1-7) and Minor (1-8) comments in v6_MDPI_Sensors_Review.md under Strategy A + Option A:
  - Major 1: Physical Lindley B_edge(t) vs virtual residual backlog proxy Q_m(t), dual u=0/u>0 paths + 10-seed Lindley/Q(0) check
  - Major 2: Complete Proposition 1 Conditions (i)-(iv) + pure algebraic Appendix A proof separated from Table 15D empirical check
  - Major 3: Aggregated Type 1 PLC gateway frame, ROI-tile parallel Type 2 offloading, explicit omitted fusion assumption + merge check
  - Major 4: Sensor-NIC idle-energy vs total sensor energy (+2.2-20.5% trade-off) in Abstract/Conclusions + E_tot vs Psi_eee + worked breakdown
  - Major 5: Clear hierarchical co-design (upper D3QN u_m only vs lower deterministic CNC) + 2x2 role-separation synergy verification
  - Major 6: Relaxed MDPI "available upon reasonable academic request" Data Availability + inline 1-cycle order & checkpoint policy (no new appendix)
  - Major 7: Per-M training clarity + honest cross-M zero-shot transfer diagnostic + single-hop / non-WCET scope
  - Minor 1-8: ICDV/PDV, P1<->Rep mapping, 9-D state vs 13-D policy input, improved v7 Fig 1 & Fig 5, tightened prose to keep <= 36 pages.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import shutil
import zipfile

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path("/home/winrain/projects/mynetsim")
SRC_DOCX = ROOT / "paper_old/TSN_GCL_D3QN_Sensors_Draft_en_v5.docx"
OUT_DOCX = ROOT / "TSN_GCL_D3QN_Sensors_Draft_en_v7.docx"
FIG_DIR = ROOT / "paper_figures/out_v7"
V6_JSON = ROOT / "result_scenarios/20261228_v6_validation/v6_validation_report.json"
V7_JSON = ROOT / "result_scenarios/20261228_v7_validation/v7_validation_report.json"

FONT_NAME = "Palatino Linotype"


def clear_para(p) -> None:
    p_el = p._p
    for child in list(p_el):
        if child.tag != qn("w:pPr"):
            p_el.remove(child)


def set_para_text(p, parts) -> None:
    """parts: str or list of str | (style_flags, text) where style_flags in {'b','i','bi','sub','sup'}."""
    clear_para(p)
    if isinstance(parts, str):
        parts = [parts]
    for item in parts:
        if isinstance(item, str):
            r = p.add_run(item)
        else:
            flag, txt = item
            r = p.add_run(txt)
            if "b" in flag:
                r.bold = True
            if "i" in flag:
                r.italic = True
            if flag == "sub":
                r.font.subscript = True
            elif flag == "sup":
                r.font.superscript = True


def insert_para_after(anchor_el, doc: Document, style_name: str, parts):
    new_p_el = OxmlElement("w:p")
    anchor_el.addnext(new_p_el)
    from docx.text.paragraph import Paragraph
    p = Paragraph(new_p_el, doc._body)
    p.style = style_name
    set_para_text(p, parts)
    return p


def _set_cell_margins(cell, top=40, bottom=40, left=60, right=60):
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
    p.paragraph_format.line_spacing = 1.05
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

    # Move table XML directly after anchor_el
    anchor_el.addnext(tbl._tbl)

    # Table-level clean MDPI borders (top/bottom 12 = 1.5pt, insideH subtle) + full width
    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="10465" w:type="dxa"/>'))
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

    # Header row
    hdr_tr = tbl.rows[0]._tr
    trPr = hdr_tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))
    for ci, h_txt in enumerate(headers):
        cell = tbl.rows[0].cells[ci]
        if col_widths_in:
            cell.width = Inches(col_widths_in[ci])
        _set_cell_margins(cell, top=32, bottom=32, left=48, right=48)
        _set_cell_shading(cell, "EBF1F6")
        _set_cell_borders(cell, top=("single", "12", "1F2937"), bottom=("single", "8", "1F2937"))
        align = WD_ALIGN_PARAGRAPH.CENTER if ci in center_cols else WD_ALIGN_PARAGRAPH.LEFT
        _format_cell_text(cell, h_txt, font_pt=font_pt, bold=True, align=align)

    # Body rows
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
            _set_cell_margins(merged, top=26, bottom=26, left=48, right=48)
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
            _set_cell_margins(cell, top=18, bottom=18, left=44, right=44)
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


def fix_equation_tables(doc: Document, total_w: int = 7857, num_w: int = 580, tbl_ind: int | None = 2608) -> int:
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
        # Fix empty <m:sup/> inside <m:nary> so LibreOffice/Word doesn't draw a placeholder box above Sigma
        for nary in t_el.findall(f".//{{{M}}}nary"):
            sup = nary.find(f"{{{M}}}sup")
            if sup is not None and not "".join(sup.itertext()).strip():
                naryPr = nary.find(f"{{{M}}}naryPr")
                if naryPr is not None and naryPr.find(f"{{{M}}}supHide") is None:
                    sh = OxmlElement("m:supHide")
                    sh.set(f"{{{M}}}val", "1")
                    naryPr.append(sh)
        # Scale OMML font size cleanly for MS Word (8pt for extra-long >=90 chars, standard 9pt otherwise)
        eq_len = len("".join(om.itertext()))
        sz_val = "16" if eq_len >= 90 else "18"
        for rpr in om.findall(".//" + qn("w:rPr")):
            for tag in ("w:sz", "w:szCs"):
                el = rpr.find(qn(tag))
                if el is None:
                    el = OxmlElement(tag)
                    rpr.append(el)
                el.set(qn("w:val"), sz_val)
        # Set paragraph-level pPr/rPr/sz (critical for LibreOffice StarMath base font sizing!)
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
        for tag in ("w:tblW", "w:tblLayout", "w:tblInd"):
            for old in list(tblPr.findall(qn(tag))):
                tblPr.remove(old)
        tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_w}" w:type="dxa"/>'))
        if tbl_ind is not None:
            tblPr.append(parse_xml(f'<w:tblInd {nsdecls("w")} w:w="{tbl_ind}" w:type="dxa"/>'))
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
                    for old in list(tcPr.findall(qn("w:tcMar"))):
                        tcPr.remove(old)
                    tcPr.append(
                        parse_xml(
                            f'<w:tcMar {nsdecls("w")}>'
                            '<w:left w:w="10" w:type="dxa"/><w:right w:w="10" w:type="dxa"/>'
                            '</w:tcMar>'
                        )
                    )
        fixed += 1
    return fixed


def widen_col0_table(tbl, add_dxa: int = 260) -> None:
    """Widen column 0 slightly (e.g. Table 9 Scenario names) borrowing evenly from numeric columns."""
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

    # Remove rogue <w:bidi/> from <w:sectPr> inherited from v5 template so all tables & equations render LTR!
    for sectPr in doc.element.body.findall(".//" + qn("w:sectPr")):
        for bidi_el in list(sectPr.findall(qn("w:bidi"))):
            sectPr.remove(bidi_el)

    # Fix equation table tblGrid/tcW so all 17 equations render unclipped across the full text column!
    eq_fixed = fix_equation_tables(doc, total_w=7857, num_w=620, tbl_ind=2608)
    print(f"Fixed equation table grids: {eq_fixed}")

    # Capture references to original paragraphs & tables BEFORE any insertions shift indices!
    P = list(doc.paragraphs)
    T = list(doc.tables)

    # -------------------------------------------------------------------------
    # 0. Update OMML Equations (10) [T12] and (14) [T16]: IPDV -> ICDV
    # -------------------------------------------------------------------------
    c10 = replace_omml_text(T[12], "IPDV", "ICDV")
    c14 = replace_omml_text(T[16], "IPDV", "ICDV")
    print(f"OMML IPDV->ICDV replacements: Eq(10)={c10}, Eq(14)={c14}")

    # -------------------------------------------------------------------------
    # 1. Abstract & Keywords (P5, P6)
    # -------------------------------------------------------------------------
    set_para_text(
        P[5],
        [
            ("b", "Abstract: "),
            "Industrial Internet of Things (IIoT) networks concurrently carry hard real-time control, bursty vision, and condition-monitoring sensor traffic over shared wired deterministic links. Local execution overwhelms vision sensors, best-effort mobile edge computing (MEC) disrupts control loops, and myopic centralized network controllers (CNC-Only) neglect MEC contention externalities and inter-cycle queues. We propose GCL-D3QN, a hierarchical Time-Sensitive Networking (TSN) Gate Control List (GCL)-aware co-design framework that decouples upper-layer offloading learning from deterministic lower-layer TSN-MEC enforcement: a compact 13-dimensional policy network (encoding a 9-dimensional Markov state plus 3-dimensional class context and node index) uses Dueling Double DQN to select only five discrete offloading ratios per node (14× per-node reduction from 70; factored joint space 70^M → 5^M), while a deterministic CNC layer enforces a Type 1 safety shield, IEEE 802.1Qbv egress slot mapping, parallel-slack dynamic voltage and frequency scaling (DVFS), and deterministic IEEE 802.3az Energy-Efficient Ethernet (EEE) dispatch. Evaluated in a single-hop simulation across five per-M independently trained scenarios (M = 15–30) over ten seeds against seven online baselines and a small-scale restricted single-cycle MINLP oracle (M = 10), GCL-D3QN achieves 0.00% observed Type 1 deadline misses across all nominal scenarios within the bounded operating envelope characterized in Proposition 1, outperforms CNC-Only on 49/50 seed–scenario pairs with 22.2–44.0% fewer vision misses (exact Wilcoxon pW ≤ 0.0039), beats 2-pass CNC on 47/50 pairs in vision misses (42/50 in reward; statistically significant on 2/5 presets in pW and tied on strict_deadline), and runs in 1.62–2.24 ms on a workstation CPU (240× faster than the M = 10 restricted MINLP oracle). Relative to the no-EEE baseline, deterministic EEE sustains 81.9–90.7% modeled sensor-NIC idle-energy savings (79.2–85.8% under detailed 5GBASE-T LPI transitions), while moderating offloading trades +2.2–20.5% higher total sensor energy versus CNC-Only (−77.6% vs. Local-Only). Ten-seed frame-level MTU/guard-band, causal-DVFS, work-conserving MEC, physical Lindley device-queue, merge-overhead, and 2×2 role-separation checks confirm co-design robustness within the modeled single-hop scope.",
        ],
    )
    set_para_text(
        P[6],
        [
            ("b", "Keywords: "),
            "Industrial Internet of Things (IIoT); sensor networks; Time-Sensitive Networking (TSN); IEEE 802.1Qbv; vision sensors; hierarchical cross-layer co-design; Energy-Efficient Ethernet (EEE); mobile edge computing (MEC); Dueling Double DQN (D3QN)",
        ],
    )

    # -------------------------------------------------------------------------
    # 2. Section 1: Introduction (P9–P15) — tightened to avoid Related Work repetition
    # -------------------------------------------------------------------------
    set_para_text(
        P[10],
        "Existing single-layer, offline, or myopic schemes fail to balance these coupled constraints. Local-only execution on 2.0 GHz sensor SoCs incurs 99.8% vision misses (35.0 ms mean) and 0.389 J/cycle drain; best-effort (BE) MEC offloading (Decoupled) [10,11] causes 100% Type 1 control misses under FIFO contention; offline TSN/TSN-MEC optimizers [12–22] cannot adapt per 10 ms hypercycle (~359 ms even for an M = 10 restricted single-cycle oracle); flat 70-action DRL (Vanilla D3QN) [23–27] degrades TSN compliance (71.1–90.4%) while recent TSN-DRL studies [28–31] omit wired parallel-slack DVFS, IEEE 802.3az EEE, Lindley queues, or bounded safety shields; and myopic rule-based CNC-Only or 2-pass CNC-2Pass controllers ignore inter-cycle MEC carry-over backlog (Bedge), inflating vision misses (20.7–61.5% for CNC-Only).",
    )
    set_para_text(
        P[11],
        "We therefore propose GCL-D3QN, a hierarchical cooperative co-design framework for wired IIoT sensor networks. Clarifying the term 'joint scheduling and offloading', GCL-D3QN does not train a monolithic DRL agent over GCL slots, DVFS, or EEE; instead, our contribution lies in cross-layer state coupling, hierarchical role separation between a learned offloading planner (upper 5-action D3QN selecting um only) and deterministic TSN-MEC enforcement (lower CNC enforcing Type 1 shielding, egress slot mapping, DVFS, and EEE), and multi-fidelity physical verification:",
    )
    set_para_text(
        P[12],
        [
            ("b", "Unified 9-D Cross-Layer MDP with Explicit Modeling Boundaries: "),
            "We couple 2-state Markovian vision bursts, a physical Lindley inter-cycle MEC compute queue (Bedge), a virtual residual congestion/retry state (Qm), parallel-slack DVFS, sensor-side 5GBASE-T EEE LPI (explicitly separating NIC idle savings from total sensor energy), and a cycle-level Inter-Cycle Delay Variation metric (ICDV, inspired by IETF RFC 3393 [32]) into a 9-D MDP state linking Problem (P1) to episode metric Rep.",
        ],
    )
    set_para_text(
        P[13],
        [
            ("b", "Hierarchical Co-Design & Bounded-Envelope Safety Shield (Proposition 1): "),
            "Upper 5-action cooperative Shielded Double-Q offloading (13-D policy input, 136,966 params, 14× per-node reduction from 70, factored joint space 70^M → 5^M, αcoop = 0.15) pairs with deterministic CNC control (Proposition 1 formal bounded-envelope Type 1 zero-miss conditions, soft-packing slot mapper s*(um), deterministic EEE em* = 1, and slack DVFS), achieving O(M log M + M(|Sshared| + dh²)) complexity and 1.62–2.24 ms workstation CPU inference (P99 2.08–2.83 ms).",
        ],
    )
    set_para_text(
        P[14],
        [
            ("b", "Uniform Ten-Seed Statistical Protocol & Stronger Baselines: "),
            "Across five per-M independently trained presets (M = 15–30) and ten seeds (50 seed–scenario pairs), we pair independent seed-level paired t-tests (n = 10, df = 9, 95% CI), Holm-adjusted pseed,Holm, and exact two-sided Wilcoxon tests (pW,seed min 0.00195) with two-regime 10-seed ablations (reporting non-significant individual deltas transparently), CNC-2Pass, 10-seed 1,000-ep tuned GCL-PPO [33,34], and a restricted single-cycle M = 10 MINLP oracle.",
        ],
    )
    set_para_text(
        P[15],
        [
            ("b", "ICDV Basin Diagnosis & Multi-Fidelity Verification Suite: "),
            "We isolate why on-policy GCL-PPO remains trapped in the Type 3 ICDV basin under Eq. (5) across 10/10 seeds even at 4× budget, verify rank-1 robustness under 10-seed retrained work-conserving MEC (WC-MEC, Table 14), and validate analytical surrogates against 10-seed frame-level Ethernet MTU/guard-band/gate-closure, 5GBASE-T LPI transition/refresh, deployable causal-DVFS, compound safety, physical Lindley device queues, partial-offloading merge overhead, and 2×2 role-separation checks (Table 15).",
        ],
    )

    # -------------------------------------------------------------------------
    # 3. Section 2: Related Work (P25, P26, T1, P27)
    # -------------------------------------------------------------------------
    set_para_text(
        P[25],
        "Three recent DRL works closely border our joint TSN-MEC scope, making a direct contrast essential. First, Xu et al. [27] (D3QN-MPCOS) studied multi-priority computation offloading over interference-limited industrial wireless links using flat D3QN; because it targets wireless channel contention rather than wired IEEE 802.1Qbv TAS switches, it omits deterministic egress slot packing, inter-cycle Lindley MEC queues, wired IEEE 802.3az EEE, and a hard real-time safety shield. Second, Huang et al. [30] applied D3QN to industrial TSN-5G deterministic computation and networking scheduling, coupling wireless-TSN queue mapping with offloading, but did not consider wired 5GBASE-T GCL sub-slot serialization, parallel-slack local DVFS, EEE idle sleep, or multi-cycle MEC queue carry-over. Third, Yao et al. [31] proposed a hierarchical multi-agent DDPG scheme (FA-DORS) for fairness-aware mixed-criticality offloading in TSN-assisted industrial edge computing; while sharing our hierarchical motivation, FA-DORS targets single-cycle fairness without inter-cycle Lindley compute backlogs, wired DVFS/EEE co-design, or a bounded-envelope zero-violation CNC shield. Building on formal shielded reinforcement learning [53], Riel et al. [54] demonstrated in wireless O-RAN slicing that decoupling DRL planning from a constrained recursive-least-squares safety net (H-RLS) enforces zero URLLC SLA violations alongside energy savings. Extending this hierarchical safety-separation principle to wired deterministic IIoT sensor networks, Table 1 contrasts GCL-D3QN against prior literature categories.",
    )
    replace_existing_table(
        T[1],
        doc,
        headers=[
            "Literature Category / Study",
            "Wired 802.1Qbv GCL",
            "Partial Offload & MEC Queue",
            "Safety Shield & Slot Mapper",
            "Parallel DVFS & 802.3az EEE",
            "Online Runtime (≤10 ms)",
        ],
        rows=[
            ["Offline TSN ILP/SMT & GA [15,16,18,36]", "○ (Static/GA)", "×", "○ / △ (Offline)", "×", "× (Hundreds ms–min)"],
            ["Model / Game / Metaheuristic TSN-MEC [19–22,39]", "○ (GCL/No-Wait)", "△ (Binary/Periodic)", "△ (Static/Decomp.)", "×", "× / △ (Offline/Iter.)"],
            ["Network-Only DRL for TSN/TAS [28,29,51,52]", "○ (Dynamic/MH-DQN)", "×", "△ (Action Mask)", "×", "○ (Online)"],
            ["TSN-5G / TSN-MEC DRL [30,31]", "△ (TSN-5G/Queue Map)", "○ (Offload/No Lindley)", "△ (Hierarchical/Fair)", "×", "○ (Online)"],
            ["Industrial Multi-Priority / Ind. 5.0 Offload [4,25,27]", "× (Wireless/IEC)", "○ (Single-Step)", "× (Flat/Graph)", "△ (RF/Weighted E)", "○ (<1 ms)"],
            ["MEC Partial Offload & DVFS [26,42–44]", "× (Wireless/BE)", "○ (Partial/Multi-Task)", "×", "△ (DVFS Only)", "○ / △"],
            ["Hierarchical / Safety-Net / FL DRL [45,49,50,54]", "× (V2X/FL/O-RAN)", "△ (Domain-Specific)", "△ (RLS Net in [54])", "△ (RF/RU Power)", "○"],
            ["Shaped / Predictive IEEE 802.3az EEE [7,8]", "× (RT Ethernet)", "×", "×", "△ (EEE Only)", "○"],
            ["GCL-D3QN (Proposed, 13-dim / 5-Action)", "○ (Egress GCL)", "○ (Lindley Queue)", "○ (Prop. 1 + CNC)", "○ (DVFS + Det. EEE)", "○ (1.62–2.24 ms)"],
        ],
        col_widths_in=[1.85, 0.95, 1.00, 1.00, 0.95, 0.95],
        font_pt=6.7,
        bold_rows={8},
        center_cols={1, 2, 3, 4, 5},
    )
    set_para_text(
        P[27],
        "*Grading criteria per column: ○ = explicitly formulated and evaluated for wired TSN-MEC; △ = partially addressed, wireless/5G-coupled, single-step only, or covering one sub-mechanism (e.g., DVFS or EEE alone); × = not explicitly addressed in the cited formulation (does not imply incompatibility). Controlled online baselines and the restricted MINLP oracle are detailed in Section 5.1 (Table 7).",
    )

    # -------------------------------------------------------------------------
    # 4. Section 3: System Model & Problem Formulation (P28–P45)
    # -------------------------------------------------------------------------
    set_para_text(
        P[30],
        "Figure 1 illustrates the single-hop star-aggregated wired deterministic IIoT sensor network comprising M heterogeneous industrial sensor end devices (iEDs, local SoC flocal = 2.0 GHz), an IEEE 802.1Qbv TSN switch [12], an IEEE 802.1Qcc CNC, and an industrial MEC server (Fedge ∈ [38, 90] GHz). To remove ambiguity regarding link contention and gate placement, the physical topology separates two link stages: (i) M dedicated point-to-point IEEE 802.3bz 5GBASE-T access links [6] connecting each sensor NIC to a dedicated TSN switch ingress port (EEE-capable at both ends, zero inter-sensor contention), and (ii) a single shared 5GBASE-T switch-to-MEC egress port (B = 5.0 Gbps, Rlink = 625,000 B/ms = 625 KB/ms under SI decimal 1 KB = 1,000 B = 8,000 bits, Dprop = 0.05 ms) where the IEEE 802.1Qbv Time-Aware Shaper (TAS) and Gate Control List (GCL) operate across priority queues (PCP 7 for Type 1, PCP 3–5 for Type 2, PCP 0–1 for Type 3). Each Tcycle = 10.0 ms GCL hypercycle partitions this shared egress port into ten sub-slots of duration Tslot = 1.0 ms: Slots 0–1 form a contiguous 0–2 ms Protected Window reserved exclusively for Type 1 hard real-time (RT) control traffic, Slots 2–8 (Sshared = {2, …, 8}) serve as dynamic shared offloading windows for Type 2/3 traffic, and Slot 9 serves as an inter-hypercycle guard/maintenance window preventing residual Slot 8 spillover from intruding into the next hypercycle's Slot 0.",
    )
    set_para_text(
        P[31],
        "To preserve real-time causality with Type 1's 2.0 ms hard deadline, the CNC leverages isochronous time-triggered sensing schedules to execute Look-Ahead Pipelined Synthesis at the end of cycle t − 1 using compact IEEE 802.1Qcc cycle-t reservation metadata (predicted payload, arrival offset, residual backlog, and current Bedge; <64 B/node, <0.01% of 5 Gbps), pre-loading the switch egress GCL and local iED dispatch commands (um*, em*, feff,m) before t = 0 (Figure 1b). Because Type 2/3 tasks can span beyond one 10 ms hypercycle (10–20 ms vision deadlines), cycle-t state updates for Bedge(t), Qm(t), and prior-cycle completion τtot,m(t − 1) rely on the CNC's deterministic analytical state estimator from cycle t − 1 dispatch rather than waiting for physical Type 2/3 task completion. With isolated 4-thread workstation inference time Δinfer = 1.62–2.24 ms (P99 2.08–2.83 ms, >70% P99 margin within 10 ms), synthesis completes well ahead of cycle start. Ideal look-ahead, clock synchronization, causal DVFS under payload noise, and semi-static GCL freezing are explicitly tested in Section 5.6.",
    )
    set_para_text(
        P[33],
        "Figure 1. (a) Wired deterministic IIoT topology separating M dedicated EEE-capable 5GBASE-T access links from the shared 5GBASE-T switch–MEC egress port (solid: data plane; dashed: control/state; dotted: inter-cycle MEC feedback), and hierarchical GCL-D3QN co-design (upper 5-action D3QN selecting um only from 13-D policy inputs vs. lower deterministic CNC layer); (b) look-ahead pipelined synthesis (Δinfer = 1.62–2.24 ms ≪ 10 ms) and 10 ms IEEE 802.1Qbv egress GCL hypercycle.",
    )
    set_para_text(
        P[35],
        "Separating standard timing bounds [55,56] from assumed representative simulation parameters (Table 2), we partition the M sensors into disjoint classes ℳ1, ℳ2, and ℳ3 (|ℳ1| + |ℳ2| + |ℳ3| = M) with cycle workload Wm = Tm · Cm (Mcycles). Type 1 (m ∈ ℳ1, w1 = 2.0 ms fixed per industrial motion-control standards [55,56]; assumed payload 16–44 KB, Cm = 0.12 Mcycles/KB) models a cell-level PLC gateway aggregating multi-axis servo, force-torque, and high-rate diagnostic streams into one deterministic gateway transfer (not a single-axis control packet; local time 0.96–2.64 ms at 2.0 GHz straddles w1). Type 2 (m ∈ ℳ2, assumed 180–480 KB nominal, capped at 600 KB under 1.25× 2-state Markov bursts [penter = 0.20, pstay = 0.65, 36.4% stationary, ~2.86-cycle mean run], 10–20 ms bounded deadlines) models GigE Vision optical inspection executing data-parallel ROI-tile / multi-crop defect CNNs (32–108 Mcycles): partitioning independent spatial ROI tiles across the five discrete offloading levels um ∈ {0, 0.25, 0.50, 0.75, 1.0} justifies parallel local and MEC inference in Equation (7). Modeling assumption: ROI tile-splitting overhead, compact pass/fail/bounding-box verdict downlink (<256 B, <1 μs at 5 Gbps), and final result-fusion delay are idealized to zero in Equation (7); Section 5.6 (Table 15, Block E) explicitly stress-tests non-zero split/fusion overheads τmerge ∈ {0.5, 1.0, 1.5} ms. Type 3 (m ∈ ℳ3, assumed 50–200 KB, 50–100 ms soft deadlines) models vibration, acoustic, and thermal condition monitoring finishing locally in 3.12 ms on average.",
    )
    set_para_text(
        P[36],
        "Table 2. Heterogeneous IIoT sensor traffic classes: standard timing criticality vs. assumed representative simulation workloads and partitioning scope.",
    )
    replace_existing_table(
        T[2],
        doc,
        headers=[
            "Traffic Class",
            "Application Unit (PCP)",
            "Mix",
            "Tm (KB)",
            "Cm (Mc/KB)",
            "wm (ms)",
            "vm",
            "am (ms)",
            "Standard vs. Assumed Scope",
        ],
        rows=[
            [
                "Type 1 (Hard RT)",
                "Aggregated multi-axis PLC gateway (PCP 7)",
                "20%",
                "16–44",
                "0.12",
                "2.0 (fixed)",
                "300",
                "0.0–1.0",
                "Std: wm [55,56]. Assumed: gateway payload, Cm, am.",
            ],
            [
                "Type 2 (Bounded)",
                "GigE Vision ROI-tile parallel AI (PCP 3–5)",
                "50%",
                "180–480 (1.25×, ≤600)",
                "0.18",
                "10.0–20.0",
                "200",
                "0.0–6.0",
                "Std/Ind: wm. Assumed: ROI tiles, Cm, Markov burst, τmerge=0 (tested Table 15E).",
            ],
            [
                "Type 3 (Soft RT)",
                "Vibration/thermal telemetry (PCP 0–1)",
                "30%",
                "50–200",
                "0.05",
                "50.0–100.0",
                "100",
                "0.0–8.0",
                "Std: soft wm [55]. Assumed: Tm, Cm, am.",
            ],
        ],
        col_widths_in=[0.80, 1.10, 0.34, 0.78, 0.46, 0.56, 0.28, 0.48, 1.90],
        font_pt=6.3,
        center_cols={2, 4, 6},
    )

    set_para_text(
        P[37],
        "3.3. TSN GCL Latency, Virtual Device Backlog vs. Lindley MEC Queue, Causal DVFS, and ICDV",
    )
    set_para_text(
        P[38],
        "For data-parallel partial offloading um ∈ {0, 0.25, 0.50, 0.75, 1.0} and shared egress slot sm ∈ {2, …, 8} (Type 1 isolated in contiguous Protected Window Slots 0–1 [0, 2.0] ms with 75% per-slot load balancing and tclose = 2.0 ms), network delay is τnet,m = DGCL,wait,m + τtx,m + Dprop (zero when um = 0) via Equation (1) (optional 802.1AS jitter εsync ~ N(0, σsync²) shifts ameff = max(0, am + εsync); identical 0.10 pacing factor in GCL and BE modes). On the 5GBASE-T egress port (Rlink = 625,000 B/ms, SI 1 KB = 1,000 B), a 600 KB burst occupies 0.9600 ms payload-level, 0.9869 ms as 400 L2 1,500 B frames (+42 B L1/L2 OH; 0.9894 ms < 1.0 ms with 2.47 μs guard band), 0.9684 ms as 67 GigE Vision 9,000 B jumbo frames (+78 B OH), or 1.0112 ms (+11.2 μs overrun) as 410 UDP/IPv4/GVSP 1,500 B frames; Equation (1)'s 1.5·Om is therefore an analytical payload-level surrogate without IEEE 802.1Qbu frame preemption, validated against wire-level MTU/guard-band/strict-9ms models in Table 15A. Critically, our formulation separates two distinct inter-cycle queue variables: (a) Bedge(t) in Equation (3) is a physical arrival–service Lindley MEC compute queue (Mcycles); whereas (b) Qm(t) in Equation (2) is NOT a physical FIFO packet queue, but an exponentially decaying virtual residual congestion/retry backlog proxy (KB-equivalent, capped at 5,000 KB representing buffer-drop saturation) capturing device-level deadline-overflow pressure (20% unserved/retry carry-over upon miss with 0.50 persistence vs. 0.20 decay on timely completion). Importantly, Qm(t) is active across BOTH offloading and local-only decisions: when um > 0, 10% paced carry-over (0.10 Qm / Rlink) increases transmission time in Equation (1); when um = 0 (or um < 0.25), Qm(t) is NOT discarded—it instead induces local re-processing/buffering stall τstall,m = 0.04 Qm / flocal in Equation (7) (0.04 Mcycles/KB local serialization overhead). Section 5.6 (Table 15, Block E) explicitly validates Equation (2) against a textbook arrival–service physical Lindley device queue Qm(t + 1) = clip(Qm(t) + Tm − (wm/τtot,m)Tm, 0, 5000), non-zero initial backlogs Qm(0) ∈ {100, 300} KB, and high-persistence coefficients. Deterministic 1-cycle environment execution order (ensuring exact reproducibility): (1) observe pre-cycle 9-D state St (with Bedge(t), Qm(t), prior τtot,m(t − 1)); (2) execute D3QN + CNC dispatch (um*, sm*, em*); (3) simulate TSN egress GCL (Eq. 1); (4) allocate MEC capacity (Eq. 4–5); (5) apply parallel-slack DVFS (Eq. 6); (6) compute τtot,m, EEE LPI energy, ICDV, deadline-miss flags, and step rewards (Eq. 7–15); (7) update Qm(t + 1) (Eq. 2) and Bedge(t + 1) (Eq. 3); and (8) advance the 2-state Markov burst process for cycle t + 1.",
    )
    set_para_text(
        P[39],
        "At the MEC server, variables follow explicit physical units (Wm, Bedge in Mcycles; Fedge, fedge,m in GHz = Mcycles/ms; delays in ms) with cycle update order: (i) observe Bedge(t) at cycle start, (ii) serve cycle-t offloads, and (iii) update Bedge(t + 1) via the Lindley recursion in Equation (3) (pipeline efficiency ηedge = 0.92, cap 1.5·Fedge·Tcycle). Priority weights ρm ∈ {48.0, 2.5, 1.0} (Types 1/2/3) approximate strict real-time vs. Linux CFS weighted priority ratios to keep Type 1 edge service well below 2.0 ms. In the primary model (Equations (4)–(5)), active offloads (um > 0) share Fedge in proportion to ωm = um Wm ρm, while Type 1 executes on preemptive threads with zero carry-over queue wait (𝕀(m ∉ ℳ1) = 0); Type 1's aggregate compute demand averages 0.5–1.5% (worst-case 3.17% in strict_deadline) and is absorbed into the 8% capacity margin (1 − ηedge) of Equation (3). Because Equation (5) is non-work-conserving across heterogeneous task sizes and cancels um Wm, Table 3 contrasts it explicitly against a work-conserving non-canceling MEC sharing alternative (WC-MEC: Type 1 preemptively consumes W_T1/Fedge first, releasing remaining capacity 1 − t1,pre/Tcycle via pure-ρm Generalized Processor Sharing [GPS] to active Type 2/3 nodes and explicitly subtracting W_T1 from Equation (3)), which is retrained over all ten seeds in Section 5.6 (Table 14):",
    )
    set_para_text(
        P[40],
        "Equation (5)'s right-hand expansion cancels um Wm, creating (i) a multi-node vision congestion externality and (ii) ~24–41 ms Type 3 edge delay versus 3.12 ms locally. Local and offloaded branches execute in parallel: when τloc,base,m = (1 − um)Wm/flocal < τoff,m, DVFS scales feff,m down to 0.45 flocal (Equation (6): 0.2 ms floor, 0.96 wm cap), giving τloc,eff,m and local stall τstall,m = 𝕀(um < 0.25)·(0.04 Qm/flocal) inside τtot,m (Equation (7)). Under nominal look-ahead (δ = 0, σsync = 0), CNC computes exact τoff,m and feff,m causally before t = 0; under payload noise or drift, Equation (6) with realized τoff,m is an optimistic bound compared against deployable Causal-DVFS in Table 15C. To quantify cycle-to-cycle temporal stability without conflating task completion times with packet-pair one-way network delay in IETF RFC 3393 [32], we define a paper-specific, RFC 3393-inspired cycle-level metric—Inter-Cycle Delay Variation ICDVm(t) = |τtot,m(t) − τtot,m(t − 1)| (t ≥ 2)—strictly distinct from standard network IPDV and reported alongside pooled class-level P99 and Packet Delay Variation (PDV = P99 − P50 across all 1,200 completed cycles/seed per class).",
    )

    set_para_text(
        P[42],
        "Per-cycle sensor-node energy Etot,m = Elocal,m + Etx,m + Ewait,m combines CMOS local SoC DVFS computation/stall energy (κ = 0.125 W/GHz³, Plocal = 1.0 W), sensor NIC active TX energy (Ptx = 1.5 W; Equation (8)), and sensor-side 5GBASE-T access-link NIC/PHY idle/wait energy Ewait,m (Psleep = 0.05 W, Pidle = 0.60 W, Pqueue = 1.10 W; Equation (9)) [6–8]. Table 3 (Part A) specifies the accounting boundary: Etot,m covers only the PoE sensor iED (local SoC + sensor-side access-link NIC/PHY), excluding switch PHY and MEC server energy (Eedge, logged separately). Under IEEE 802.3-2022 Clause 78/126 for 5GBASE-T LPI [6] (Ts ≈ 5.76 μs, Tw,sys ≈ 14.72 μs bounded by Tw = 20 μs, periodic refresh ~3.13%, Tmin,LPI = Ts + Tw ≈ 25.8 μs), single-slot sensor transmission leaves Tinact,m ≥ 9,000 μs (>340× Tmin,LPI). Crucially, modeled sensor-NIC idle-energy saving is defined strictly against the no-EEE NIC idle denominator as (1 − Σm Ewait,m / Σm Ewait,m(0)) × 100%—and must NOT be conflated with total sensor or network energy reduction. For concrete illustration on default (M = 15, seed 42): Local-Only draws 0.3895 J/cycle (Elocal = 0.2995, Ewait = 0.0900 J, EEE = 0.0%), CNC-Only draws 0.0725 J (Elocal = 0.0570, Etx = 0.0056, Ewait = 0.0098 J vs. Ewait(0) = 0.0897 J → 89.1% NIC idle saving), whereas GCL-D3QN draws 0.0870 J (Elocal = 0.0720 [82.8%], Etx = 0.0051, Ewait = 0.0099 J → 89.1% NIC idle saving)—a +20.5% total sensor energy trade-off vs. CNC-Only from keeping more vision tiles local to relieve MEC congestion (incidentally lowering separately logged MEC server energy from 3.625 to 3.405 J/cycle, though MEC/switch energy remains outside the sensor objective). Table 15B verifies Equations (8)–(9) against detailed 5GBASE-T transition/refresh/Tmin,LPI dynamics.",
    )

    # Insert Table 3 (Energy Boundary & Primary vs WC-MEC Comparison) right after Eq (9) [T11]!
    p_t3_cap = insert_para_after(
        T[11]._tbl,
        doc,
        "MDPI_4.1.1_one_table_caption",
        "Table 3. (Part A) Sensor-node energy accounting boundary and IEEE 802.3az 5GBASE-T EEE scope; (Part B) structural comparison between Primary MEC sharing (Equations (3)–(5)) and the 10-seed Work-Conserving MEC alternative (WC-MEC, Table 14).",
    )
    t3_new = build_mdpi_table_after(
        p_t3_cap._p,
        doc,
        headers=["Component / Modeling Aspect", "Primary Model Specification", "Scope / Alternative (WC-MEC) Specification"],
        rows=[
            ["Part A: Energy Accounting Boundary & IEEE 802.3az 5GBASE-T Scope", "", ""],
            ["Sensor SoC CPU & Stall (Elocal,m)", "Included in Etot,m: κ feff,m³ τloc,eff,m + Plocal τstall,m", "CMOS DVFS over [0.9, 2.0] GHz; sensor-side only"],
            ["Sensor NIC Active TX (Etx,m)", "Included in Etot,m: Ptx · τtx,m (1.5 W, access link)", "Sensor-side 5GBASE-T TX only"],
            ["Sensor NIC Idle / LPI (Ewait,m)", "Included in Etot,m & EEE% denominator Ewait,m(0)", "Sensor-side access-link PHY (5GBASE-T; verified w/ LPI transitions in Table 15B)"],
            ["Switch PHY & MEC Server Energy", "Excluded from Etot,m (MEC Eedge logged separately)", "Shared switch–MEC egress port excluded from EEE sleep"],
            ["Part B: Primary MEC Model vs. Work-Conserving Non-Canceling MEC (WC-MEC)", "", ""],
            ["Type 1 CPU Capacity Accounting", "Shares Fedge via ρ1 = 48.0 in Eq. (4); 0.5–3.17% load absorbed by 1−ηedge = 8% in Eq. (3)", "Preemptively uses full Fedge for t1,pre = W_T1/Fedge; W_T1 explicitly subtracted in Eq. (3)"],
            ["Type 2/3 Sharing & Work-Conservation", "ωm = um Wm ρm (Eq. 4–5): non-work-conserving, cancels um Wm, creates strong externality", "Pure-ρm GPS over active Type 2/3 using F_rem = Fedge(1 − t1,pre/Tcycle): work-conserving, no cancellation"],
            ["Real-World Scheduler Approximation", "Weighted quota-capped virtualization / priority-scaled container shares", "Preemptive RT thread + work-conserving weighted Linux CFS / GPS pool (10-seed verified, Table 14)"],
        ],
        col_widths_in=[1.80, 2.45, 2.45],
        font_pt=6.6,
        subhdr_rows={0, 5},
    )

    set_para_text(
        P[44],
        "Problem (P1) minimizes discounted end-to-end latency, sensor energy Etot,m, ICDV, and deadline-miss penalties Φmiss,m while maximizing TSN compliance Ψtsn,m, deadline-gated NIC LPI shaping Ψeee,m, and slot headroom Ψidle,m (Equations (10)–(13); α = 140 ms/J, vm ∈ {300, 200, 100}, ccomp = 6, cviol = 25, weee = 18, β = 8). Clarifying objective consistency between Etot,m and Ψeee,m: Etot,m penalizes absolute sensor Joules dominated by local SoC compute (Elocal ≈ 83% of Etot,m, curbing excessive local execution), whereas Ψeee,m acts as a normalized [0, 1] deadline-gated shaping bonus rewarding collision-free slots that preserve pure LPI sleep (though Ewait,m enters both terms in different scales, ~1.4 ms-eq in αEwait vs. up to 16 ms-eq in Ψeee when compliant); in Equation (13), (1 − 0.35 um) favors moderate offloading that retains shared-slot headroom.",
    )
    set_para_text(
        P[45],
        "with weee = 18, β = 8, subject to (C1) Pr[τtot,m > wm | m ∈ ℳ1] = 0 within the bounded operating envelope of Proposition 1, (C2) um ∈ {0, 0.25, 0.50, 0.75, 1.0}, (C3) sm ∈ {2, …, 8} (Type 1 in {0, 1}), (C4) em ∈ {0, 1}, and (C5) Σm fedge,m ≤ Fedge. Coupled Equations (3)–(5) and ICDV make (P1) an NP-hard stochastic MINLP over a 70^M factored joint action space (|Am| = 5 × 7 × 2 = 70 per node).",
    )

    # -------------------------------------------------------------------------
    # 5. Section 4: Proposed Method (P46–P54, T20)
    # -------------------------------------------------------------------------
    set_para_text(
        P[47],
        "4.1. Nine-Dimensional MDP State, Role Separation, and P1-to-Reward Mapping",
    )
    set_para_text(
        P[48],
        "Each sensor maintains a 9-D physical/MDP state vector st,m = [Tm, Cm, wm, vm, Qm, τrem,m, τtot,m(t − 1), Dedge,q(t), bburst(t)] (stacked into St ∈ ℝ^{M×9}, normalized by [800, 0.25, 100, 300, 1000, 10, 30, 10, 1]; Table 4, Part A), which is augmented with a 3-D class context and 1-D node index to form the 13-D policy network input xt,m (Section 4.2). Clarifying control ownership (Table 4, Part B), GCL-D3QN does NOT train DRL over GCL slots, DVFS, or EEE: (1) the upper cooperative D3QN selects only the 5 offloading ratios um ∈ {0, 0.25, 0.50, 0.75, 1.0} per node (14× per-node reduction from 70; factored multi-node space 70^M → 5^M), while (2) the lower deterministic CNC enforces the Type 1 safety shield, egress slot mapping s*(um), deterministic EEE (em* = 1), and parallel-slack DVFS (feff,m). Bridging Problem (P1) to DRL training and evaluation (Equation (14)): minimizing the γ = 0.98 discounted cost in (P1) maps directly to maximizing the negated, 0.01-scaled per-node step reward rm(t) = −0.01 · Jm(t) (scaling preserves gradients and relative class weights vm ∈ {300, 200, 100} identically), while D3QN updates use γ = 0.98 discounted targets over cooperative blended reward rcoop,m(t) (Equation (15), αcoop = 0.15) and Section 5 reports the undiscounted device-averaged 40-cycle episode metric Rep = Σ_{t=1}^{40} (1/M) Σ_m rm(t) for direct policy comparison across all methods:",
    )

    # Insert Table 4 right after Eq (15) [T17]!
    p_t4_cap = insert_para_after(
        T[17]._tbl,
        doc,
        "MDPI_4.1.1_one_table_caption",
        "Table 4. (Part A) 9-D MDP state vs. 13-D policy network input specification (units, normalization, causality); (Part B) hierarchical control-variable ownership between upper D3QN and lower CNC.",
    )
    build_mdpi_table_after(
        p_t4_cap._p,
        doc,
        headers=["Feature / Decision Variable", "Owner / Dim", "Unit & Norm.", "Observation Instant / Rule & Causality"],
        rows=[
            ["Part A: 9-D Physical/MDP State st,m → Augmented to 13-D Policy Network Input xt,m = [st,m (9), cctx(t) (3), m/(M−1) (1)]", "", "", ""],
            ["Tm, Cm, wm, vm (Task spec)", "s[0..3] (4)", "KB/800, Mc/0.25, ms/100, /300", "Cycle t−1 look-ahead reservation metadata (causal; noisy T̂m in Sec. 5.6)"],
            ["Qm(t), τrem,m(t) (Virtual Q/GCL)", "s[4..5] (2)", "KB-eq/1000, ms/10", "Pre-cycle virtual congestion/retry proxy (Eq. 2) & open window (causal)"],
            ["τtot,m(t−1), Dedge,q(t), bburst(t)", "s[6..8] (3)", "ms/30, ms/10, {0,1}/1", "CNC analytical prior-cycle delay, physical Lindley Bedge(t)/Fedge, burst flag"],
            ["cctx(t) = [T̄T2, w̄T2, 18·T̄T1]", "ctx (3)", "Normalized [0, 1]", "Same-cycle class-aware load summary across ℳ2 and ℳ1 (known pre-cycle)"],
            ["Normalized node index m/(M−1)", "pos (1)", "Unitless [0, 1]", "Static topology position (per-M training; cross-M zero-shot tested Table 15E)"],
            ["Part B: Hierarchical Co-Design Ownership (70/node → 5 learned actions [14×/node]; factored space 70^M → 5^M)", "", "", ""],
            ["Offloading ratio um (Type 2/3)", "Upper D3QN", "5 levels {0..1.0}", "ONLY variable learned by D3QN (argmaxc Q[m, c], λQ = 1.0); causal pre-cycle"],
            ["Type 1 offloading um (Control)", "Lower CNC", "{0.00, 0.50}", "Deterministic Safety Shield (Prop. 1: u=0.50 if τloc > θctrl wm or Qm > 1 KB)"],
            ["Egress GCL slot sm", "Lower CNC", "Slots {0,1}/{2..8}", "Deterministic lexsort + Eq. (17) soft-packing (NOT learned by DRL); argmin tie-break"],
            ["EEE sleep flag em", "Lower CNC", "em* = 1", "Deterministic LPI dispatch (dominates when Tinact ≫ Tmin,LPI; ablated vs 10-act)"],
            ["Local CPU clock feff,m (DVFS)", "Lower CNC", "[0.9, 2.0] GHz", "Closed-form Eq. (6) slack scaling (causal nominal; estimator-tested Table 15C)"],
        ],
        col_widths_in=[1.65, 0.80, 1.15, 3.10],
        font_pt=6.3,
        subhdr_rows={0, 6},
    )

    set_para_text(
        P[49],
        "4.2. 13-D Class-Aware Policy Input Encoder and Shielded Double-Q Target",
    )
    set_para_text(
        P[50],
        "While Dedge,q(t) and bburst(t) inside the 9-D state st,m expose prior-cycle macro congestion, they omit same-cycle concurrent Type 2 burst load before dispatch; conversely, naively appending a 9-D cross-node mean (19-D) injects four constant/duplicate features and mixes 2, 15, and 75 ms deadlines. We therefore append compact 3-D class context cctx(t) = [meank∈ℳ₂(Tk/800), meank∈ℳ₂(wk/20), meank∈ℳ₁(18·Tk/800)] and static position m/(M − 1) to form the 13-D policy network input xt,m = [st,m, cctx(t), m/(M − 1)] ∈ ℝ13 feeding a shared trunk (13→256→256, LayerNorm + ReLU; 136,966 params) and Dueling heads (256→128→1 or 5). All DRL baselines share this exact 13-D input encoder; Section 5.4 ablates 10-D (no cctx) and 19-D variants, and Section 5.6 notes that omitting frozen GCL slot vectors weakens Markovity at K ≥ 50 ms.",
    )
    set_para_text(
        P[52],
        "Compared with on-policy GCL-PPO, off-policy Bellman optimality yields rapid replay efficiency (beating CNC-Only by Episode 50) and immunity to the ICDV local optimum under Eq. (5): exploring local Type 3 execution (3.12 ms) from offloading (~25–40 ms) creates a one-step ICDV spike that drives on-policy advantage negative and collapses P(u = 0) → 0, whereas Equation (16)'s max operator bootstraps the sustained local return directly.",
    )
    set_para_text(
        P[54],
        "The lower CNC layer traverses nodes in descending vm, ascending wm, and ascending am order (deterministic lexsort). (1) For Type 1 control sensors, the Safety Shield evaluates observable inputs (τ̂loc,full,m, wm, Qm) and assigns um* = 0.50, em* = 1 in Protected Window Slots 0–1 (arrival slot arr_slot = clip(⌊am/Tslot⌋, 0, 1) if current load < 0.75 Tslot, else least-loaded protected slot; contiguous gate closure tclose = 2.0 ms) whenever τ̂loc,full,m > θctrl·wm (default 0.85 → 1.70 ms) or Qm > 1.0 KB, and um* = 0.00, em* = 1 otherwise. Proposition 1 (complete Conditions (i)–(iv) and pure algebraic proof in Appendix A, strictly separated from empirical stress tests) establishes sufficient conditions for zero Type 1 misses: (i) θctrl ≤ 1 − δmax and Qm(0) = 0; (ii) am ∈ [0, 1.0] ms with N1 τtx,1,max < 0.75 Tslot inside contiguous [0, 2.0] ms Protected Window; (iii) worst-case offloaded completion τoff,1,max = τnet,1,max + τedge,1,max ≤ w1 − Tw (1.231–1.570 ms < 1.98 ms across all five presets, 0.261–0.578 ms under WC-MEC); and (iv) either nominal δmax = 0, Type 1 local DVFS disabled (feff,m = flocal), or margin-capped slack ≤ (1 − δmax)(w1 − Tw). Outside this bounded envelope, zero misses are NOT formally guaranteed and the shield acts strictly as a best-effort fallback (u = 0.50, least-loaded protected slot) to reduce overshoot. (2) For Type 2/3 in pure-Q mode (λQ = 1.0), um* follows argmax Q[m, c], em* = 1, and when um* > 0, the slot mapper selects s ∈ {2, …, 8} minimizing Equation (17) (NumPy argmin earliest-slot tie-break; O(M log M + M(|Sshared| + dh²)); Algorithm 1).",
    )

    # Update Algorithm 1 [T20] text cleanly & keep title row glued to algorithm body
    for ri_a, row in enumerate(T[20].rows):
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell in row.cells:
            for p_a in cell.paragraphs:
                if ri_a == 0:
                    p_a.paragraph_format.keep_with_next = True
                if "0.00% Drop Guarantee" in p_a.text:
                    for r in p_a.runs:
                        if "0.00% Drop Guarantee" in r.text:
                            r.text = r.text.replace("0.00% Drop Guarantee", "Prop. 1 Bounded Envelope")
                if "Hard Safety Shield" in p_a.text:
                    for r in p_a.runs:
                        if "Hard Safety Shield" in r.text:
                            r.text = r.text.replace("Hard Safety Shield", "Type 1 Safety Shield")
                if "Local-only execution + EEE LPI sleep" in p_a.text:
                    for r in p_a.runs:
                        if "Local-only execution + EEE LPI sleep" in r.text:
                            r.text = r.text.replace("Local-only execution + EEE LPI sleep", "Local-only + EEE LPI sleep")

    # -------------------------------------------------------------------------
    # 6. Section 5: Experimental Evaluation
    # -------------------------------------------------------------------------
    set_para_text(
        P[57],
        "Experiments ran in Python 3.12.3, PyTorch 2.15.0+cu132 (CUDA 13.2), Gymnasium 1.4.0, and NumPy 2.5.4 on a Linux workstation (Intel Xeon Gold 6230, 2.10 GHz, 40 logical threads, 62 GiB RAM, NVIDIA RTX 3060 12 GB). All inference timings (Mean, P99, and maximum observed inference time on the evaluated workstation; comparative timings rather than certified RTOS WCET bounds) ran in an isolated single-process 4-thread CPU mirror pass after warmup. Across five scenarios (Table 5), every DRL model trained independently per scenario and per M (scalability evaluation rather than cross-M zero-shot transfer, which is explicitly tested in Table 15E) over ten seeds (42, 100, 2024, 7, 123, 2025, 314, 999, 512, 77; 250 episodes × 40 cycles; fixed final-episode checkpoint at ep = 250 evaluated with zero validation cherry-picking on 30 disjoint CRN test episodes/seed, seeds 10000 + 100i + ep, totaling 12,000 cycles/scenario). Avoiding pseudoreplication, we report independent seed-level paired t-tests (n = 10, df = 9, 95% CI), Holm-Bonferroni pseed,Holm, and exact two-sided Wilcoxon tests pW,seed (min 0.00195; Table 6, Appendix B).",
    )
    set_para_text(P[58], "Table 5. Five heterogeneous IIoT evaluation scenario presets (10 independent seeds × 30 evaluation episodes each; models trained independently per scenario).")
    set_para_text(P[60], "Table 6. Physical system parameters and complete DRL (13-dim 5-action GCL-D3QN and GCL-PPO baseline) training hyperparameters.")
    set_para_text(
        P[61],
        "We evaluate eight online policies plus a restricted single-cycle MINLP oracle (Section 5.5); Table 7 summarizes the exact information access, active control layers, action space, and online complexity of every baseline to ensure transparent fairness auditing: (1) Local-Only (um = 0, em = 0), (2) Decoupled (BE) (fixed u = 0.50/1.00/0.00 over unisolated FIFO with identical 0.10 backlog factor, unweighted MEC sharing, no DVFS/EEE), (3) Greedy-Slot (Type 1 local, Type 2 u = 0.75 least-loaded slot, Type 3 local + EEE), (4) Vanilla D3QN (flat 70-action 13-dim D3QN without CNC), (5) GCL-PPO (PPO baseline sharing the exact 13-dim encoder, 5-action space, Type 1 shield, slot mapper, αcoop = 0.15, CleanRL separate Actor/Critic trunks, GAE, and KL limit [33,34]; also evaluated at 4× budget [1,000 episodes] across all 10 seeds with LR/entropy annealing and return normalization in Section 5.4), (6) CNC-Only (No RL, λQ = 0.0; sequential 1-step myopic physics with priors uinit = 0.35/0.65/0.00), (7) CNC-2Pass (Iter. BR; executes a second best-response pass over Pass-1 realizations to eliminate hardcoded uinit prior error), and (8) GCL-D3QN (Proposed, 13-dim, 5-action, λQ = 1.0).",
    )

    # Insert Table 7 (Baseline Fairness Matrix) right after P61!
    p_t7_cap = insert_para_after(
        P[61]._p,
        doc,
        "MDPI_4.1.1_one_table_caption",
        "Table 7. Fairness and capability matrix across all eight online policies and the restricted single-cycle MINLP oracle.",
    )
    build_mdpi_table_after(
        p_t7_cap._p,
        doc,
        headers=["Policy", "GCL", "MEC Q", "T1 Shield", "Partial u", "DVFS", "EEE", "Multi-Cycle", "Action / Node", "Complexity"],
        rows=[
            ["Local-Only", "No", "No", "No", "No (u=0)", "No", "No", "No", "Fixed (1)", "O(M)"],
            ["Decoupled (BE)", "FIFO", "No", "No", "Fixed", "No", "No", "No", "Fixed (1)", "O(M log M)"],
            ["Greedy-Slot", "Slot", "No", "No", "Fixed 0.75", "Yes", "T3 only", "No", "Heuristic", "O(M|S|)"],
            ["Vanilla D3QN", "Obs", "Obs", "No", "Learned", "Yes", "Learned", "Learned", "Flat 70", "O(M dh²)"],
            ["GCL-PPO (Baseline)", "CNC", "Obs", "Yes", "Learned", "Yes", "Det. e=1", "Learned", "5 (14× red.)", "O(M log M + M dh²)"],
            ["CNC-Only (No RL)", "CNC", "1-Step", "Yes", "Myopic", "Yes", "1-Step", "No", "10 (enum.)", "O(M|S|·10)"],
            ["CNC-2Pass (Iter. BR)", "CNC", "1-Step", "Yes", "2-Pass", "Yes", "1-Step", "No", "10 (2-pass)", "O(2M|S|·10)"],
            ["Restricted MINLP*", "Hung.", "1-Step", "Fixed", "4^{N2} enum", "Yes", "Exact", "No", "4^{N2}×Hung.", "O(4^{N2} N2³)"],
            ["GCL-D3QN (Proposed)", "CNC", "Obs", "Yes", "Learned", "Yes", "Det. e=1", "Learned", "5 (14× red.)", "O(M log M + M dh²)"],
        ],
        col_widths_in=[1.15, 0.42, 0.48, 0.54, 0.66, 0.40, 0.52, 0.62, 0.85, 1.06],
        font_pt=6.3,
        bold_rows={8},
        center_cols={1, 2, 3, 4, 5, 6, 7},
    )

    # Sec 5.2 (P63–P67, T23 -> Table 8)
    set_para_text(
        P[63],
        "Table 8 and Figure 2 report 10-seed results on default (M = 15, 50 GHz). GCL-D3QN achieves 0.00% observed Type 1 control deadline misses (global max observed Type 1 latency 1.6999 ms < 2.0 ms across 12,000 cycles, matching Proposition 1; during training, the CNC safety shield eliminates exploration violations completely—0.00% vs. Vanilla D3QN's 1.54–1.56%), 3.12 ms Type 3 latency, reward -3.36±0.92, Type 2 miss rate 11.58±2.05%, TSN compliance 98.7%, and 89.0% modeled sensor-NIC idle-energy savings (matching CNC-Only's 89.1%). Against CNC-Only, GCL-D3QN cuts Type 2 misses by 9.11 pp (−44.0%, pseed = 1.8×10⁻⁷, exact pW = 0.0020, 10/10 wins) and EdgeQ by 67.9% (0.40 → 0.13 ms), running 1.41× faster (1.70 vs. 2.41 ms). Against prior-free CNC-2Pass (Rep = -4.10, T2M = 15.77%, 4.64 ms), GCL-D3QN cuts T2M by 4.19 pp (pW = 0.0039, 9/10 wins) while running 2.73× faster. Moderating offloading adds +20.5% total sensor energy vs. CNC-Only while saving 77.6% vs. Local-Only and 2.7% vs. Vanilla D3QN. Against the GCL-PPO baseline, GCL-D3QN gains +7.35 reward (pW = 0.0020) and avoids its 25.07 ms Type 3 ICDV basin trap (Figure 2b).",
    )
    set_para_text(P[64], "Table 8. Default scenario (M = 15, 50 GHz) ten-seed multi-objective comparison across all eight online policies (Mean ± Std, n = 10).")
    # Update Table 8 header & PPO label in T[23]
    for cell in T[23].rows[0].cells:
        if "IPDV" in cell.text:
            _format_cell_text(cell, cell.text.replace("IPDV", "ICDV"), font_pt=6.8, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    for row in T[23].rows[1:]:
        if "SOTA PG" in row.cells[0].text:
            _format_cell_text(row.cells[0], "GCL-PPO (Baseline)", font_pt=6.8, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT)
    set_para_text(
        P[65],
        "*T1M%/T2M%: Type 1/2 deadline miss rates (%); T2Lat/T2P99/ICDV/EdgeQ: Type 2 mean, pooled P99, inter-cycle delay variation, and MEC queue wait (ms); E: sensor-node energy/cycle (J); EEE%: modeled sensor-NIC idle-energy saving; TSN%: GCL compliance. Type 3 latency: 3.12 ms except GCL-PPO (25.07 ms); Type 2 PDV (P99−P50, 1,200 cycles/seed): GCL-D3QN 6.83, CNC-2Pass 6.16, CNC-Only 6.27, GCL-PPO 7.02, Vanilla D3QN 6.02, Greedy-Slot 7.35, Decoupled 5.84, Local-Only 21.21 ms. †Isolated 4-thread workstation CPU Mean (P99) ms over 12,000 cycles (maximum observed inference time: GCL-D3QN 3.02, CNC-Only 5.11, CNC-2Pass 9.11 ms).",
    )
    set_para_text(
        P[67],
        "Figure 2. Default scenario across all eight online policies including CNC-2Pass (10-seed Mean ± Std): (a) Type 2 vision deadline miss rate (−44.0% vs. CNC-Only, −26.6% vs. CNC-2Pass, pseed = 1.8×10⁻⁷, 10/10 wins); (b) per-class latency and P99 highlighting GCL-PPO's Type 3 ICDV basin trap; (c) MEC queue (−67.9%) and TSN compliance; (d) sensor-node energy and modeled NIC EEE savings.",
    )

    # Sec 5.3 (P68–P75, T24 -> Table 9, T25 -> Table 10)
    set_para_text(P[68], "5.3. Cross-Scenario Evaluation and Ten-Seed Statistical Significance")
    set_para_text(
        P[69],
        "Tables 9–10 and Figure 3 present cross-scenario evaluation across all five independently trained presets, reporting CNC-2Pass alongside modeled NIC EEE% and maximum observed inference times across all 12,000 cycles/scenario. Against CNC-Only, GCL-D3QN wins on 49/50 seed–scenario pairs in Rep and 49/50 seed–scenario pairs in T2M (exact Wilcoxon pW ≤ 0.0039 across all five presets; 0.00% observed T1M with global max Type 1 latency ≤1.7000 ms; 3.11–3.13 ms T3) while maintaining modeled NIC EEE savings of 81.9–90.7% (matching or exceeding CNC-Only's 81.6–90.6%). Against prior-free CNC-2Pass, it is important to distinguish vision-miss gains from reward significance: GCL-D3QN wins on 47/50 seed–scenario pairs in T2M (−9.3 to −26.6%, statistically significant across all five presets at exact pW ≤ 0.0039) and 42/50 seed–scenario pairs in Rep, where paired t-tests reach pt ≤ 0.049 on four of five presets, exact Wilcoxon is statistically significant on heavy_vision and congested_edge (pW = 0.0039) but non-significant on default and large_scale (pW = 0.0840, as a single outlier seed—seed = 123 analyzed in Section 5.4—occupies rank 10 despite 9/10 wins), and strict_deadline Rep is statistically tied (pt = 0.6714, pW = 0.6250) despite 10/10 T2M wins. Crucially, Table 9 and Figure 3d reveal an online timing bottleneck for CNC-2Pass: executing a second sequential physics pass pushes its maximum observed inference time above 10.0 ms on all four stressed presets (10.17–14.60 ms) and pushes even its P99 latency to 10.99 ms > 10 ms at M = 30, whereas GCL-D3QN runs 2.73–3.96× faster (2.24 ms mean, P99 2.73 ms, max observed 3.48 ms at M = 30; 2.03× faster than CNC-Only's 4.55 ms). Relative to CNC-Only, T2M reductions span −36.7% on heavy_vision, −24.6% on congested_edge, −22.2% on strict_deadline, and −33.8% on large_scale (sensor energy trade-off +2.2–20.5%).",
    )
    set_para_text(P[70], "Table 9. Cross-scenario ten-seed mean performance across four stressed IIoT presets and six active policies including CNC-2Pass (default in Table 8; ±Std in Figure 3).")
    for cell in T[24].rows[0].cells:
        if "IPDV" in cell.text:
            _format_cell_text(cell, cell.text.replace("IPDV", "ICDV"), font_pt=6.4, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    for row in T[24].rows[1:]:
        if "SOTA PG" in row.cells[1].text:
            _format_cell_text(row.cells[1], "GCL-PPO (Baseline)", font_pt=6.4, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT)
    widen_col0_table(T[24], add_dxa=300)
    set_para_text(
        P[71],
        "*Type 3 mean latency: GCL-D3QN/CNC-Only/CNC-2Pass 3.11–3.13 ms vs. GCL-PPO 23.8–42.2 ms. †Isolated 4-thread workstation CPU maximum observed inference time (ms, 12,000 cycles each): GCL-D3QN [default 3.02, heavy_vision 6.16, strict_deadline 3.48, congested_edge 2.62, large_scale 3.48]; CNC-2Pass exceeds 10.0 ms on all four stressed presets (heavy_vision 14.31, strict_deadline 10.17, congested_edge 10.77, large_scale 14.60, with P99 = 10.99 ms on large_scale). Lower bounds: Local-Only T1M 43.70–44.41%, T2M 99.8–100.0%, Rep −152.8 to −113.6, E 0.32–0.75 J; Decoupled (BE) T1M 100.00% (TSN 11.6–39.8%, Rep −412.7 to −193.2).",
    )
    set_para_text(P[72], "Table 10. Paired statistical tests for GCL-D3QN vs. top three baselines (independent seed-level n = 10, df = 9, paired t-test pt and exact two-sided Wilcoxon pW).")
    set_para_text(
        P[73],
        "*Δ = GCL-D3QN − baseline. Exact Wilcoxon minimum at n = 10 is pW = 0.00195 (10/10 wins). Vs. CNC-Only: 49/50 seed–scenario pair Rep wins (pseed,Holm ≤ 0.0023), 49/50 T2M wins (pseed,Holm ≤ 0.0003). Vs. CNC-2Pass: 42/50 seed–scenario pair Rep wins (4/5 presets pt ≤ 0.049; 2/5 pW ≤ 0.0039), 47/50 T2M wins (5/5 pW ≤ 0.0039).",
    )
    set_para_text(
        P[75],
        "Figure 3. Five-scenario cross-scenario evaluation across six active policies including CNC-2Pass (10-seed Mean ± Std): (a) Rep; (b) Type 2 deadline miss rate (% vs. CNC-Only); (c) pooled P99 tail latency; (d) isolated 4-thread workstation inference time vs. 10 ms hypercycle limit (at M = 30, GCL-D3QN runs 3.96× faster than CNC-2Pass—whose P99 reaches 10.99 ms > 10 ms—and 2.03× faster than CNC-Only).",
    )

    # Sec 5.4 (P77–P85, T26 -> Table 11 with 10-seed 1,000-ep PPO!)
    set_para_text(
        P[79],
        "Figure 4. Ten-seed training curves across four representative scenarios (w = 11, Mean ± 95% CI) and final greedy evaluation means (dotted line; strict_deadline follows the same rapid monotonic convergence and is omitted from the 2×2 layout for compactness, with final metrics in Tables 9–10). In (a), greedy (ε = 0) checkpoints (diamonds, ±Std) beat CNC-Only (-5.91) by Episode 50 (-4.43).",
    )
    ppo_def_10 = v6["ppo_extended_1000ep_10seed"]["default"]["summary_1000ep"]
    ppo_def_t3 = v6["ppo_extended_1000ep_10seed"]["default"]["summary_t3_local_fixed"]
    ppo_cng_10 = v6["ppo_extended_1000ep_10seed"]["congested_edge"]["summary_1000ep"]
    ppo_cng_t3 = v6["ppo_extended_1000ep_10seed"]["congested_edge"]["summary_t3_local_fixed"]

    set_para_text(
        P[80],
        f"Table 11 and Figure 5a–b present our complete 10-seed unconfounded ablation on default and congested_edge alongside a uniform 10-seed 4×-budget (1,000-episode) CleanRL-tuned GCL-PPO baseline (complete 10-seed medians, 95% CIs, Cohen's d, and exact pW appear in Appendix B, Table A1). Four statistically grounded findings emerge: (1) hierarchical 5-action factorization + CNC mapping drives the dominant, highly significant performance leap (Vanilla D3QN -11.70 → Proposed -3.36, exact pW = 0.0020, d = +4.14, 10/10 wins); (2) Deterministic EEE (5-action vs. 10-action) eliminates EEE exploration noise, raising modeled NIC idle savings by +2.48 pp on default (86.6% → 89.0%) and +13.52 pp on congested_edge (75.5% → 89.0%), winning 10/10 seeds in EEE% (pW = 0.0020) and 8/10 in Rep on both regimes; (3) compact 13-dim class-aware context, Shielded Mask, and αcoop = 0.15 show no statistically significant difference on low-contention default (all individual pt ≥ 0.36, pW ≥ 0.16; Proposed's elevated default Std of 0.92 traces entirely to outlier seed = 123 at Rep = -5.77—excluding seed = 123 yields -3.10±0.38, and the all-10 median of -2.96 exceeds every ablated variant's median of -3.00 to -3.38). On bottlenecked congested_edge (Figure 5b), every component yields a positive mean and median improvement (+Global Mean 19d -18.08 [med -17.82], w/o Class Ctx 10d -18.34 [med -18.08], w/o Mask -18.74 [med -18.44], w/o Det. EEE -18.96 [med -18.74], w/o Coop α = 0 -19.29 [med -19.60] vs. Proposed -17.77 [med -16.37], d = +0.19 to +0.45, 6–8/10 wins), yet individual single-component deltas do not reach statistical significance at n = 10 (individual pt = 0.19–0.56, pW = 0.16–0.49; Table A1) and are therefore interpreted strictly as consistent directional trends rather than individually proven causal leaps; and (4) extended 1,000-episode GCL-PPO remains trapped in the Type 3 ICDV basin on all 10/10 seeds (default R = {ppo_def_10['reward']['mean']:.2f}±{ppo_def_10['reward']['std']:.2f}, T3 = {ppo_def_10['t3_mean_lat_ms']['mean']:.2f}±{ppo_def_10['t3_mean_lat_ms']['std']:.2f} ms; congested_edge R = {ppo_cng_10['reward']['mean']:.2f}±{ppo_cng_10['reward']['std']:.2f}, T3 = {ppo_cng_10['t3_mean_lat_ms']['mean']:.2f}±{ppo_cng_10['t3_mean_lat_ms']['std']:.2f} ms). A 10-seed auxiliary diagnostic fixing Type 3 locally for GCL-PPO (250 ep) lifts default PPO to R = {ppo_def_t3['reward']['mean']:.2f}±{ppo_def_t3['reward']['std']:.2f} (T2M {ppo_def_t3['miss_rate_type2']['mean']:.2f}±{ppo_def_t3['miss_rate_type2']['std']:.2f}%—still below autonomous GCL-D3QN), whereas congested_edge still collapses to R = {ppo_cng_t3['reward']['mean']:.2f}±{ppo_cng_t3['reward']['std']:.2f} (T2M {ppo_cng_t3['miss_rate_type2']['mean']:.2f}%), confirming that on-policy PPO suffers both the Type 3 ICDV trap under Equation (5) and severe instability under Lindley queue saturation.",
    )
    set_para_text(P[81], "Table 11. Complete uniform ten-seed unconfounded ablation (default & congested_edge), CNC-2Pass, and 4×-budget (1,000-ep) GCL-PPO baseline (Mean ± Std, n = 10 independent seeds across every row; full paired effect sizes and medians in Appendix B, Table A1).")
    # Update the two 1,000-ep GCL-PPO rows in T[26] from n=5 -> n=10 with exact merged 10-seed stats!
    for ri, row in enumerate(T[26].rows[1:]):
        m_txt = row.cells[1].text.strip()
        if "GCL-PPO (1,000 ep" in m_txt:
            sc_is_def = ri < 12
            sd = ppo_def_10 if sc_is_def else ppo_cng_10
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
        P[82],
        "*1,000-ep tuned GCL-PPO baseline (uniform n = 10 seeds, 40k steps, LR/entropy anneal, return normalization); 250-ep 10-seed GCL-PPO = −10.71 (T2M 14.65%) on default and −65.63 (T2M 85.71%) on congested_edge. Individual component ablations (13d/19d/10d/Mask/Coop) do not individually reach p < 0.05 at n = 10; see Appendix B (Table A1) for exact 95% CIs, Cohen's d, medians, and pW.",
    )
    set_para_text(
        P[85],
        "Figure 5. 2×2 ten-seed ablation and hyperparameter sensitivity: (a) default ablation; (b) congested_edge ablation (directional monotonic mean gains across components; statistical details in Table A1); (c) λQ Pareto sweep (λQ = 0.40 best reward vs. λQ = 1.00 2.8× faster); (d) θctrl safety sweep confirming 0.00% T1M up to 0.95 and breach above 1.00 (hatched).",
    )

    # Sec 5.5 (P86–P91, T27 -> Table 12)
    set_para_text(
        P[87],
        "On a small topology (M = 10, Fedge = 32.0 GHz), our Restricted Single-Cycle Exact MINLP Oracle solves a tractable subproblem—fixing Type 1 via the safety shield and Type 3 locally (u = 0, e = 1), enumerating all 4⁵ = 1,024 Type 2 offloading vectors under identical Equations (1)–(14), and solving collision-free O(N₂³) Hungarian matching across 80 snapshots and five 40-step closed-loop episodes (Table 12, Figure 6). Because Type 1/3 actions are fixed and optimization is single-cycle rather than multi-horizon, this benchmark represents a restricted single-cycle optimum rather than the global optimum of full Problem (P1). On 1-step snapshots, GCL-D3QN achieves +0.1384 (ΔR = 0.0272 vs. Restricted Oracle +0.1656), outperforming CNC-Only (+0.1348) and CNC-2Pass (+0.1370). Over 40-step closed-loop episodes, GCL-D3QN leads all real-time policies (-0.88, EdgeQ 0.10 ms—below the myopic oracle's 0.14 ms), cutting T2M by 48.2% vs. CNC-Only and 35.6% vs. CNC-2Pass while running 240× faster than the restricted M = 10 MINLP oracle (1.50 vs. 359.0 ms on the workstation CPU). The residual gap to the restricted oracle (+1.95, T2M 5.3%) stems from parallel independent argmaxc Q[m, c] decoding and greedy sequential slot packing versus exhaustive combinatorial search plus Hungarian matching—which becomes structurally infeasible whenever N2 > |Sshared| = 7 (as in heavy_vision and large_scale) and breaches 10 ms by 36× even at N2 = 5.",
    )
    set_para_text(P[88], "Table 12. Small-scale restricted single-cycle exact MINLP oracle comparison (M = 10, 32 GHz; fixed Type 1 shield & Type 3 local; isolated 4-thread workstation timing).")
    _format_cell_text(T[27].rows[1].cells[0], "Restricted 1-Step MINLP*", font_pt=6.8, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT)
    set_para_text(
        P[89],
        "*Restricted 1-Step MINLP fixes Type 1 (shield) and Type 3 (u = 0, e = 1), enumerating Type 2 u ∈ {0.25..1.0}⁵ + Hungarian matching each cycle (O(4^{N2}·N2³); not a global optimum of full (P1); 1-step: 353.8 ms vs. GCL-D3QN 1.61 ms).",
    )
    set_para_text(
        P[91],
        "Figure 6. Small-scale restricted single-cycle exact MINLP oracle (M = 10, 32 GHz): (a) 40-step T2M (−48.2% vs. CNC-Only, −35.6% vs. CNC-2Pass) and EdgeQ; (b) log-scale workstation runtime vs. 40-step reward (240× faster than the M = 10 restricted MINLP oracle).",
    )

    # Sec 5.6 (P92–P100, T28 -> Table 13, T29 -> Table 14 [10-seed WC-MEC!], NEW Table 15!)
    set_para_text(P[92], "5.6. Deployment Robustness (CRN), Ten-Seed Work-Conserving MEC, and Model-Fidelity Verification")
    set_para_text(
        P[93],
        "We first stress-tested all ten seeds zero-shot under CRN streams across three deployment non-idealities (Table 13, Figure 7). Under ±20% payload noise (with nominal Eq. (6) DVFS), CNC-Only drops ΔR = -1.78 (-5.91 → -7.69), whereas GCL-D3QN drops ΔR = -0.96 (1.86× more robust); applying Proposition 1's analytical rule θctrl ≤ 1 − δmax at θctrl = 0.80 restores 0.00% T1M across 10/10 seeds (T2M 13.14%, Figure 7a ☆). Up to 100 μs 802.1AS clock drift, GCL-D3QN maintains 0.00% T1M and outperforms ideal CNC-Only (-4.24 vs. -5.91, Figure 7b). Under semi-static GCL freezing, GCL-D3QN preserves the lowest T2M at every K (K = 100 ms: 31.95% vs. 34.78%); zero-shot reward is virtually tied at K = 50 ms (-15.064 vs. -15.060 for CNC-Only) and reverses at K = 100 ms (-16.16 vs. -15.80) because frozen slot vectors are absent from the MDP state.",
    )

    wc_def = v6["work_conserving_mec_10seed"]["default"]
    wc_cng = v6["work_conserving_mec_10seed"]["congested_edge"]
    set_para_text(
        P[94],
        f"Next, we conducted five structural model-fidelity and causality verifications across all ten seeds (Tables 14–15). First, sweeping the Equation (1) MTU overflow factor across {{1.0, 1.5, 2.0, 2.5}} (10 seeds) confirms ranking invariance (GCL-D3QN shifts by only 0.03 on default and 0.29 on heavy_vision). Second, Table 14 upgrades our retrained Work-Conserving Non-Canceling MEC (WC-MEC; Table 3, Part B) verification to a full n = 10 seeds with per-class MEC CPU shares and exact Wilcoxon tests. Complete rank-1 reward invariance holds across both regimes: on default, GCL-D3QN ({wc_def['summary']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}±{wc_def['summary']['GCL-D3QN (Proposed)']['reward']['std']:.2f}) significantly beats CNC-Only (10/10 wins, pt < 0.0001, pW = 0.0020), CNC-2Pass (8/10 Rep wins, pt = 0.0147, pW = 0.0137; 10/10 T2M wins, pW = 0.0020), and GCL-PPO in reward (9/10 wins, pt = 0.0041, pW = 0.0098, d = +1.21), while T2M is statistically tied with PPO (12.18% vs. 11.34%, pt = 0.250, pW = 0.557; PPO's Type 3 latency normalizes to 3.00 ms, confirming that its Type 3 ICDV trap depends specifically on Equation (5) cancellation). On congested_edge, GCL-D3QN ({wc_cng['summary']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}±{wc_cng['summary']['GCL-D3QN (Proposed)']['reward']['std']:.2f}, T2M {wc_cng['summary']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}%) decisively leads all three baselines across both reward and T2M (10/10 vs. CNC-Only and CNC-2Pass at pW = 0.0020; 9/10 vs. GCL-PPO at pW = 0.0039/0.0059 with 7.9× tighter Std), shifting Type 3 edge share down to 1.8% (vs. PPO 4.8%) and cutting EdgeQ by 41.9% (3.60 → 2.09 ms).",
    )
    set_para_text(P[95], "Table 13. Ten-seed CRN zero-shot robustness summary under deployment non-idealities on default (Mean; nominal Eq. (6) DVFS; causal DVFS in Table 15C).")
    set_para_text(P[99], "Table 14. Ten-seed retrained work-conserving non-canceling MEC sharing (WC-MEC) verification on default and congested_edge (Mean ± Std, n = 10, df = 9; class CPU shares & exact Wilcoxon pW).")

    # Rebuild Table 14 [T29] with full 10-seed WC-MEC numbers!
    def _wc_row(sc_lbl, sc_dict, m_key, m_disp):
        s = sc_dict["summary"][m_key]
        sh = f"{s['t1_edge_share_pct']['mean']:.0f}/{s['t2_edge_share_pct']['mean']:.0f}/{s['t3_edge_share_pct']['mean']:.0f}"
        if m_key == "GCL-D3QN (Proposed)":
            p_str = "Reference"
        else:
            st = sc_dict["paired_stats"][f"GCL-D3QN vs {m_key}"]
            rt, rw = st["reward"]["p_t_seed"], st["reward"]["p_w_seed"]
            tt, tw = st["miss_rate_type2"]["p_t_seed"], st["miss_rate_type2"]["p_w_seed"]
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
        T[29],
        doc,
        headers=["Scenario", "Method", "Rep ↑", "T2 Miss ↓", "T2P99", "EdgeQ", "T3Lat", "CPU% (1/2/3)", "pt / pW (Rep; T2 pW)†"],
        rows=wc_rows,
        col_widths_in=[0.78, 1.05, 0.72, 0.78, 0.44, 0.44, 0.44, 0.65, 1.40],
        font_pt=6.3,
        bold_rows={3, 7},
        center_cols={2, 3, 4, 5, 6, 7},
    )
    set_para_text(
        P[100],
        "*WC-MEC (Table 3, Part B): Type 1 preemptively executes at full Fedge (0.00% T1M, max observed T1 = 1.700 ms across all methods) and releases remaining capacity via work-conserving pure-ρm GPS to active Type 2/3 nodes while explicitly subtracting W_T1 from Eq. (3). CPU% (1/2/3) denotes mean share of allocated MEC GHz across Types 1/2/3; modeled NIC EEE% = 87.7–88.7%. †Independent seed-level paired t-test pt and exact two-sided Wilcoxon pW (n = 10, df = 9; min pW = 0.00195).",
    )

    # Insert paragraph + Table 15 (5-Block Model-Fidelity, Causality, Queue, Merge & Role-Separation Suite) right after P100!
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

    p_m15_txt = insert_para_after(
        P[100]._p,
        doc,
        "MDPI_3.1_text",
        "Third, Table 15 summarizes five 10-seed zero-retraining verification blocks on saved v5 checkpoints: (A) Frame-Level Ethernet MTU, Guard Band & Gate Closure (9,000 B jumbo, 1,500 B L2, 1,500 B UDP/IPv4, cross-slot cursor carry-over, strict 9.0 ms closure)—preserves 0.00% T1M and widens GCL-D3QN's margin over CNC-2Pass (strict-9ms default: +1.66 R, −5.38 pp T2M; heavy_vision: +6.92 R, −11.24 pp T2M, pW = 0.0039/0.0020); (B) Detailed 5GBASE-T LPI—adding transition power, refresh (3.13–10%), and Tmin,LPI ≤ 5.0 ms shifts modeled NIC idle savings modestly (−2.7 to −3.2 pp to 79.2–85.8% at 5G spec; 76.2–77.5% at Tmin = 5 ms) with invariant rank-1; (C) Deployable Causal-DVFS vs. Oracle-DVFS—0.000 diff at δ = 0% (exact nominal causality) and negligible drift effect (−4.25 vs. −4.24), with +1.53/+4.02 pp T2M penalty at ±10/20% noise while preserving 0.00% T1M (θctrl = 0.80) and beating Causal CNC-Only by +3.01/+3.16 R; (D) Compound Safety Stress (±20% noise + 100 μs drift + Causal-DVFS, 36,000 cycles)—0.44–0.49% T1M at θctrl = 0.85 (max 2.119 ms vs. Prop. 1 bound 2.125 ms) and 0.00% T1M (max 1.994–1.995 ms) at θctrl = 0.80 (disabling Type 1 DVFS per Prop. 1 Condition (iv) yields identical R = -20.90, 0.00% T1M, max 1.9946 ms on congested_edge); and (E) Queue Fidelity, Merge Overhead, 2×2 Role Separation & Cross-M Zero-Shot—(i) replacing virtual Eq. (2) with a physical arrival–service Lindley device queue leaves default virtually unchanged (-3.37/11.62% vs. -3.36/11.58%, T1M 0.00%), while non-zero Qm(0) = 300 KB and high-persistence coefficients preserve rank-1 on both presets; on bottlenecked congested_edge under zero-shot physical Lindley queues without retraining, GCL-D3QN still cuts T2M by −6.92 pp (51.85% vs. 58.77%, T1M 0.00%) while reward dips (-23.12 vs. -22.36) due to un-decayed local queue buildup on nodes selecting u = 0; (ii) adding Type 2 ROI split/fusion overhead τmerge ∈ {0.5, 1.0, 1.5} ms widens GCL-D3QN's margin over CNC-2Pass to 10/10 wins at 1.0–1.5 ms (pW = 0.0020/0.0020); (iii) 2×2 role separation confirms strict synergy of BOTH layers (replacing CNC soft-packing with Round-Robin collapses TSN 98.7% → 83.5% and triples T2M 11.58% → 33.37%, while replacing D3QN with CNC-Only nearly doubles T2M 11.58% → 20.69%, both pW = 0.0020); and (iv) zero-shot transfer from default (M = 15) preserves 0.00% T1M and scales strongly when class mix is fixed (M = 30 large_scale: -8.13/19.85% vs. native -7.68/18.65%, beating CNC-Only -10.41/28.17%, pW = 0.0039) but degrades under heavy class-mix shift (M = 20 heavy_vision: -21.34/33.77% vs. native -15.31/24.55%, tying CNC-Only -21.61), confirming why per-scenario training is currently required.",
    )
    p_t15_cap = insert_para_after(
        p_m15_txt._p,
        doc,
        "MDPI_4.1.1_one_table_caption",
        "Table 15. Ten-seed physical-fidelity, 5GBASE-T LPI, causal-DVFS, compound safety, queue/merge sensitivity, 2×2 role-separation, and cross-M zero-shot verification suite (saved v5 checkpoints, n = 10).",
    )
    t15_rows = [
        ["Block A: Frame-Level Ethernet MTU + Non-Preemptive Guard Band + Gate Closure (T1M = 0.00% across all rows)", "", "", "", "", ""],
        [
            "default | Payload (Eq. 1) / 9000 B Jumbo",
            f"{fl_def['payload']['GCL-D3QN (Proposed)']['reward']['mean']:.2f} ({fl_def['jumbo9000_udp']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}) / {fl_def['payload']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}%",
            f"{fl_def['payload']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f} ({fl_def['jumbo9000_udp']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}) / 15.8%",
            f"{fl_def['payload']['CNC-Only (No RL)']['reward']['mean']:.2f} ({fl_def['jumbo9000_udp']['CNC-Only (No RL)']['reward']['mean']:.2f})",
            f"98.7% / 97.0%",
            "0.0840 / 0.0039",
        ],
        [
            "default | 1500 B L2 / 1500 B UDP+GB",
            f"{fl_def['mtu1500_l2']['GCL-D3QN (Proposed)']['reward']['mean']:.2f} ({fl_def['mtu1500_udp']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}) / {fl_def['mtu1500_udp']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}%",
            f"{fl_def['mtu1500_l2']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f} ({fl_def['mtu1500_udp']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}) / 17.1%",
            f"{fl_def['mtu1500_l2']['CNC-Only (No RL)']['reward']['mean']:.2f} ({fl_def['mtu1500_udp']['CNC-Only (No RL)']['reward']['mean']:.2f})",
            f"96.8% / 95.4%",
            "0.0273 / 0.0039",
        ],
        [
            "default | 1500 B UDP + Strict 9 ms Gate",
            f"{fl_def['mtu1500_udp_strict9ms']['GCL-D3QN (Proposed)']['reward']['mean']:.2f} / {fl_def['mtu1500_udp_strict9ms']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}%",
            f"{fl_def['mtu1500_udp_strict9ms']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f} / {fl_def['mtu1500_udp_strict9ms']['CNC-2Pass (Iter. BR)']['miss_rate_type2']['mean']:.2f}%",
            f"{fl_def['mtu1500_udp_strict9ms']['CNC-Only (No RL)']['reward']['mean']:.2f} / {fl_def['mtu1500_udp_strict9ms']['CNC-Only (No RL)']['miss_rate_type2']['mean']:.2f}%",
            f"{fl_def['mtu1500_udp_strict9ms']['GCL-D3QN (Proposed)']['tsn_compliance_rate']['mean']:.1f}%",
            "0.0039 / 0.0020",
        ],
        [
            "heavy_vision | 1500 B UDP / Strict 9 ms",
            f"{fl_hv['mtu1500_udp']['GCL-D3QN (Proposed)']['reward']['mean']:.2f} ({fl_hv['mtu1500_udp_strict9ms']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}) / 35.2%",
            f"{fl_hv['mtu1500_udp']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f} ({fl_hv['mtu1500_udp_strict9ms']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}) / 46.4%",
            f"{fl_hv['mtu1500_udp']['CNC-Only (No RL)']['reward']['mean']:.2f} ({fl_hv['mtu1500_udp_strict9ms']['CNC-Only (No RL)']['reward']['mean']:.2f})",
            f"74.3% / 85.0%",
            "0.0039 / 0.0020",
        ],
        ["Block B: Detailed IEEE 802.3-2022 5GBASE-T EEE LPI Sensitivity (Modeled NIC Idle Savings / Sensor Energy E)", "", "", "", "", ""],
        [
            "default | 5G Spec (3.1%) / Tmin=5.0 ms",
            f"85.8% / 77.5% ({eee_def['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['total_energy_j']['mean']:.4f} J)",
            f"85.8% / 77.0% (R:{eee_def['lpi_5g_spec_ref3.1pct']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f})",
            f"85.8% / 76.9% (R:{eee_def['lpi_5g_spec_ref3.1pct']['CNC-Only (No RL)']['reward']['mean']:.2f})",
            f"{eee_def['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['tsn_compliance_rate']['mean']:.1f}% / 0.00%",
            f"R:{eee_def['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}; Rank-1",
        ],
        [
            "heavy_vision | 5G Spec / Tmin=5.0 ms",
            f"79.2% / 76.2% ({eee_hv['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['total_energy_j']['mean']:.4f} J)",
            f"78.9% / 75.9% (R:{eee_hv['lpi_5g_spec_ref3.1pct']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f})",
            f"78.9% / 75.9% (R:{eee_hv['lpi_5g_spec_ref3.1pct']['CNC-Only (No RL)']['reward']['mean']:.2f})",
            f"{eee_hv['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['tsn_compliance_rate']['mean']:.1f}% / 0.00%",
            f"R:{eee_hv['lpi_5g_spec_ref3.1pct']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}; Rank-1",
        ],
        ["Block C: Deployable Causal-DVFS (CNC Estimator) vs. Oracle-DVFS (default; Rep / T2M%)", "", "", "", "", ""],
        ["δ=0% / σsync=100 μs | Oracle vs. Causal", "-3.36 / -4.24 vs -3.36 / -4.25", "Diff 0.000 / -0.01", "-5.91 / -6.97 (Causal)", "T1M 0.00%", "Exact / Drift inv."],
        ["δ=±10% / ±20%(θ=0.80) | Oracle vs. Causal", "-3.71 / -4.43 vs -4.27 / -6.05", "ΔT2M +1.53 / +4.02 pp", "-7.28 / -9.21 (Causal)", "T1M 0.00%", "GCL +3.01/+3.16 R"],
        ["Block D: Compound Safety Stress (±20% Noise + 100 μs Drift + Causal-DVFS; 36,000 Cycles; θctrl = 0.85 → 0.80)", "", "", "", "", ""],
        ["default | θctrl = 0.85 → 0.80", "-6.43/17.16% → -6.59/17.81%", "-8.34/23.35% → -8.47/24.12%", "-9.61 → -9.80 (CNC1)", "0.44%→0.00%", "maxT1 1.995 ms"],
        ["congested_edge | θ = 0.85 → 0.80 (T1-noDVFS)", "-20.57/51.21% → -20.90/52.31%", "-25.44/63.67% → -25.55/64.23%", "-26.67 → -26.63 (CNC1)", "0.44%→0.00%", "maxT1 1.995 ms*"],
        ["strict_deadline | θctrl = 0.85 → 0.80", "-5.00/30.28% → -5.40/32.72%", "-5.67/33.50% → -5.98/35.72%", "-6.27 → -6.63 (CNC1)", "0.49%→0.00%", "maxT1 1.994 ms"],
        ["Block E: Queue Fidelity (Lindley/Q0), Merge Overhead (τmerge), 2×2 Role Separation & Cross-M Zero-Shot (n = 10)", "", "", "", "", ""],
        [
            "default | Physical Lindley Qm / Q0=300 KB",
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
            "Merge τmerge=1.0 ms | def / heavy_vision",
            f"{mg_def['merge_1.0ms']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}/{mg_def['merge_1.0ms']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}% | {mg_hv['merge_1.0ms']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}/{mg_hv['merge_1.0ms']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}%",
            f"{mg_def['merge_1.0ms']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}/{mg_def['merge_1.0ms']['CNC-2Pass (Iter. BR)']['miss_rate_type2']['mean']:.2f}% | {mg_hv['merge_1.0ms']['CNC-2Pass (Iter. BR)']['reward']['mean']:.2f}/{mg_hv['merge_1.0ms']['CNC-2Pass (Iter. BR)']['miss_rate_type2']['mean']:.2f}%",
            f"{mg_def['merge_1.0ms']['CNC-Only (No RL)']['reward']['mean']:.2f} | {mg_hv['merge_1.0ms']['CNC-Only (No RL)']['reward']['mean']:.2f}",
            "T1M 0.00%",
            "0.0020 / 0.0020",
        ],
        [
            "2×2 Role | def: D3QN+Soft vs D3QN+RR",
            f"{rl_def['GCL-D3QN (Proposed)']['reward']['mean']:.2f}/{rl_def['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}% (TSN 98.7%)",
            f"D3QN+RR: {rl_def['D3QN + RR-Slot']['reward']['mean']:.2f}/{rl_def['D3QN + RR-Slot']['miss_rate_type2']['mean']:.2f}% (83.5%)",
            f"CNC+RR: {rl_def['CNC-Only + RR-Slot']['reward']['mean']:.2f}/36.4%",
            "cong:-17.8 vs -30.5",
            "pW 0.0020/0.0020",
        ],
        [
            "Zero-Shot (M=15→30 / M=15→20 HV)",
            f"LS: {zs_ls['Zero-Shot (from M=15)']['reward']['mean']:.2f}/{zs_ls['Zero-Shot (from M=15)']['miss_rate_type2']['mean']:.2f}% | HV: {zs_hv['Zero-Shot (from M=15)']['reward']['mean']:.2f}/{zs_hv['Zero-Shot (from M=15)']['miss_rate_type2']['mean']:.2f}%",
            f"Native: {zs_ls['GCL-D3QN (Proposed)']['reward']['mean']:.2f} | {zs_hv['GCL-D3QN (Proposed)']['reward']['mean']:.2f}",
            f"CNC1: {zs_ls['CNC-Only (No RL)']['reward']['mean']:.2f} | {zs_hv['CNC-Only (No RL)']['reward']['mean']:.2f}",
            "T1M 0.00%",
            "LS pW=0.0039 vsC1",
        ],
    ]
    t15_new = build_mdpi_table_after(
        p_t15_cap._p,
        doc,
        headers=["Verification Condition", "GCL-D3QN (Proposed)", "CNC-2Pass / Contrast", "CNC-Only (No RL)", "TSN% / T1M%", "pW (vs 2Pass) / Note"],
        rows=t15_rows,
        col_widths_in=[1.62, 1.30, 1.20, 1.00, 0.72, 0.86],
        font_pt=5.95,
        subhdr_rows={0, 5, 8, 11, 15},
        center_cols={4, 5},
    )
    insert_para_after(
        t15_new._tbl,
        doc,
        "MDPI_4.3_table_footer",
        "*Block A pW: 10-seed Wilcoxon (Rep / T2M) vs. CNC-2Pass (vs. CNC-Only: pW = 0.0020/0.0020 on all rows). Block B: 5G Spec Ts = 5.76 μs, Tw = 20 μs, refresh 3.13%, Tmin = 25.8 μs. Block D: disabling Type 1 DVFS on congested_edge gives identical R = -20.90, T1M = 0.00%, maxT1 = 1.9946 ms (Prop. 1 Cond. iv). Block E: high-persistence virtual Qm gives default -3.83/12.17% vs -4.72/16.55% (2P) and congested -20.92/50.20% vs -24.83/60.81% (2P); merge 0.5/1.5 ms preserve 10/10 rank-1 (pW ≤ 0.0039).",
    )

    # -------------------------------------------------------------------------
    # 7. Section 6: Discussion (P102–P104) — tightened, zero redundant number repetition
    # -------------------------------------------------------------------------
    set_para_text(
        P[102],
        "Hierarchical synergy, MEC sharing, and energy trade-offs: The 2×2 role-separation test (Table 15E) proves that neither upper D3QN offloading nor lower deterministic CNC soft-packing suffices alone—removing CNC soft-packing collapses TSN compliance by ~15 pp and triples vision misses, whereas removing learned offloading nearly doubles vision misses. Comparing Tables 11 and 14 alongside the Type-3-fixed diagnostic isolates GCL-PPO's Type 3 stall specifically to Eq. (5) workload cancellation; removing cancellation under WC-MEC resolves PPO's default Type 3 stall (tying T2M at 11.34% vs. 12.18%), yet GCL-D3QN retains significant reward superiority on default (pW = 0.0098) and dominates both reward and T2M under Lindley queue saturation on congested_edge (7.9× tighter Std). From an energy perspective, GCL-D3QN's primary gain is vision deadline reliability and MEC queue relief rather than total sensor energy reduction: while deterministic EEE achieves 81.9–90.7% sensor-NIC idle-energy savings (79.2–85.8% under full 5GBASE-T LPI), moderating offloading increases local SoC compute energy, raising total sensor energy by +2.2–20.5% over CNC-Only (−77.6% vs. Local-Only) while lowering separately tracked MEC server energy (3.405 vs. 3.625 J/cycle on default).",
    )
    set_para_text(
        P[103],
        "Physical fidelity, causality, timing, and queue dynamics: Table 15 highlights four practical deployment takeaways. First, wire-level Ethernet MTU segmentation, non-preemptive guard bands, strict 9.0 ms gate closure, and non-zero Type 2 ROI split/fusion overheads (τmerge = 0.5–1.5 ms) amplify GCL-D3QN's lead over CNC-2Pass (up to 10/10 wins, pW = 0.0020) because learned offloading moderation avoids slot-boundary spillover and excessive partial-split penalties. Second, while nominal look-ahead DVFS is exactly causal (0.000 diff at δ = 0%), deployable Causal-DVFS under ±10–20% noise incurs +1.53 to +4.02 pp T2M versus oracle DVFS, and adversarial cross-node noise requires disabling Type 1 DVFS or applying (1 − δmax) slack capping (Proposition 1 Condition (iv), verified at zero reward cost on congested_edge). Third, substituting a textbook arrival–service physical Lindley device queue preserves rank-1 invariance on default (-3.37 vs. -4.11) and retains −6.92 pp lower T2M on congested_edge, though zero-shot reward dips (-23.12 vs. -22.36) when un-decayed local queues saturate without retraining under the new dynamics. Fourth, workstation 4-thread timings confirm a decisive runtime advantage over CNC-2Pass (whose max inference exceeds 10 ms on all four stressed presets and reaches P99 = 10.99 ms at M = 30), yet workstation maxima are comparative timings rather than certified RTOS WCET bounds.",
    )
    set_para_text(
        P[104],
        "Limitations and future work: All findings are bounded to our single-hop analytical simulation scope: (i) single-hop star topology rather than multi-hop bridged TSN paths; (ii) analytical network/energy models without hardware-measured PHY traces, switch/MEC energy inside the objective, or IEEE 802.1Qbu preemption; (iii) representative assumed workloads (Table 2) rather than factory packet captures; (iv) per-M independent training (zero-shot M = 15 → 30 preserves strong gains at fixed traffic mix, but severe class-mix shift on M = 20 heavy_vision drops reward to CNC-Only levels) and frozen-GCL reward loss at K = 100 ms due to omitted frozen-slot state conditioning; (v) no native re-implementation of external TSN-MEC DRL schemes with incompatible formulations (mitigated via same-environment 10-seed CleanRL GCL-PPO, CNC-2Pass, and restricted MINLP); and (vi) Proposition 1's bounded-envelope preconditions exclude link failures or noise exceeding 1 − θctrl. Future work will address OMNeT++/INET/NeSTiNg multi-hop 802.1Qbu validation [28,29], permutation-equivariant GNN policies, frozen-slot conditioning, full-system (sensor + switch + MEC) energy co-optimization, and C++/ONNX RTOS hardware-in-the-loop WCET certification.",
    )

    # -------------------------------------------------------------------------
    # 8. Section 7: Conclusions (P106) — aligned strictly with Reviewer Section 5.3
    # -------------------------------------------------------------------------
    set_para_text(
        P[106],
        "This paper proposed GCL-D3QN, a hierarchical cross-layer co-design framework for wired heterogeneous IIoT sensor networks separating an upper 5-action Dueling Double DQN offloading planner (13-D policy inputs derived from a 9-D MDP state, 14× per-node reduction from 70, αcoop = 0.15) from a deterministic lower CNC layer enforcing a Type 1 safety shield, IEEE 802.1Qbv egress slot mapping, parallel-slack DVFS, and deterministic IEEE 802.3az EEE. Across five per-M independently trained scenarios (M = 15–30) over ten seeds in a single-hop simulation, GCL-D3QN achieves 0.00% observed Type 1 deadline misses across all nominal presets within the formally characterized bounded operating envelope of Proposition 1 (Conditions (i)–(iv)), outperforms CNC-Only on 49/50 seed–scenario pairs (−22.2 to −44.0% vision misses, pW ≤ 0.0039), beats CNC-2Pass on 47/50 pairs in vision misses (5/5 presets pW ≤ 0.0039) and 42/50 in reward (pW ≤ 0.0039 on congested_edge/heavy_vision, statistically tied on strict_deadline), and runs in 1.62–2.24 ms on a workstation CPU (240× faster than the M = 10 restricted single-cycle MINLP oracle). Deterministic EEE sustains 81.9–90.7% modeled sensor-NIC idle-energy savings (79.2–85.8% under detailed 5GBASE-T LPI transitions), trading +2.2–20.5% higher total sensor energy versus CNC-Only (−77.6% vs. Local-Only) for superior vision deadline reliability and lower MEC backlog. Ten-seed WC-MEC, frame-level MTU/guard-band, causal-DVFS, physical Lindley device-queue, merge-overhead, and 2×2 role-separation verifications confirm co-design robustness within the single-hop analytical simulation boundary; multi-hop TSN validation, factory workload traces, GNN-based zero-shot transfer, and embedded RTOS hardware-in-the-loop WCET certification remain key directions for future work.",
    )

    # -------------------------------------------------------------------------
    # 9. Back Matter: Data Availability Statement (P111) + Slim Appendices A & B (Option A)
    # -------------------------------------------------------------------------
    set_para_text(
        P[111],
        [
            ("b", "Data Availability Statement: "),
            "The simulation code, configuration files, evaluation scripts, and aggregated per-seed summary statistics supporting the findings of this study are available from the corresponding author upon reasonable academic request (public repository archiving is deferred due to ongoing follow-up research and institutional intellectual property review). To support independent methodological reproduction, all mathematical formulations, deterministic cycle execution ordering, network architectures, training hyperparameters, fixed checkpoint selection criteria, and random seed definitions are fully documented in Sections 3–5 and Appendices A–B.",
        ],
    )

    # Appendix A: Complete Proposition 1 Conditions (i)-(iv) + Pure Algebraic Proof + Separated Remark
    cur = P[112]._p
    p_app_a = insert_para_after(cur, doc, "MDPI_2.1_heading1", "Appendix A. Formal Proof of Proposition 1 (Type 1 Bounded-Envelope Safety Shield)")
    p_a1 = insert_para_after(
        p_app_a._p,
        doc,
        "MDPI_3.1_text",
        [
            ("b", "Proposition 1 (Sufficient Conditions for Bounded-Envelope Zero Type 1 Control Deadline Miss). "),
            "Consider cycle t with N1 = |ℳ1| Type 1 control PLC gateways (Tm ∈ [16, 44] KB, Cm = 0.12 Mcycles/KB, W1,max = 5.28 Mcycles, flocal = 2.0 GHz, am ∈ [0, 1.0] ms, w1 = 2.0 ms) sharing contiguous Protected Window Slots 0–1 ([0, 2.0] ms, tclose = 2.0 ms) on a 5 Gbps egress link (Rlink = 625 KB/ms, Dprop = 0.05 ms) and MEC capacity Fedge (ρ1 = 48.0), under bounded payload observation noise |T̂m − Tm| ≤ δmax Tm (δmax ∈ [0, 1)) and zero clock drift (εsync = 0). Under the CNC Safety Shield—assigning um* = 0.50, em* = 1 in Protected Window Slots 0–1 (arr_slot = clip(⌊am/Tslot⌋, 0, 1) if load < 0.75 Tslot, else least-loaded) whenever τ̂loc,full,m > θctrl w1 or Qm > 1.0 KB, and um* = 0.00, em* = 1 otherwise—every Type 1 task satisfies τtot,m ≤ w1 = 2.0 ms (and Qm(t) = 0 inductively for all t ≥ 1) if all four conditions hold: ",
            "(i) Threshold & Initial State: θctrl ≤ 1 − δmax and Qm(0) = 0; ",
            "(ii) Protected Window Capacity: N1 τtx,1,max < 0.75 Tslot (where τtx,1,max = 0.5 T1,max / Rlink = 0.0352 ms); ",
            "(iii) Worst-Case Offload Bound: τoff,1,max := N1 τtx,1,max + Dprop + τedge,1,max ≤ w1 − Tw = 1.98 ms, where τedge,1,max = (Σk ωk,max)/(Fedge ρ1) (Primary MEC Eq. (5)) or (N1·0.5 W1,max)/Fedge (WC-MEC), with Σk ωk,max = N1(0.5 W1,max ρ1) + N2(W2,max ρ2) + N3(W3,max ρ3) (W2,max = 108, W3,max = 10 Mcycles); and ",
            "(iv) Type 1 DVFS Safety Margin: either (a) nominal δmax = 0 (Eq. (6) slack capped at 0.96 w1 = 1.92 ms), (b) Type 1 local DVFS disabled (feff,m = flocal = 2.0 GHz), or (c) margin-capped Type 1 slack ≤ (1 − δmax)(w1 − Tw).",
        ],
    )
    p_a2 = insert_para_after(
        p_a1._p,
        doc,
        "MDPI_3.1_text",
        [
            ("b", "Proof (Purely Algebraic; No Empirical Assumptions). "),
            "Proceed by induction on t assuming Qm(t) = 0 (base case Qm(0) = 0 by (i)). Case 1 (um* = 0.00): The shield gives τ̂loc,full,m = (T̂m Cm)/flocal ≤ θctrl w1. Since T̂m ≥ (1 − δmax) Tm, true completion delay satisfies τtot,m = (Tm Cm)/flocal ≤ (θctrl/(1 − δmax)) w1 ≤ w1 by (i). Case 2 (um* = 0.50): (a) Local branch: unscaled time is 0.5 W1,max/flocal = 1.32 ms; under (iv-a) Eq. (6) bounds τloc,eff,m ≤ 0.96 w1 = 1.92 ms; under (iv-b) τloc,eff,m ≤ 1.32 ms; under (iv-c) feff,m ≥ 0.5 Ŵm / ((1 − δmax)(w1 − Tw)) ⇒ τloc,eff,m = 0.5 Wm / feff,m ≤ (Wm/Ŵm)(1 − δmax)(w1 − Tw) ≤ w1 − Tw. In all three subcases of (iv), τloc,eff,m + Tw ≤ w1. (b) Network branch: Because all Type 1 tasks share PCP 7, arrive within am ∈ [0, 1.0] ms, and enter arr_slot ∈ {0, 1} whose cumulative load satisfies N1 τtx,1,max < 0.75 ms by (ii), even if all N1 sensors arrive simultaneously at am = 1.0 ms (Slot 1), serialization completes by 1.0 + N1 τtx,1,max < 1.75 ms < tclose = 2.0 ms. Hence Dbase = 0, slot overflow Om = 0, and τnet,1 ≤ N1 τtx,1,max + Dprop. (c) Offload branch: Adding worst-case MEC service τedge,1,max gives τoff,1 + Tw ≤ τoff,1,max + Tw ≤ w1 by (iii). Taking the max of local and offload branches yields τtot,m ≤ w1 in both Case 1 and Case 2; thus Equation (2) (and physical Lindley queues) maintains Qm(t + 1) = 0, completing the induction. □ ",
            ("b", "Reproducible Preset Bounds: "),
            "Evaluating (ii)–(iii) across all five presets yields: default (N1/N2/N3 = 3/8/4, Fedge = 50 GHz): Σωmax = 2580.16, τnet,1,max = 0.1556 ms, τedge,1,max = 1.0751 ms → τoff,1,max = 1.2307 ms (WC-MEC 0.3140 ms); heavy_vision (3/14/3, 75 GHz): Σωmax = 4190.16 → 1.3195 ms (0.2612 ms); strict_deadline (6/6/3, 50 GHz): Σωmax = 2410.32, τnet,1,max = 0.2612 ms → 1.2655 ms (0.5780 ms); congested_edge (3/8/4, 38 GHz): Σωmax = 2580.16 → 1.5702 ms (0.3640 ms); large_scale (6/15/9, 90 GHz): Σωmax = 4900.32 → 1.3955 ms (0.4372 ms)—all strictly below w1 − Tw = 1.98 ms.",
        ],
    )
    p_a3 = insert_para_after(
        p_a2._p,
        doc,
        "MDPI_3.1_text",
        [
            ("b", "Remark (Separation of Formal Guarantees from Empirical Stress Tests & Failure Boundaries). "),
            "Empirical observations in Section 5.6 are separate from the proof above: across 60,000 nominal cycles (δmax = 0, θctrl = 0.85), observed maxima of 1.6998–1.7000 ms match the Case 1 analytical ceiling θctrl w1 = 1.7000 ms. Violating (i) (δmax = 0.20, θctrl = 0.85) yields a theoretical breach of (0.85/0.80)×2.0 = 2.125 ms (matching observed 2.119 ms, 0.44–0.49% T1M in Table 15D). Notably, under uncompensated Eq. (6) Causal-DVFS (violating (iv) at δmax = 0.20), adversarial cross-node noise (own −20% error paired with +20% competitor overestimation) could theoretically push local execution to 0.96 w1/0.80 + Tw = 2.42 ms > w1, even though zero misses occurred across 36,000 random stress cycles at θctrl = 0.80 (Table 15D, max 1.995 ms); enforcing (iv-b) (disabling Type 1 DVFS) restores formal guarantee on congested_edge at zero reward cost (R = −20.90, maxT1 = 1.9946 ms). Outside Conditions (i)–(iv) (e.g., link outage or extreme MEC depletion), zero misses are not guaranteed and the shield operates strictly as an overshoot-minimizing fallback.",
        ],
    )

    p_app_b = insert_para_after(p_a3._p, doc, "MDPI_2.1_heading1", "Appendix B. Reproducibility Protocol and Complete 10-Seed Ablation Statistics")
    p_b1 = insert_para_after(
        p_app_b._p,
        doc,
        "MDPI_3.1_text",
        [
            ("b", "Implementation & Evaluation Protocol: "),
            "(1) Platform: Python 3.12.3, PyTorch 2.15.0+cu132 (CUDA 13.2), Gymnasium 1.4.0, NumPy 2.5.4; Xeon Gold 6230 (2.10 GHz, 40 threads, 62 GiB RAM), RTX 3060 (12 GB); isolated torch.set_num_threads(4) timing after 1-step warmup. (2) Encoding: 9-D state divided by STATE_NORM = [800, 0.25, 100, 300, 1000, 10, 30, 10, 1], concatenated with class-masked 3-D cctx(t) (vnorm > 0.85 T1, 0.50 < vnorm ≤ 0.85 T2) and m/(M − 1) → 13-D input. (3) Networks: D3QN 13→256→256 (LN+ReLU), Value 256→128→1, Advantage 256→128→5 (136,966 params), SmoothL1, Adam (lr = 5×10⁻⁴, clip 5.0), buffer 20,000, batch 64/2 steps, target sync/8 ep, ε: 1.0 → 0.02 (0.980/ep). GCL-PPO uses separate Actor (lr = 3×10⁻⁴, final weights ×0.1, bias 0) and Critic (5×10⁻⁴), 4-ep rollout (4 epochs, mb 32, clip 0.20, GAE 0.95, KL 0.03; 1,000-ep adds linear LR decay to 5%, entropy 0.05→0.005, return-std scaling). (4) Seeding & Checkpoints: Ten seeds {42, 100, 2024, 7, 123, 2025, 314, 999, 512, 77}; train env seed = seed×1000+ep; eval uses fixed final ep = 250 weights (no validation cherry-picking) over 30 CRN episodes (10000+100i+ep); Eq. (17) tie-break = NumPy argmin (earliest slot). Table A1 details full 10-seed ablation statistics.",
        ],
    )
    p_ta1_cap = insert_para_after(
        p_b1._p,
        doc,
        "MDPI_4.1.1_one_table_caption",
        "Table A1. Complete ten-seed ablation paired statistics (GCL-D3QN Proposed 13d/5a vs. each variant on default and congested_edge; n = 10, df = 9).",
    )
    ta1_rows = [
        ["default (Proposed Median Rep = -2.96; Mean = -3.36±0.92)", "", "", "", "", "", ""],
        ["vs. Vanilla D3QN (Flat 70)", "-11.64", "+8.33 [+6.89, +9.77]", "<0.0001 / 0.0020", "+4.14", "10/10", "-16.58 pp (<0.0001)"],
        ["vs. DQN (Flat 70)", "-11.91", "+8.90 [+5.67, +12.12]", "0.0002 / 0.0020", "+1.97", "10/10", "-15.91 pp (0.0011)"],
        ["vs. DDQN (Flat 70)", "-11.82", "+9.28 [+6.72, +11.84]", "<0.0001 / 0.0020", "+2.59", "10/10", "-18.30 pp (0.0001)"],
        ["vs. GCL-PPO (250 ep)", "-10.81", "+7.35 [+6.73, +7.97]", "<0.0001 / 0.0020", "+8.45", "10/10", "-3.08 pp (0.0004)"],
        ["vs. CNC-Only (No RL)", "-5.97", "+2.55 [+1.88, +3.22]", "<0.0001 / 0.0020", "+2.73", "10/10", "-9.11 pp (<0.0001)"],
        ["vs. CNC-2Pass (Iter. BR)", "-4.11", "+0.74 [+0.12, +1.36]", "0.0247 / 0.0840", "+0.85", "9/10", "-4.19 pp (<0.0001)"],
        ["vs. +Global Mean (19-dim)", "-3.03", "-0.22 [-0.80, +0.37]", "0.4237 / 1.0000", "-0.27", "5/10", "+0.54 pp (0.3541)"],
        ["vs. w/o Class Ctx (10-dim)", "-3.00", "-0.09 [-0.70, +0.53]", "0.7589 / 0.4316", "-0.10", "7/10", "+0.31 pp (0.5979)"],
        ["vs. w/o Det. EEE (10-act)", "-3.38", "-0.01 [-0.60, +0.59]", "0.9832 / 0.1602", "-0.01", "8/10*", "+0.06 pp (0.9108)"],
        ["vs. w/o Shielded Mask", "-3.17", "-0.13 [-0.65, +0.40]", "0.5943 / 0.1934", "-0.17", "8/10", "+0.22 pp (0.6590)"],
        ["vs. w/o Coop (α = 0)", "-3.03", "-0.26 [-0.88, +0.36]", "0.3609 / 0.4922", "-0.30", "4/10", "+0.48 pp (0.4310)"],
        ["congested_edge (Proposed Median Rep = -16.37; Mean = -17.77±3.25)", "", "", "", "", "", ""],
        ["vs. CNC-Only (No RL)", "-23.29", "+5.49 [+3.31, +7.66]", "0.0003 / 0.0020", "+1.80", "10/10", "-15.11 pp (<0.0001)"],
        ["vs. CNC-2Pass (Iter. BR)", "-22.17", "+4.30 [+2.13, +6.47]", "0.0015 / 0.0039", "+1.42", "9/10", "-11.95 pp (0.0003)"],
        ["vs. GCL-PPO (250 ep)", "-62.56", "+47.86 [+29.27, +66.45]", "0.0003 / 0.0020", "+1.84", "10/10", "-39.32 pp (0.0003)"],
        ["vs. +Global Mean (19-dim)", "-17.82", "+0.31 [-0.86, +1.47]", "0.5627 / 0.4922", "+0.19", "6/10", "-0.34 pp (0.8016)"],
        ["vs. w/o Class Ctx (10-dim)", "-18.08", "+0.57 [-1.08, +2.22]", "0.4544 / 0.3223", "+0.25", "7/10", "-0.98 pp (0.5585)"],
        ["vs. w/o Det. EEE (10-act)", "-18.74", "+1.19 [-0.95, +3.32]", "0.2395 / 0.1602", "+0.40", "8/10*", "-1.49 pp (0.4624)"],
        ["vs. w/o Shielded Mask", "-18.44", "+0.97 [-0.58, +2.51]", "0.1898 / 0.1602", "+0.45", "7/10", "-1.85 pp (0.1215)"],
        ["vs. w/o Coop (α = 0)", "-19.60", "+1.52 [-1.19, +4.22]", "0.2373 / 0.2754", "+0.40", "7/10", "-3.07 pp (0.2013)"],
    ]
    ta1_new = build_mdpi_table_after(
        p_ta1_cap._p,
        doc,
        headers=["Ablation Comparison (Proposed vs.)", "Var. Med.", "Rep Δ [95% CI]", "pt / exact pW", "Cohen's d", "Rep Wins", "T2M Δ (pt)"],
        rows=ta1_rows,
        col_widths_in=[1.55, 0.58, 1.32, 1.05, 0.58, 0.55, 1.07],
        font_pt=6.3,
        subhdr_rows={0, 12},
        center_cols={1, 2, 3, 4, 5, 6},
    )
    insert_para_after(
        ta1_new._tbl,
        doc,
        "MDPI_4.3_table_footer",
        "*Vs. w/o Det. EEE (10-act): Proposed wins 10/10 seeds in modeled NIC EEE% on both default (+2.48 pp, pW = 0.0020) and congested_edge (+13.52 pp, pW = 0.0020). Individual component ablations (rows 7–11 and 16–20) are non-significant at α = 0.05 (n = 10) and reported with full uncertainty.",
    )

    # -------------------------------------------------------------------------
    # 10. Abbreviations Table [T30]: update IPDV->ICDV, add GPS/GVSP/IFG/WC-MEC, drop SOTA/WCET if unused
    # -------------------------------------------------------------------------
    for row in T[30].rows:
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

    # Save intermediate docx then swap embedded PNGs directly in the zip
    tmp_path = OUT_DOCX.with_suffix(".tmp.docx")
    doc.save(str(tmp_path))

    img_swap = {
        "word/media/image5.png": FIG_DIR / "fig1_system_architecture_gcl.png",
        "word/media/image6.png": FIG_DIR / "fig2_default_multimetric.png",
        "word/media/image7.png": FIG_DIR / "fig3_cross_scenario_performance.png",
        "word/media/image8.png": FIG_DIR / "fig4_training_convergence.png",
        "word/media/image9.png": FIG_DIR / "fig5_ablation_and_sensitivity.png",
        "word/media/image10.png": FIG_DIR / "fig6_s4_minlp_oracle.png",
        "word/media/image11.png": FIG_DIR / "fig7_s6_robustness.png",
    }
    with zipfile.ZipFile(tmp_path, "r") as zin, zipfile.ZipFile(OUT_DOCX, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename in img_swap:
                zout.writestr(item, img_swap[item.filename].read_bytes())
            else:
                zout.writestr(item, zin.read(item.filename))
    tmp_path.unlink()
    print(f"[OK] Built English v7 manuscript -> {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
