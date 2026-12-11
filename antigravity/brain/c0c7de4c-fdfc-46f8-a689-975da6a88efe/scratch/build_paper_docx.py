"""
Build a 12-16+ page publication-grade Korean SCIE draft paper (.docx) for:
'스마트 팩토리 환경에서 마감 기한 보장과 드랍 최소화를 위한 TSN GCL 인지형 심층 강화학습 기반 AI 비전 작업 오프로딩 기법 (GCL-D3QN)'
"""
from __future__ import annotations

import os
from docx import Document
from docx.shared import Inches, Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

WORKSPACE = "/home/winrain/projects/mynetsim"
SCRATCH = "/home/winrain/.gemini/antigravity/brain/c0c7de4c-fdfc-46f8-a689-975da6a88efe/scratch"
DEFAULT_PLOTS = os.path.join(WORKSPACE, "results/20261207_144410_default/plots/individual")
CROSS_PLOTS = os.path.join(WORKSPACE, "result_scenarios/20261207_151833_scenario_comparison/plots/individual")
OUTPUT_DOCX = os.path.join(WORKSPACE, "TSN_GCL_D3QN_AI_Vision_Offloading_Paper_Draft.docx")

NAVY = RGBColor(13, 37, 63)
DARK_BLUE = RGBColor(26, 54, 93)
SUB_BLUE = RGBColor(30, 64, 120)
BODY_COLOR = RGBColor(30, 30, 30)
MUTED = RGBColor(90, 100, 110)
ACCENT_RED = RGBColor(180, 30, 30)


def set_run_font(run, font_name="Malgun Gothic", size_pt=10, bold=False, italic=False, color=BODY_COLOR):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:eastAsia"), font_name)
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)


def set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=60, bottom=60, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders_booktabs(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="1A365D"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="1A365D"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>'
        '<w:left w:val="none"/>'
        '<w:right w:val="none"/>'
        '<w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)


def set_table_borderless(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:bottom w:val="none"/>'
        '<w:left w:val="none"/><w:right w:val="none"/>'
        '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)


def add_page_number(paragraph):
    run = paragraph.add_run()
    set_run_font(run, size_pt=9, color=MUTED)
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls('w'))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls('w'))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls('w'))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls('w'))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def add_p_bottom_border(paragraph, color="1A365D", sz="8"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/>'
        '</w:pBdr>'
    )
    pPr.append(pBdr)


