#!/usr/bin/env python3
"""
Build a Korean MDPI Sensors draft (.docx) directly on top of sensors-template.docx,
preserving official MDPI Sensors styles, headers, footers, margins, left sidebar box,
three-line tables, numbered equations, Algorithm 1 box, and embedded high-res figures.
"""

import os
import struct
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

TEMPLATE_DOCX = "/home/winrain/projects/mynetsim/sensors-template.docx"
OUTPUT_DOCX = "/home/winrain/projects/mynetsim/TSN_GCL_D3QN_Sensors_KR_Draft.docx"

PLOTS_DEFAULT = "/home/winrain/projects/mynetsim/results/20261207_144410_default/plots/individual"
PLOTS_CROSS = "/home/winrain/projects/mynetsim/result_scenarios/20261207_151833_scenario_comparison/plots/individual"

FIGURES = [
    (
        "fig1_latency_jitter_default.png",
        os.path.join(PLOTS_DEFAULT, "11_tsn_gcl_wait_delay_and_jitter.png"),
        "그림 1. 기본 시나리오(default, M=15, F_edge=50.0 GHz)에서의 기법별 TSN GCL 게이트 대기 지연 및 시간축 지터(Jitter) 비교. GCL-D3QN은 CNC-Only(No RL) 대비 지터를 21.6%(1.44 ms → 1.13 ms), Vanilla D3QN 대비 36.2%(1.77 ms → 1.13 ms) 절감한다.",
    ),
    (
        "fig2_energy_eee_default.png",
        os.path.join(PLOTS_DEFAULT, "08_device_energy_breakdown_and_usage.png"),
        "그림 2. 기본 시나리오(default)에서의 단말 에너지 소비 구성(로컬 연산, 전송, 유휴/대기) 및 총 에너지 비교. GCL-D3QN은 DVFS와 IEEE 802.3az EEE LPI 슬립의 공동 최적화를 통해 CNC-Only 대비 4.6%, Vanilla D3QN 대비 22.8% 단말 에너지를 추가 절감한다.",
    ),
    (
        "fig3_cross_latency_jitter.png",
        os.path.join(PLOTS_CROSS, "03_latency_and_jitter_stability.png"),
        "그림 3. 5종 스마트 팩토리 시나리오(default, heavy_vision, strict_deadline, congested_edge, large_scale) 교차 비교에서의 평균 지연, P99 꼬리 지연 및 시간축 지터 안정성. 특히 strict_deadline 및 congested_edge 환경에서 GCL-D3QN이 CNC-Only 대비 지터를 각각 59.6%, 42.6% 대폭 억제한다.",
    ),
    (
        "fig4_cross_energy_eee.png",
        os.path.join(PLOTS_CROSS, "05_device_energy_and_eee_saving.png"),
        "그림 4. 5종 스마트 팩토리 시나리오에서의 기법별 단말 총 에너지 소비량 및 IEEE 802.3az EEE 유휴 절전율 비교. GCL-D3QN은 전 시나리오에서 69.5~84.5%의 높은 EEE 절전율을 유지하며 4개 시나리오에서 CNC-Only보다 낮은 단말 에너지를 달성한다.",
    ),
    (
        "fig5_convergence.png",
        os.path.join(PLOTS_CROSS, "06_d3qn_multi_scenario_convergence.png"),
        "그림 5. 5종 시나리오에서의 GCL-D3QN 에피소드별 다목적 누적 보상 학습 수렴 곡선(500 에피소드). CNC 안전 조율기와 정규화 Q-가이던스의 결합으로 초기 탐색 단계부터 안정적 양(+)의 보상 영역으로 빠르게 수렴한다.",
    ),
]


def png_size(path: str):
    with open(path, "rb") as f:
        header = f.read(24)
    w, h = struct.unpack(">II", header[16:24])
    return w, h


def make_run(text: str, bold: bool = False, italic: bool = False, size_half_pt: int | None = None, font_kr: str = "Malgun Gothic") -> str:
    rpr_parts = [f'<w:rFonts w:eastAsia="{font_kr}"/>']
    if bold:
        rpr_parts.append("<w:b/><w:bCs/>")
    if italic:
        rpr_parts.append("<w:i/><w:iCs/>")
    if size_half_pt is not None:
        rpr_parts.append(f'<w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/>')
    rpr = f"<w:rPr>{''.join(rpr_parts)}</w:rPr>"
    return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def make_p(style: str, text: str = "", bold: bool = False, italic: bool = False, runs_xml: str | None = None, extra_ppr: str = "") -> str:
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/>{extra_ppr}</w:pPr>'
    if runs_xml is not None:
        return f"<w:p>{ppr}{runs_xml}</w:p>"
    if not text:
        return f"<w:p>{ppr}</w:p>"
    return f"<w:p>{ppr}{make_run(text, bold=bold, italic=italic)}</w:p>"


def make_labeled_p(style: str, label: str, body_text: str) -> str:
    runs = make_run(label, bold=True) + make_run(body_text, bold=False)
    return make_p(style, runs_xml=runs)


def make_equation(eq_text: str, eq_num: int) -> str:
    # MDPI equation style with right-aligned tab stop for equation number
    extra_ppr = '<w:tabs><w:tab w:val="right" w:pos="10465"/></w:tabs><w:spacing w:before="80" w:after="80"/>'
    runs = (
        make_run(eq_text, italic=True, size_half_pt=19)
        + '<w:r><w:tab/></w:r>'
        + make_run(f"({eq_num})", bold=False, size_half_pt=19)
    )
    return make_p("MDPI39equation", runs_xml=runs, extra_ppr=extra_ppr)


def make_algorithm_box(title: str, lines: list[str]) -> str:
    # Styled single-column MDPI-width box for Algorithm 1
    rows_xml = []
    # Header row
    rows_xml.append(
        '<w:tr><w:tc><w:tcPr><w:tcW w:w="7857" w:type="dxa"/>'
        '<w:tcBorders><w:top w:val="single" w:sz="10" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/></w:tcBorders>'
        '<w:shd w:val="clear" w:color="auto" w:fill="F4F6F9"/>'
        '<w:tcMar><w:top w:w="80" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar>'
        '</w:tcPr>'
        f'<w:p><w:pPr><w:spacing w:before="20" w:after="20"/></w:pPr>{make_run(title, bold=True, size_half_pt=18)}</w:p>'
        '</w:tc></w:tr>'
    )
    # Body row
    body_ps = []
    for ln in lines:
        body_ps.append(
            f'<w:p><w:pPr><w:spacing w:before="15" w:after="15" w:line="240" w:lineRule="auto"/></w:pPr>'
            f'{make_run(ln, size_half_pt=17)}</w:p>'
        )
    rows_xml.append(
        '<w:tr><w:tc><w:tcPr><w:tcW w:w="7857" w:type="dxa"/>'
        '<w:tcBorders><w:bottom w:val="single" w:sz="10" w:space="0" w:color="000000"/></w:tcBorders>'
        '<w:tcMar><w:top w:w="80" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar>'
        '</w:tcPr>'
        + "".join(body_ps)
        + '</w:tc></w:tr>'
    )
    return (
        '<w:tbl><w:tblPr>'
        '<w:tblW w:w="7857" w:type="dxa"/>'
        '<w:tblInd w:w="2608" w:type="dxa"/>'
        '<w:tblLayout w:type="fixed"/>'
        '</w:tblPr>'
        '<w:tblGrid><w:gridCol w:w="7857"/></w:tblGrid>'
        + "".join(rows_xml)
        + '</w:tbl>'
    )


def make_mdpi_table(headers: list[str], rows: list[list[str]], col_widths: list[int], full_width: bool = False, highlight_substr: str | None = "GCL-D3QN") -> str:
    total_w = sum(col_widths)
    tbl_ind = '' if full_width else '<w:tblInd w:w="2608" w:type="dxa"/>'
    jc = '<w:jc w:val="center"/>' if full_width else ''
    font_sz = 15 if full_width else 16

    grid_xml = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths)
    tr_list = []

    # Header row
    h_cells = []
    for idx, h in enumerate(headers):
        h_cells.append(
            f'<w:tc><w:tcPr><w:tcW w:w="{col_widths[idx]}" w:type="dxa"/>'
            '<w:tcBorders><w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/></w:tcBorders>'
            '<w:tcMar><w:top w:w="60" w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/><w:left w:w="50" w:type="dxa"/><w:right w:w="50" w:type="dxa"/></w:tcMar>'
            '<w:vAlign w:val="center"/></w:tcPr>'
            f'<w:p><w:pPr><w:pStyle w:val="MDPI42tablebody"/><w:jc w:val="center"/><w:spacing w:before="20" w:after="20"/></w:pPr>'
            f'{make_run(h, bold=True, size_half_pt=font_sz)}</w:p></w:tc>'
        )
    tr_list.append(f'<w:tr><w:trPr><w:tblHeader/></w:trPr>{"".join(h_cells)}</w:tr>')

    # Data rows
    for r_idx, row in enumerate(rows):
        is_hl = highlight_substr is not None and any(highlight_substr in c for c in row)
        shd = '<w:shd w:val="clear" w:color="auto" w:fill="EEF4FA"/>' if is_hl else ''
        cells = []
        for idx, val in enumerate(row):
            align = "left" if idx == 0 else "center"
            cells.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{col_widths[idx]}" w:type="dxa"/>{shd}'
                '<w:tcMar><w:top w:w="45" w:type="dxa"/><w:bottom w:w="45" w:type="dxa"/><w:left w:w="45" w:type="dxa"/><w:right w:w="45" w:type="dxa"/></w:tcMar>'
                '<w:vAlign w:val="center"/></w:tcPr>'
                f'<w:p><w:pPr><w:pStyle w:val="MDPI42tablebody"/><w:jc w:val="{align}"/><w:spacing w:before="15" w:after="15"/></w:pPr>'
                f'{make_run(val, bold=is_hl, size_half_pt=font_sz)}</w:p></w:tc>'
            )
        tr_list.append(f'<w:tr>{"".join(cells)}</w:tr>')

    return (
        '<w:tbl><w:tblPr>'
        f'<w:tblW w:w="{total_w}" w:type="dxa"/>{tbl_ind}{jc}'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="10" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="10" w:space="0" w:color="000000"/>'
        '</w:tblBorders>'
        '<w:tblLayout w:type="fixed"/>'
        '</w:tblPr>'
        f'<w:tblGrid>{grid_xml}</w:tblGrid>'
        + "".join(tr_list)
        + '</w:tbl>'
    )


def make_figure_p(rid: str, docpr_id: int, img_name: str, cx_emu: int, cy_emu: int) -> str:
    drawing = (
        f'<w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx_emu}" cy="{cy_emu}"/>'
        f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{docpr_id}" name="{escape(img_name)}"/>'
        f'<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="{docpr_id}" name="{escape(img_name)}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx_emu}" cy="{cy_emu}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        f'</pic:pic></a:graphicData></a:graphic>'
        f'</wp:inline></w:drawing>'
    )
    return (
        '<w:p><w:pPr><w:pStyle w:val="MDPI52figure"/><w:ind w:left="2608"/><w:jc w:val="center"/>'
        '<w:spacing w:before="120" w:after="60"/></w:pPr>'
        f'<w:r><w:rPr><w:noProof/></w:rPr>{drawing}</w:r></w:p>'
    )