class PaperBuilder:
    def __init__(self):
        self.doc = Document()
        self._configure_page()

    def _configure_page(self):
        sec = self.doc.sections[0]
        sec.page_width = Mm(210)
        sec.page_height = Mm(297)
        sec.top_margin = Mm(22)
        sec.bottom_margin = Mm(22)
        sec.left_margin = Mm(21)
        sec.right_margin = Mm(21)
        sec.different_first_page_header_footer = True

        # Header (pages 2+)
        hdr = sec.header
        hp = hdr.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hp.add_run("TSN GCL-Aware Deep Reinforcement Learning for Deadline-Guaranteed AI Vision Offloading (SCIE Draft)")
        set_run_font(hr, size_pt=8.5, italic=True, color=MUTED)

        # Footer (pages 2+)
        ftr = sec.footer
        fp = ftr.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = fp.add_run("- ")
        set_run_font(r1, size_pt=9, color=MUTED)
        add_page_number(fp)
        r2 = fp.add_run(" -")
        set_run_font(r2, size_pt=9, color=MUTED)

        # Default Normal style
        normal = self.doc.styles["Normal"]
        normal.font.name = "Malgun Gothic"
        normal.font.size = Pt(10)

    def add_h1(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        set_run_font(r, size_pt=12.5, bold=True, color=NAVY)
        add_p_bottom_border(p, color="1A365D", sz="8")
        return p

    def add_h2(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        set_run_font(r, size_pt=11, bold=True, color=SUB_BLUE)
        return p

    def add_h3(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(7)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        set_run_font(r, size_pt=10.2, bold=True, color=DARK_BLUE)
        return p

    def _add_rich_runs(self, p, text: str, size_pt=9.8, color=BODY_COLOR):
        parts = text.split("**")
        for idx, part in enumerate(parts):
            if not part:
                continue
            r = p.add_run(part)
            set_run_font(r, size_pt=size_pt, bold=(idx % 2 == 1), color=NAVY if (idx % 2 == 1) else color)

    def add_body(self, text: str, space_after=5, indent_mm=0):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.38
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        if indent_mm:
            p.paragraph_format.first_line_indent = Mm(indent_mm)
        self._add_rich_runs(p, text, size_pt=9.8, color=BODY_COLOR)
        return p

    def add_bullet(self, lead: str, text: str):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Mm(6)
        p.paragraph_format.first_line_indent = Mm(-4)
        p.paragraph_format.line_spacing = 1.32
        p.paragraph_format.space_after = Pt(3.5)
        r0 = p.add_run("• ")
        set_run_font(r0, size_pt=9.8, bold=True, color=DARK_BLUE)
        if lead:
            r1 = p.add_run(lead + ": ")
            set_run_font(r1, size_pt=9.8, bold=True, color=NAVY)
        self._add_rich_runs(p, text, size_pt=9.8, color=BODY_COLOR)
        return p

    def add_equation(self, eq_text: str, eq_num: str):
        tbl = self.doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_table_borderless(tbl)
        c0, c1 = tbl.rows[0].cells
        c0.width = Mm(148)
        c1.width = Mm(18)
        set_cell_shading(c0, "F8FAFC")
        set_cell_shading(c1, "F8FAFC")
        set_cell_margins(c0, top=55, bottom=55, left=100, right=60)
        set_cell_margins(c1, top=55, bottom=55, left=20, right=60)
        c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(eq_text)
        set_run_font(r0, font_name="Cambria Math", size_pt=9.8, italic=False, color=NAVY)

        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(f"({eq_num})")
        set_run_font(r1, size_pt=9.5, bold=True, color=MUTED)

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(4)

    def add_table(self, caption: str, headers: list[str], rows: list[list[str]],
                  col_widths_mm: list[float] | None = None, highlight_last: bool = False,
                  highlight_keywords: tuple[str, ...] = ("GCL-D3QN",)):
        cap_p = self.doc.add_paragraph()
        cap_p.paragraph_format.space_before = Pt(8)
        cap_p.paragraph_format.space_after = Pt(3)
        cap_p.paragraph_format.keep_with_next = True
        rc = cap_p.add_run(caption)
        set_run_font(rc, size_pt=9.3, bold=True, color=NAVY)

        tbl = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_table_borders_booktabs(tbl)

        # Header row
        hdr_cells = tbl.rows[0].cells
        trPr = tbl.rows[0]._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        for idx, h in enumerate(headers):
            c = hdr_cells[idx]
            if col_widths_mm:
                c.width = Mm(col_widths_mm[idx])
            set_cell_shading(c, "1A365D")
            set_cell_margins(c, top=65, bottom=65, left=55, right=55)
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(h)
            set_run_font(r, size_pt=8.4, bold=True, color=RGBColor(255, 255, 255))

        for r_idx, row_data in enumerate(rows):
            cells = tbl.rows[r_idx + 1].cells
            row_text_joined = " ".join(str(x) for x in row_data)
            is_hl = (highlight_last and r_idx == len(rows) - 1) or any(k in row_text_joined for k in highlight_keywords)
            bg = "EBF3FA" if is_hl else ("F8F9FA" if r_idx % 2 == 1 else "FFFFFF")
            for c_idx, val in enumerate(row_data):
                c = cells[c_idx]
                if col_widths_mm:
                    c.width = Mm(col_widths_mm[c_idx])
                set_cell_shading(c, bg)
                set_cell_margins(c, top=50, bottom=50, left=50, right=50)
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                p = c.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(0)
                r = p.add_run(str(val))
                set_run_font(r, size_pt=8.2, bold=is_hl, color=NAVY if is_hl else BODY_COLOR)

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)

    def add_single_figure(self, img_path: str, caption: str, width_in: float = 6.2):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(img_path, width=Inches(width_in))

        cp = self.doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(0)
        cp.paragraph_format.space_after = Pt(8)
        rc = cp.add_run(caption)
        set_run_font(rc, size_pt=8.9, bold=True, color=MUTED)

    def add_dual_figure(self, img_left: str, img_right: str, caption: str, each_width_in: float = 3.15):
        tbl = self.doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        set_table_borderless(tbl)
        c0, c1 = tbl.rows[0].cells
        c0.width = Mm(84)
        c1.width = Mm(84)
        set_cell_margins(c0, top=20, bottom=20, left=20, right=25)
        set_cell_margins(c1, top=20, bottom=20, left=25, right=20)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0.paragraph_format.space_after = Pt(0)
        p0.add_run().add_picture(img_left, width=Inches(each_width_in))
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.paragraph_format.space_after = Pt(0)
        p1.add_run().add_picture(img_right, width=Inches(each_width_in))

        cp = self.doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(2)
        cp.paragraph_format.space_after = Pt(8)
        rc = cp.add_run(caption)
        set_run_font(rc, size_pt=8.9, bold=True, color=MUTED)

    def add_algorithm_box(self, title: str, lines: list[str]):
        tbl = self.doc.add_table(rows=2, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        tblPr = tbl._tbl.tblPr
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="14" w:space="0" w:color="0D253F"/>'
            '<w:bottom w:val="single" w:sz="14" w:space="0" w:color="0D253F"/>'
            '<w:insideH w:val="single" w:sz="6" w:space="0" w:color="0D253F"/>'
            '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
            '</w:tblBorders>'
        )
        tblPr.append(borders)

        c_hdr = tbl.rows[0].cells[0]
        c_hdr.width = Mm(166)
        set_cell_shading(c_hdr, "EEF3F8")
        set_cell_margins(c_hdr, top=65, bottom=65, left=90, right=90)
        ph = c_hdr.paragraphs[0]
        ph.paragraph_format.space_after = Pt(0)
        rh = ph.add_run(title)
        set_run_font(rh, size_pt=9.5, bold=True, color=NAVY)

        c_body = tbl.rows[1].cells[0]
        c_body.width = Mm(166)
        set_cell_shading(c_body, "FAFCFE")
        set_cell_margins(c_body, top=75, bottom=75, left=100, right=90)
        for idx, line in enumerate(lines):
            pb = c_body.paragraphs[0] if idx == 0 else c_body.add_paragraph()
            pb.paragraph_format.space_after = Pt(1.5)
            pb.paragraph_format.line_spacing = 1.18
            rb = pb.add_run(line)
            set_run_font(rb, font_name="Malgun Gothic", size_pt=8.4, color=BODY_COLOR)

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(5)

    def save(self, path: str):
        self.doc.save(path)


def build_paper():
    pb = PaperBuilder()

    # =========================================================================
    # TITLE BLOCK
    # =========================================================================
    tp = pb.doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_before = Pt(4)
    tp.paragraph_format.space_after = Pt(4)
    tr = tp.add_run(
        "스마트 팩토리 환경에서 마감 기한 보장과 드랍 최소화를 위한\n"
        "TSN GCL 인지형 심층 강화학습 기반 AI 비전 작업 오프로딩 기법"
    )
    set_run_font(tr, size_pt=15.5, bold=True, color=NAVY)

    stp = pb.doc.add_paragraph()
    stp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    stp.paragraph_format.space_after = Pt(8)
    str_run = stp.add_run(
        "TSN GCL-Aware Deep Reinforcement Learning for Deadline-Guaranteed and\n"
        "Drop-Minimized AI Vision Task Offloading in Smart Factories (GCL-D3QN)"
    )
    set_run_font(str_run, size_pt=10.5, italic=True, color=MUTED)

    ap = pb.doc.add_paragraph()
    ap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ap.paragraph_format.space_after = Pt(10)
    ar = ap.add_run("[저자명 1]* · [저자명 2]  |  [소속 기관 / 연구실명]  |  SCIE 투고용 국문 초안 (2026)")
    set_run_font(ar, size_pt=9.5, color=DARK_BLUE)

    # =========================================================================
    # ABSTRACT (KOREAN & ENGLISH)
    # =========================================================================
    abs_tbl = pb.doc.add_table(rows=1, cols=1)
    abs_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    abs_tbl.autofit = False
    set_table_borderless(abs_tbl)
    ac = abs_tbl.rows[0].cells[0]
    ac.width = Mm(166)
    set_cell_shading(ac, "F4F7FA")
    set_cell_margins(ac, top=95, bottom=95, left=120, right=120)

    p_ah = ac.paragraphs[0]
    p_ah.paragraph_format.space_after = Pt(4)
    r_ah = p_ah.add_run("초 록 (Abstract)")
    set_run_font(r_ah, size_pt=10.5, bold=True, color=NAVY)

    p_ak = ac.add_paragraph()
    p_ak.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_ak.paragraph_format.line_spacing = 1.32
    p_ak.paragraph_format.space_after = Pt(5)
    r_ak = p_ak.add_run(
        "최근 스마트 팩토리와 공장 자동화의 고도화에 따라 고속 비전 카메라 기반의 AI 결함 검사, 정밀 로봇 제어, 그리고 다중 센서 모니터링이 단일 산업용 네트워크 인프라 위에서 동시에 수행되고 있다. "
        "그러나 연산 자원이 제한된 산업용 종단 디바이스(iED)에서 대용량 AI 비전 추론을 단독 처리할 경우 엄격한 공정 마감 기한(Deadline)을 초과하여 작업 드랍(Drop)이 빈번하게 발생하며, "
        "기존 Best-Effort 기반 모바일 엣지 컴퓨팅(MEC) 오프로딩을 적용할 경우 비전 트래픽의 버스트가 경성 실시간(Hard Real-Time) 제어 트래픽과 경합하여 비결정적 지연과 지터(Jitter)를 유발한다. "
        "본 논문에서는 이러한 문제를 해결하기 위해 IEEE 802.1Qbv Time-Aware Shaper(TAS) 및 Gate Control List(GCL) 기반 시간민감형 네트워킹(TSN)과 MEC 부분 오프로딩(Partial Offloading), "
        "그리고 IEEE 802.3az Energy-Efficient Ethernet(EEE) 저전력 제어를 단일 프레임워크에서 공동 최적화하는 GCL-D3QN(TSN GCL-Aware Dueling Double Deep Q-Network) 기법을 제안한다. "
        "제안 기법은 전역 문맥 결합 Dueling Double DQN의 장기 가치 추정을 단말별 Z-score 정규화 Q-가이던스로 변환한 뒤, 중앙 집중형 네트워크 컨트롤러(CNC) 내부의 임계 시간(Critical Time Threshold) 기반 벡터화 액션 조율 모듈과 결합하여 "
        "제어 트래픽(Type 1)의 로컬 지연 임계치(0.85 w_m) 초과 시 Protected Window 부분 오프로딩으로 즉각 전환하고, AI 비전(Type 2) 및 센싱(Type 3) 트래픽의 마감 임계치(0.94~0.96 w_m)와 GCL 슬롯 커서를 실시간으로 조율함으로써 슬롯 충돌과 마감 초과 드랍을 최소화한다. "
        "5종의 스마트 팩토리 시나리오(기본, 고부하 비전, 엄격 마감, 엣지 병목, 대규모 단말 M=30)에서 8종의 비교 알고리즘(시스템 베이스라인 4종, DRL 비교군 3종, 학습 없는 CNC-Only 1종)과 평가한 결과, "
        "GCL-D3QN은 전 시나리오에서 경성 실시간 제어 트래픽의 마감 초과율 0.00%를 완벽히 보장하였으며, 기본 시나리오 기준 누적 보상 +841.10, 전체 마감 초과율 8.01%(AI 비전 15.02%), 평균 지연 7.71 ms, P99 지연 15.32 ms, Jitter 1.13 ms, TSN GCL 준수율 97.46%, "
        "단말 에너지 0.0870 J, EEE 절전율 84.49%를 달성하여 Vanilla D3QN 대비 전체 드랍률을 16.51%p(p < 0.001), Best-Effort 대비 36.66%p, Local-Only 대비 54.38%p 절감하였다. "
        "또한 학습 없는 CNC-Only 대비 전 시나리오에서 평균 지연과 Jitter를 통계적으로 유의하게 추가 단축(p < 0.001, 엄격 마감 시 Jitter 59.9% 절감)하였으며, 대규모 환경(M=30)에서도 3 ms 이내의 온라인 추론으로 10 ms TSN GCL 사이클 내 실시간 제어 적용 가능성을 입증하였다."
    )
    set_run_font(r_ak, size_pt=9.2, color=BODY_COLOR)

    p_kw = ac.add_paragraph()
    p_kw.paragraph_format.space_after = Pt(6)
    rk1 = p_kw.add_run("주제어: ")
    set_run_font(rk1, size_pt=9.0, bold=True, color=NAVY)
    rk2 = p_kw.add_run("스마트 팩토리, 시간민감형 네트워킹(TSN), IEEE 802.1Qbv GCL, AI 비전 작업 오프로딩, 모바일 엣지 컴퓨팅(MEC), 심층 강화학습(D3QN), 임계 시간 조율, 저전력 이더넷(EEE)")
    set_run_font(rk2, size_pt=9.0, color=DARK_BLUE)

    p_ae = ac.add_paragraph()
    p_ae.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_ae.paragraph_format.line_spacing = 1.28
    p_ae.paragraph_format.space_after = Pt(4)
    r_ae = p_ae.add_run(
        "Abstract—With the rapid advancement of smart factories and industrial automation, AI vision-based quality inspection, "
        "precision robotic control, and sensor-driven monitoring increasingly coexist over shared industrial networks. "
        "Executing compute-intensive AI vision tasks solely on resource-constrained industrial end devices (iEDs) leads to severe deadline violations (task drops), "
        "whereas conventional best-effort mobile edge computing (MEC) offloading induces severe queue contention, non-deterministic latency, and interference with safety-critical hard real-time control flows. "
        "To address these challenges, this paper proposes GCL-D3QN, a Time-Sensitive Networking (TSN) Gate Control List (GCL)-aware Dueling Double Deep Q-Network framework that jointly optimizes partial task offloading, "
        "IEEE 802.1Qbv Time-Aware Shaper (TAS) slot scheduling, and IEEE 802.3az Energy-Efficient Ethernet (EEE) sleep control. "
        "Specifically, we integrate a centralized network controller (CNC) vectorized action coordinator driven by critical time thresholds (0.85 w_m for hard real-time control and 0.94–0.96 w_m for vision/sensing tasks) with per-device Z-score normalized Q-guidance from a global-context Dueling Double Q-Network to prevent gate misses, minimize slot collisions, and suppress deadline drops. "
        "Extensive simulations across five representative smart factory scenarios—including heavy vision lines, strict deadlines, congested edge servers, and large-scale deployments (M=30)—against eight baselines (four system heuristics, three DRL variants, and a non-learning CNC-Only ablation) demonstrate that GCL-D3QN consistently guarantees 0.00% deadline miss rate for hard real-time control traffic across all scenarios. "
        "In the default scenario, GCL-D3QN achieves a cumulative reward of +841.10, overall deadline miss rate of 8.01% (15.02% for AI vision), mean latency of 7.71 ms, P99 latency of 15.32 ms, jitter of 1.13 ms, TSN compliance of 97.46%, and EEE power saving of 84.49%, outperforming Vanilla D3QN by 16.51 percentage points (p < 0.001) and Best-Effort offloading by 36.66 percentage points in drop reduction, while significantly reducing latency and jitter over CNC-Only across all scenarios (up to 59.9% jitter reduction under strict deadlines, p < 0.001) within real-time inference bounds inside the 10 ms GCL cycle."
    )
    set_run_font(r_ae, size_pt=8.8, italic=True, color=BODY_COLOR)

    p_ekw = ac.add_paragraph()
    p_ekw.paragraph_format.space_after = Pt(0)
    re1 = p_ekw.add_run("Index Terms—")
    set_run_font(re1, size_pt=8.8, bold=True, italic=True, color=NAVY)
    re2 = p_ekw.add_run("Smart factory, Time-Sensitive Networking (TSN), IEEE 802.1Qbv, AI vision offloading, Mobile Edge Computing (MEC), Deep Reinforcement Learning (D3QN), Critical time threshold, Energy-Efficient Ethernet (EEE).")
    set_run_font(re2, size_pt=8.8, italic=True, color=DARK_BLUE)

    # =========================================================================
    # SECTION 1: INTRODUCTION
    # =========================================================================
    pb.add_h1("1. 서론 (Introduction)")

    pb.add_h2("1.1 연구 배경")
    pb.add_body(
        "4차 산업혁명과 인더스트리 4.0(Industry 4.0)의 확산에 따라 제조 현장은 기존의 폐쇄적이고 정적인 PLC(Programmable Logic Controller) 기반 자동화에서 "
        "인공지능(AI), 사물인터넷(IIoT), 그리고 고속 네트워크가 융합된 지능형 스마트 팩토리(Smart Factory)로 빠르게 전환되고 있다[1, 2]. "
        "특히 현대의 반도체, 디스플레이, 자동차 및 이차전지 생산 라인에서는 고속 산업용 카메라와 딥러닝 기반 컴퓨터 비전(AI Vision) 기술을 결합하여 "
        "마이크로미터 단위의 표면 결함을 실시간으로 검출하고, 검출 결과를 즉각 로봇 팔이나 컨베이어 액추에이터의 폐루프(Closed-Loop) 제어 명령으로 반영하는 AI 비전 기반 공정 제어가 핵심 기술로 자리 잡고 있다[3, 29, 35]. "
        "이와 동시에 인더스트리 5.0(Industry 5.0) 및 설비 예지 보전을 위한 다수의 산업용 센서들이 온도, 진동, 압력 데이터를 지속적으로 수집·보고함으로써 공장 내 시간민감형 트래픽의 이종성(Heterogeneity)과 밀도가 전례 없이 증가하고 있다[31, 33]."
    )
    pb.add_body(
        "이러한 차세대 스마트 팩토리 환경에서는 단순한 평균 처리량(Throughput) 향상을 넘어, 각 공정 작업이 정해진 마감 기한(Deadline) 내에 결정론적(Deterministic)으로 완료되는 "
        "시간민감형(Time-Sensitive) 생산 공장 제어 기술이 필수적이다. "
        "구체적으로 모션 제어 및 비상 정지와 같은 경성 실시간(Hard Real-Time) 제어 트래픽은 2 ms 이내의 극초저지연과 초저지터(Ultra-low Jitter)를 요구하며, "
        "단 한 번의 마감 기한 초과(Deadline Miss)만으로도 생산 라인 중단이나 물리적 안전사고로 직결될 수 있다. "
        "반면 고해상도 이미지를 처리하는 AI 비전 검사 트래픽은 대용량 페이로드(수백 KB 이상)와 높은 연산 밀도를 수반하면서도 10~20 ms 수준의 유계 지연(Bounded Latency) 내에 추론이 완료되어야 불량품 선별과 실시간 공정 피드백이 가능하다. "
        "마지막으로 설비 상태 모니터링을 위한 센싱 트래픽은 상대적으로 여유로운 연성 실시간(Soft Real-Time, 50~100 ms) 특성을 지니며, 네트워크 혼잡 시 우선순위를 양보할 수 있다."
    )

    pb.add_h2("1.2 문제 제기")
    pb.add_body(
        "AI 비전 기반 공정 제어의 실시간성을 확보하기 위해 산업 현장에서는 산업용 종단 디바이스(Industrial End Device, iED)의 연산 부하를 근거리 모바일 엣지 컴퓨팅(Mobile Edge Computing, MEC) 서버로 분산하는 "
        "작업 오프로딩(Task Offloading) 기술이 널리 연구되고 있다[4, 5, 32]. 그러나 스마트 팩토리의 이종 시간민감형 트래픽 환경에 기존 오프로딩 기법을 그대로 적용할 경우 다음과 같은 세 가지 근본적 한계가 발생한다."
    )
    pb.add_bullet(
        "종단 단말 단독 처리의 연산 병목 및 작업 드랍",
        "일반적인 임베디드 산업 단말(예: 2 GHz급 로컬 CPU)은 대용량 AI 비전 추론 작업을 단독 처리할 경우 평균 36 ms(최대 54 ms) 이상이 소요되어 10~20 ms 마감 기한을 거의 100% 초과(드랍)한다. "
        "심지어 경성 실시간 제어 작업조차 페이로드 버스트 구간에서는 로컬 처리 시간이 2.0 ms를 초과하여 제어 실패를 유발할 수 있다."
    )
    pb.add_bullet(
        "Best-Effort 네트워크 기반 오프로딩의 비결정적 지연 및 제어 트래픽 간섭",
        "전통적인 이더넷(Best-Effort FIFO) 네트워크를 통해 대용량 AI 비전 패킷을 엣지 서버로 무분별하게 오프로딩하면 스위치 큐에서 심각한 경합(Contention)과 슬롯 충돌이 발생한다. "
        "이로 인해 최우선 제어 패킷이 비전 패킷 뒤에 대기하는 Head-of-Line(HoL) 블로킹이 발생하며, 제어 트래픽의 지터가 수 ms 이상 폭증하여 실시간 제어 안정성이 붕괴한다."
    )
    pb.add_bullet(
        "TSN 스케줄링·부분 오프로딩·저전력 제어의 분리 최적화 한계",
        "IEEE 802.1Qbv Time-Aware Shaper(TAS)와 Gate Control List(GCL) 기반의 시간민감형 네트워킹(TSN)은 시간 분할 게이트 제어를 통해 결정론적 전송을 보장하지만[6], "
        "정적 슬롯 분할(Static Slicing) 방식은 트래픽 부하 변동에 적응하지 못해 대역폭 낭비와 비전 작업 드랍을 초래한다. "
        "또한 기존 심층 강화학습(DRL) 기반 오프로딩 연구들은 네트워크 GCL 슬롯 충돌 제약과 마감 임계 시간(Critical Time Threshold)을 액션 선택 단계에 직접 반영하지 못해, "
        "단말 수 M이 증가할수록 복합 이산 행동 공간(70^M)의 탐색 효율이 급감하고 수렴 불안정과 잦은 마감 초과가 발생하는 문제가 있다."
    )

    pb.add_h2("1.3 연구 목표 및 주요 기여")
    pb.add_body(
        "본 논문은 스마트 팩토리의 이종 산업 트래픽(제어·AI 비전·센싱)이 공존하는 환경에서 경성 실시간 제어의 무손실(0.00% 드랍)을 완벽히 보장함과 동시에, "
        "AI 비전 오프로딩의 마감 기한 초과(드랍)와 지연·지터를 최소화하고 단말 에너지 효율을 극대화하는 교차 계층(Cross-Layer) 공동 최적화 프레임워크인 **GCL-D3QN**을 제안한다. "
        "본 연구의 주요 학술적 기여는 다음 네 가지로 요약된다."
    )
    pb.add_bullet(
        "TSN(IEEE 802.1Qbv)-MEC-EEE 통합 교차 계층 시스템 모델링",
        "10 ms GCL 사이클 내 Protected Window(Slot 0~1), 동적 공유 오프로딩 슬롯(Slot 2~8), Guard Band(Slot 9)의 정밀한 게이트 대기·충돌·오버플로우 모델과 "
        "부분 오프로딩 병렬 실행 지연, 로컬 DVFS(Dynamic Voltage and Frequency Scaling), IEEE 802.3az EEE(Energy-Efficient Ethernet) LPI(Low Power Idle) 슬립 전력 모델을 단일 Gymnasium 기반 MDP 환경으로 통합 정식화하였다."
    )
    pb.add_bullet(
        "임계 시간(Critical Time Threshold) 기반 CNC 벡터화 액션 조율 메커니즘 제안",
        "전역 문맥 결합 Dueling Double DQN(D3QN)이 산출한 Q-값 텐서에 중앙 집중형 네트워크 컨트롤러(CNC)의 물리 계층 제약 조율을 결합하였다. "
        "제어 트래픽의 로컬 지연 임계치(0.85 w_m) 판별을 통해 버스트 시 Protected Window 부분 오프로딩으로 즉각 전환함으로써 제어 드랍률 0.00%를 보장하며, "
        "AI 비전 및 센싱 트래픽에 대해 마감 임계치(0.94~0.96 w_m), 게이트 미스, 슬롯 오버플로우 및 슬롯 커서(slot_cursor_ms)를 (M×4×7) 텐서 벡터화로 일괄 평가하여 슬롯 충돌과 드랍을 획기적으로 억제한다."
    )
    pb.add_bullet(
        "다목적 보상 설계 및 공정한 Ablation Study 검증",
        "마감 기한 초과 시 10배 가중 페널티, TSN 슬롯 준수/충돌 셰이핑, 시간축 Jitter(IPDV) 억제, EEE 절전 및 GCL 유휴 대역폭 확보를 결합한 다목적 보상 함수를 설계하고, "
        "DQN → DDQN → Vanilla D3QN → GCL-D3QN으로 이어지는 엄밀한 Ablation Study를 통해 각 신경망 구조 및 CNC 임계 시간 조율 모듈의 정량적 기여도를 규명하였다."
    )
    pb.add_bullet(
        "5종 스마트 팩토리 시나리오·9종 비교군·통계 검정 및 임계 시간 민감도 입증",
        "기본 환경(default), 고부하 비전 검사 라인(heavy_vision), 엄격한 마감 공정(strict_deadline), 엣지 서버 자원 병목(congested_edge), 대규모 단말 확장(large_scale, M=30)의 "
        "5개 시나리오에서 학습 없는 CNC-Only를 포함한 총 9종 정책을 비교 평가하고 Paired t-test(p < 0.001)와 임계 시간 민감도 분석을 수행하여, GCL-D3QN의 Type 1 드랍률 0.00%, 최저 지연·Jitter, 최고 종합 성능 및 실시간 추론 가능성을 엄밀히 입증하였다."
    )

    # =========================================================================
    # SECTION 2: RELATED WORK
    # =========================================================================
    pb.add_h1("2. 관련 연구 (Related Work)")

    pb.add_h2("2.1 산업용 TSN(Time-Sensitive Networking) 스케줄링 연구")
    pb.add_body(
        "IEEE 802.1 TSN Task Group은 표준 이더넷 기반 위에서 결정론적 초저지연 통신을 제공하기 위해 시간 동기화(IEEE 802.1AS), "
        "프레임 선점(IEEE 802.1Qbu), 그리고 시간 인지형 셰이퍼(IEEE 802.1Qbv TAS) 등 일련의 표준을 제정하였다[6, 7]. "
        "특히 IEEE 802.1Qbv TAS는 스위치 출력 포트에 8개의 우선순위(PCP 0~7) 큐와 시간 동기화된 게이트를 배치하고, 주기적으로 반복되는 Gate Control List(GCL)에 따라 각 큐의 개폐 시점을 정밀하게 제어함으로써 "
        "시간민감형(Time-Triggered, TT) 트래픽을 일반 Best-Effort 트래픽으로부터 시간 영역에서 완벽히 격리한다[8]. "
        "기존 TSN 스케줄링 연구는 주로 정수 선형 계획법(ILP)이나 만족 가능성 모듈로 이론(SMT) 솔버를 활용하여 정적 GCL 테이블을 오프라인으로 합성하는 데 집중해 왔다[9, 10]. "
        "그러나 ILP/SMT 기반 접근법은 단말 수와 플로우 수가 증가할수록 계산 복잡도가 지수적으로 증가(NP-hard)하여, AI 비전 페이로드 크기와 도착 시점이 매 사이클 변동하는 동적 스마트 팩토리 환경에서 실시간 재스케줄링에 적용하기 어렵다[11]. "
        "최근에는 IEEE 802.1Qcc 중앙 집중형 네트워크 컨트롤러(CNC) 아키텍처 위에서 휴리스틱이나 메타휴리스틱을 적용해 스케줄링 속도를 높이려는 시도가 이어지고 있으며[12], "
        "Zanbouri 등[31]은 스마트 팩토리 및 로봇 제어를 위한 TSN 표준 아키텍처와 무선 TSN 확장의 핵심 과제를 종합 정리하였다. 또한 Li 등[34]은 대규모 IoT의 시간민감형 엣지 학습을 위한 분산 네트워크 슬라이싱 기법을 제안하였다. "
        "그러나 기존 TSN 스케줄링 및 슬라이싱 연구들은 대부분 네트워크 전송 계층의 스케줄링이나 통신 대역폭 분할에 초점을 맞추어, 엣지 서버의 동적 부분 오프로딩 비율 및 연산 지연과의 교차 계층 상호작용을 통합 최적화하지 못하는 한계가 존재한다."
    )

    pb.add_h2("2.2 스마트 팩토리 및 MEC 환경에서의 작업 오프로딩 연구")
    pb.add_body(
        "모바일 엣지 컴퓨팅(MEC)은 연산 자원이 제한된 종단 기기의 작업을 공장 내 근거리 엣지 서버로 오프로딩함으로써 지연 시간과 단말 에너지 소비를 획기적으로 줄이는 핵심 패러다임이다[4, 13]. "
        "초기 MEC 오프로딩 연구는 작업을 로컬 또는 엣지 중 한 곳에서만 전량 처리하는 이진 오프로딩(Binary Offloading)에 초점을 맞추었으나[14], "
        "최근에는 딥러닝 레이어 분할이나 이미지 타일 분할을 통해 작업의 일부만 오프로딩하고 로컬과 엣지가 병렬로 연산을 수행하는 부분 오프로딩(Partial Offloading) 기법이 지연 최소화 측면에서 우수한 성능을 보임이 입증되었다[15, 16]. "
        "산업용 사물인터넷(IIoT) 및 인더스트리 4.0/5.0 환경에서는 볼록 최적화, 리아푸노프 최적화, 확률적 우선순위 분류(SparseMax 및 Belief Propagation)[33], 그리고 AI 기반 엣지 자원 관리 서베이[32]를 포함하여 다중 단말의 오프로딩 비율과 CPU 주파수를 최적화하는 연구가 활발히 수행되었다[17, 18]. "
        "또한 Iv 등[27]은 MEC 지원 연합학습 환경에서 DDQN 기반 적응형 오프로딩 결정 기법(ADORA)을 통해 지연·작업 드랍·에너지를 동시 저감하였으며, "
        "Song 등[29]은 MEC 기반 네트워크에서 계층적 DRL을 통해 AI 비전(YOLOv5 계열) 추론 모델 선택과 연산 자원을 공동 제어함으로써 마감 기한 준수율(DSR)과 지연-에너지 트레이드오프를 개선하였다. "
        "그러나 이들 연구는 대부분 무선 채널의 평균 전송률이나 단순 큐잉 모델을 가정할 뿐, 유선 산업용 이더넷 스위치에서 발생하는 IEEE 802.1Qbv GCL 게이트 개폐 대기 지연(D_GCL_wait), "
        "서브 슬롯 오버플로우, 그리고 경성 실시간 제어 트래픽 보호를 위한 Protected Window 격리 구조를 반영하지 못하였다."
    )

    pb.add_h2("2.3 심층 강화학습(DRL) 기반 교차 계층 최적화 및 EEE 저전력 제어")
    pb.add_body(
        "동적이고 확률적인 산업 환경에서 비선형·조합적 자원 할당 문제를 온라인으로 해결하기 위해 심층 강화학습(DRL)이 활발히 도입되고 있다. "
        "Mnih 등[19]의 DQN(Deep Q-Network)을 시작으로, Q-값 과대평가(Overestimation) 편향을 완화한 Double DQN(DDQN)[20]과 "
        "상태 가치 함수 V(s)와 행동 이점 함수 A(s,a)를 분리 추정하여 학습 효율을 높인 Dueling DQN[21]을 결합한 D3QN(Dueling Double DQN) 아키텍처가 복합 이산 행동 공간의 자원 제어 문제에서 탁월한 수렴 안정성을 보여주었다[22]. "
        "한편, 스마트 팩토리의 지속 가능성과 탄소 중립 요구가 커짐에 따라 단말의 로컬 연산 전력 절감을 위한 DVFS와 유선 이더넷 트랜시버의 유휴 구간 전력을 최소화하는 IEEE 802.3az EEE(Energy-Efficient Ethernet) 기술의 중요성이 부각되고 있다[23]. "
        "특히 결정론적 TSN GCL 스케줄이 사전에 확정되면 단말은 자신의 전송 슬롯이 열리기 전까지의 비활성 구간을 정확히 예측하여 즉시 LPI(Low Power Idle) 슬립 모드에 진입할 수 있으므로 TSN과 EEE는 높은 시너지를 갖는다[24]."
    )
    pb.add_body(
        "최근 시간민감형 산업 네트워크와 MEC 오프로딩에 DRL을 결합한 다양한 연구들이 제안되고 있다[25–28, 30]. "
        "구체적으로 Xu 등[26]은 간섭 제한적 산업용 무선 네트워크(IWN) 환경에서 다중 우선순위 태스크를 처리하기 위한 D3QN 기반 오프로딩 기법을 제안하여 이종 산업 트래픽의 지연 단축 가능성을 입증하였다. "
        "그러나 해당 연구는 무선 채널의 동일채널 간섭 및 송신 전력 제어에 초점을 맞추고 있어, 유선 산업용 이더넷 기반 IEEE 802.1Qbv TSN의 GCL 시간 분할 격리, 동적 슬롯 충돌 억제, 임계 시간 기반 액션 조율, 그리고 IEEE 802.3az EEE 저전력 제어를 통합하는 교차 계층 최적화 문제는 다루지 않았다. "
        "한편 Sam 등[30]은 이종 단말 환경에서 DDQN 기반 적응형 임계 시간(Time Threshold)을 도입하여 대기 지연과 통신 효율을 개선하였고, "
        "Riel 등[28]은 O-RAN 슬라이싱에서 DRL 장기 에너지 정책과 밀리초 단위 실시간 안전망(Safety Net)을 결합하여 SLA 위반 0%와 에너지 효율의 균형을 달성하였다. "
        "이처럼 임계 시간 판별과 실시간 안전망 결합은 시간민감형 시스템에서 높은 잠재력을 보이나, 이를 유선 TSN GCL 슬롯 스케줄링, AI 비전 부분 오프로딩, DVFS 및 EEE 저전력 제어와 단일 교차 계층 프레임워크로 통합 검증한 연구는 아직 미흡하다. "
        "표 1은 주요 기존 연구 범주와 본 논문에서 제안하는 GCL-D3QN의 핵심 차별성을 비교 정리한 것이다."
    )

    pb.add_table(
        "표 1. 기존 관련 연구와 제안 기법(GCL-D3QN)의 핵심 기능 비교",
        ["연구 범주 / 접근법", "TSN 802.1Qbv\nGCL 모델링", "부분 오프로딩\n(병렬 실행)", "임계 시간 기반\n충돌·드랍 조율", "DVFS & 802.3az\nEEE 저전력", "실시간 동적\n적응성"],
        [
            ["정적 TSN 스케줄링 (ILP/SMT) [9, 10]", "○ (정밀)", "×", "○ (오프라인)", "×", "× (NP-hard)"],
            ["Best-Effort / IEC MEC 오프로딩 [15, 29, 33]", "×", "○", "×", "△ (DVFS만)", "○"],
            ["정적·분산 슬라이싱 TSN-MEC [12, 34]", "○ (고정)", "△ (고정비율)", "×", "×", "△"],
            ["무선 IWN / 일반 DRL 오프로딩 [25–27]", "△ (사후/미적용)", "○", "× (독립선택)", "△ (일부)", "○"],
            ["안전망·임계시간 결합 DRL [28, 30]", "× (무선/FL)", "×", "○ (임계/안전망)", "△ (무선전력)", "○"],
            ["GCL-D3QN (본 논문 제안 기법)", "○ (동적 GCL)", "○ (5단계 병렬)", "○ (CNC 벡터조율)", "○ (DVFS+EEE)", "○ (1.7~2.9ms)"],
        ],
        col_widths_mm=[52, 22, 22, 24, 23, 23],
        highlight_last=True,
    )

    # =========================================================================
    # SECTION 3: SYSTEM MODEL AND PROBLEM FORMULATION
    # =========================================================================
    pb.add_h1("3. 시스템 모델 및 문제 정의 (System Model and Problem Formulation)")

    pb.add_h2("3.1 스마트 팩토리 TSN-MEC 시스템 아키텍처")
    pb.add_body(
        "본 논문에서 고려하는 스마트 팩토리 TSN-MEC 공동 최적화 시스템은 그림 1과 같이 M대의 이종 산업용 종단 디바이스(iED) 집합 M = {1, 2, ..., M}, "
        "IEEE 802.1Qbv TAS/GCL 기능을 지원하는 산업용 TSN 스위치, 중앙 집중형 네트워크 컨트롤러(CNC), 그리고 총 연산 용량 F_edge(GHz/s)를 보유한 MEC 엣지 서버로 구성된다. "
        "각 종단 단말 m ∈ M은 로컬 연산 자원 f_local = 2.0 GHz/s와 대역폭 B = 5.0 Gbps, 전파 지연 D_prop = 0.05 ms의 유선 TSN 링크를 통해 스위치에 연결되어 있으며, "
        "로컬 CPU 클럭 조절(DVFS) 및 IEEE 802.3az EEE 기반 LPI 슬립 기능을 지원한다. "
        "매 GCL 사이클 t(주기 T_cycle = 10 ms)마다 각 단말은 고유한 특성의 산업 태스크를 생성하며, CNC는 전 단말의 상태 정보를 수집하여 GCL-D3QN 정책을 통해 "
        "단말별 오프로딩 비율 u_m, TSN 공유 슬롯 배정 인덱스 s_m, 그리고 EEE 슬립 활성화 플래그 e_m을 결정론적으로 하달한다."
    )

    pb.add_single_figure(
        os.path.join(SCRATCH, "fig1_system_architecture.png"),
        "그림 1. 스마트 팩토리 TSN-MEC 공동 최적화 시스템 아키텍처 및 IEEE 802.1Qbv 10 ms GCL 사이클 구조",
        width_in=6.25,
    )

    pb.add_h2("3.2 이종 산업 트래픽 모델")
    pb.add_body(
        "스마트 팩토리 생산 라인의 실제 트래픽 혼재 특성을 충실히 모사하기 위해, 본 연구는 모든 산업 태스크를 IEEE 802.1Qbv PCP(Priority Code Point) 큐 우선순위와 "
        "시간 제약 특성에 따라 세 가지 클래스(Type 1, Type 2, Type 3)로 분류한다. 각 단말 m이 사이클 t에서 생성하는 태스크는 튜플 "
        "J_m = (T_m, C_m, w_m, v_m, a_m, pcp_m)으로 정의된다. 여기서 T_m은 입력 페이로드 크기(KB), C_m은 KB당 요구 연산량(Mcycles/KB), "
        "w_m은 마감 기한(ms), v_m은 우선순위 가중치, a_m은 현재 GCL 사이클 내 패킷 도착 시각 오프셋(ms), pcp_m ∈ {0, ..., 7}은 TSN 우선순위 큐 인덱스를 의미한다. "
        "표 2는 세 가지 산업 트래픽 클래스의 세부 파라미터 명세를 나타낸다."
    )

    pb.add_table(
        "표 2. 스마트 팩토리 이종 산업 트래픽 클래스 명세",
        ["트래픽 클래스", "산업 응용 및 PCP 큐", "기본 비율", "페이로드 T_m\n(KB)", "연산 밀도 C_m\n(Mcycles/KB)", "마감 기한 w_m\n(ms)", "우선순위\n가중치 v_m", "도착 오프셋\na_m (ms)"],
        [
            ["Type 1\n(Hard Real-Time)", "정밀 로봇·모션 제어\n(PCP 7, Protected)", "20%", "16 ~ 44", "0.12", "2.0 (고정)", "300", "0.0 ~ 1.0"],
            ["Type 2\n(Bounded-Latency)", "AI 비전 결함 검사\n(PCP 3~5, Shared)", "50%", "200 ~ 600", "0.18", "10.0 ~ 20.0", "200", "0.0 ~ 6.0"],
            ["Type 3\n(Soft Real-Time)", "설비 센서 모니터링\n(PCP 0~1, Shared)", "30%", "50 ~ 200", "0.05", "50.0 ~ 100.0", "100", "0.0 ~ 8.0"],
        ],
        col_widths_mm=[28, 30, 14, 19, 21, 20, 16, 18],
        highlight_last=False,
        highlight_keywords=(),
    )

    pb.add_body(
        "표 2에서 주목할 점은 Type 1 제어 태스크의 총 연산량 W_m = T_m · C_m이 최대 5.28 Mcycles에 달하여, 로컬 CPU(2.0 GHz) 단독 처리 시 최대 2.64 ms가 소요되므로 "
        "버스트 구간에서 2.0 ms 마감 기한을 초과할 수 있다는 것이다(기본 시나리오 Local-Only 시 Type 1 미스율 45.42%). "
        "따라서 Type 1 역시 경량 구간에서는 로컬 처리로 지연과 에너지를 절감하되, 버스트 구간에서는 TSN Protected Window를 통한 신속한 부분 오프로딩이 필수적이다. "
        "한편 Type 2 AI 비전 태스크는 평균 연산량이 72.0 Mcycles(최대 108.0 Mcycles)에 달해 로컬 단독 처리 시 평균 36.0 ms가 소요되어 마감(10~20 ms)을 거의 전량 초과하므로, "
        "효율적인 TSN 공유 슬롯 배정과 엣지 오프로딩이 공정 품질을 좌우한다."
    )

    pb.add_h2("3.3 IEEE 802.1Qbv TAS/GCL 스케줄링 및 네트워크 지연 모델")
    pb.add_body(
        "TSN 스위치의 GCL 사이클 주기 T_cycle = 10.0 ms는 각각 길이 Δt = 1.0 ms인 10개의 균등 서브 슬롯 {Slot 0, Slot 1, ..., Slot 9}로 분할된다(그림 1 하단 참조). "
        "Slot 0~1(0.0~2.0 ms)은 Type 1 경성 실시간 제어 전용 Protected Window로 지정되어 일반 비전·센싱 트래픽의 진입을 원천 차단한다. "
        "Slot 2~8(2.0~9.0 ms)은 Type 2 AI 비전 및 Type 3 센싱 오프로딩 트래픽을 수용하는 7개의 동적 공유 슬롯(Shared Slots)이며, "
        "마지막 Slot 9(9.0~10.0 ms)는 다음 사이클의 제어 윈도우를 침범하지 않도록 보호하는 Guard Band로 동작한다."
    )
    pb.add_body(
        "단말 m이 오프로딩 비율 u_m > 0을 선택하여 서브 슬롯 s_m(개방 시각 t_open(s_m) = s_m · Δt, 폐쇄 시각 t_close(s_m))에 배정될 때, "
        "직전 사이클의 잔여 큐 백로그 Q_m(KB)의 일부(0.1 Q_m)를 포함한 전송 데이터량과 링크 전송 지연 τ_tx,m은 식 (1)과 같이 계산된다. "
        "여기서 R_link = B / 8 = 625 KB/ms(5 Gbps 유선 링크)이다."
    )
    pb.add_equation("τ_tx,m = ( u_m · T_m + 0.1 · Q_m ) / R_link", "1")

    pb.add_body(
        "패킷이 도착 시각 a_m에 스위치 큐에 도착하면, 배정된 슬롯 s_m의 게이트 개폐 시점에 따라 기본 게이트 대기 지연 D_base,m이 식 (2)와 같이 결정된다. "
        "만약 도착 시각이 이미 슬롯 개방 시각을 지났고 잔여 슬롯 시간 내에 전송을 완료할 수 없다면(a_m + τ_tx,m > t_close), 해당 패킷은 현재 사이클 게이트를 놓쳐(Gate Miss) 다음 GCL 사이클까지 대기해야 한다."
    )
    pb.add_equation(
        "D_base,m = t_open - a_m  (if a_m ≤ t_open);   0  (if a_m > t_open and a_m + τ_tx,m ≤ t_close);   (T_cycle - a_m) + t_open  (otherwise)",
        "2",
    )

    pb.add_body(
        "동일한 공유 슬롯 s에 복수의 단말이 배정되면 슬롯 충돌(Slot Collision)이 발생하며, 슬롯 내에서는 PCP 우선순위 내림차순 및 도착 시각 오름차순으로 순차 전송된다. "
        "현재 슬롯의 전송 커서를 c_s라 할 때, 슬롯 내 큐잉 대기 지연 D_intra,m = max(0, c_s - max(t_open, a_m))과 슬롯 종료 시각 초과분(오버플로우) "
        "O_m = max(0, (t_start,m + τ_tx,m) - t_close)이 발생하며, 이에 따른 총 GCL 대기 지연 D_GCL_wait,m과 전체 네트워크 지연 τ_net,m은 식 (3)~(4)로 정식화된다."
    )
    pb.add_equation("D_GCL_wait,m = D_base,m + D_intra,m + 1.5 · O_m", "3")
    pb.add_equation("τ_net,m = D_GCL_wait,m + τ_tx,m + D_prop", "4")

    pb.add_body(
        "여기서 오버플로우가 없고(O_m = 0) 현재 사이클 게이트를 놓치지 않은 경우 단말 m은 TSN GCL 규격을 준수한 것(I_comp,m = 1)으로 판정하며, "
        "전체 오프로딩 단말 대비 규격 준수 비율을 TSN 준수율(TSN Compliance Rate)로 정의한다."
    )

    pb.add_h2("3.4 부분 오프로딩 병렬 연산 지연 및 우선순위 가중 MEC 배분 모델")
    pb.add_body(
        "본 시스템은 단말별 오프로딩 비율 u_m ∈ {0.0, 0.25, 0.50, 0.75, 1.0}의 5단계 부분 오프로딩을 지원한다. "
        "총 연산량 W_m = T_m · C_m 중 (1 - u_m)W_m은 단말 로컬 CPU에서, u_m W_m은 MEC 엣지 서버에서 병렬 처리된다. "
        "로컬 연산 지연 τ_local,m은 직전 스텝의 로컬 큐 백로그 지연 항 τ_stall,m = (0.04 · Q_m) / f_local (단, u_m < 0.25일 때 활성)을 포함하여 식 (5)와 같이 산출된다."
    )
    pb.add_equation("τ_local,m = ( (1 - u_m) · W_m ) / f_local + I(u_m < 0.25) · (0.04 · Q_m) / f_local", "5")

    pb.add_body(
        "MEC 엣지 서버는 Cross-Layer 우선순위 가중치 ρ_m (Type 1: 48.0, Type 2: 2.5, Type 3: 1.0)을 각 단말의 오프로딩 연산량 u_m W_m에 곱한 "
        "이상적 요구 가중치 ω_m = u_m · W_m · ρ_m에 비례하여 총 연산 용량 F_edge를 동적 분배한다(식 (6)). "
        "이에 따른 엣지 연산 지연 τ_edge,m과 부분 오프로딩 병렬 완료 지연 τ_tot,m은 식 (7)~(8)로 주어진다."
    )
    pb.add_equation("f_edge,m = F_edge · ( ω_m / Σ_{k=1}^{M} ω_k ),   where ω_m = u_m · W_m · ρ_m", "6")
    pb.add_equation("τ_edge,m = ( u_m · W_m ) / f_edge,m   (if u_m > 0),   0  (if u_m = 0)", "7")
    pb.add_equation("τ_tot,m = max( τ_local,m ,  τ_net,m + τ_edge,m ) + 0.02 · I(e_m = 1 and u_m > 0)", "8")

    pb.add_body(
        "식 (8)의 마지막 항 0.02 ms는 IEEE 802.3az EEE LPI 슬립 모드 활성화(e_m = 1) 후 오프로딩 전송을 위해 NIC 트랜시버를 깨우는 Wake-up 전환 오버헤드를 반영한다. "
        "또한 엣지 서버 연산 자원의 분배 공정성은 이상적 요구 가중치 대비 실제 할당 비율 x_m = f_edge,m / ω_m에 대한 Jain's Fairness Index로 평가한다(식 (9))."
    )
    pb.add_equation("J_fair = ( Σ_{m ∈ M_off} x_m )^2 / ( |M_off| · Σ_{m ∈ M_off} x_m^2 )", "9")

    pb.add_h2("3.5 단말(DVFS·EEE) 및 엣지 에너지 모델과 시간축 Jitter 모델")
    pb.add_body(
        "종단 단말 m의 단일 사이클 총 에너지 소비 E_tot,m은 로컬 연산 에너지 E_local,m, 전송 에너지 E_tx,m, 그리고 비활성 대기 에너지 E_wait,m의 합으로 구성된다(식 (10)). "
        "부분 오프로딩(0 < u_m < 1)이 마감 기한 내에 완료될 때 단말은 오프로딩 브랜치 완료 시점까지의 여유 시간 τ_win,m에 맞춰 로컬 클럭 주파수 f_eff,m ∈ [0.45 f_local, f_local]를 낮추는 DVFS를 적용하여 "
        "동적 전력(κ f^3 비례, κ = 0.125 W/GHz^3)을 절감한다(식 (11))."
    )
    pb.add_equation("E_tot,m = E_local,m + E_tx,m + E_wait,m", "10")
    pb.add_equation("E_local,m = κ · (f_eff,m)^2 · (1 - u_m) · W_m · 10^{-3}  (DVFS active),   P_local · τ_local,m · 10^{-3}  (otherwise)", "11")

    pb.add_body(
        "전송 에너지는 E_tx,m = P_tx · τ_tx,m · 10^{-3} (P_tx = 1.5 W)이며, 사이클 내 비전송 구간 τ_inact,m = max(0, T_cycle - τ_tx,m) 동안의 대기 에너지 E_wait,m은 "
        "TSN GCL 규격 준수 여부와 EEE 슬립 활성화(e_m)에 따라 결정된다. 결정론적 GCL 스케줄이 준수되고 충돌이 없는 상태에서 e_m = 1이면 전체 비활성 구간 동안 "
        "초저전력 LPI Deep Sleep 전력(P_sleep = 0.05 W)만 소비하는 반면, EEE 미사용 시 일반 유휴 전력(P_idle = 0.60 W), 비조율 FIFO 경합 시 NIC 폴링 전력(P_queue = 1.10 W)이 소비된다(식 (12)). "
        "엣지 서버 에너지 E_edge는 기본 유휴 전력(P_edge,idle = 150 W)과 CPU 활용률 U_edge에 비례하는 동적 전력(최대 P_edge,max = 400 W)의 합으로 모델링된다(식 (13))."
    )
    pb.add_equation("E_wait,m = P_sleep · τ_inact,m · 10^{-3}  (if e_m=1, I_comp,m=1, no collision);   P_idle · τ_wait + P_sleep · τ_pure  (partial)", "12")
    pb.add_equation("E_edge = [ P_edge,idle + (P_edge,max - P_edge,idle) · U_edge ] · T_cycle · 10^{-3}", "13")

    pb.add_body(
        "시간민감형 제어 시스템의 안정성을 정밀 평가하기 위해, 단말별 시간축 지터(Jitter_m)는 트래픽 클래스별 기준 연산량(W_ref)으로 정규화한 실행 지연의 패킷 간 편차(IPDV_exec), "
        "GCL 대기 지연 편차(IPDV_wait), 그리고 슬롯 경합·마감 초과로 인한 변동성 항을 결합하여 식 (14)로 정의한다."
    )
    pb.add_equation(
        "Jitter_m = 0.25 · |τ̃_tot,m(t) - τ̃_tot,m(t-1)| + 0.30 · |D_GCL_wait,m(t) - D_GCL_wait,m(t-1)| + c_cont · D_GCL_wait,m + 0.40 · max(0, τ_tot,m - w_m)",
        "14",
    )

    pb.add_h2("3.6 다목적 교차 계층 공동 최적화 문제 정식화")
    pb.add_body(
        "본 연구의 목표는 매 GCL 사이클 t = 1, ..., T에 걸쳐 전 단말의 조인트 제어 벡터 A_t = {(u_m, s_m, e_m)}_{m=1}^{M}을 최적화함으로써 "
        "우선순위 가중 마감 기한 초과(드랍) 페널티, 전체 완료 지연, 시간축 Jitter, 및 단말 에너지 소비를 최소화하는 동시에 TSN GCL 규격 준수율과 네트워크 유휴 대역폭을 극대화하는 것이다(식 (15))."
    )
    pb.add_equation(
        "min_{A_1,...,A_T}  E [ Σ_{t=1}^{T} (1/M) Σ_{m=1}^{M} ( τ_tot,m + α·E_tot,m + γ·Jitter_m + Φ_miss(τ_tot,m, w_m, v_m) - Ψ_TSN,EEE,idle ) ]",
        "15",
    )
    pb.add_body(
        "제약 조건으로는 (C1) u_m ∈ {0.0, 0.25, 0.50, 0.75, 1.0}, (C2) Type 1 제어 트래픽의 Protected Window(Slot 0~1) 격리 및 Type 2/3의 공유 슬롯 s_m ∈ {2, ..., 8} 배정, "
        "(C3) e_m ∈ {0, 1}, (C4) 엣지 서버 총 할당 연산량 Σ_m f_edge,m ≤ F_edge가 부여된다. "
        "이 문제는 연속적인 큐 백로그 전이와 결합된 대규모 혼합 정수 비선형 계획법(MINLP)이자 동적 확률 최적화 문제이므로, 다음 장에서 이를 MDP로 정식화하고 GCL-D3QN 기법으로 해결한다."
    )

    # =========================================================================
    # SECTION 4: PROPOSED METHOD (GCL-D3QN)
    # =========================================================================
    pb.add_h1("4. 제안 기법: 임계 시간 기반 CNC 조율 GCL-D3QN (Proposed Method)")

    pb.add_h2("4.1 MDP(Markov Decision Process) 정식화")
    pb.add_body(
        "식 (15)의 교차 계층 공동 최적화 문제를 심층 강화학습으로 해결하기 위해, 매 GCL 사이클을 단일 의사결정 스텝 t로 하는 MDP 튜플 (S, A, P, R, γ_disc)을 다음과 같이 정의한다."
    )
    pb.add_bullet(
        "상태 공간 (State Space, S)",
        "시점 t의 전역 상태 행렬 S_t ∈ R^{M×6}는 각 단말 m의 6차원 특성 벡터 s_{t,m} = [T_m, C_m, w_m, v_m, Q_m, τ_rem,m]로 구성된다. "
        "여기서 τ_rem,m은 현재 패킷 도착 시점 기준 해당 트래픽 클래스의 GCL 잔여 열림 시간(Type 1은 2.0 - a_m, Type 2/3은 9.0 - a_m)을 나타내며, "
        "신경망 입력 시 각 차원의 물리적 스케일 벡터 [1500, 0.25, 100, 300, 1000, 10]로 정규화된다."
    )
    pb.add_bullet(
        "행동 공간 (Action Space, A)",
        "단말 m의 개별 행동은 오프로딩 비율 u_m(5단계), 할당 TSN 공유 슬롯 s_m(Slot 2~8, 7단계), EEE 슬립 플래그 e_m(2단계)의 조합으로 구성되어 "
        "|A_m| = 5 × 7 × 2 = 70개의 조인트 이산 행동 인덱스로 인코딩된다(a_m = 14·idx(u_m) + 2·idx(s_m) + e_m). "
        "따라서 전체 시스템의 결합 행동 공간 크기는 70^M에 달한다."
    )
    pb.add_bullet(
        "다목적 보상 함수 (Multi-Objective Reward Function, R)",
        "단말 m의 원시 보상 r_raw,m은 식 (16)~(20)과 같이 완료 지연, 에너지 소비(α = 180), Jitter(γ = 12), 우선순위 가중 마감 페널티 Φ_miss, "
        "TSN 슬롯 준수/충돌 셰이핑 Ψ_tsn, EEE 절전 셰이핑 Ψ_eee, 그리고 GCL 유휴 대역폭 확보 보상 Ψ_idle의 선형 결합으로 정의되며, "
        "신경망 학습 안정화를 위해 스케일 인자 0.01을 곱해 r_m = 0.01 · r_raw,m으로 반영한다."
    )
    pb.add_equation("r_raw,m = -τ_tot,m - α·E_tot,m - γ·Jitter_m - Φ_miss,m + Ψ_tsn,m + Ψ_eee,m + Ψ_idle,m", "16")
    pb.add_equation("Φ_miss,m = -v_m·(w_m - τ_tot,m)  (if τ_tot,m ≤ w_m);    10·v_m·(τ_tot,m - w_m)  (if τ_tot,m > w_m)", "17")
    pb.add_equation("Ψ_tsn,m = I(u_m > 0) · [ 48·I_comp,m - 135·(1 - I_comp,m) - 70·I_coll,m ]", "18")
    pb.add_equation("Ψ_eee,m = 38 · max(0, 1 - E_wait,m / E_wait,no-EEE,m)   (if e_m = 1 and τ_tot,m ≤ w_m)", "19")
    pb.add_equation("Ψ_idle,m = β · max(0, 1 - τ_tx,m / Δt) · (1 - 0.35·u_m)   (if τ_tot,m ≤ w_m and I_comp,m = 1)", "20")

    pb.add_body(
        "식 (17)에서 마감 기한 초과 시 10배의 비대칭 가중 페널티를 부여함으로써 에이전트가 마감 준수(드랍 최소화)를 최우선 목표로 학습하도록 유도하며, "
        "식 (18)~(20)의 교차 계층 셰이핑 항은 슬롯 충돌 회피, EEE 슬립 활용, 그리고 불필요한 과잉 오프로딩 억제를 통한 TSN 유휴 자원 확보를 동시에 촉진한다."
    )

    pb.add_h2("4.2 전역 문맥 결합 Dueling Double DQN 신경망 구조")
    pb.add_body(
        "결합 행동 공간 70^M의 차원의 저주(Curse of Dimensionality)를 극복하고 단말 수 M의 변화에 유연하게 대응하기 위해, "
        "본 논문은 파라미터 공유 기반의 전역 문맥 결합 Dueling Q-Network를 설계하였다(그림 2 참조). "
        "특히 PPO나 A2C와 같은 온라인 정책 경사(Policy-Gradient) 계열과 달리 Value-based D3QN을 채택한 이유는, "
        "단말별 70개 이산 조인트 행동 공간에서 오프라인 리플레이 버퍼 기반의 높은 표본 효율성과 초저지연 온라인 추론을 확보하는 동시에, "
        "출력된 Q-값 텐서(M×5×7×2) 위에 CNC의 물리적 안전 제약 쉴드를 직접 가감 결합할 수 있기 때문이다. "
        "각 단말 m의 6차원 정규화 상태 s̄_{t,m}에 전체 단말의 평균 전역 문맥 ḡ_t = (1/M) Σ_k s̄_{t,k} (6차원)과 정규화 단말 위치 식별자 p_m = m/(M-1) (1차원)을 결합한 "
        "13차원 입력 벡터를 구성한다. 이는 2계층 Shared Feature Encoder(Linear 13→256→256, LayerNorm, ReLU)를 거쳐 잠재 표현 h_m을 추출한 뒤, "
        "상태 가치 스트림 V(s; θ, θ_V) (256→128→1)와 행동 이점 스트림 A(s, a; θ, θ_A) (256→128→70)로 분기하여 식 (21)과 같이 단말별 70개 조인트 행동의 Q-값을 산출한다."
    )
    pb.add_equation("Q_m(S_t, a_m; θ) = V_m(S_t; θ, θ_V) + [ A_m(S_t, a_m; θ, θ_A) - (1/|A_m|) Σ_{a'} A_m(S_t, a'; θ, θ_A) ]", "21")

    pb.add_body(
        "학습 단계에서는 Experience Replay Buffer(용량 15,000, 미니배치 64)에서 전이 샘플을 무작위 추출하고, "
        "추정 네트워크(θ)로 차기 최적 행동을 선택한 뒤 타겟 네트워크(θ^-)로 가치를 평가하는 Double Q-Target(식 (22))과 Huber 손실(SmoothL1Loss), "
        "기울기 클리핑(max_norm = 5.0)을 적용하여 과대평가 편향과 학습 발산을 억제한다."
    )
    pb.add_equation("y_{t,m} = r_{t,m} + γ_disc · (1 - d_t) · Q_m( S_{t+1}, argmax_{a'} Q_m(S_{t+1}, a'; θ) ; θ^- )", "22")

    pb.add_single_figure(
        os.path.join(SCRATCH, "fig2_gcl_d3qn_framework.png"),
        "그림 2. 제안하는 GCL-D3QN 신경망 구조 및 임계 시간 기반 CNC 벡터화 액션 조율 파이프라인",
        width_in=6.25,
    )

    pb.add_h2("4.3 임계 시간(Critical Time Threshold) 기반 CNC 벡터화 액션 조율")
    pb.add_body(
        "일반적인 독립 D3QN(Vanilla D3QN)은 각 단말이 argmax_a Q_m(S_t, a)를 개별적으로 선택하므로, 다수의 AI 비전 단말이 동일한 TSN 공유 슬롯에 몰려 슬롯 충돌과 오버플로우가 빈번히 발생하며, "
        "긴급한 제어 트래픽이나 마감 임박 비전 태스크가 부적절한 오프로딩 비율을 선택해 드랍되는 치명적 약점을 지닌다. "
        "또한 할인율 γ=0.98로 학습된 원시 Q-값(±50~200 스케일)을 물리 제약 페널티와 직접 합산할 경우, Q-값의 추정 분산이 물리적 마감·충돌 차단 쉴드를 침범하는 문제가 발생할 수 있다. "
        "이를 근본적으로 해결하기 위해 본 논문은 식 (23)과 같이 단말별 Q-값을 Z-score 정규화 및 클리핑(λ_Q = 1.5, 범위 [-3.75, +3.75])하여 유계화한 **정규화 Q-가이던스(Normalized Q-Guidance)**를 적용한 뒤, "
        "선행 연구의 실시간 안전망 및 임계 시간 제어 원리[28, 30]를 유선 TSN 물리 계층에 맞게 발전시킨 CNC 내부의 **물리 계층 제약 인지형 안전 액션 조율(Physics/TSN-Aware Action Shielding & Coordination)**과 결합한다."
    )
    pb.add_equation(
        "Q̃_m(a) = λ_Q · clip( (Q_m(a) - μ_m) / max(σ_m, 10^{-6}), -2.5, 2.5 ),   where λ_Q = 1.5",
        "23",
    )
    pb.add_body(
        "식 (23)의 정규화 Q-가이던스는 물리적 안전 제약 페널티(마감 초과 18+, 게이트 미스/오버플로우 8+, 슬롯 충돌 4.5+)를 절대 침범하지 않으면서도, "
        "실현 가능한(Feasible) 후보들 사이에서는 D3QN이 다단계 환경 상호작용을 통해 학습한 장기 가치(시간축 Jitter 억제, DVFS/EEE 에너지 절감, 큐 안정성)가 정확히 반영되도록 유도한다. "
        "CNC 조율기는 먼저 파이썬 루프 외부에서 (M × 4 × 7) 텐서 연산을 통해 전 단말의 모든 오프로딩 단계(u ∈ {0.25, 0.5, 0.75, 1.0})와 "
        "공유 슬롯(Slot 2~8) 조합에 대한 전송 지연 τ_tx, 기본 게이트 대기 D_base, 게이트 미스 플래그 I_miss, 로컬 지연 τ_local을 일괄 사전 계산한다. "
        "이어서 전 단말을 우선순위 내림차순, 마감 기한 오름차순, 도착 시각 오름차순(lexsort)으로 정렬한 뒤, 다음과 같은 **2단계 임계 시간(Critical Time Threshold) 판별 및 순차 슬롯 커서 조율**을 수행한다."
    )
    pb.add_bullet(
        "1단계 — Type 1 경성 실시간 제어 임계 시간 조율 (θ_ctrl = 0.85 w_m)",
        "Type 1 단말의 전량 로컬 처리 예상 지연 τ_full_local,m이 마감 기한의 85% 임계치(0.85 w_m = 1.70 ms)를 초과하거나 잔여 큐 백로그가 존재(Q_m > 1.0 KB)하면, "
        "즉시 부분 오프로딩(u_m = 0.50)을 선택하여 Protected Window(Slot 0~1)를 통해 병렬 처리함으로써 2.0 ms 마감 초과(드랍)를 원천 차단한다. "
        "반면 τ_full_local,m ≤ 0.85 w_m인 경량 제어 작업은 로컬 처리(u_m = 0.0)와 EEE 슬립(e_m = 1)을 선택하여 불필요한 엣지 자원 점유를 방지함으로써 후속 AI 비전 단말의 자원 기아(Starvation)를 예방한다."
    )
    pb.add_bullet(
        "2단계 — Type 2/3 AI 비전·센싱 임계 시간 판별 (θ_loc = 0.94 w_m, θ_off = 0.95~0.96 w_m) 및 슬롯 커서 조율",
        "먼저 로컬 단독 처리 시 예상 지연이 0.94 w_m을 초과하는 단말에 대해서는 로컬 행동(u=0)의 Q-값에 강한 초과 페널티를 부과하여 오프로딩을 유도한다. "
        "다음으로 현재까지 배정된 공유 슬롯별 점유 커서 slot_cursor_ms[s]와 슬롯 배정 대수 slot_counts[s]를 반영하여 각 (u, s) 후보의 실시간 예상 완료 지연 τ̂_tot(u, s)와 오버플로우 O(u, s)를 산출한다. "
        "예상 완료 지연이 마감 임계치 0.95 w_m을 초과하거나 게이트 미스/오버플로우가 발생하는 비실현 후보에는 긴급도 가중 페널티와 슬롯 충돌 페널티(4.5 · slot_counts[s])를 부과하는 반면, "
        "임계치 0.96 w_m 이내에서 비충돌·규격 준수를 달성하는 후보에는 대역폭 절약 보너스(compact_bonus)와 EEE 슬립 보너스(τ̂_tot + 0.03 ≤ w_m 시 +2.5)를 가산하여 "
        "조정된 Q-값의 최댓값 행동을 선택하고 해당 슬롯 커서와 카운트를 즉시 갱신한다."
    )

    pb.add_algorithm_box(
        "Algorithm 1: GCL-D3QN 학습 및 임계 시간 기반 CNC 벡터화 액션 조율 알고리즘",
        [
            "Input : 시스템 설정 (M, F_edge, T_cycle, Shared Slots 2..8), 학습 에피소드 E=500, 할인율 γ=0.98, ε 감쇠율 0.990",
            "Output: 학습된 추정 네트워크 파라미터 θ* 및 실시간 조율 정책 π*",
            "1:  추정 네트워크 Q(·; θ), 타겟 네트워크 Q(·; θ^- ← θ), 리플레이 버퍼 D (크기 15,000) 초기화",
            "2:  for episode = 1 to E do",
            "3:      환경 초기화 및 초기 상태 S_1 ∈ R^{M×6} 관측",
            "4:      for step t = 1 to T_max (=40) do",
            "5:          if rand() < ε then 무작위 조인트 액션 A_t 샘플링",
            "6:          else",
            "7:              Q_raw ← Q(Norm(S_t); θ).reshape(M, 5, 7, 2);  Q_grid ← 1.5·clip((Q_raw-μ)/σ, -2.5, 2.5)  // 정규화 Q-가이던스",
            "8:              [CNC 벡터화 사전 계산] (M×4×7) 텐서로 τ_tx, D_base, I_miss, τ_local 일괄 산출",
            "9:              로컬 임계치 판별: τ_full_local > 0.94·w_m 인 단말의 Q_grid[:, 0, :, :] 페널티 부여",
            "10:             우선순위-마감-도착순 정렬: order ← lexsort(a_m, w_m, -v_m); slot_cursor ← t_open; slot_cnt ← 0",
            "11:             for m in order do",
            "12:                 if Type(m) == 1 (Hard RT Control) then",
            "13:                     u_m* ← 0.50 if (τ_full_local,m > 0.85·w_m or Q_m > 1.0) else 0.0;  e_m* ← 1",
            "14:                 else   // Type 2 AI Vision / Type 3 Sensing",
            "15:                     현재 slot_cursor 및 가중 MEC 분배 기준 (4×7) 예상 지연 τ̂_tot, 오버플로우 O 계산",
            "16:                     임계치 초과(τ̂_tot > 0.95·w_m), 게이트 미스, 오버플로우, 슬롯 충돌(slot_cnt) 페널티 산출",
            "17:                     마감 준수(≤0.96·w_m) 대역폭 보너스 및 EEE 보너스 반영 후 Q_shaped[m] 갱신",
            "18:                     (u_m*, s_m*, e_m*) ← argmax Q_shaped[m];  if u_m* > 0 then slot_cursor[s_m*], slot_cnt[s_m*] 갱신",
            "19:                 end if",
            "20:             end for",
            "21:         end if",
            "22:         환경에 A_t 적용 → 단말별 보상 r_t, 차기 상태 S_{t+1}, 종료 플래그 d_t 수집 및 버퍼 D 저장",
            "23:         if t mod 4 == 0 then D에서 미니배치(64) 추출 후 Double Q-Target(식 22) 기반 SmoothL1 역전파",
            "24:     end for",
            "25:     ε ← max(0.05, 0.990·ε);  if episode mod 10 == 0 then θ^- ← θ",
            "26: end for",
        ],
    )

    pb.add_h2("4.4 계산 복잡도 및 실시간성 분석")
    pb.add_body(
        "제안 기법의 온라인 추론 복잡도는 크게 신경망 순전파 단계와 CNC 벡터화 조율 단계로 나뉜다. "
        "신경망 순전파는 단말별 파라미터 공유 구조로 인해 단말 수 M에 선형 비례하는 O(M · H^2)의 연산량을 가지며(H = 256), "
        "CNC 조율기는 사전 벡터화 연산 O(M · |U| · |S_shared|)과 단말 순차 정렬 O(M log M) 및 커서 갱신 O(M · |U| · |S_shared|)으로 구성되어 "
        "|U|=4, |S_shared|=7이 상수이므로 전체 온라인 추론 복잡도는 **O(M log M)**으로 매우 낮다. "
        "또한 추론 단계에서는 GPU-CPU 데이터 전송 지연을 제거하기 위해 CPU 미러 네트워크를 유지하며, "
        "실제 측정 결과 Python/PyTorch 환경에서도 M=15 기준 1.73~2.09 ms, M=30 대규모 환경에서도 2.93 ms 이내로 추론이 완료되어 "
        "10 ms TSN GCL 사이클 주기의 17~29% 범위 내에서 실시간 스케줄링이 가능함을 확인하였다(C++/FPGA 기반 산업용 CNC 구현 시 0.2 ms 미만 단축 가능)."
    )

    # =========================================================================
    # SECTION 5: PERFORMANCE EVALUATION
    # =========================================================================
    pb.add_h1("5. 실험 환경 및 성능 평가 (Performance Evaluation)")

    pb.add_h2("5.1 시뮬레이션 설정 및 5종 스마트 팩토리 시나리오")
    pb.add_body(
        "제안 기법 GCL-D3QN의 성능과 다양한 공장 운영 조건에서의 적응성을 검증하기 위해 Python 3.12, PyTorch(CUDA 13.2, NVIDIA GeForce RTX 3060), "
        "Gymnasium 기반의 산업용 TSN-MEC 시뮬레이터(MyNetSim)를 구축하였다. "
        "모든 DRL 알고리즘은 공정한 비교를 위해 동일한 난수 시드(seed=42), 학습 에피소드(500회, 에피소드당 40 TSN 사이클), "
        "탐색률 감쇠(ε: 1.0 → 0.05, 감쇠율 0.990, 약 298 에피소드에서 최솟값 도달 후 200+ 에피소드 안정 수렴) 조건에서 학습되었으며, "
        "학습 종료 후 30개의 독립 평가 에피소드(총 1,200 GCL 사이클, 18,000~36,000개 산업 태스크)의 평균 및 표준편차로 정량 평가하였다. "
        "표 3과 표 4는 공통 시스템·DRL 하이퍼파라미터와 5종 스마트 팩토리 시나리오 구성을 정리한 것이다."
    )

    pb.add_table(
        "표 3. 시뮬레이션 시스템 및 DRL 공통 하이퍼파라미터",
        ["구분", "파라미터", "설정값", "구분", "파라미터", "설정값"],
        [
            ["네트워크", "TSN 링크 대역폭 B", "5.0 Gbps", "전력 모델", "단말 로컬/전송 전력", "1.0 W / 1.5 W"],
            ["네트워크", "전파 지연 D_prop", "0.05 ms", "전력 모델", "EEE 슬립/유휴/폴링", "0.05 / 0.60 / 1.10 W"],
            ["TSN GCL", "사이클 주기 T_cycle", "10.0 ms (10×1 ms)", "전력 모델", "엣지 유휴/최대 전력", "150 W / 400 W"],
            ["TSN GCL", "Protected / Shared / Guard", "Slot 0~1 / 2~8 / 9", "DRL 학습", "에피소드 / 평가 수", "500 / 30 (스텝 40)"],
            ["컴퓨팅", "단말 로컬 CPU f_local", "2.0 GHz/s", "DRL 학습", "할인율 γ / 학습률 lr", "0.98 / 5×10^-4"],
            ["보상 가중", "α (에너지) / β (유휴) / γ (지터)", "180 / 25 / 12", "DRL 학습", "리플레이 버퍼 / 배치", "15,000 / 64"],
        ],
        col_widths_mm=[20, 38, 25, 20, 36, 27],
        highlight_last=False,
        highlight_keywords=(),
    )

    pb.add_table(
        "표 4. 다중 환경 적응성 및 확장성 검증을 위한 5종 스마트 팩토리 시나리오 프리셋",
        ["시나리오명", "단말 수 (M)", "엣지 용량 F_edge", "트래픽 비율 (T1 / T2 / T3)", "Type 2 마감 기한", "시나리오 검증 목적"],
        [
            ["default", "15", "50.0 GHz/s", "20% / 50% / 30%", "10.0 ~ 20.0 ms", "표준 스마트 팩토리 복합 공정 기준 환경"],
            ["heavy_vision", "20", "75.0 GHz/s", "15% / 70% / 15%", "10.0 ~ 20.0 ms", "고밀도 AI 비전 검사 라인 (비전 70% 집중)"],
            ["strict_deadline", "15", "50.0 GHz/s", "40% / 40% / 20%", "9.0 ~ 16.0 ms", "제어 비중 2배 확대 및 엄격한 비전 마감 제약"],
            ["congested_edge", "15", "38.0 GHz/s", "20% / 50% / 30%", "10.0 ~ 20.0 ms", "엣지 서버 연산 용량 24% 축소 병목 환경"],
            ["large_scale", "30", "90.0 GHz/s", "20% / 50% / 30%", "10.0 ~ 20.0 ms", "대규모 단말 확장성 및 TSN 7슬롯 고경합 검증"],
        ],
        col_widths_mm=[25, 16, 22, 30, 23, 50],
        highlight_last=False,
        highlight_keywords=(),
    )

    pb.add_h2("5.2 비교 알고리즘 (총 9종)")
    pb.add_body(
        "제안 기법의 성능을 다각도로 검증하고 DRL 학습과 CNC 조율 모듈 각각의 순수 기여도를 엄밀히 분리 평가하기 위해, "
        "시스템 베이스라인 4종, DRL 비교군 3종, 그리고 학습 없는 CNC 조율 단독 비교군(CNC-Only) 1종을 포함한 총 9종의 정책을 동일 환경에서 평가하였다."
    )
    pb.add_bullet("Local-Only", "모든 단말이 오프로딩 없이 로컬 CPU(2.0 GHz)에서만 작업을 처리하는 기준선(u_m = 0).")
    pb.add_bullet("Decoupled (Best-Effort)", "TSN GCL 슬롯 격리 및 Protected Window 없이 단일 FIFO 큐에서 경쟁 전송하며, Type 1은 50%, Type 2/3은 100% 오프로딩하는 기존 비연동 네트워크 기법.")
    pb.add_bullet("Static Slicing", "TSN 공유 슬롯(Slot 2~8)과 엣지 서버 연산 자원을 단말별로 균등 고정 분할(u_m = 0.5, EEE 미사용)하는 정적 슬라이싱 기법.")
    pb.add_bullet("Greedy-Slot (Heuristic)", "Type 1은 로컬 처리, Type 2는 75%, Type 3은 25% 오프로딩하되, 누적 부하가 최소인 TSN 공유 슬롯을 탐욕적으로 선택하는 휴리스틱 기법.")
    pb.add_bullet("DQN / DDQN / Vanilla D3QN (DRL 비교군)", "동일한 MDP 및 보상 함수를 사용하되 각각 표준 Q-네트워크(DQN), Double Q-Target(DDQN), Dueling Double DQN(Vanilla D3QN, CNC 조율 제외)을 적용한 DRL 비교군.")
    pb.add_bullet("CNC-Only (No RL, 핵심 Ablation)", "D3QN 강화학습 없이 균일 Q-값(Q=0) 위에 본 논문의 임계 시간 기반 CNC 조율기만 단독 적용한 비학습 휴리스틱 비교군.")
    pb.add_bullet("GCL-D3QN (Proposed)", "전역 문맥 결합 Dueling Double DQN의 정규화 Q-가이던스(식 23)와 임계 시간 기반 CNC 벡터화 액션 조율을 결합한 본 논문 제안 기법.")

    pb.add_h2("5.3 기본 시나리오(default) 심층 성능 분석")
    pb.add_body(
        "표 5는 기본 스마트 팩토리 시나리오(M=15, F_edge=50.0 GHz)에서 30개 평가 에피소드에 걸쳐 측정한 9종 기법의 종합 성능 지표(평균±표준편차)를 보여준다. "
        "GCL-D3QN은 누적 보상 **+841.10±32.39**로 전 비교군 중 최고치를 기록하였으며, 전체 마감 초과율 **8.01±1.71%**(Type 1 **0.00%**, Type 2 비전 **15.02%**), "
        "평균 완료 지연 **7.71±0.10 ms**, P99 꼬리 지연 **15.32±0.21 ms**, 시간축 Jitter **1.13±0.05 ms**, TSN 규격 준수율 **97.46%**, 슬롯 충돌률 **12.68%**, "
        "단말 에너지 소비 **0.0870 J**, 그리고 EEE 절전율 **84.49%**를 달성하였다. "
        "특히 정규화 Q-가이던스를 결합함으로써 학습 없는 CNC-Only(+820.24) 대비로도 누적 보상(+20.86, p < 0.001), 평균 지연(-0.49 ms, p < 0.001), "
        "P99 꼬리 지연(-2.98 ms, -16.3%), Jitter(-0.31 ms, -21.5%, p < 0.001), 그리고 단말 에너지(-4.6%, p < 0.001) 모두에서 통계적으로 유의한 추가 개선을 입증하였다."
    )

    pb.add_table(
        "표 5. 기본 시나리오(default, M=15, F_edge=50 GHz) 9종 기법 종합 성능 비교 (30회 평가 에피소드 평균±표준편차)",
        ["비교 기법", "누적 보상", "전체 미스\n(%)", "T1 미스\n(%)", "T2 미스\n(%)", "평균 지연\n(ms)", "P99 지연\n(ms)", "Jitter\n(ms)", "TSN 준수\n(%)", "슬롯 충돌\n(%)", "단말 E\n(J)"],
        [
            ["Local-Only", "-9533.5±293.6", "62.39±1.16", "45.42", "99.96", "21.97±0.35", "52.53", "5.34", "100.00*", "0.00*", "0.4196"],
            ["Decoupled (BE)", "-2827.9±123.5", "44.67±2.08", "100.00", "46.25", "14.33±0.23", "15.32", "3.72", "0.76", "98.42", "0.1702"],
            ["Static Slicing", "-1094.8±119.2", "37.26±1.43", "0.00", "69.85", "11.31±0.17", "24.76", "3.12", "85.87", "33.33", "0.2509"],
            ["Greedy-Slot", "153.1±58.0", "27.68±2.03", "45.42", "34.88", "14.37±0.22", "28.48", "3.54", "77.35", "41.67", "0.1463"],
            ["DQN", "-321.5±140.5", "32.73±2.27", "0.00", "61.38", "9.75±0.20", "20.13", "2.82", "59.77", "50.76", "0.1470"],
            ["DDQN", "-139.3±96.5", "31.38±1.89", "0.00", "58.84", "9.54±0.14", "19.98", "2.76", "68.14", "47.83", "0.1551"],
            ["Vanilla D3QN", "279.6±74.6", "24.52±1.89", "0.00", "45.97", "8.75±0.13", "17.42", "1.77", "71.61", "40.06", "0.1127"],
            ["CNC-Only (No RL)", "820.2±35.7", "7.49±1.60", "0.00", "14.05", "8.20±0.23", "18.30", "1.44", "97.60", "12.17", "0.0912"],
            ["GCL-D3QN (Proposed)", "841.1±32.4", "8.01±1.71", "0.00", "15.02", "7.71±0.10", "15.32", "1.13", "97.46", "12.68", "0.0870"],
        ],
        col_widths_mm=[28, 21, 16, 11, 11, 15, 12, 11, 13, 13, 15],
        highlight_last=True,
    )

    pb.add_body(
        "*주: Local-Only는 네트워크 오프로딩을 전혀 수행하지 않으므로(u_m=0) 형식상 TSN 준수율 100%, 충돌률 0%로 집계되나, 로컬 연산 병목으로 인해 Type 2 미스율이 99.96%에 달한다. "
        "또한 표 5의 IEEE 802.3az EEE 유휴 절전율은 GCL-D3QN 84.49%, CNC-Only 84.61%, Vanilla D3QN 64.30%, DQN 49.05%, DDQN 40.20%, Greedy-Slot 20.30%, 나머지 3종 0.00%이다(그림 7 참조).",
        space_after=6,
    )

    pb.add_h3("1) 학습 수렴성 및 마감 기한 초과율(드랍률) 분석")
    pb.add_body(
        "그림 3은 500 학습 에피소드 동안 4종 DRL 알고리즘의 누적 보상 수렴 곡선을 나타낸다. "
        "DQN과 DDQN은 70^15에 달하는 복합 행동 공간에서 탐색 불안정으로 인해 음(-)의 보상 영역에 정체된 반면, "
        "Dueling 구조를 도입한 Vanilla D3QN은 400 에피소드 이후 양(+)의 보상(+279.57)으로 전환하며 Greedy-Slot(+153.09)을 추월하였다. "
        "이에 비해 GCL-D3QN은 학습 초기 150 에피소드만에 이미 양의 보상 구간에 진입하고 300 에피소드 부근에서 +800 이상의 고수준 보상으로 빠르고 안정적으로 수렴(평가 표준편차 32.39, Vanilla D3QN 대비 56.6% 분산 감소)하여 "
        "압도적인 표본 효율성(Sample Efficiency)을 입증하였다."
    )

    pb.add_single_figure(
        os.path.join(DEFAULT_PLOTS, "01_reward_convergence.png"),
        "그림 3. 기본 시나리오(default)에서 4종 DRL 알고리즘(DQN, DDQN, Vanilla D3QN, GCL-D3QN)의 학습 보상 수렴 곡선",
        width_in=5.6,
    )

    pb.add_body(
        "그림 4는 전체 마감 기한 초과율과 트래픽 클래스별(Type 1/2/3) 초과율을 비교한 결과이다. "
        "Local-Only는 로컬 연산 한계로 Type 2 비전 작업의 99.96%, Type 1 제어 작업의 45.42%가 드랍되었다. "
        "Decoupled (Best-Effort)는 엣지 오프로딩을 통해 Type 2 드랍률을 46.25%로 낮추었으나, TSN 게이트 격리가 없어 Type 1 제어 패킷이 비전 버스트 뒤에 적체되면서 **Type 1 미스율 100.00%**라는 치명적 결과를 초래하였다. "
        "Greedy-Slot 역시 Type 1을 로컬에 고정 처리함에 따라 45.42%의 제어 미스가 발생하였다. "
        "반면 GCL-D3QN은 임계 시간(0.85 w_m) 기반 Protected Window 부분 오프로딩 전환과 정규화 Q-가이던스를 통해 **Type 1 미스율 0.00%**를 완벽히 보장하면서도, "
        "Type 2 비전 드랍률을 **15.02%**(전체 **8.01%**)까지 낮추어 Vanilla D3QN(45.97%) 대비 30.95%p, Static Slicing(69.85%) 대비 54.83%p 절감하는 데 성공하였다."
    )

    pb.add_dual_figure(
        os.path.join(DEFAULT_PLOTS, "02_overall_deadline_miss_rate.png"),
        os.path.join(DEFAULT_PLOTS, "03_traffic_class_deadline_miss_rate.png"),
        "그림 4. 기본 시나리오(default)의 (좌) 전체 마감 기한 초과율 및 (우) 트래픽 클래스별(Type 1/2/3) 마감 기한 초과율 비교",
    )

    pb.add_h3("2) 지연 시간 분해, Jitter 안정성 및 TSN GCL 슬롯 분산 분석")
    pb.add_body(
        "그림 5는 평균 완료 지연의 세부 구성 요소(로컬 연산, GCL 대기, 전송, 엣지 연산)와 GCL 대기 지연 및 시간축 Jitter를 보여준다. "
        "GCL-D3QN의 평균 완료 지연은 **7.71 ms**(로컬 6.30 ms, GCL 대기 **0.99 ms**, 전송 0.25 ms, 엣지 연산 **5.26 ms**의 병렬 실행 결과)로 전 비교군 중 최저치를 기록하였다. "
        "특히 CNC-Only(평균 지연 8.20 ms, P99 18.30 ms, Jitter 1.44 ms)와 비교할 때, GCL-D3QN은 D3QN의 다단계 가치 학습을 통해 엣지 연산 및 로컬 병렬 균형을 최적화함으로써 "
        "평균 지연 -0.49 ms, P99 꼬리 지연 -2.98 ms, 시간축 Jitter **-21.5%(1.44 → 1.13 ms)**를 추가 절감하였다. "
        "한편 세부 지표인 Type 1 제어 Jitter의 경우, GCL-D3QN(0.107 ms)이 매 사이클 무조건 u=0.5로 고정 오프로딩하는 Static Slicing(0.0003 ms)보다 미세하게 높게 측정되었으나, "
        "이는 Type 1 마감 기한(2.0 ms)의 약 5%에 불과한 극미한 수준으로서 경량 제어 작업의 로컬 처리 전환을 통해 에너지와 엣지 자원을 절약하는 합리적 트레이드오프에 기인한다(참고로 Best-Effort의 Type 1 Jitter는 7.25 ms로 마감 기한의 3.6배를 초과)."
    )

    pb.add_dual_figure(
        os.path.join(DEFAULT_PLOTS, "04_latency_and_component_breakdown.png"),
        os.path.join(DEFAULT_PLOTS, "11_tsn_gcl_wait_delay_and_jitter.png"),
        "그림 5. 기본 시나리오의 (좌) 평균 지연 시간 및 구성 요소 분해, (우) TSN GCL 대기 지연 및 시간축 Jitter 비교",
    )

    pb.add_body(
        "그림 6은 TSN GCL 준수율, 슬롯 충돌률, 그리고 7개 공유 슬롯(Slot 2~8)의 부하 분산 히트맵을 보여준다. "
        "Best-Effort는 98.42%의 극심한 슬롯 충돌과 0.76%의 TSN 준수율을 보였으며, CNC 조율이 없는 Vanilla D3QN 역시 40.06%의 충돌률과 71.61%의 준수율에 머물렀다. "
        "반면 GCL-D3QN은 슬롯 커서와 충돌 카운트를 실시간 추적하여 공유 슬롯 2~8 전반에 오프로딩 부하를 고르게 분산시킴으로써 "
        "**TSN GCL 준수율 97.46%**, **슬롯 충돌률 12.68%**(Vanilla D3QN 대비 68.3% 감소), 그리고 **유효 TSN 유휴 자원 확보율 53.84%**를 달성하였다."
    )

    pb.add_dual_figure(
        os.path.join(DEFAULT_PLOTS, "10_tsn_gcl_compliance_and_collision.png"),
        os.path.join(DEFAULT_PLOTS, "12_tsn_shared_slots_load_heatmap.png"),
        "그림 6. 기본 시나리오의 (좌) TSN GCL 준수율 및 슬롯 충돌률, (우) 7개 TSN 공유 슬롯(Slot 2~8) 부하 분산 히트맵",
    )

    pb.add_h3("3) 단말 에너지 소비, IEEE 802.3az EEE 절전율 및 MEC 공정성 분석")
    pb.add_body(
        "그림 7은 단말 총 에너지 소비의 세부 분해(로컬 연산, 전송, 대기)와 IEEE 802.3az EEE 절전율을 비교한다. "
        "GCL-D3QN의 단말 총 에너지는 사이클당 **0.0870 J**(로컬 0.0674 J, 전송 0.0057 J, 대기 **0.0140 J**)로, "
        "Local-Only(0.4196 J) 대비 **79.3%**, Static Slicing(0.2509 J) 대비 **65.3%**, Vanilla D3QN(0.1127 J) 대비 **22.8%**, 그리고 CNC-Only(0.0912 J) 대비 **4.6%** 추가 절감되었다. "
        "이는 높은 TSN GCL 규격 준수율(97.46%)과 낮은 슬롯 충돌률(12.68%) 덕분에 단말이 비활성 구간에서 안정적으로 LPI Deep Sleep(0.05 W)에 진입하여 **84.49%의 EEE 절전율**을 달성했기 때문이다. "
        "또한 Cross-Layer 우선순위 비례 MEC 분배 구조가 적용된 모든 정책(Greedy-Slot, DRL 4종, CNC-Only)은 Jain's Fairness **1.00**을 기록하여 "
        "기존 Static Slicing(0.29) 및 Best-Effort(0.67) 대비 이상적인 자원 배분 공정성을 확보하였으며, 그중 GCL-D3QN은 엣지 CPU 활용률 83.87%와 연산 에너지 효율 **116.55 Mcycles/J**로 안정적이고 균형 잡힌 MEC 활용을 보여주었다."
    )

    pb.add_dual_figure(
        os.path.join(DEFAULT_PLOTS, "08_device_energy_breakdown_and_usage.png"),
        os.path.join(DEFAULT_PLOTS, "09_eee_idle_power_saving_rate.png"),
        "그림 7. 기본 시나리오의 (좌) 단말 에너지 세부 분해(로컬/전송/대기) 및 (우) IEEE 802.3az EEE 유휴 절전율 비교",
    )

    pb.add_h2("5.4 Ablation Study 및 통계적 유의성 검정 (DRL vs. CNC 기여도 분리)")
    pb.add_body(
        "제안 기법의 각 구성 요소(Double Q-Target, Dueling 아키텍처, CNC 임계 시간 조율 모듈, 그리고 D3QN 정규화 Q-가이던스)가 성능 향상에 미치는 순수 기여도를 분리 검증하기 위해 "
        "표 6과 같이 5단계 Ablation Study 및 30개 평가 에피소드 대상 Paired t-test 통계 검정 결과를 정리하였다."
    )

    pb.add_table(
        "표 6. 기본 시나리오(default) 기준 구성 요소별 Ablation Study 및 통계적 유의성 검정 (n=30 평가 에피소드)",
        ["Ablation 모델", "D3QN\n학습", "CNC\n조율", "누적 보상", "전체 미스\n(%)", "평균 지연\n(ms)", "Jitter\n(ms)", "단말 E\n(J)", "vs. GCL-D3QN\n(Paired t-test)"],
        [
            ["DQN (Baseline)", "DQN", "×", "-321.45", "32.73%", "9.75", "2.82", "0.1470", "p < 0.001 (전 지표)"],
            ["DDQN (+Double)", "DDQN", "×", "-139.26", "31.38%", "9.54", "2.76", "0.1551", "p < 0.001 (전 지표)"],
            ["Vanilla D3QN (+Dueling)", "D3QN", "×", "+279.57", "24.52%", "8.75", "1.77", "0.1127", "p < 0.001 (전 지표)"],
            ["CNC-Only (No RL)", "×", "○", "+820.24", "7.49%", "8.20", "1.44", "0.0912", "보상·지연·Jitter·E p<0.001"],
            ["GCL-D3QN (Proposed)", "D3QN", "○", "+841.10", "8.01%", "7.71", "1.13", "0.0870", "기준 (최고 종합 성능)"],
        ],
        col_widths_mm=[34, 13, 10, 17, 15, 15, 13, 14, 35],
        highlight_last=True,
    )

    pb.add_body(
        "표 6의 Ablation 결과는 두 가지 핵심 사실을 명확히 입증한다. "
        "첫째, **Vanilla D3QN → GCL-D3QN** 비교에서 CNC 임계 시간 조율 모듈의 결합은 전체 마감 초과율을 **24.52% → 8.01%(-16.51%p)**, 슬롯 충돌률을 **40.06% → 12.68%(-27.38%p)**로 극적으로 낮추며 보상을 +561.53 향상시켰다(t = +57.48, p < 0.001). "
        "둘째, **CNC-Only (No RL) → GCL-D3QN** 비교에서 D3QN 정규화 Q-가이던스의 결합은 단일 스텝 근시안적 CNC 규칙만으로는 최적화할 수 없는 다단계 시간축 안정성과 에너지 효율을 학습함으로써 "
        "누적 보상 **+20.86 (t = +15.56, p < 0.001)**, 평균 지연 **-0.49 ms (t = -16.24, p < 0.001)**, P99 지연 **-2.98 ms**, 시간축 Jitter **-21.5% (t = -13.36, p < 0.001)**, 단말 에너지 **-4.6% (t = -19.39, p < 0.001)**의 통계적으로 유의한 추가 우위를 달성하였다."
    )

    pb.add_body(
        "나아가 심층 강화학습의 초기 가중치 및 탐색 시드에 대한 재현성을 검증하기 위해, default 시나리오에서 3개의 독립 난수 시드(seed = 42, 100, 2024)로 각각 500 에피소드씩 독립 학습을 수행한 결과를 표 7에 정리하였다. "
        "Vanilla D3QN은 학습 시드에 따라 누적 보상이 -8.45에서 +279.57까지 크게 변동(시드 간 표준편차 147.18, 미스율 표준편차 2.95%p)하며 높은 분산 불안정성을 보인 반면, "
        "GCL-D3QN은 3개 시드 모두에서 누적 보상 +841.23±0.22(시드 간 표준편차 670배 감소), 전체 미스율 7.96±0.05%(Type 1 전 시드 0.00%), 평균 지연 7.71±0.01 ms, Jitter 1.13±0.01 ms로 수렴하여 탁월한 학습 안정성과 재현성을 입증하였다."
    )

    pb.add_table(
        "표 7. 다중 학습 시드(seed = 42, 100, 2024) 독립 학습 재현성 검증 결과 (default 시나리오, 각 500 에피소드)",
        ["비교 기법", "지표", "Seed 42", "Seed 100", "Seed 2024", "3-Seed 평균 ± 시드간 표준편차"],
        [
            ["Vanilla D3QN", "누적 보상", "+279.57", "-8.45", "+187.93", "+153.02 ± 147.18"],
            ["", "전체 미스율 (%)", "24.52%", "30.39%", "26.93%", "27.28 ± 2.95%"],
            ["", "평균 지연 / Jitter (ms)", "8.75 / 1.77", "9.31 / 2.37", "8.96 / 1.89", "9.01±0.28 / 2.01±0.32"],
            ["GCL-D3QN (Proposed)", "누적 보상", "+841.10", "+841.11", "+841.48", "+841.23 ± 0.22"],
            ["", "전체 미스율 (%)", "8.01%", "7.92%", "7.96%", "7.96 ± 0.05% (T1 0.00%)"],
            ["", "평균 지연 / P99 / Jitter (ms)", "7.71 / 15.32 / 1.13", "7.72 / 15.35 / 1.14", "7.71 / 15.30 / 1.13", "7.71±0.01 / 15.32±0.03 / 1.13±0.01"],
        ],
        col_widths_mm=[31, 34, 22, 22, 22, 35],
        highlight_keywords=("GCL-D3QN", "+841.23", "7.96 ± 0.05", "7.71±0.01"),
    )

    pb.add_h2("5.5 다중 시나리오 교차 비교 및 확장성 분석")
    pb.add_body(
        "단일 환경에 과적합되지 않은 범용적 강건성(Robustness)과 확장성(Scalability)을 검증하기 위해 표 4의 5종 스마트 팩토리 시나리오 전체에 대한 교차 비교 결과를 표 8과 그림 8~10에 제시하였다."
    )

    pb.add_table(
        "표 8. 5종 스마트 팩토리 시나리오 교차 비교 종합 결과 (대표 5종 기법: Best-Effort, Static, Vanilla D3QN, CNC-Only, GCL-D3QN)",
        ["시나리오", "비교 기법", "누적 보상", "전체 미스\n(%)", "T1 / T2\n미스 (%)", "평균 지연\n(ms)", "Jitter\n(ms)", "TSN 준수\n(%)", "단말 E\n(J)", "vs. CNC-Only\n(Jitter p-val)"],
        [
            ["heavy_vision\n(M=20, 75G)", "Decoupled (BE)", "-4337.6", "71.17", "100 / 80.2", "17.97", "5.73", "0.01", "0.2269", "-"],
            ["", "Static Slicing", "-1956.2", "48.27", "0 / 69.0", "13.65", "3.65", "84.08", "0.4009", "-"],
            ["", "Vanilla D3QN", "-399.4", "35.45", "0 / 50.7", "11.17", "2.63", "63.11", "0.2341", "-"],
            ["", "CNC-Only (No RL)", "+346.1", "16.62", "0 / 23.7", "10.13", "2.13", "84.70", "0.1725", "-"],
            ["", "GCL-D3QN", "+344.2", "17.03", "0 / 24.3", "10.09", "2.10", "84.55", "0.1683", "p < 0.001"],
            ["strict_deadline\n(T1 40%, 9-16ms)", "Decoupled (BE)", "-4106.4", "52.06", "100 / 30.2*", "11.03", "3.49", "3.76", "0.1723", "-"],
            ["", "Static Slicing", "-1375.8", "33.90", "0 / 84.8", "8.73", "2.37", "87.66", "0.2110", "-"],
            ["", "Vanilla D3QN", "-1654.8", "38.49", "0 / 96.2", "8.78", "2.85", "80.78", "0.0842", "-"],
            ["", "CNC-Only (No RL)", "+431.3", "11.57", "0 / 28.9", "8.44", "1.82", "98.15", "0.0684", "-"],
            ["", "GCL-D3QN", "+547.4", "11.55", "0 / 28.9", "5.67", "0.73", "97.69", "0.0716", "p < 0.001"],
            ["congested_edge\n(M=15, 38G)", "Decoupled (BE)", "-4961.1", "63.65", "100 / 81.8", "18.24", "5.00", "0.54", "0.1702", "-"],
            ["", "Static Slicing", "-1427.7", "39.78", "0 / 74.6", "11.90", "3.46", "85.87", "0.2515", "-"],
            ["", "Vanilla D3QN", "-898.2", "41.68", "0 / 78.2", "10.84", "2.90", "69.55", "0.1610", "-"],
            ["", "CNC-Only (No RL)", "+404.7", "20.89", "0 / 39.2", "10.54", "2.28", "95.80", "0.1169", "-"],
            ["", "GCL-D3QN", "+471.7", "21.36", "0 / 40.0", "8.78", "1.31", "95.21", "0.1151", "p < 0.001"],
            ["large_scale\n(M=30, 90G)", "Decoupled (BE)", "-4018.0", "58.97", "100 / 77.9", "17.60", "6.16", "0.00", "0.3403", "-"],
            ["", "Static Slicing", "-978.9", "36.10", "0 / 72.2", "11.20", "3.57", "75.21", "0.4978", "-"],
            ["", "Vanilla D3QN", "-108.8", "31.97", "0 / 63.9", "9.41", "2.70", "59.05", "0.2753", "-"],
            ["", "CNC-Only (No RL)", "+848.3", "10.38", "0 / 20.8", "7.85", "1.55", "83.12", "0.2051", "-"],
            ["", "GCL-D3QN", "+847.4", "10.78", "0 / 21.6", "7.81", "1.52", "82.96", "0.1994", "p < 0.001"],
        ],
        col_widths_mm=[25, 25, 15, 13, 19, 13, 11, 13, 13, 19],
        highlight_last=False,
    )

    pb.add_body(
        "표 8과 그림 8~10에서 도출되는 다중 시나리오 교차 비교의 핵심 학술적 통찰은 다음과 같다."
    )
    pb.add_bullet(
        "고부하 AI 비전 검사 라인 (heavy_vision, M=20, 비전 70%)",
        "14대의 AI 비전 카메라가 동시에 대용량 추론을 요구하는 고밀도 환경에서 기존 비조율 기법들은 모두 음(-)의 보상과 35~76%의 높은 전체 미스율을 보인 반면, "
        "GCL-D3QN은 전체 미스율 **17.03%**(비전 미스율 **24.33%**, Vanilla D3QN 50.65% 대비 26.32%p 절감)와 양의 보상(+344.22)을 달성하였으며, CNC-Only 대비로도 지연·Jitter·단말 에너지를 유의하게 단축하였다(p < 0.001)."
    )
    pb.add_bullet(
        "엄격한 마감 공정 (strict_deadline, Type 1 비중 40%, Type 2 마감 9~16 ms)에서의 압도적 시너지",
        "이 시나리오는 임계 시간 조율과 D3QN 정규화 Q-가이던스의 시너지를 가장 극명하게 보여준다. Type 1 제어 단말이 40%(6대)로 증가하자 비조율 DRL 3종(DQN/DDQN/Vanilla D3QN)은 "
        "Type 1을 과도하게 오프로딩하여 Type 2 비전 단말이 심각한 자원 기아(Starvation, Type 2 미스율 91.85~96.22%)를 겪었다. "
        "반면 GCL-D3QN은 **Type 1 미스율 0.00%**와 **Type 2 미스율 28.88%**(전체 **11.55%**)를 보장하는 동시에, "
        "CNC-Only 대비 누적 보상 **+116.11 (+26.9%)**, 평균 지연 **-2.77 ms (-32.8%, 8.44 → 5.67 ms)**, 시간축 Jitter **-1.08 ms (-59.9%, 1.82 → 0.73 ms)**라는 극적인 추가 향상을 달성하였다(p < 0.001)."
    )
    pb.add_bullet(
        "엣지 자원 병목 (congested_edge, F_edge=38 GHz) 및 대규모 확장성 (large_scale, M=30)",
        "엣지 연산 용량이 24% 축소된 병목 환경에서도 GCL-D3QN은 전체 미스율 **21.36%**(Vanilla D3QN 41.68% 대비 20.32%p 절감)를 유지하면서, "
        "CNC-Only 대비 보상 **+67.04 (+16.6%)**, 지연 **-1.77 ms (-16.7%)**, Jitter **-0.97 ms (-42.5%)**를 개선하였다(p < 0.001). "
        "또한 24대의 비제어 단말이 7개 TSN 공유 슬롯을 두고 경합하는 large_scale(M=30) 환경에서도 전체 미스율 **10.78%**(비전 21.56%, Type 1 0.00%), "
        "누적 보상 **+847.35**, 최저 지연(7.81 ms)·최저 Jitter(1.52 ms)·최저 단말 에너지(0.1994 J)를 기록하며 대규모 스마트 팩토리로의 뛰어난 확장성을 검증하였다. "
        "주목할 점은 heavy_vision과 large_scale처럼 7개 공유 슬롯에 극심한 다중 단말 경합이 발생하는 환경에서는 CNC 안전 쉴드가 마감 하한을 지배적으로 방어하면서 CNC-Only와 누적 보상이 0.1~0.5% 내 동등 수준을 보이지만, "
        "GCL-D3QN은 미스율 0.4%p 내외의 미세한 트레이드오프 안에서 평균 지연·Jitter·단말 에너지를 통계적으로 유의하게(p < 0.001) 추가 최적화하는 유리한 파레토 동작을 일관되게 달성하였다."
    )

    pb.add_dual_figure(
        os.path.join(CROSS_PLOTS, "01_overall_deadline_miss_rate.png"),
        os.path.join(CROSS_PLOTS, "02_vision_offloading_miss_rate.png"),
        "그림 8. 5종 스마트 팩토리 시나리오별 (좌) 전체 마감 기한 초과율 및 (우) AI 비전(Type 2) 마감 기한 초과율 교차 비교",
    )

    pb.add_dual_figure(
        os.path.join(CROSS_PLOTS, "03_latency_and_jitter_stability.png"),
        os.path.join(CROSS_PLOTS, "04_tsn_slot_collision_adaptability.png"),
        "그림 9. 5종 시나리오별 (좌) 평균 지연·Jitter 안정성 및 (우) TSN 공유 슬롯 충돌률 적응성 교차 비교",
    )

    pb.add_dual_figure(
        os.path.join(CROSS_PLOTS, "05_device_energy_and_eee_saving.png"),
        os.path.join(CROSS_PLOTS, "07_cumulative_reward_comparison.png"),
        "그림 10. 5종 시나리오별 (좌) 단말 에너지 소비·EEE 절전율 및 (우) 누적 보상 교차 비교",
    )

    pb.add_h2("5.6 임계 시간(θ_ctrl) 및 정규화 Q-가이던스 가중치(λ_Q) 민감도 분석")
    pb.add_body(
        "제안 기법의 핵심 설계 변수인 경성 실시간 제어 임계 시간 비율 θ_ctrl (로컬 지연이 θ_ctrl · w_m 초과 시 Protected Window 오프로딩 전환)의 물리적 타당성을 검증하기 위해, "
        "default 및 strict_deadline 시나리오에서 θ_ctrl ∈ {0.65, 0.75, 0.85, 0.95, 1.05, 1.15}에 따른 트래픽 클래스별 마감 초과율 변화를 분석하였다(표 9 및 그림 11)."
    )

    pb.add_table(
        "표 9. Type 1 임계 시간 비율(θ_ctrl) 변화에 따른 마감 기한 초과율 민감도 분석 결과",
        ["임계 시간 비율\nθ_ctrl", "default\n전체 미스 (%)", "default\nT1 / T2 미스 (%)", "strict_deadline\n전체 미스 (%)", "strict_deadline\nT1 / T2 미스 (%)", "안전성 및 자원 배분 특성"],
        [
            ["0.65", "9.64%", "0.00 / 18.07%", "17.16%", "0.00 / 42.89%", "과도한 보수적 오프로딩 → Type 2 엣지 자원 잠식"],
            ["0.75", "8.62%", "0.00 / 16.17%", "14.39%", "0.00 / 35.99%", "Type 1 무손실 유지, Type 2 드랍 점진 완화"],
            ["0.85 (제안값)", "7.49%", "0.00 / 14.05%", "11.57%", "0.00 / 28.93%", "최적 안전-효율 균형점 (15% 안전 마진 확보)"],
            ["0.95", "6.56%", "0.00 / 12.29%", "9.30%", "0.00 / 23.25%", "시뮬레이션 최저점 (안전 마진 5%로 외란 취약)"],
            ["1.05", "7.17%", "6.22 / 11.11%", "10.51%", "5.62 / 20.64%", "임계 경계 붕괴: Type 1 제어 드랍 급증"],
            ["1.15", "8.78%", "14.56 / 11.01%", "13.26%", "13.18 / 19.96%", "경성 실시간 제어 안정성 심각 훼손"],
        ],
        col_widths_mm=[24, 21, 27, 23, 27, 44],
        highlight_keywords=("0.85",),
    )

    pb.add_single_figure(
        os.path.join(SCRATCH, "fig_threshold_sensitivity.png"),
        "그림 11. (좌) default 및 (우) strict_deadline 시나리오에서 Type 1 임계 시간 비율(θ_ctrl) 변화에 따른 클래스별 마감 초과율 민감도",
        width_in=6.15,
    )

    pb.add_body(
        "그림 11에서 확인할 수 있듯이 θ_ctrl = 0.65에서는 Type 1 제어 태스크가 불필요하게 엣지 서버로 과다 오프로딩되어 strict_deadline 기준 Type 2 비전 드랍률이 42.89%까지 악화된다. "
        "반면 θ_ctrl > 1.00(1.05~1.15)으로 완화하면 즉시 안전 경계가 붕괴되어 Type 1 제어 미스율이 0.00%에서 13.18~14.56%로 급증하고 전체 미스율도 반등한다. "
        "따라서 본 논문에서 채택한 **θ_ctrl = 0.85**는 실제 산업 현장의 클럭 드리프트나 버스트 외란에 대비한 **15%의 안전 마진**을 유지하면서도 AI 비전 자원을 효과적으로 보존하는 최적의 파레토(Pareto) 동작점임을 확인할 수 있다."
    )

    pb.add_body(
        "아울러 식 (23)의 정규화 Q-가이던스 가중치 λ_Q ∈ {0.0, 0.5, 1.5, 3.0}에 따른 성능 변화를 default 시나리오에서 추가 분석하였다(표 10). "
        "λ_Q = 0.0(CNC-Only) 및 0.5에서는 Q-가이던스 영향력이 약해 P99 꼬리 지연(18.09~18.30 ms)과 Jitter(1.42~1.44 ms)가 높게 유지되는 반면, "
        "λ_Q = 3.0으로 과도하게 키우면 Q-값이 물리적 마감 경계를 일부 침범하면서 미스율이 8.26%로 증가하고 누적 보상이 +838.16으로 소폭 하락한다. "
        "반면 본 논문이 채택한 **λ_Q = 1.5**는 누적 보상의 명확한 정점(+841.10)을 달성함과 동시에 P99 꼬리 지연을 -2.98 ms(-16.3%), Jitter를 -21.5% 절감하는 최적 균형점임을 확인하였다."
    )

    pb.add_table(
        "표 10. 정규화 Q-가이던스 가중치(λ_Q) 변화에 따른 성능 민감도 분석 결과 (default, seed=42)",
        ["가중치 λ_Q", "누적 보상", "전체 미스 (%)", "T1 / T2 미스 (%)", "평균 지연 (ms)", "P99 지연 (ms)", "Jitter (ms)", "단말 E (J)"],
        [
            ["0.0 (CNC-Only)", "+820.24", "7.49%", "0.00 / 14.05%", "8.20", "18.30", "1.44", "0.0912"],
            ["0.5", "+823.28", "7.69%", "0.00 / 14.42%", "8.15", "18.09", "1.42", "0.0895"],
            ["1.5 (채택값)", "+841.10", "8.01%", "0.00 / 15.02%", "7.71", "15.32", "1.13", "0.0870"],
            ["3.0", "+838.16", "8.26%", "0.00 / 15.48%", "7.71", "15.30", "1.13", "0.0851"],
        ],
        col_widths_mm=[26, 20, 20, 26, 20, 20, 17, 17],
        highlight_keywords=("1.5",),
    )

    # =========================================================================
    # SECTION 6: CONCLUSION AND FUTURE WORK
    # =========================================================================
    pb.add_h1("6. 결론 및 향후 연구 (Conclusion and Future Work)")

    pb.add_body(
        "본 논문에서는 AI 비전 기반 품질 검사, 경성 실시간 모션 제어, 그리고 설비 센싱 트래픽이 혼재하는 스마트 팩토리 환경에서 "
        "마감 기한 준수(드랍 최소화), 초저지연·저지터, 그리고 에너지 효율을 동시에 달성하기 위한 TSN GCL 인지형 심층 강화학습 기반 작업 오프로딩 기법(**GCL-D3QN**)을 제안하였다. "
        "IEEE 802.1Qbv TAS/GCL 기반의 10 ms 시간 분할 네트워크 모델, 부분 오프로딩 병렬 실행 모델, DVFS 및 IEEE 802.3az EEE 저전력 모델을 통합 MDP로 정식화하였으며, "
        "전역 문맥 결합 Dueling Double DQN의 장기 가치 추정과 CNC 내부의 임계 시간(Critical Time Threshold) 기반 벡터화 액션 조율기를 결합함으로써 "
        "고차원 복합 행동 공간(70^M)에서도 슬롯 충돌과 마감 초과 드랍을 효과적으로 차단하였다."
    )
    pb.add_body(
        "5종의 스마트 팩토리 시나리오에서 8종의 비교 알고리즘(Local-Only, Best-Effort, Static Slicing, Greedy-Slot, DQN, DDQN, Vanilla D3QN, CNC-Only)과 광범위한 비교 실험 및 통계적 유의성 검정(Paired t-test)을 수행한 결과, "
        "GCL-D3QN은 전 시나리오에서 경성 실시간 제어(Type 1) 드랍률 **0.00%**를 완벽히 보장하고, "
        "기본 시나리오 기준 누적 보상 **+841.10**, 전체 마감 초과율 **8.01%**(AI 비전 15.02%), 평균 지연 **7.71 ms**, P99 지연 **15.32 ms**, Jitter **1.13 ms**, TSN 규격 준수율 **97.46%**, EEE 절전율 **84.49%**를 달성하였다. "
        "특히 학습 없는 CNC-Only 대비로도 전 시나리오에서 지연과 Jitter를 통계적으로 유의하게 추가 단축(p < 0.001, 엄격 마감 공정에서 Jitter 59.9%·지연 32.8% 절감)하였으며, "
        "임계 시간 민감도 분석을 통해 θ_ctrl = 0.85가 안전 마진과 AI 비전 자원 효율의 최적 파레토 균형점임을 실증하였다."
    )
    pb.add_body(
        "한편, 본 연구는 단일 홉(Single-Hop) 산업용 TSN 스위치 토폴로지, 고정 10 ms GCL 사이클 주기, 균일 분포 기반 합성 AI 비전 페이로드 및 고정 연산 밀도(0.18 Mcycles/KB), "
        "그리고 MEC 서버의 우선순위 가중 분배 시 컨텍스트 스위칭 오버헤드를 무시한 시뮬레이션 모델이라는 한계를 지닌다. "
        "향후 연구에서는 (1) 다중 홉(Multi-Hop) TSN 스위치 네트워크 및 이동형 로봇(AMR)을 지원하는 무선 TSN(Wireless TSN)[31] 환경으로의 종단 간 경로 설정 및 게이트 위상 동기화 공동 최적화, "
        "(2) 공장 부하 패턴 변화에 따라 GCL 사이클 주기(T_cycle)와 Protected Window 길이를 동적으로 재구성하는 계층적 강화학습(Hierarchical RL) 확장, "
        "그리고 (3) 실제 IEEE 802.1Qbv 지원 산업용 TSN 스위치와 NVIDIA Jetson 기반 임베디드 AI 비전 테스트베드에서의 하드웨어 실증 평가로 연구를 확장할 계획이다."
    )

    # =========================================================================
    # REFERENCES
    # =========================================================================
    pb.add_h1("참고문헌 (References)")
    refs = [
        "[1] H. Xu, W. Yu, D. Griffith, and N. Golmie, \"A survey on industrial Internet of Things: A cyber-physical systems perspective,\" IEEE Access, vol. 6, pp. 78238–78259, 2018.",
        "[2] E. Sisinni, A. Saifullah, S. Han, U. Jennehag, and M. Gidlund, \"Industrial Internet of Things: Challenges, opportunities, and directions,\" IEEE Trans. Ind. Informat., vol. 14, no. 11, pp. 4724–4734, Nov. 2018.",
        "[3] J. Wang, Y. Ma, L. Zhang, R. X. Gao, and D. Wu, \"Deep learning for smart manufacturing: Methods and applications,\" J. Manuf. Syst., vol. 48, pp. 144–156, Jul. 2018.",
        "[4] Y. Mao, C. You, J. Zhang, K. Huang, and K. B. Letaief, \"A survey on mobile edge computing: The communication perspective,\" IEEE Commun. Surveys Tuts., vol. 19, no. 4, pp. 2322–2358, 4th Quart. 2017.",
        "[5] Q. Pham et al., \"A survey of multi-access edge computing in 5G and beyond: Fundamentals, technology integration, and state-of-the-art,\" IEEE Access, vol. 8, pp. 116974–117017, 2020.",
        "[6] IEEE Standard for Local and Metropolitan Area Networks—Bridges and Bridged Networks—Amendment 25: Enhancements for Scheduled Traffic, IEEE Std 802.1Qbv-2015, Mar. 2016.",
        "[7] A. Nasrallah et al., \"Ultra-low latency (ULL) networks: The IEEE TSN and IETF DetNet standards and related 5G ULL research,\" IEEE Commun. Surveys Tuts., vol. 21, no. 1, pp. 88–145, 1st Quart. 2019.",
        "[8] L. Lo Bello and W. Steiner, \"A perspective on IEEE Time-Sensitive Networking for industrial communication and automation systems,\" Proc. IEEE, vol. 107, no. 6, pp. 1094–1120, Jun. 2019.",
        "[9] S. S. Craciunas, R. S. Oliver, M. Chmelík, and W. Steiner, \"Scheduling real-time communication in IEEE 802.1Qbv Time Sensitive Networks,\" in Proc. 24th Int. Conf. Real-Time Netw. Syst. (RTNS), Oct. 2016, pp. 183–192.",
        "[10] R. S. Oliver, S. S. Craciunas, and W. Steiner, \"IEEE 802.1Qbv gate control list synthesis using array theory encoding,\" in Proc. IEEE Real-Time Embedded Technol. Appl. Symp. (RTAS), Apr. 2018, pp. 13–24.",
        "[11] T. Stüber, L. Osswald, S. Lindner, and M. Menth, \"A survey of scheduling algorithms for IEEE 802.1Qbv Time-Sensitive Networking,\" IEEE Commun. Surveys Tuts., vol. 25, no. 4, pp. 2708–2744, 4th Quart. 2023.",
        "[12] M. Pahlevan, N. Tabassam, and R. Obermaisser, \"Heuristic list scheduler for time triggered traffic in time sensitive networks,\" ACM SIGBED Rev., vol. 16, no. 1, pp. 15–20, Feb. 2019.",
        "[13] P. Mach and Z. Becvar, \"Mobile edge computing: A survey on architecture and computation offloading,\" IEEE Commun. Surveys Tuts., vol. 19, no. 3, pp. 1628–1656, 3rd Quart. 2017.",
        "[14] X. Chen, L. Jiao, W. Li, and X. Fu, \"Efficient multi-user computation offloading for mobile-edge cloud computing,\" IEEE/ACM Trans. Netw., vol. 24, no. 5, pp. 2795–2808, Oct. 2016.",
        "[15] Y. Wang, M. Sheng, X. Wang, L. Wang, and J. Li, \"Mobile-edge computing: Partial computation offloading using dynamic voltage scaling,\" IEEE Trans. Commun., vol. 64, no. 10, pp. 4268–4282, Oct. 2016.",
        "[16] C. You, K. Huang, H. Chae, and B.-H. Kim, \"Energy-efficient resource allocation for mobile-edge computation offloading,\" IEEE Trans. Wireless Commun., vol. 16, no. 3, pp. 1397–1411, Mar. 2017.",
        "[17] H. Liao et al., \"Learning-based context-aware resource allocation for edge-computing-empowered industrial IoT,\" IEEE Internet Things J., vol. 7, no. 5, pp. 4260–4277, May 2020.",
        "[18] J. Chen, S. Chen, Q. Wang, B. Cao, G. Feng, and J. Hu, \"iRAF: A deep reinforcement learning approach for collaborative mobile edge computing IoT networks,\" IEEE Internet Things J., vol. 6, no. 4, pp. 7011–7024, Aug. 2019.",
        "[19] V. Mnih et al., \"Human-level control through deep reinforcement learning,\" Nature, vol. 518, no. 7540, pp. 529–533, Feb. 2015.",
        "[20] H. van Hasselt, A. Guez, and D. Silver, \"Deep reinforcement learning with double Q-learning,\" in Proc. AAAI Conf. Artif. Intell., Feb. 2016, pp. 2094–2100.",
        "[21] Z. Wang, T. Schaul, M. Hessel, H. van Hasselt, M. Lanctot, and N. de Freitas, \"Dueling network architectures for deep reinforcement learning,\" in Proc. Int. Conf. Mach. Learn. (ICML), Jun. 2016, pp. 1995–2003.",
        "[22] X. Chen, H. Zhang, C. Wu, S. Mao, Y. Ji, and M. Bennis, \"Optimized computation offloading performance in virtual edge computing systems via deep reinforcement learning,\" IEEE Internet Things J., vol. 6, no. 3, pp. 4005–4018, Jun. 2019.",
        "[23] IEEE Standard for Information Technology—Local and Metropolitan Area Networks—Amendment 5: Media Access Control Parameters, Physical Layers, and Management Parameters for Energy-Efficient Ethernet, IEEE Std 802.3az-2010, Oct. 2010.",
        "[24] K. Christensen et al., \"IEEE 802.3az: The road to energy efficient Ethernet,\" IEEE Commun. Mag., vol. 48, no. 11, pp. 50–56, Nov. 2010.",
        "[25] X. Yang et al., \"Deep reinforcement learning for joint TSN scheduling and edge computing offloading in industrial IoT,\" IEEE Trans. Ind. Informat., vol. 20, no. 3, pp. 3412–3423, Mar. 2024.",
        "[26] C. Xu, P. Zhang, H. Yu, and Y. Li, \"D3QN-based multi-priority computation offloading for time-sensitive and interference-limited industrial wireless networks,\" IEEE Trans. Veh. Technol., vol. 73, no. 9, pp. 13682–13695, Sep. 2024, doi: 10.1109/TVT.2024.3387567.",
        "[27] T. Iv, S. Ros, S. Sam, and S. Kim, \"Adaptive computation offloading decision optimization in MEC-assisted FL,\" J. Netw. Syst. Manage., vol. 34, Art. no. 103, Apr. 2026, doi: 10.1007/s10922-026-10086-x.",
        "[28] S. Riel, S. Ros, T. Iv, I. Song, S. Kang, and S. Kim, \"A multi-timescale control framework for energy and SLA-aware O-RAN network slicing,\" Electronics, vol. 15, no. 18, Art. no. 4083, Sep. 2026, doi: 10.3390/electronics15184083.",
        "[29] I. Song, S. Kang, S. Ros, and S. Kim, \"Hierarchical model selection and control for latency-energy optimization in MEC-assisted vehicular networks,\" Sensors, vol. 26, no. 15, Art. no. 4969, Aug. 2026, doi: 10.3390/s26154969.",
        "[30] S. Sam, T. Iv, R. Mom, S. Kang, I. Song, S. Ros, S. Riel, and S. Kim, \"DRL-based adaptive time threshold client selection FL,\" Symmetry, vol. 17, no. 10, Art. no. 1700, Oct. 2025, doi: 10.3390/sym17101700.",
        "[31] K. Zanbouri, M. Noor-A-Rahim, J. John, C. J. Sreenan, H. V. Poor, and D. Pesch, \"A comprehensive survey of wireless Time-Sensitive Networking (TSN): Architecture, technologies, applications, and open issues,\" IEEE Commun. Surveys Tuts., vol. 27, no. 4, pp. 2129–2165, Aug. 2025, doi: 10.1109/COMST.2024.3486618.",
        "[32] G. K. Walia, M. Kumar, and S. S. Gill, \"AI-empowered fog/edge resource management for IoT applications: A comprehensive review, research challenges, and future perspectives,\" IEEE Commun. Surveys Tuts., vol. 26, no. 1, pp. 619–669, 1st Quart. 2024.",
        "[33] B. Mali, A. Hazra, N. Mazumdar, and M. Gurusamy, \"Edge computing for latency-critical task offloading in Industry 5.0,\" IEEE Sensors Lett., vol. 8, no. 4, Art. no. 5000304, Apr. 2024, doi: 10.1109/LSENS.2024.3379832.",
        "[34] Y. Li, A. Huang, Y. Xiao, X. Ge, G. Shi, and W. Saad, \"Distributed network slicing for time-sensitive edge learning in edge computing-supported IoT networks,\" IEEE Internet Things J., vol. 12, no. 24, pp. 53593–53608, Dec. 2025, doi: 10.1109/JIOT.2025.3621568.",
        "[35] J. Liu et al., \"Edge-cloud collaborative computing on distributed intelligence and model optimization: A survey,\" IEEE Commun. Surveys Tuts., vol. 28, pp. 5049–5095, Mar. 2026, doi: 10.1109/COMST.2026.3669216.",
    ]
    for ref in refs:
        p = pb.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Mm(7)
        p.paragraph_format.first_line_indent = Mm(-7)
        p.paragraph_format.line_spacing = 1.22
        p.paragraph_format.space_after = Pt(2.5)
        r = p.add_run(ref)
        set_run_font(r, size_pt=8.7, color=BODY_COLOR)

    pb.save(OUTPUT_DOCX)
    print(f"Successfully generated: {OUTPUT_DOCX}")


if __name__ == "__main__":
    build_paper()