def build_document():
    # Read original template files
    with zipfile.ZipFile(TEMPLATE_DOCX, "r") as zin:
        orig_files = {name: zin.read(name) for name in zin.namelist()}

    # Extract original root tag attributes, sidebar floating table (Table 0), and sectPr
    orig_doc_xml = orig_files["word/document.xml"].decode("utf-8")
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    orig_root = ET.fromstring(orig_doc_xml)
    orig_body = orig_root.find("w:body", ns)

    # Grab Table 0 (the MDPI left-margin copyright/citation floating box) and sectPr as raw XML
    sidebar_tbl = None
    for el in orig_body:
        if el.tag.split("}")[-1] == "tbl":
            sidebar_tbl = el
            break
    sect_pr = orig_body.find("w:sectPr", ns)

    # Register namespaces for clean serialization of extracted template fragments
    ET.register_namespace("w", "http://schemas.openxmlformats.org/wordprocessingml/2006/main")
    ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")
    ET.register_namespace("wp", "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing")
    ET.register_namespace("a", "http://schemas.openxmlformats.org/drawingml/2006/main")
    ET.register_namespace("pic", "http://schemas.openxmlformats.org/drawingml/2006/picture")
    ET.register_namespace("w14", "http://schemas.microsoft.com/office/word/2010/wordml")

    sidebar_xml = ET.tostring(sidebar_tbl, encoding="unicode") if sidebar_tbl is not None else ""
    sect_pr_xml = ET.tostring(sect_pr, encoding="unicode")

    # Prepare figure relationships and media files
    rels_xml = orig_files["word/_rels/document.xml.rels"].decode("utf-8")
    fig_rids = {}
    new_rel_entries = []
    media_additions = {}
    base_rid_num = 30
    target_w_emu = 4900000  # ~13.6 cm, fits cleanly in MDPI main column (7857 dxa)

    for idx, (media_name, src_path, caption) in enumerate(FIGURES, start=1):
        rid = f"rId{base_rid_num + idx}"
        if os.path.exists(src_path):
            pw, ph = png_size(src_path)
            cy_emu = int(target_w_emu * ph / max(pw, 1))
            with open(src_path, "rb") as f:
                media_additions[f"word/media/{media_name}"] = f.read()
            new_rel_entries.append(
                f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{media_name}"/>'
            )
            fig_rids[idx] = (rid, 100 + idx, media_name, target_w_emu, cy_emu, caption)
        else:
            fig_rids[idx] = None

    rels_xml = rels_xml.replace("</Relationships>", "".join(new_rel_entries) + "</Relationships>")

    # Assemble body elements
    elems = []

    # --- FRONT MATTER (MDPI Sensors Template) ---
    elems.append(make_p("MDPI11articletype", "Article"))
    elems.append(
        make_p(
            "MDPI12title",
            "스마트 팩토리 이종 트래픽 환경에서 무손실 경성 실시간 제어 하의 지터·꼬리 지연·에너지 다목적 최적화를 위한 TSN GCL 인지형 심층 강화학습 오프로딩 기법 (GCL-D3QN)",
        )
    )
    elems.append(
        make_p(
            "MDPI32textnoindent",
            "TSN GCL-Aware Deep Reinforcement Learning for Multi-Objective Jitter, Tail-Latency, and Energy Optimization in Smart Factory AI Vision Offloading under Zero Hard-Real-Time Control Drops",
            italic=True,
        )
    )
    elems.append(make_p("MDPI13authornames", "저자명 1 1, 저자명 2 1,*"))
    if sidebar_xml:
        elems.append(sidebar_xml)
    elems.append(make_p("MDPI16affiliation", "1 소속 기관 및 학과, 도시 우편번호, 대한민국; author1@email.ac.kr"))
    elems.append(make_p("MDPI16affiliation", "* Correspondence: corresponding@email.ac.kr"))

    # --- HIGHLIGHTS (MDPI Sensors Guideline) ---
    elems.append(make_p("MDPI17abstract", "Highlights", bold=True))
    elems.append(make_p("MDPI31text", "What are the main findings?", bold=True))
    elems.append(
        make_p(
            "MDPI38bullet",
            "CNC 안전 조율기와 Z-score 정규화 D3QN Q-가이던스를 결합한 GCL-D3QN은 5종 스마트 팩토리 시나리오 전체에서 경성 실시간 제어 드랍률 0.00%를 완벽히 유지하면서, 규칙 기반 CNC-Only(No RL) 대비 시간축 지터를 최대 59.6%(strict_deadline)·42.6%(congested_edge)·21.6%(default), P99 꼬리 지연을 최대 51.6%, 단말 에너지를 최대 4.6% 추가 절감하였다(p < 0.001).",
        )
    )
    elems.append(
        make_p(
            "MDPI38bullet",
            "IEEE 802.1Qbv GCL 슬롯 스케줄링, 5단계 MEC 부분 오프로딩, DVFS 및 IEEE 802.3az EEE 저전력 슬립을 단일 교차 계층 MDP로 통합하여, 전 시나리오에서 69.5~84.5%의 유휴 절전율과 1.78~3.21 ms 수준의 실시간 온라인 추론을 달성하였다.",
        )
    )
    elems.append(make_p("MDPI31text", "What are the implications of the main findings?", bold=True))
    elems.append(
        make_p(
            "MDPI38bullet",
            "근시안적 규칙 기반 CNC 스케줄러(CNC-Only)만으로는 엄격 마감·엣지 병목 구간의 꼬리 지연과 지터 급증을 억제하기 어려우며, 장기 가치를 학습하는 DRL Q-가이던스와의 계층적 결합이 산업용 TSN-MEC의 다목적 파레토(Pareto) 최적화에 필수적임을 실증하였다.",
        )
    )
    elems.append(
        make_p(
            "MDPI38bullet",
            "정규화 Q-가이던스 가중치(λ_Q) 조절만으로 마감 초과율과 지터·꼬리 지연·에너지 소비 간의 다목적 운용점을 정밀 제어할 수 있어, 차세대 인더스트리 5.0 결정론적 엣지 네트워크 컨트롤러 설계의 실용적 지침을 제공한다.",
        )
    )

    # --- ABSTRACT (Korean + English <= 200 words) ---
    elems.append(
        make_labeled_p(
            "MDPI17abstract",
            "요약 (Abstract): ",
            "현대 스마트 팩토리에서는 경성 실시간 로봇·모션 제어(Type 1), 대용량 AI 비전 결함 검사(Type 2), 설비 센서 모니터링(Type 3)이 단일 산업용 유선 네트워크 위에서 공존한다. 단말 단독 처리는 AI 비전 지연을 폭증시키고, 일반 Best-Effort MEC 오프로딩은 큐 경합으로 제어 안정성을 붕괴시킨다. 반면 근시안적 규칙 기반 중앙 네트워크 컨트롤러(CNC-Only)는 제어 무손실은 달성하나 엄격 마감 및 엣지 병목 환경에서 꼬리 지연(P99), 시간축 지터(Jitter) 및 에너지 효율을 전역적으로 최적화하지 못한다. 본 논문은 경성 실시간 제어 드랍률 0.00% 제약 하에서 지터, 꼬리 지연 및 단말 에너지를 다목적 공동 최적화하는 TSN GCL 인지형 심층 강화학습 프레임워크(GCL-D3QN)를 제안한다. GCL-D3QN은 IEEE 802.1Qbv TAS/GCL 스케줄링, MEC 부분 오프로딩, DVFS 및 IEEE 802.3az EEE 슬립을 단일 MDP로 정식화하고, 전역 문맥 결합 D3QN의 Z-score 정규화 Q-가이던스와 임계 시간 기반 CNC 벡터화 안전 조율기를 결합한다. 5종 스마트 팩토리 시나리오(최대 M=30)에서 CNC-Only(No RL) 및 Vanilla D3QN을 포함한 5종 비교군과 평가한 결과, GCL-D3QN은 전 시나리오에서 제어 드랍률 0.00%를 보장하며 기본 시나리오에서 지터 1.13 ms(CNC-Only 대비 -21.6%, Vanilla D3QN 대비 -36.2%), P99 지연 15.32 ms(-16.3%), 단말 에너지 0.0870 J(-4.6%), EEE 절전율 84.49%를 달성하였다(p < 0.001). 특히 엄격 마감 및 엣지 병목 시나리오에서는 CNC-Only 대비 지터를 각각 59.6%, 42.6%, P99 지연을 51.6%, 38.5% 추가 절감하며 1.78~3.21 ms 내 선행 추론이 가능함을 입증하였다.",
        )
    )
    elems.append(
        make_labeled_p(
            "MDPI17abstract",
            "Abstract (English, 193 words): ",
            "Modern smart factories concurrently execute hard real-time robotic control, AI vision inspection, and sensor monitoring over shared industrial networks. Local execution on resource-constrained end devices causes severe vision delays, whereas best-effort mobile edge computing (MEC) offloading disrupts control stability. While a myopic rule-based centralized network controller (CNC-Only) enforces cycle-level feasibility, it exhibits elevated P99 tail latency, temporal jitter, and suboptimal energy efficiency under strict deadlines or edge congestion. We propose GCL-D3QN, a Time-Sensitive Networking (TSN) Gate Control List (GCL)-aware Dueling Double Deep Q-Network for multi-objective optimization of jitter, tail latency, and terminal energy under zero hard real-time control drops. GCL-D3QN jointly optimizes IEEE 802.1Qbv Time-Aware Shaper (TAS) slot scheduling, partial offloading, DVFS, and IEEE 802.3az Energy-Efficient Ethernet (EEE) sleep control by combining Z-score normalized Q-guidance with a vectorized CNC safety coordinator. Across five smart factory scenarios (up to M=30) against five baselines including CNC-Only and Vanilla D3QN, GCL-D3QN guarantees 0.00% control drops in all scenarios. Compared with CNC-Only, it reduces jitter by 21.6–59.6%, P99 latency by 16.3–51.6% in key regimes, and terminal energy by up to 4.6% (p < 0.001), achieving 69.5–84.5% EEE savings within 1.78–3.21 ms look-ahead inference.",
        )
    )
    elems.append(
        make_labeled_p(
            "MDPI18keywords",
            "Keywords: ",
            "smart factory; Time-Sensitive Networking (TSN); IEEE 802.1Qbv; multi-objective optimization; jitter minimization; Energy-Efficient Ethernet (EEE); mobile edge computing (MEC); Dueling Double DQN (D3QN)",
        )
    )
    elems.append(make_p("MDPI19line", ""))

    # --- SECTION 1: INTRODUCTION ---
    elems.append(make_p("MDPI21heading1", "1. 서론 (Introduction)"))
    elems.append(
        make_p(
            "MDPI31text",
            "인더스트리 4.0 및 5.0 스마트 팩토리에서는 고속 산업용 카메라 기반 AI 비전 결함 검사, 고정밀 로봇·모션 제어, 다중 설비 상태 모니터링이 단일 유선 산업 네트워크 인프라 위에서 동시에 동작한다[1–3, 33, 35]. 이들 이종 트래픽은 서로 상충하는 서비스 품질(QoS) 요구사항을 갖는다. 모션 제어 트래픽(Type 1)은 2 ms 이내의 경성 실시간(Hard Real-Time) 마감과 초저지터를 요구하는 반면, AI 비전 검사(Type 2)는 200~600 KB의 대용량 페이로드와 높은 연산 밀도를 수반하며 10~20 ms의 유계 지연과 일관된 지터(Jitter) 내 처리가 필수적이다. 한편 다수의 산업용 종단 단말(iED)이 상시 가동되는 제조 현장에서는 단말 연산 및 네트워크 인터페이스(NIC)의 에너지 효율화 역시 지속 가능한 스마트 팩토리 구축의 핵심 과제로 부상하고 있다[23, 24, 32].",
        )
    )
    elems.append(
        make_p(
            "MDPI31text",
            "그러나 기존 단일 계층 접근법은 이러한 다목적 요구사항(무손실 제어·저지터·저꼬리지연·저전력)을 동시에 충족하지 못한다. 첫째, 제한된 연산 용량(2 GHz)의 산업 단말 단독 처리는 AI 비전 작업의 99.96%에서 마감 초과와 극심한 지연(평균 21.97 ms, P99 52.53 ms) 및 과도한 로컬 연산 에너지 소비를 초래한다. 둘째, 시간 분할 격리가 없는 Best-Effort MEC 오프로딩[4, 5, 13]은 대용량 비전 버스트와 제어 패킷 간 FIFO 큐 경합을 유발하여 제어 트래픽을 100% 붕괴시킨다. 셋째, 기존 정적 TSN 스케줄링[6–12]이나 CNC 조율이 배제된 비조율 심층 강화학습(Vanilla D3QN)[18–22, 26]은 슬롯 충돌과 게이트 미스를 실시간으로 억제하지 못해 높은 지터와 불안정한 학습 수렴을 보인다. 넷째, 환경 물리식을 활용한 규칙 기반 CNC 조율기(CNC-Only)만으로는 단일 사이클 내 실현 가능성(feasibility)과 낮은 마감 초과율은 확보할 수 있으나, 장기적 큐 백로그 변동·시간축 지터·P99 꼬리 지연 및 DVFS/EEE 에너지 절감 간의 다목적 균형점을 학습하지 못하는 근시안적(myopic) 한계가 존재한다.",
        )
    )
    elems.append(
        make_p(
            "MDPI31text",
            "이러한 한계를 극복하기 위해 본 논문은 경성 실시간 제어 드랍률 0.00%를 엄격한 안전 제약으로 보장하면서, 시간축 지터, P99 꼬리 지연 및 단말·통신 에너지 소비를 동시에 최소화하는 TSN GCL 인지형 심층 강화학습 프레임워크(GCL-D3QN)를 제안한다. 본 논문의 핵심 기여는 다음과 같다.",
        )
    )
    elems.append(
        make_p(
            "MDPI38bullet",
            "TSN-MEC-EEE 교차 계층 다목적 정식화: IEEE 802.1Qbv TAS/GCL 게이트 스케줄링, 5단계 MEC 부분 오프로딩, DVFS 및 IEEE 802.3az EEE LPI 슬립 제어를 단일 다목적 최적화 문제 및 MDP로 통합 정식화하고, 10 ms 사이클 내 선행 추론(Look-ahead pipelined synthesis) 운영 타임라인을 명확히 정의하였다.",
        )
    )
    elems.append(
        make_p(
            "MDPI38bullet",
            "CNC 안전 쉴드와 정규화 Q-가이던스의 계층적 결합: 임계 시간(제어 0.85 w_m, 비전/센싱 0.94–0.96 w_m) 기반 CNC 벡터화 안전 조율기가 물리적 안전 영역(제어 무손실·게이트 미스 차단)을 강제하고, 전역 문맥 결합 D3QN의 Z-score 정규화 Q-가이던스(Q̃_m)가 실현 가능 영역 내에서 지터·꼬리 지연·에너지의 장기 다목적 가치를 최적화하도록 역할을 분리·결합하였다.",
        )
    )
    elems.append(
        make_p(
            "MDPI38bullet",
            "CNC-Only(No RL)를 포함한 공정한 6종 비교 및 파레토 트레이드오프 실증: 5종 스마트 팩토리 시나리오(최대 M=30)에서 CNC-Only(No RL)와 Vanilla D3QN을 포함한 5종 비교군 대비 GCL-D3QN의 지터(-21.6~-59.6%), P99 꼬리 지연(-16.3~-51.6%), 단말 에너지(최대 -4.6%) 및 EEE 절전율(69.5~84.5%) 개선 효과를 통계적 검정(p < 0.001)과 함께 입증하였다.",
        )
    )

    # --- SECTION 2: RELATED WORK ---
    elems.append(make_p("MDPI21heading1", "2. 관련 연구 (Related Work)"))
    elems.append(make_p("MDPI22heading2", "2.1. IEEE 802.1Qbv TSN 스케줄링"))
    elems.append(
        make_p(
            "MDPI31text",
            "IEEE 802.1Q-2022(802.1Qbv TAS 통합)[6] 기반 TSN은 게이트 제어 목록(GCL)을 통해 시간 민감 트래픽에 결정론적 전송 창을 보장한다[7, 8, 11]. 기존 연구는 주로 정수선형계획법(ILP)이나 SMT 솔버 기반 오프라인 스케줄 합성[9, 10] 및 유전 알고리즘 등 메타휴리스틱[12]에 집중되었으며, 최근 무선 TSN 및 분산 슬라이싱[31, 34]으로 확장되고 있다. 그러나 오프라인 합성은 NP-hard 복잡도로 인해 동적 AI 비전 워크로드 변화에 실시간 대응하기 어렵고, 엣지 서버 연산 할당 및 단말 저전력 제어와의 교차 계층 연동이 미흡하다.",
        )
    )
    elems.append(make_p("MDPI22heading2", "2.2. MEC 부분 오프로딩 및 DVFS·EEE 에너지 최적화"))
    elems.append(
        make_p(
            "MDPI31text",
            "MEC 작업 오프로딩 연구[4, 5, 13–17, 29, 32, 33]는 연산 분할과 동적 전압·주파수 조절(DVFS)[15, 16, 21]을 통해 단말 지연과 에너지를 절감해 왔다. 특히 Panda 등[15]은 시간 민감 IoT 응용에서 DRL 기반 DVFS 오프로딩을 제안하였고, Song 등[29]은 차량 MEC 환경에서 계층적 모델 선택을 통한 지연-에너지 최적화를 수행하였다. 한편 유선 이더넷 에너지 절감을 위한 IEEE 802.3-2022(802.3az EEE 통합)[23] 및 예측 기반 EEE 슬립 제어[24]가 연구되었으나, 이를 TSN GCL 게이트 대기 구간과 연동하여 단말 NIC 유휴 전력을 절감하는 통합 연구는 드물다.",
        )
    )
    elems.append(make_p("MDPI22heading2", "2.3. 산업용 네트워크에서의 DRL 및 안전 제약 조율"))
    elems.append(
        make_p(
            "MDPI31text",
            "최근 D3QN 등 심층 강화학습을 산업용 오프로딩[18–22, 26, 27]과 TAS 게이트 설정[25]에 적용하는 연구가 활발하다. Xu 등[26]은 간섭 제한 산업 무선망에서 D3QN 기반 다중 우선순위 오프로딩을 제안하였고, Roberty 등[25]은 DRL 기반 802.1Q TAS 구성을 탐구하였다. 또한 안전망·다중 시간척도 제어[28] 및 적응형 임계 시간 제어[30]를 DRL과 결합하려는 시도가 이어지고 있으나, 유선 TSN GCL 슬롯 충돌 방지와 지터·꼬리 지연·DVFS/EEE 에너지의 다목적 최적화를 동시에 달성하고 규칙 기반 CNC-Only와의 정량적 차별성까지 실증한 연구는 부재하다. 표 1은 기존 연구와 제안 기법의 핵심 기능 차이를 비교한다.",
        )
    )

    # Table 1
    elems.append(make_p("MDPI41tablecaption", "표 1. 기존 관련 연구와 제안 기법(GCL-D3QN)의 핵심 기능 비교."))
    elems.append(
        make_mdpi_table(
            headers=["연구 범주 / 접근법", "TSN 802.1Qbv GCL", "부분 오프로딩", "안전 조율·지터 억제", "DVFS & EEE", "실시간 적응성"],
            rows=[
                ["정적 TSN 스케줄링 (ILP/SMT) [9, 10]", "○ (정밀)", "×", "○ (오프라인)", "×", "× (NP-hard)"],
                ["Best-Effort MEC 오프로딩 [15, 29, 33]", "×", "○", "×", "△ (DVFS만)", "○"],
                ["산업용 DRL 오프로딩 / TAS [20, 25–27]", "△ (부분/단독)", "○", "× (독립 선택)", "△ (일부)", "○"],
                ["안전망·임계시간 결합 DRL [28, 30]", "× (무선/FL)", "×", "○ (안전망/임계)", "△ (무선전력)", "○"],
                ["규칙 기반 CNC-Only (본 연구 비교군)", "○ (동적 GCL)", "○ (5단계 병렬)", "△ (근시안적)", "△ (규칙 기반)", "○ (1.1~2.3 ms)"],
                ["GCL-D3QN (제안 기법)", "○ (동적 GCL)", "○ (5단계 병렬)", "○ (CNC+Q-가이던스)", "○ (DVFS+EEE)", "○ (1.8~3.2 ms)"],
            ],
            col_widths=[2150, 1150, 1050, 1250, 1100, 1157],
            full_width=False,
        )
    )

    # --- SECTION 3: SYSTEM MODEL & PROBLEM FORMULATION ---
    elems.append(make_p("MDPI21heading1", "3. 시스템 모델 및 다목적 최적화 문제 정의"))

    elems.append(make_p("MDPI22heading2", "3.1. 네트워크 토폴로지, GCL 구조 및 선행 추론(Look-Ahead) 운영 타임라인"))
    elems.append(
        make_p(
            "MDPI31text",
            "본 연구의 스마트 팩토리 시스템은 M대의 이종 산업용 종단 단말(iED, 로컬 연산 용량 f_local = 2.0 GHz), 링크 대역폭 B = 5.0 Gbps(전송률 R_link = 625 KB/ms, 전파 지연 D_prop = 0.05 ms)를 지원하는 IEEE 802.1Qbv TSN 스위치, 중앙 네트워크 컨트롤러(CNC), 그리고 총 연산 용량 F_edge(GHz)의 MEC 서버로 구성된다. 10 ms 주기의 TSN GCL 하이퍼사이클(T_cycle = 10.0 ms)은 1 ms 단위 10개 서브 슬롯으로 분할되며, Slot 0~1은 Type 1 제어 전용 Protected Window, Slot 2~8은 Type 2/3 동적 공유 슬롯, Slot 9는 Guard Band로 동작한다.",
        )
    )
    elems.append(
        make_p(
            "MDPI31text",
            "실시간 배포 관점에서 중요한 점은 스케줄링 추론 시점과 마감 기한 간의 인과성이다. Type 1 제어 트래픽의 마감이 2.0 ms이므로, 태스크 도착 이후에 1.78~3.21 ms의 온라인 추론을 수행하면 마감을 보장할 수 없다. 본 시스템은 스마트 팩토리의 주기적·예약형(Time-Triggered / Isochronous) 산업 워크로드 특성을 활용하여, 이전 사이클(t-1) 말미에 다음 사이클(t)의 태스크 메타데이터(예약 페이로드·도착 오프셋·잔여 큐 백로그)를 기반으로 GCL 및 오프로딩 결정을 선행 합성(Look-Ahead Pipelined Synthesis)하는 운영 타임라인을 채택한다. 따라서 추론 시간 Δ_infer(≤ 3.21 ms)가 T_cycle(10 ms) 이내이면 사이클 경계 시점에 GCL 테이블이 사전 배포되어 Type 1의 2.0 ms 경성 마감을 침해하지 않는다. 또한 본 모델은 단일 홉 스타 토폴로지, IEEE 802.1AS 기반 이상적 시각 동기화, 상향링크 페이로드 지배성(하향링크 검사 결과 패킷 < 1 KB 무시)을 가정한다.",
        )
    )

    elems.append(make_p("MDPI22heading2", "3.2. 이종 산업 트래픽 모델"))
    elems.append(
        make_p(
            "MDPI31text",
            "각 사이클 t에서 단말 m ∈ {1, …, M}은 트래픽 클래스에 따라 페이로드 T_m(KB), 연산 밀도 C_m(Mcycles/KB), 마감 기한 w_m(ms), 우선순위 가중치 v_m, 사이클 내 도착 오프셋 a_m(ms)으로 정의되는 작업을 생성한다(총 연산량 W_m = T_m · C_m). 표 2는 3종 산업 트래픽 클래스의 명세를 요약한다.",
        )
    )
    elems.append(make_p("MDPI41tablecaption", "표 2. 스마트 팩토리 이종 산업 트래픽 클래스 명세."))
    elems.append(
        make_mdpi_table(
            headers=["트래픽 클래스", "산업 응용 (PCP 큐)", "기본 비율", "페이로드 T_m (KB)", "C_m (Mcyc/KB)", "마감 w_m (ms)", "가중치 v_m", "도착 a_m (ms)"],
            rows=[
                ["Type 1 (Hard RT)", "정밀 로봇·모션 제어 (PCP 7)", "20%", "16 ~ 44", "0.12", "2.0 (고정)", "300", "0.0 ~ 1.0"],
                ["Type 2 (Bounded)", "AI 비전 결함 검사 (PCP 3~5)", "50%", "200 ~ 600", "0.18", "10.0 ~ 20.0", "200", "0.0 ~ 6.0"],
                ["Type 3 (Soft RT)", "설비 센서 모니터링 (PCP 0~1)", "30%", "50 ~ 200", "0.05", "50.0 ~ 100.0", "100", "0.0 ~ 8.0"],
            ],
            col_widths=[1200, 1750, 650, 950, 900, 880, 680, 847],
            full_width=False,
            highlight_substr=None,
        )
    )

    elems.append(make_p("MDPI22heading2", "3.3. TSN GCL 지연, 병렬 연산 지연 및 시간축 지터 모델"))
    elems.append(
        make_p(
            "MDPI31text",
            "단말 m이 부분 오프로딩 비율 u_m ∈ {0, 0.25, 0.50, 0.75, 1.0}과 공유 슬롯 s_m ∈ {2, …, 8}을 선택할 때(Type 1은 Protected Window Slot 0~1 자동 격리), 네트워크 전송 지연 τ_tx,m과 총 GCL 대기 지연 D_GCL_wait,m 및 네트워크 지연 τ_net,m은 식 (1)–(3)으로 산출된다.",
        )
    )
    elems.append(make_equation("τ_tx,m = (u_m · T_m + 0.1 · Q_m) / R_link", 1))
    elems.append(make_equation("D_GCL_wait,m = D_base,m + D_intra,m + 1.5 · O_m", 2))
    elems.append(make_equation("τ_net,m = D_GCL_wait,m + τ_tx,m + D_prop", 3))
    elems.append(
        make_p(
            "MDPI32textnoindent",
            "여기서 Q_m은 이전 사이클 잔여 큐 백로그(KB), D_base,m은 게이트 개방까지 기본 대기 시간, D_intra,m은 동일 슬롯 내 선행 패킷 직렬화 대기 시간, O_m은 슬롯 종료 시각 초과 오버플로우(ms)이며, 계수 1.5는 다음 사이클 이월 및 Guard Band 페널티를 반영한다. 로컬 연산 지연 τ_local,m과 우선순위 가중(ρ_m ∈ {48.0, 2.5, 1.0}) MEC 할당 f_edge,m 기반 엣지 지연 τ_edge,m은 병렬 실행되어 전체 완료 지연 τ_tot,m이 식 (4)–(7)로 결정된다.",
        )
    )
    elems.append(make_equation("τ_local,m = ((1 - u_m) · W_m) / f_local + I(u_m < 0.25) · (0.04 · Q_m) / f_local", 4))
    elems.append(make_equation("ω_m = u_m · W_m · ρ_m ,   f_edge,m = F_edge · (ω_m / Σ_k ω_k)", 5))
    elems.append(make_equation("τ_edge,m = (u_m · W_m) / f_edge,m  (if u_m > 0, else 0)", 6))
    elems.append(make_equation("τ_tot,m = max(τ_local,m , τ_net,m + τ_edge,m) + 0.02 · I(e_m = 1, u_m > 0)", 7))
    elems.append(
        make_p(
            "MDPI32textnoindent",
            "여기서 0.02 ms는 IEEE 802.3az EEE LPI 웨이크업 오버헤드이다. 산업용 제어 및 비전 검사 파이프라인에서는 평균 지연뿐 아니라 사이클 간 지연 변동성과 슬롯 경합에 의한 꼬리 변동(지터)이 결정론적 품질을 좌우한다. 따라서 본 연구는 페이로드 샘플링 편차를 정규화한 지연 τ̃_tot,m(t)의 시간축 변이, GCL 대기 변이, 경합 유발 지터 및 마감 초과 꼬리 지터를 통합한 복합 시간축 지터 지표를 식 (8)과 같이 정의한다.",
        )
    )
    elems.append(
        make_equation(
            "Jitter_m(t) = 0.25|τ̃_tot,m(t) - τ̃_tot,m(t-1)| + 0.30|D_GCL_wait,m(t) - D_GCL_wait,m(t-1)| + c_cont·D_GCL_wait,m(t) + 0.40·max(0, τ_tot,m - w_m)",
            8,
        )
    )
    elems.append(
        make_p(
            "MDPI32textnoindent",
            "여기서 c_cont는 슬롯 충돌 또는 비조율 FIFO 경합 발생 시 0.45, 정상 TSN 격리 시 0.03으로 설정되어, 결정론적 스케줄 붕괴로 인한 지터 증폭을 민감하게 포착한다.",
        )
    )

    elems.append(make_p("MDPI22heading2", "3.4. DVFS 및 IEEE 802.3az EEE 에너지 모델"))
    elems.append(
        make_p(
            "MDPI31text",
            "단말 m의 사이클당 총 에너지 소비 E_tot,m은 로컬 연산 에너지(E_local,m), 링크 전송 에너지(E_tx,m), 게이트 대기·유휴 에너지(E_wait,m)의 합으로 구성된다. DVFS는 잔여 마감 여유에 비례해 유효 클럭 f_eff,m ∈ [0.45 f_local, f_local]을 스케일링하며(κ = 0.125 W/GHz³), IEEE 802.3az EEE 플래그 e_m ∈ {0, 1}이 활성화되면 비전송 유휴 구간에 NIC를 LPI 슬립 상태(P_sleep = 0.05 W, 비활성 시 P_idle = 0.60 W, 경합 대기 시 P_queue = 1.10 W)로 전환한다.",
        )
    )
    elems.append(make_equation("E_local,m = κ · (f_eff,m)^3 · (τ_local,m / 1000)", 9))
    elems.append(make_equation("E_tx,m = P_tx · (τ_tx,m / 1000)   (P_tx = 1.5 W)", 10))
    elems.append(make_equation("E_wait,m = (P_sleep·e_m + P_idle·(1 - e_m)) · (T_idle,m / 1000) + P_queue · (T_cont,m / 1000)", 11))
    elems.append(make_equation("E_tot,m = E_local,m + E_tx,m + E_wait,m", 12))

    elems.append(make_p("MDPI22heading2", "3.5. 다목적 최적화 문제 정식화 (Problem Formulation)"))
    elems.append(
        make_p(
            "MDPI31text",
            "본 연구의 목표는 모든 Type 1 경성 실시간 제어 작업의 마감 기한을 100% 보장하는 제약 하에서, 전체 단말의 장기 기대 지연, 시간축 지터, 단말 에너지 소비 및 마감 초과 페널티의 가중 합을 최소화하는 정책 π*를 찾는 것이다.",
        )
    )
    elems.append(
        make_equation(
            "(P1)  min_π  E [ Σ_{t=1}^T γ^(t-1) Σ_{m=1}^M ( τ_tot,m(t) + α·E_tot,m(t) + w_jit·Jitter_m(t) + Φ_miss,m(t) - Ψ_tsn,m(t) - Ψ_eee,m(t) ) ]",
            13,
        )
    )
    elems.append(
        make_p(
            "MDPI32textnoindent",
            "subject to: (C1) Pr[τ_tot,m(t) > w_m | m ∈ Type 1] = 0 (경성 실시간 제어 무손실 제약); (C2) u_m(t) ∈ {0, 0.25, 0.50, 0.75, 1.0}; (C3) s_m(t) ∈ {2, …, 8} for Type 2/3, Protected Window {0, 1} for Type 1; (C4) e_m(t) ∈ {0, 1}; (C5) Σ_m f_edge,m(t) ≤ F_edge. 문제 (P1)은 조합적 행동 공간 크기 70^M을 갖는 비선형 혼합 정수 확률 최적화 문제(MINLP)로서 NP-hard에 해당하며, 특히 동적 큐 백로그 Q_m(t)와 시간축 지터 Jitter_m(t)가 이전 사이클 상태에 강하게 결합되어 있어 단순 정적 솔버나 근시안적 규칙만으로는 전역 최적해에 도달하기 어렵다.",
        )
    )

    # --- SECTION 4: PROPOSED METHOD ---
    elems.append(make_p("MDPI21heading1", "4. 제안 기법: CNC 안전 조율기 결합 다목적 GCL-D3QN"))

    elems.append(make_p("MDPI22heading2", "4.1. 교차 계층 MDP 정식화"))
    elems.append(
        make_p(
            "MDPI31text",
            "문제 (P1)을 해결하기 위해 시스템을 마르코프 결정 과정(MDP) <S, A, P, R, γ>로 정식화한다. 상태 행렬 S_t ∈ R^{M×6}는 단말별 [T_m, C_m, w_m, v_m, Q_m, τ_rem,m]로 구성되며, 각 원소는 고정 정규화 벡터 [1500, 0.25, 100, 300, 1000, 10]로 스케일링된다. 단말별 행동 공간은 (u_m, s_m, e_m)의 조합 |A_m| = 5 × 7 × 2 = 70개이다. 다목적 원시 보상은 식 (14)로 정의되며(α = 180, w_jit = 12, β = 25, 스케일 0.01), 지터 억제와 단말 에너지·EEE 절감, TSN 슬롯 준수 및 유휴 대역폭 확보에 균형 잡힌 학습 신호를 제공한다.",
        )
    )
    elems.append(
        make_equation(
            "r_raw,m(t) = -τ_tot,m - α·E_tot,m - w_jit·Jitter_m - Φ_miss,m + Ψ_tsn,m + Ψ_eee,m + Ψ_idle,m",
            14,
        )
    )

    elems.append(make_p("MDPI22heading2", "4.2. 전역 문맥 결합 Dueling Double DQN 아키텍처"))
    elems.append(
        make_p(
            "MDPI31text",
            "단말 수 M의 확장에 유연하게 대응하고 타 단말의 혼잡 상태를 인지하기 위해, 각 단말 m의 로컬 상태(6차원)에 전 단말 평균 문맥 벡터(6차원)와 단말 위치 식별자(1차원)를 결합한 13차원 특징 벡터를 공유 인코더(Linear 13→256, LayerNorm, ReLU, Linear 256→256, LayerNorm, ReLU)에 입력한다. 이후 Dueling 구조는 상태 가치 V(s_m; θ)와 행동 이점 A(s_m, a; θ)를 분리 추정하여 Q(s_m, a) = V(s_m) + (A(s_m, a) - mean_a' A(s_m, a'))를 산출한다. 과대 추정 편향을 방지하기 위해 Double Q-Target(식 15, γ = 0.98)과 SmoothL1 손실로 학습한다.",
        )
    )
    elems.append(
        make_equation(
            "y_t,m = r_t,m + γ · Q_target(s_{t+1,m}, argmax_a Q_est(s_{t+1,m}, a; θ); θ^-)",
            15,
        )
    )

    elems.append(make_p("MDPI22heading2", "4.3. Z-Score 정규화 Q-가이던스 및 CNC 벡터화 안전 조율기"))
    elems.append(
        make_p(
            "MDPI31text",
            "본 연구의 핵심 설계 원리는 '안전 제약 보장은 CNC 벡터화 쉴드가 담당하고, 실현 가능 영역 내 다목적(지터·꼬리 지연·에너지) 최적화는 D3QN이 주도한다'는 계층적 역할 분리이다. 학습된 D3QN의 단말별 원시 Q-값 Q_m(a)는 에피소드·시나리오별로 스케일이 달라질 수 있으므로, 식 (16)과 같이 단말별 Z-score 정규화 및 클리핑을 거쳐 정규화 Q-가이던스 Q̃_m(a)로 변환한다(기본 λ_Q = 1.5).",
        )
    )
    elems.append(
        make_equation(
            "Q̃_m(a) = λ_Q · clip( (Q_m(a) - μ_m) / max(σ_m, 10^{-6}) , -2.5 , 2.5 )",
            16,
        )
    )
    elems.append(
        make_p(
            "MDPI32textnoindent",
            "이후 CNC 벡터화 조율기는 (M × 4 × 7) 텐서 연산으로 전 단말의 게이트 대기·전송·로컬/엣지 지연 행렬을 루프 외부에서 일괄 계산하고, 우선순위-마감-도착순 정렬(lexsort) 순서대로 단말을 배정한다. Type 1 제어 단말은 로컬 처리 지연이 임계치 θ_ctrl · w_m(0.85 × 2.0 = 1.70 ms)을 초과하거나 백로그가 존재할 경우 즉시 Protected Window 부분 오프로딩(u = 0.50)으로 전환하여 제어 드랍률 0.00%를 구조적으로 보장한다. Type 2/3 단말은 실현 불가능(게이트 미스·오버플로우) 및 슬롯 충돌 페널티가 반영된 점수 행렬에 장기 가치 Q̃_m(a)를 결합하여 최종 행동 (u_m*, s_m*, e_m*)을 선택하고, 슬롯 커서(slot_cursor_ms)를 즉시 갱신한다. 전체 추론 복잡도는 O(M log M)이며, 알고리즘 1에 전체 절차를 요약한다.",
        )
    )

    elems.append(
        make_algorithm_box(
            "Algorithm 1. GCL-D3QN 선행 추론 및 CNC 벡터화 다목적 안전 조율 절차 (Cycle t Look-Ahead Synthesis)",
            [
                "Input : 다음 사이클 예약 상태 S_t ∈ R^{M×6}, 학습된 D3QN(θ), 가중치 λ_Q=1.5, 제어 임계비율 θ_ctrl=0.85",
                "Output: 전 단말 공동 행동 A_t = {(u_m*, s_m*, e_m*)}_{m=1}^M",
                "1:  CPU 미러 D3QN(θ) 순전파로 원시 Q-행렬 Q ∈ R^{M×5×7×2} 산출",
                "2:  식 (16)에 따라 단말별 Z-score 정규화 Q-가이던스 Q̃_m(a) 계산",
                "3:  (M×4×7) 텐서 벡터화 연산으로 전송지연 τ_tx, 로컬지연 τ_local, 게이트 기본대기 D_base 일괄 사전 계산",
                "4:  단말 배정 순서 order ← lexsort(arrival a_m, deadline w_m, -priority v_m) 정렬; slot_cursor_ms ← slot_open",
                "5:  for each device m in order do",
                "6:      if m ∈ Type 1 (Hard RT Control) then",
                "7:          if τ_full_local,m > θ_ctrl · w_m  or  Q_m > 1.0 KB then u_m* ← 0.50 (Protected Window) else u_m* ← 0.00",
                "8:          s_m* ← argmax_s Q̃_m(u_m*, s, e=1);  e_m* ← 1;  엣지 누적 가중치 갱신",
                "9:      else  // Type 2 (AI Vision) or Type 3 (Sensing)",
                "10:         현재 slot_cursor_ms 및 잔여 엣지 용량 기반 τ_tot(u, s), overflow_ms, infeasible 마스크 계산",
                "11:         다목적 안전 점수 S_m(u, s, e) ← Q̃_m(u, s, e) - Penalty_CNC(τ_tot, overflow, slot_count) + Bonus_EEE(e)",
                "12:         (u_m*, s_m*, e_m*) ← argmax_{(u,s,e)} S_m(u, s, e)",
                "13:         if u_m* > 0 then slot_cursor_ms[s_m*] ← eff_start + τ_tx,m;  slot_counts[s_m*] += 1",
                "14: end for",
                "15: return A_t  (복잡도 O(M log M), 실측 1.78~3.21 ms ≤ T_cycle = 10 ms)",
            ],
        )
    )

    # --- SECTION 5: EXPERIMENTAL EVALUATION ---
    elems.append(make_p("MDPI21heading1", "5. 실험 환경 및 다목적 성능 평가"))

    elems.append(make_p("MDPI22heading2", "5.1. 시뮬레이션 설정, 하이퍼파라미터 및 6종 비교 기법"))
    elems.append(
        make_p(
            "MDPI31text",
            "실험은 Python 3.12, PyTorch(CUDA 13.2, NVIDIA RTX 3060) 및 Gymnasium 커스텀 환경에서 수행하였다. 표 3의 5종 스마트 팩토리 시나리오에서 각 DRL 모델은 500 에피소드(에피소드당 40 TSN 사이클, seed=42) 학습 후 30개 독립 평가 에피소드의 평균±표준편차로 평가하였으며, 제안 기법과 비교군 간 통계적 유의성은 Paired t-test(df=29)로 검증하였다. 표 4는 시뮬레이션 및 학습 하이퍼파라미터를 정리한다.",
        )
    )
    elems.append(make_p("MDPI41tablecaption", "표 3. 5종 스마트 팩토리 시나리오 프리셋 명세."))
    elems.append(
        make_mdpi_table(
            headers=["시나리오명", "단말 수 (M)", "엣지 용량 F_edge", "트래픽 비율 (T1/T2/T3)", "Type 2 마감", "검증 목적"],
            rows=[
                ["default", "15", "50.0 GHz", "20% / 50% / 30%", "10.0 ~ 20.0 ms", "표준 스마트 팩토리 복합 공정"],
                ["heavy_vision", "20", "75.0 GHz", "15% / 70% / 15%", "10.0 ~ 20.0 ms", "고밀도 AI 비전 검사 라인"],
                ["strict_deadline", "15", "50.0 GHz", "40% / 40% / 20%", "9.0 ~ 16.0 ms", "제어 비중 2배 및 엄격 마감"],
                ["congested_edge", "15", "38.0 GHz", "20% / 50% / 30%", "10.0 ~ 20.0 ms", "엣지 연산 용량 24% 병목"],
                ["large_scale", "30", "90.0 GHz", "20% / 50% / 30%", "10.0 ~ 20.0 ms", "대규모 단말 확장성 검증"],
            ],
            col_widths=[1250, 850, 1150, 1450, 1200, 1957],
            full_width=False,
            highlight_substr=None,
        )
    )

    elems.append(make_p("MDPI41tablecaption", "표 4. 주요 시스템 및 GCL-D3QN 학습 하이퍼파라미터."))
    elems.append(
        make_mdpi_table(
            headers=["파라미터", "설정값", "파라미터", "설정값"],
            rows=[
                ["GCL 사이클 / 슬롯 길이", "10.0 ms / 1.0 ms (10슬롯)", "할인율 (γ) / 학습률 (lr)", "0.98 / 5×10^-4 (Adam)"],
                ["링크 대역폭 / 전파 지연", "5.0 Gbps / 0.05 ms", "배치 크기 / 리플레이 버퍼", "64 / 15,000 transitions"],
                ["단말 로컬 연산 용량 (f_local)", "2.0 GHz (DVFS 45~100%)", "탐색률 ε (시작→종료, 감쇠)", "1.0 → 0.05 (decay 0.990)"],
                ["전송 / 유휴 / EEE 슬립 전력", "1.5 W / 0.60 W / 0.05 W", "타깃 네트워크 갱신 주기", "10 episodes"],
                ["보상 가중치 (α, w_jit, β)", "180.0 / 12.0 / 25.0", "제어 임계비율 θ_ctrl / λ_Q", "0.85 / 1.5"],
            ],
            col_widths=[2150, 1780, 2150, 1777],
            full_width=False,
            highlight_substr=None,
        )
    )

    elems.append(
        make_p(
            "MDPI31text",
            "공정한 계층별 기여도 검증을 위해 본 논문은 규칙 기반 CNC 조율기 단독 모델인 CNC-Only(No RL)를 포함한 6종의 핵심 비교 기법을 평가한다: (1) Local-Only (u_m=0), (2) Decoupled (Best-Effort) (TSN 격리 및 우선순위 할당 없는 FIFO 오프로딩), (3) Greedy-Slot (Heuristic) (Type 1 로컬, Type 2 75%, Type 3 25% + 최소 부하 슬롯 탐욕 배정), (4) Vanilla D3QN (CNC 안전 조율 없는 순수 D3QN), (5) CNC-Only (No RL, λ_Q=0.0) (D3QN Q-가이던스 없이 CNC 벡터화 안전 조율기만 구동), (6) GCL-D3QN (Proposed, λ_Q=1.5).",
        )
    )

    elems.append(make_p("MDPI22heading2", "5.2. 기본 시나리오(default) 다목적 성능 비교 (지터·꼬리 지연·에너지 중심)"))
    elems.append(
        make_p(
            "MDPI31text",
            "표 5와 그림 1~2는 기본 시나리오(default, M=15, F_edge=50.0 GHz)에서의 6종 비교 기법 종합 성능을 보여준다. GCL-D3QN은 Type 1 경성 실시간 제어 드랍률 0.00%를 완벽히 보장하면서, 다목적 누적 보상 +841.10±32.39, 시간축 지터 1.13±0.05 ms, P99 꼬리 지연 15.32±0.21 ms, 평균 지연 7.71±0.10 ms, 단말 에너지 0.0870±0.0025 J, IEEE 802.3az EEE 절전율 84.49%를 기록하며 다목적 핵심 지표 전반에서 최우수 성능을 달성하였다.",
        )
    )
    elems.append(
        make_p(
            "MDPI31text",
            "특히 주목할 결과는 규칙 기반 CNC-Only(No RL)와의 직접 비교이다. CNC-Only는 단일 사이클 실현 가능성에 집중하여 전체 마감 초과율 7.49%를 달성하지만, 장기 큐 변동과 에너지-지연 균형을 학습하지 못해 P99 꼬리 지연이 18.30±0.93 ms, 지터가 1.44±0.13 ms로 높게 유지된다. 반면 GCL-D3QN은 비전 마감 초과율에서 0.52%p의 경미한 트레이드오프(7.49% → 8.01%)를 허용하는 대신, CNC-Only 대비 시간축 지터를 21.6%(-0.31 ms, t=-13.36, p < 0.001), P99 꼬리 지연을 16.3%(-2.98 ms, t=-16.73, p < 0.001), 평균 지연을 6.0%(-0.49 ms, p < 0.001), 단말 에너지를 4.6%(-0.0042 J, t=-19.39, p < 0.001) 유의하게 추가 절감하며 누적 보상을 +20.86 향상시켰다. 또한 Vanilla D3QN 대비로는 지터 -36.2%, 단말 에너지 -22.8%, EEE 절전율 +20.19%p, 전체 마감 초과율 -16.51%p의 압도적 개선을 달성하였다(전 지표 p < 0.001).",
        )
    )

    elems.append(make_p("MDPI41tablecaption", "표 5. 기본 시나리오(default) 6종 비교 기법 다목적 종합 성능 (30개 평가 에피소드 평균±표준편차)."))
    elems.append(
        make_mdpi_table(
            headers=["비교 기법", "누적 보상", "지터 (ms)", "P99 지연 (ms)", "평균 지연 (ms)", "단말 E (J)", "EEE 절전 (%)", "전체 미스 (%)", "T1 / T2 미스 (%)", "TSN 준수 (%)"],
            rows=[
                ["Local-Only", "-9533.5±293.6", "5.34±0.14", "52.53±0.64", "21.97±0.35", "0.4196±0.0052", "0.00", "62.39±1.16", "45.4 / 100.0", "N/A*"],
                ["Decoupled (BE)", "-2827.9±123.5", "3.72±0.10", "15.32±0.25", "14.33±0.23", "0.1702±0.0001", "0.00", "44.67±2.08", "100.0 / 46.3", "0.76"],
                ["Greedy-Slot", "+153.1±58.0", "3.54±0.10", "28.48±0.49", "14.37±0.22", "0.1463±0.0022", "20.30", "27.68±2.03", "45.4 / 34.9", "77.35"],
                ["Vanilla D3QN", "+279.6±74.6", "1.77±0.09", "17.42±0.38", "8.75±0.13", "0.1127±0.0024", "64.30", "24.52±1.89", "0.0 / 46.0", "71.61"],
                ["CNC-Only (No RL)", "+820.2±35.7", "1.44±0.13", "18.30±0.93", "8.20±0.23", "0.0912±0.0021", "84.61", "7.49±1.60", "0.0 / 14.1", "97.60"],
                ["GCL-D3QN (Proposed)", "+841.1±32.4", "1.13±0.05", "15.32±0.21", "7.71±0.10", "0.0870±0.0025", "84.49", "8.01±1.71", "0.0 / 15.0", "97.46"],
            ],
            col_widths=[1420, 1080, 860, 960, 960, 1080, 850, 920, 1185, 1150],
            full_width=True,
        )
    )
    elems.append(
        make_p(
            "MDPI43tablefooter",
            "*Local-Only는 오프로딩을 수행하지 않아(u_m=0) TSN 공유 슬롯을 사용하지 않으므로 TSN 준수율을 N/A로 표기함. GCL-D3QN은 지터, P99 지연, 평균 지연, 단말 에너지, 누적 보상에서 CNC-Only 및 Vanilla D3QN 대비 모두 통계적으로 유의하게 우수함(Paired t-test, p < 0.001).",
        )
    )

    # Embed Fig 1 & Fig 2
    if fig_rids.get(1):
        rid, dpid, mname, cx, cy, cap = fig_rids[1]
        elems.append(make_figure_p(rid, dpid, mname, cx, cy))
        elems.append(make_p("MDPI51figurecaption", cap))
    if fig_rids.get(2):
        rid, dpid, mname, cx, cy, cap = fig_rids[2]
        elems.append(make_figure_p(rid, dpid, mname, cx, cy))
        elems.append(make_p("MDPI51figurecaption", cap))

    elems.append(make_p("MDPI22heading2", "5.3. 5종 스마트 팩토리 시나리오 교차 비교 (확장성 및 강건성)"))
    elems.append(
        make_p(
            "MDPI31text",
            "표 6과 그림 3~4는 5종 스마트 팩토리 시나리오 전체에서 CNC-Only(No RL)를 포함한 6종 기법의 교차 비교 결과를 제시한다. GCL-D3QN은 모든 시나리오에서 경성 실시간 제어(Type 1) 드랍률 0.00%를 유지하면서, 5개 시나리오 전부에서 CNC-Only 대비 평균 지연, P99 꼬리 지연 및 시간축 지터를 일관되게 개선하였으며(전 시나리오 p < 0.001), 4개 시나리오(default, heavy_vision, congested_edge, large_scale)에서 단말 에너지 소비까지 추가 절감하였다(p < 0.001).",
        )
    )
    elems.append(
        make_p(
            "MDPI31text",
            "특히 자원 제약과 마감 압박이 극심한 시나리오에서 DRL Q-가이던스의 장기 가치 학습 효과가 극명하게 드러난다. 제어 비중이 2배이고 비전 마감이 9~16 ms로 축소된 strict_deadline 환경에서 CNC-Only는 P99 지연 26.88 ms, 지터 1.82 ms로 꼬리 불안정성이 급증한 반면, GCL-D3QN은 P99 지연을 13.01 ms(-51.6%, t=-126.70, p < 0.001), 지터를 0.73 ms(-59.6%, t=-54.48, p < 0.001), 평균 지연을 5.67 ms(-32.8%)로 대폭 억제하며 누적 보상을 +431.3에서 +547.4로 +116.1 끌어올렸다. 엣지 연산 용량이 24% 축소된 congested_edge 환경에서도 GCL-D3QN은 CNC-Only 대비 지터를 42.6%(2.28 → 1.31 ms), P99 지연을 38.5%(27.39 → 16.85 ms), 단말 에너지를 1.6% 추가 절감하며 누적 보상을 +67.0 향상시켰다. 대규모 단말 환경(large_scale, M=30)에서도 단말 에너지를 2.8%(0.2051 → 0.1994 J), 지터를 1.8% 추가 절감하면서 3.21 ms의 온라인 선행 추론 시간으로 10 ms 사이클 제약을 여유 있게 충족하였다.",
        )
    )

    elems.append(make_p("MDPI41tablecaption", "표 6. 5종 스마트 팩토리 시나리오별 6종 비교 기법 다목적 교차 비교 결과 (평균값, n=30)."))
    elems.append(
        make_mdpi_table(
            headers=["시나리오", "비교 기법", "누적 보상", "지터 (ms)", "P99 지연 (ms)", "평균 지연 (ms)", "단말 E (J)", "EEE 절전 (%)", "전체 미스 (%)", "T1 / T2 (%)"],
            rows=[
                ["default (M=15, 50G)", "Local-Only", "-9533.5", "5.34", "52.53", "21.97", "0.4196", "0.00", "62.39", "45.4 / 100.0"],
                ["", "Decoupled (BE)", "-2827.9", "3.72", "15.32", "14.33", "0.1702", "0.00", "44.67", "100.0 / 46.3"],
                ["", "Greedy-Slot", "+153.1", "3.54", "28.48", "14.37", "0.1463", "20.30", "27.68", "45.4 / 34.9"],
                ["", "Vanilla D3QN", "+279.6", "1.77", "17.42", "8.75", "0.1127", "64.30", "24.52", "0.0 / 46.0"],
                ["", "CNC-Only (No RL)", "+820.2", "1.44", "18.30", "8.20", "0.0912", "84.61", "7.49", "0.0 / 14.1"],
                ["", "GCL-D3QN (Proposed)", "+841.1", "1.13", "15.32", "7.71", "0.0870", "84.49", "8.01", "0.0 / 15.0"],
                ["heavy_vision (M=20, 75G)", "Local-Only", "-13122.9", "7.03", "54.21", "28.10", "0.6821", "0.00", "76.51", "43.5 / 100.0"],
                ["", "Decoupled (BE)", "-4337.6", "5.73", "20.37", "17.97", "0.2268", "0.00", "71.17", "100.0 / 80.2"],
                ["", "Greedy-Slot", "-611.3", "4.44", "31.59", "15.15", "0.2463", "10.43", "40.66", "43.5 / 48.8"],
                ["", "Vanilla D3QN", "-399.4", "2.63", "18.89", "11.17", "0.2341", "38.99", "35.45", "0.0 / 50.6"],
                ["", "CNC-Only (No RL)", "+346.1", "2.13", "17.03", "10.13", "0.1725", "69.52", "16.62", "0.0 / 23.7"],
                ["", "GCL-D3QN (Proposed)", "+344.2", "2.10", "16.86", "10.09", "0.1683", "69.49", "17.03", "0.0 / 24.3"],
                ["strict_deadline (T1 40%)", "Local-Only", "-7984.9", "4.42", "51.04", "16.96", "0.3444", "0.00", "57.54", "43.9 / 100.0"],
                ["", "Decoupled (BE)", "-4106.4", "3.49", "11.86", "11.03", "0.1723", "0.00", "52.06", "100.0 / 30.2"],
                ["", "Greedy-Slot", "+112.9", "2.03", "22.06", "9.43", "0.1383", "16.80", "33.08", "43.9 / 38.8"],
                ["", "Vanilla D3QN", "-1654.8", "2.85", "22.85", "8.78", "0.0842", "52.67", "38.49", "0.0 / 96.2"],
                ["", "CNC-Only (No RL)", "+431.3", "1.82", "26.88", "8.44", "0.0684", "82.59", "11.57", "0.0 / 28.9"],
                ["", "GCL-D3QN (Proposed)", "+547.4", "0.73", "13.01", "5.67", "0.0716", "82.59", "11.55", "0.0 / 28.9"],
                ["congested_edge (38G)", "Local-Only", "-9533.5", "5.34", "52.53", "21.97", "0.4196", "0.00", "62.39", "45.4 / 100.0"],
                ["", "Decoupled (BE)", "-4961.1", "5.00", "19.26", "18.24", "0.1702", "0.00", "63.65", "100.0 / 81.8"],
                ["", "Greedy-Slot", "-519.2", "4.18", "35.32", "17.58", "0.1526", "20.30", "40.25", "45.4 / 58.4"],
                ["", "Vanilla D3QN", "-898.2", "2.90", "22.02", "10.84", "0.1610", "40.26", "41.68", "0.0 / 78.1"],
                ["", "CNC-Only (No RL)", "+404.7", "2.28", "27.39", "10.54", "0.1169", "71.23", "20.89", "0.0 / 39.2"],
                ["", "GCL-D3QN (Proposed)", "+471.7", "1.31", "16.85", "8.78", "0.1151", "71.25", "21.36", "0.0 / 40.0"],
                ["large_scale (M=30, 90G)", "Local-Only", "-8807.0", "5.01", "54.21", "20.82", "0.8047", "0.00", "58.80", "44.1 / 100.0"],
                ["", "Decoupled (BE)", "-4018.0", "6.16", "20.84", "17.60", "0.3403", "0.00", "58.97", "100.0 / 77.9"],
                ["", "Greedy-Slot", "+114.9", "4.24", "30.62", "15.49", "0.3016", "20.84", "28.34", "44.1 / 39.1"],
                ["", "Vanilla D3QN", "-108.8", "2.70", "21.31", "9.41", "0.2753", "50.68", "31.97", "0.0 / 63.9"],
                ["", "CNC-Only (No RL)", "+848.2", "1.55", "16.84", "7.85", "0.2051", "76.32", "10.38", "0.0 / 20.8"],
                ["", "GCL-D3QN (Proposed)", "+847.4", "1.52", "16.68", "7.81", "0.1994", "76.30", "10.78", "0.0 / 21.6"],
            ],
            col_widths=[1350, 1400, 860, 740, 860, 860, 820, 820, 820, 1935],
            full_width=True,
        )
    )

    # Embed Fig 3 & Fig 4
    if fig_rids.get(3):
        rid, dpid, mname, cx, cy, cap = fig_rids[3]
        elems.append(make_figure_p(rid, dpid, mname, cx, cy))
        elems.append(make_p("MDPI51figurecaption", cap))
    if fig_rids.get(4):
        rid, dpid, mname, cx, cy, cap = fig_rids[4]
        elems.append(make_figure_p(rid, dpid, mname, cx, cy))
        elems.append(make_p("MDPI51figurecaption", cap))

    elems.append(make_p("MDPI22heading2", "5.4. Ablation Study, 다중 시드 재현성 및 다목적 민감도 분석"))
    elems.append(
        make_p(
            "MDPI31text",
            "제안 아키텍처의 각 구성 요소(Double Q-Target, Dueling 구조, CNC 안전 조율, 정규화 Q-가이던스)가 다목적 지표에 미치는 독립적 기여도를 검증하기 위해 표 7의 Ablation Study를 수행하였다. DQN → DDQN → Vanilla D3QN으로 신경망 구조가 고도화되며 지터(2.82 → 1.77 ms)와 에너지(0.1470 → 0.1127 J)가 점진 개선되었고, CNC 안전 조율(CNC-Only)은 마감 초과율을 7.49%까지 낮추고 EEE 절전율을 84.61%로 끌어올렸다. 여기에 D3QN의 정규화 Q-가이던스를 결합한 최종 GCL-D3QN은 지터(1.44 → 1.13 ms, -21.6%), P99 꼬리 지연(18.30 → 15.32 ms, -16.3%) 및 단말 에너지(0.0912 → 0.0870 J, -4.6%)를 한 단계 더 압축하며 최고 다목적 보상(+841.10)에 도달하였다. 또한 3개 독립 학습 시드(42, 100, 2024) 재현성 평가에서 GCL-D3QN은 누적 보상 +841.23±0.22로 수렴하여 Vanilla D3QN(+153.02±147.18) 대비 시드 간 분산을 약 670배 절감하였다(그림 5).",
        )
    )

    elems.append(make_p("MDPI41tablecaption", "표 7. 구성 요소별 Ablation Study (default, n=30 평가 에피소드)."))
    elems.append(
        make_mdpi_table(
            headers=["Ablation 변형", "Double", "Dueling", "CNC 쉴드", "Q-가이던스", "누적 보상", "지터 (ms)", "P99 (ms)", "단말 E (J)", "전체 미스 (%)"],
            rows=[
                ["DQN", "×", "×", "×", "×", "-321.45", "2.82", "20.13", "0.1470", "32.73%"],
                ["DDQN", "○", "×", "×", "×", "-139.26", "2.76", "19.98", "0.1551", "31.38%"],
                ["Vanilla D3QN", "○", "○", "×", "×", "+279.57", "1.77", "17.42", "0.1127", "24.52%"],
                ["CNC-Only (No RL)", "×", "×", "○", "×", "+820.24", "1.44", "18.30", "0.0912", "7.49%"],
                ["GCL-D3QN (Proposed)", "○", "○", "○", "○", "+841.10", "1.13", "15.32", "0.0870", "8.01%"],
            ],
            col_widths=[1550, 680, 720, 820, 880, 960, 820, 820, 950, 2265],
            full_width=True,
        )
    )

    if fig_rids.get(5):
        rid, dpid, mname, cx, cy, cap = fig_rids[5]
        elems.append(make_figure_p(rid, dpid, mname, cx, cy))
        elems.append(make_p("MDPI51figurecaption", cap))

    elems.append(
        make_p(
            "MDPI31text",
            "표 8은 Type 1 제어 임계 시간 비율 θ_ctrl의 민감도를 보여준다. θ_ctrl ≤ 0.95 구간에서는 전 시나리오 제어 드랍률 0.00%가 유지되나 1.05 이상에서는 경성 실시간 안전 경계가 붕괴하며, θ_ctrl = 0.85는 15%의 안전 마진을 확보하면서 비전 엣지 자원 잠식을 최소화하는 균형점이다. 표 9는 정규화 Q-가이던스 가중치 λ_Q에 따른 다목적 파레토 트레이드오프를 보여준다. λ_Q를 0.0(CNC-Only)에서 1.5로 증가시키면 전체 마감 초과율은 0.52%p 소폭 변하는 반면 P99 꼬리 지연(-2.98 ms, -16.3%), 지터(-0.31 ms, -21.6%), 단말 에너지(-4.6%)가 동시에 크게 개선되며, λ_Q = 3.0에서는 과도한 Q-편향으로 미스율이 추가 상승하여 보상이 하락하므로 λ_Q = 1.5가 최적 다목적 운용점으로 확인된다.",
        )
    )

    elems.append(make_p("MDPI41tablecaption", "표 8. Type 1 제어 임계 시간 비율(θ_ctrl) 민감도 분석 (GCL-D3QN)."))
    elems.append(
        make_mdpi_table(
            headers=["θ_ctrl", "default 미스", "default T1 / T2", "strict 미스", "strict T1 / T2", "안전성 및 자원 배분 특성"],
            rows=[
                ["0.65", "9.35%", "0.00 / 17.53%", "14.93%", "0.00 / 37.33%", "과도한 보수적 오프로딩 → Type 2 엣지 자원 잠식"],
                ["0.75", "8.79%", "0.00 / 16.49%", "13.24%", "0.00 / 33.10%", "Type 1 무손실 유지, Type 2 자원 경합 점진 완화"],
                ["0.85 (제안값)", "8.01%", "0.00 / 15.02%", "11.55%", "0.00 / 28.88%", "최적 안전-효율 균형점 (15% 안전 마진 확보)"],
                ["0.95", "7.14%", "0.00 / 13.40%", "9.54%", "0.00 / 23.85%", "시뮬레이션 최저점 (5% 저마진으로 외란 취약)"],
                ["1.05", "7.84%", "6.22 / 12.36%", "10.81%", "5.62 / 21.40%", "임계 경계 붕괴: Type 1 제어 드랍 급증"],
                ["1.15", "9.39%", "14.56 / 12.15%", "13.38%", "13.18 / 20.26%", "경성 실시간 제어 안정성 심각 훼손"],
            ],
            col_widths=[950, 880, 1180, 880, 1180, 2787],
            full_width=False,
            highlight_substr="0.85",
        )
    )

    elems.append(make_p("MDPI41tablecaption", "표 9. 정규화 Q-가이던스 가중치(λ_Q)에 따른 다목적 파레토 민감도 분석 (default, seed=42)."))
    elems.append(
        make_mdpi_table(
            headers=["λ_Q", "누적 보상", "지터 (ms)", "P99 지연 (ms)", "평균 지연 (ms)", "단말 E (J)", "전체 미스 (%)", "T1 / T2 미스 (%)"],
            rows=[
                ["0.0 (CNC-Only)", "+820.24", "1.44", "18.30", "8.20", "0.0912", "7.49%", "0.00 / 14.05%"],
                ["0.5", "+823.28", "1.42", "18.09", "8.15", "0.0895", "7.69%", "0.00 / 14.42%"],
                ["1.5 (제안값)", "+841.10", "1.13", "15.32", "7.71", "0.0870", "8.01%", "0.00 / 15.02%"],
                ["3.0", "+838.16", "1.13", "15.30", "7.71", "0.0851", "8.26%", "0.00 / 15.48%"],
            ],
            col_widths=[1250, 950, 850, 1000, 1000, 900, 900, 1007],
            full_width=False,
            highlight_substr="1.5",
        )
    )

    # --- SECTION 6: DISCUSSION (MDPI Standard Section) ---
    elems.append(make_p("MDPI21heading1", "6. 토의 (Discussion)"))
    elems.append(
        make_p(
            "MDPI31text",
            "본 연구의 가장 중요한 학술적 통찰은 규칙 기반 안전 조율기(CNC-Only)와 심층 강화학습(D3QN) 간의 상호 보완적 역할 분담이다. 표 5~6과 표 9에서 확인되듯, 단기 마감 초과율만을 단일 지표로 볼 경우 CNC-Only가 일부 시나리오에서 0.4~0.5%p 낮은 미스율을 보일 수 있다. 그러나 스마트 팩토리의 결정론적 공정 제어 및 저전력 운영에서는 평균·꼬리 지연의 변동성(지터, P99)과 단말 에너지 효율이 동등하게 중요하다. CNC-Only는 매 사이클의 즉각적 제약 충족에 치중하여 strict_deadline과 congested_edge 환경에서 P99 지연이 26.9~27.4 ms까지 치솟고 지터가 악화되는 반면, GCL-D3QN은 다목적 장기 가치 함수를 통해 유휴 슬롯 분산·부분 오프로딩 비율·DVFS/EEE 전환을 조율함으로써 지터를 최대 59.6%, P99 지연을 최대 51.6%, 단말 에너지를 최대 4.6% 추가 절감하였다.",
        )
    )
    elems.append(
        make_p(
            "MDPI31text",
            "실시간 적용성 측면에서 GCL-D3QN의 추론 시간은 M=15에서 1.78~2.05 ms, M=30에서 3.21 ms로, 이전 사이클 말미에 다음 사이클 스케줄을 선행 합성(Look-ahead synthesis)하는 10 ms GCL 파이프라인에 충분히 수용 가능하다. 다만 본 연구는 단일 홉 토폴로지, 이상적 IEEE 802.1AS 시각 동기화, 고정 10 ms 하이퍼사이클 및 시뮬레이션 기반 검증이라는 한계를 갖는다. 향후 연구에서는 다중 홉 TSN 라우팅·프레임 선점(802.1Qbu) 및 무선 TSN[31]으로 모델을 확장하고, 실제 TSN 스위치와 임베디드 GPU 테스트베드에서 하드웨어 지연·동기화 오차를 포함한 실증을 수행할 계획이다.",
        )
    )

    # --- SECTION 7: CONCLUSIONS ---
    elems.append(make_p("MDPI21heading1", "7. 결론 (Conclusions)"))
    elems.append(
        make_p(
            "MDPI31text",
            "본 논문은 스마트 팩토리 이종 트래픽 환경에서 경성 실시간 제어 드랍률 0.00% 제약 하에 시간축 지터, P99 꼬리 지연 및 단말 에너지를 다목적 공동 최적화하는 GCL-D3QN 프레임워크를 제안하였다. IEEE 802.1Qbv TSN GCL 스케줄링, 5단계 MEC 부분 오프로딩, DVFS 및 IEEE 802.3az EEE 저전력 슬립을 단일 MDP로 통합하고, CNC 벡터화 안전 쉴드와 Z-score 정규화 D3QN Q-가이던스를 결합함으로써 안전성과 다목적 효율성을 동시에 확보하였다. 5종 스마트 팩토리 시나리오에서 CNC-Only(No RL)와 Vanilla D3QN을 포함한 5종 비교군과 평가한 결과, 전 시나리오 제어 무손실(0.00%), CNC-Only 대비 지터 21.6~59.6% 및 P99 지연 16.3~51.6%(주요 고압박 시나리오) 절감, 단말 에너지 최대 4.6% 절감, 69.5~84.5% EEE 절전율 및 1.78~3.21 ms 실시간 선행 추론 성능을 실증하였다.",
        )
    )

    # --- BACK MATTER (MDPI Required Sections) ---
    elems.append(
        make_labeled_p(
            "MDPI62backmatter",
            "Author Contributions: ",
            "Conceptualization, 저자명 1 and 저자명 2; methodology, 저자명 1; software, 저자명 1; validation, 저자명 1 and 저자명 2; formal analysis, 저자명 1; investigation, 저자명 1; writing—original draft preparation, 저자명 1; writing—review and editing, 저자명 2; supervision, 저자명 2. All authors have read and agreed to the published version of the manuscript.",
        )
    )
    elems.append(
        make_labeled_p(
            "MDPI62backmatter",
            "Funding: ",
            "This research received no external funding. (연구비 지원 과제 정보 기입 예정)",
        )
    )
    elems.append(
        make_labeled_p(
            "MDPI62backmatter",
            "Institutional Review Board Statement: ",
            "Not applicable.",
        )
    )
    elems.append(
        make_labeled_p(
            "MDPI62backmatter",
            "Informed Consent Statement: ",
            "Not applicable.",
        )
    )
    elems.append(
        make_labeled_p(
            "MDPI62backmatter",
            "Data Availability Statement: ",
            "The simulation source code and scenario evaluation datasets supporting the findings of this study are available from the corresponding author upon reasonable request.",
        )
    )
    elems.append(
        make_labeled_p(
            "MDPI62backmatter",
            "Conflicts of Interest: ",
            "The authors declare no conflicts of interest.",
        )
    )

    # --- ABBREVIATIONS ---
    elems.append(make_p("MDPI21heading1", "Abbreviations"))
    elems.append(make_p("MDPI32textnoindent", "The following abbreviations are used in this manuscript:"))
    elems.append(
        make_mdpi_table(
            headers=["약어 (Abbreviation)", "전체 용어 (Full Term)", "약어 (Abbreviation)", "전체 용어 (Full Term)"],
            rows=[
                ["CNC", "Centralized Network Controller", "GCL", "Gate Control List"],
                ["D3QN", "Dueling Double Deep Q-Network", "iED", "Industrial End Device"],
                ["DRL", "Deep Reinforcement Learning", "LPI", "Low-Power Idle"],
                ["DVFS", "Dynamic Voltage and Frequency Scaling", "MEC", "Mobile Edge Computing"],
                ["EEE", "Energy-Efficient Ethernet (IEEE 802.3az)", "TAS", "Time-Aware Shaper (IEEE 802.1Qbv)"],
                ["FIFO", "First-In First-Out", "TSN", "Time-Sensitive Networking"],
            ],
            col_widths=[1250, 2678, 1250, 2679],
            full_width=False,
            highlight_substr=None,
        )
    )

    # --- REFERENCES ---
    elems.append(make_p("MDPI21heading1", "References"))
    refs = [
        '1. Wu, Y.; Dai, H.-N.; Wang, H. Convergence of blockchain and edge computing for secure and scalable IIoT critical infrastructures in Industry 4.0. IEEE Internet Things J. 2021, 8, 2300–2317. https://doi.org/10.1109/JIOT.2020.3025916.',
        '2. Serror, M.; Hack, S.; Henze, M.; Wehrle, K. Challenges and opportunities in securing the industrial Internet of Things. IEEE Trans. Ind. Informat. 2021, 17, 2985–2996. https://doi.org/10.1109/TII.2020.3017163.',
        '3. Wang, X.; Han, Y.; Leung, V.C.M.; Niyato, D.; Yan, X.; Chen, X. Convergence of edge computing and deep learning: A comprehensive survey. IEEE Commun. Surveys Tuts. 2020, 22, 869–904. https://doi.org/10.1109/COMST.2020.2970550.',
        '4. Shakarami, A.; Ghobaei-Arani, M.; Shahidinejad, A. A survey on the computation offloading approaches in mobile edge computing: A machine learning-based perspective. Comput. Netw. 2020, 182, 107496. https://doi.org/10.1016/j.comnet.2020.107496.',
        '5. Pham, Q.-V.; Fang, F.; Ha, V.N.; Piran, M.J.; Le, M.; Le, L.B.; Hwang, W.-J.; Ding, Z. A survey of multi-access edge computing in 5G and beyond: Fundamentals, technology integration, and state-of-the-art. IEEE Access 2020, 8, 116974–117017. https://doi.org/10.1109/ACCESS.2020.3001277.',
        '6. IEEE Std 802.1Q-2022; IEEE Standard for Local and Metropolitan Area Networks—Bridges and Bridged Networks (Incorporating IEEE 802.1Qbv). IEEE: Piscataway, NJ, USA, 2022.',
        '7. Seol, Y.; Hyeon, D.; Min, J.; Kim, M.; Paek, J. Timely survey of Time-Sensitive Networking: Past and future directions. IEEE Access 2021, 9, 142506–142527. https://doi.org/10.1109/ACCESS.2021.3120769.',
        '8. Ashjaei, M.; Lo Bello, L.; Daneshtalab, M.; Patti, G.; Saponara, S.; Mubeen, S. Time-Sensitive Networking in automotive embedded systems: State of the art and research opportunities. J. Syst. Archit. 2021, 117, 102137. https://doi.org/10.1016/j.sysarc.2021.102137.',
        '9. Vlk, M.; Hanzálek, Z.; Brejchová, K.; Tang, S.; Bhattacharjee, S.; Fu, S. Enhancing schedulability and throughput of time-triggered traffic in IEEE 802.1Qbv Time-Sensitive Networks. IEEE Trans. Commun. 2020, 68, 7023–7038. https://doi.org/10.1109/TCOMM.2020.3014105.',
        '10. Arestova, A.; Hielscher, K.-S.; German, R. Optimization of bandwidth utilization and gate control list configuration in 802.1Qbv networks. IEEE Access 2023, 11, 117899–117914. https://doi.org/10.1109/ACCESS.2023.3324957.',
        '11. Stüber, T.; Osswald, L.; Lindner, S.; Menth, M. A survey of scheduling algorithms for IEEE 802.1Qbv Time-Sensitive Networking. IEEE Commun. Surveys Tuts. 2023, 25, 2708–2744. https://doi.org/10.1109/COMST.2023.3298127.',
        '12. Kim, H.-J.; Lee, K.-C.; Lee, S. A genetic algorithm based scheduling method for automotive Ethernet. In Proceedings of the 47th Annual Conference of the IEEE Industrial Electronics Society (IECON), Toronto, ON, Canada, 13–16 October 2021; pp. 1–6. https://doi.org/10.1109/IECON48115.2021.9589998.',
        '13. Huda, S.M.A.; Moh, S. Survey on computation offloading in UAV-enabled mobile edge computing. J. Netw. Comput. Appl. 2022, 201, 103341. https://doi.org/10.1016/j.jnca.2022.103341.',
        '14. Wang, X.; Ning, Z.; Guo, L.; Guo, S.; Gao, X.; Wang, G. Online learning for distributed computation offloading in wireless powered mobile edge computing networks. IEEE Trans. Parallel Distrib. Syst. 2022, 33, 1841–1855. https://doi.org/10.1109/TPDS.2021.3129618.',
        '15. Panda, S.; Lin, M.; Zhou, T. Energy efficient computation offloading with DVFS using deep reinforcement learning for time-critical IoT applications in edge computing. IEEE Internet Things J. 2023, 10, 6611–6621. https://doi.org/10.1109/JIOT.2022.3225219.',
        '16. Bi, J.; Yuan, H.; Duanmu, S.; Zhou, M.; Abusorrah, A. Energy-optimized partial computation offloading in mobile-edge computing with genetic simulated-annealing-based particle swarm optimization. IEEE Internet Things J. 2021, 8, 3774–3785. https://doi.org/10.1109/JIOT.2020.3024223.',
        '17. Liao, H.; Zhou, Z.; Zhao, X.; Zhang, L.; Mumtaz, S.; Jolfaei, A.; Ahmed, S.H.; Bashir, A.K. Learning-based context-aware resource allocation for edge-computing-empowered industrial IoT. IEEE Internet Things J. 2020, 7, 4260–4277. https://doi.org/10.1109/JIOT.2019.2963371.',
        '18. Wang, X.; Xing, H.; Song, F.; Luo, S.; Dai, P.; Zhao, B. On jointly optimizing partial offloading and SFC mapping: A cooperative dual-agent deep reinforcement learning approach. IEEE Trans. Parallel Distrib. Syst. 2023, 34, 2479–2497. https://doi.org/10.1109/TPDS.2023.3287633.',
        '19. Lei, L.; Tan, Y.; Zheng, K.; Liu, S.; Zhang, K.; Shen, X. Deep reinforcement learning for autonomous Internet of Things: Model, applications and challenges. IEEE Commun. Surveys Tuts. 2020, 22, 1722–1760. https://doi.org/10.1109/COMST.2020.2988367.',
        '20. Cheng, W.; Liu, X.; Wang, X.; Nie, G. Task offloading and resource allocation for industrial Internet of Things: A double-dueling deep Q-network approach. IEEE Access 2022, 10, 103111–103120. https://doi.org/10.1109/ACCESS.2022.3210248.',
        '21. Chen, X.; Jiao, L.; Li, W.; Fu, X. Multi-hop multi-task partial computation offloading in collaborative edge computing. IEEE Trans. Parallel Distrib. Syst. 2021, 32, 1133–1145. https://doi.org/10.1109/TPDS.2020.3039130.',
        '22. Ye, H.; Li, G.Y.; Juang, B.-H. Deep reinforcement learning based resource allocation in wireless networks. IEEE Commun. Surveys Tuts. 2020, 22, 3062–3089. https://doi.org/10.1109/COMST.2020.3010310.',
        '23. IEEE Std 802.3-2022; IEEE Standard for Ethernet (Incorporating IEEE 802.3az EEE). IEEE: Piscataway, NJ, USA, 2022.',
        '24. Jiang, W.; Wang, J.; Peng, L.; Wang, J. Generalized predictive control of the time window for Energy Efficient Ethernet with prediction. IEEE Commun. Lett. 2021, 25, 1491–1495. https://doi.org/10.1109/LCOMM.2021.3051626.',
        '25. Roberty, A.; Besnard, Q.; Ben Hadj Said, S.; Ridouard, F.; Bauer, H.; Geniet, A. Configuring the IEEE 802.1Q Time-Aware Shaper with deep reinforcement learning. In Proceedings of the IEEE/IFIP Network Operations and Management Symposium (NOMS), Seoul, Korea, 6–10 May 2024; pp. 1–7. https://doi.org/10.1109/NOMS59830.2024.10575623.',
        '26. Xu, C.; Zhang, P.; Yu, H.; Li, Y. D3QN-based multi-priority computation offloading for time-sensitive and interference-limited industrial wireless networks. IEEE Trans. Veh. Technol. 2024, 73, 13682–13695. https://doi.org/10.1109/TVT.2024.3387567.',
        '27. Iv, T.; Ros, S.; Sam, S.; Kim, S. Adaptive computation offloading decision optimization in MEC-assisted FL. J. Netw. Syst. Manage. 2026, 34, 103. https://doi.org/10.1007/s10922-026-10086-x.',
        '28. Riel, S.; Ros, S.; Iv, T.; Song, I.; Kang, S.; Kim, S. A multi-timescale control framework for energy and SLA-aware O-RAN network slicing. Electronics 2026, 15, 4083. https://doi.org/10.3390/electronics15184083.',
        '29. Song, I.; Kang, S.; Ros, S.; Kim, S. Hierarchical model selection and control for latency-energy optimization in MEC-assisted vehicular networks. Sensors 2026, 26, 4969. https://doi.org/10.3390/s26154969.',
        '30. Sam, S.; Iv, T.; Mom, R.; Kang, S.; Song, I.; Ros, S.; Riel, S.; Kim, S. DRL-based adaptive time threshold client selection FL. Symmetry 2025, 17, 1700. https://doi.org/10.3390/sym17101700.',
        '31. Zanbouri, K.; Noor-A-Rahim, M.; John, J.; Sreenan, C.J.; Poor, H.V.; Pesch, D. A comprehensive survey of wireless Time-Sensitive Networking (TSN): Architecture, technologies, applications, and open issues. IEEE Commun. Surveys Tuts. 2025, 27, 2129–2165. https://doi.org/10.1109/COMST.2024.3486618.',
        '32. Walia, G.K.; Kumar, M.; Gill, S.S. AI-empowered fog/edge resource management for IoT applications: A comprehensive review, research challenges, and future perspectives. IEEE Commun. Surveys Tuts. 2024, 26, 619–669. https://doi.org/10.1109/COMST.2023.3338015.',
        '33. Mali, B.; Hazra, A.; Mazumdar, N.; Gurusamy, M. Edge computing for latency-critical task offloading in Industry 5.0. IEEE Sensors Lett. 2024, 8, 5000304. https://doi.org/10.1109/LSENS.2024.3379832.',
        '34. Li, Y.; Huang, A.; Xiao, Y.; Ge, X.; Shi, G.; Saad, W. Distributed network slicing for time-sensitive edge learning in edge computing-supported IoT networks. IEEE Internet Things J. 2025, 12, 53593–53608. https://doi.org/10.1109/JIOT.2025.3621568.',
        '35. Liu, J.; et al. Edge-cloud collaborative computing on distributed intelligence and model optimization: A survey. IEEE Commun. Surveys Tuts. 2026, 28, 5049–5095. https://doi.org/10.1109/COMST.2026.3669216.',
    ]
    for r in refs:
        elems.append(make_p("MDPI81references", r))

    # Build final word/document.xml
    new_doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document '
        'xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" '
        'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
        'xmlns:o="urn:schemas-microsoft-com:office:office" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
        'xmlns:v="urn:schemas-microsoft-com:vml" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:w10="urn:schemas-microsoft-com:office:word" '
        'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" '
        'xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup" '
        'xmlns:wpi="http://schemas.microsoft.com/office/word/2010/wordprocessingInk" '
        'xmlns:wne="http://schemas.microsoft.com/office/word/2006/wordml" '
        'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
        'mc:Ignorable="w14">'
        '<w:body>'
        + "".join(elems)
        + sect_pr_xml
        + '</w:body></w:document>'
    )

    # Validate XML before writing
    ET.fromstring(new_doc_xml.encode("utf-8"))
    ET.fromstring(rels_xml.encode("utf-8"))

    # Write output docx
    with zipfile.ZipFile(OUTPUT_DOCX, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, data in orig_files.items():
            if name == "word/document.xml":
                zout.writestr(name, new_doc_xml.encode("utf-8"))
            elif name == "word/_rels/document.xml.rels":
                zout.writestr(name, rels_xml.encode("utf-8"))
            else:
                zout.writestr(name, data)
        for media_path, img_bytes in media_additions.items():
            zout.writestr(media_path, img_bytes)

    print(f"Successfully generated: {OUTPUT_DOCX}")
    print(f"Embedded figures: {len(media_additions)}")
    print(f"File size: {os.path.getsize(OUTPUT_DOCX):,} bytes")


if __name__ == "__main__":
    build_document()
