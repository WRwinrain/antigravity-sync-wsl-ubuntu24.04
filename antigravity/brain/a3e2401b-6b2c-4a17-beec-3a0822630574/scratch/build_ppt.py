import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# Colors (clean, neutral palette easy to re-theme in PowerPoint)
COLOR_BG = RGBColor(255, 255, 255)
COLOR_PRIMARY = RGBColor(27, 54, 93)      # Deep Navy
COLOR_ACCENT = RGBColor(37, 99, 235)      # Clean Blue
COLOR_TEXT = RGBColor(31, 41, 55)         # Dark Charcoal
COLOR_MUTED = RGBColor(107, 114, 128)     # Muted Gray
COLOR_LIGHT_BG = RGBColor(243, 246, 250)  # Soft Light Box
COLOR_BORDER = RGBColor(209, 213, 219)    # Subtle Border
COLOR_HIGHLIGHT_BG = RGBColor(235, 243, 255)
COLOR_RED = RGBColor(185, 28, 28)
COLOR_GREEN = RGBColor(21, 128, 61)
COLOR_AMBER = RGBColor(180, 83, 9)

FONT_NAME = "Malgun Gothic"


def set_font(run, size=14, bold=False, color=COLOR_TEXT, name=FONT_NAME):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_header(slide, title_text, subtitle_tag=None, slide_num=None, total_slides=8):
    # Subtle top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.12), Inches(12.13), Inches(0.03))
    bar.fill.solid()
    bar.fill.fore_color.rgb = COLOR_PRIMARY
    bar.line.fill.background()

    # Title
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.32), Inches(10.5), Inches(0.75))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title_text
    set_font(r, size=24, bold=True, color=COLOR_PRIMARY)

    # Optional section tag on right
    if subtitle_tag:
        tag_tb = slide.shapes.add_textbox(Inches(10.6), Inches(0.45), Inches(2.13), Inches(0.4))
        ttf = tag_tb.text_frame
        ttf.margin_left = ttf.margin_right = ttf.margin_top = ttf.margin_bottom = 0
        tp = ttf.paragraphs[0]
        tp.alignment = PP_ALIGN.RIGHT
        tr = tp.add_run()
        tr.text = subtitle_tag
        set_font(tr, size=11, bold=True, color=COLOR_ACCENT)

    # Footer
    if slide_num is not None:
        ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.12), Inches(12.13), Inches(0.28))
        ftf = ft.text_frame
        ftf.margin_left = ftf.margin_right = ftf.margin_top = ftf.margin_bottom = 0
        fp = ftf.paragraphs[0]
        fp.alignment = PP_ALIGN.RIGHT
        fr = fp.add_run()
        fr.text = f"GCL-D3QN Paper Summary  |  {slide_num} / {total_slides}"
        set_font(fr, size=9.5, bold=False, color=COLOR_MUTED)


def add_card(slide, left, top, width, height, title=None, bullets=None, bg_color=COLOR_LIGHT_BG, border_color=COLOR_BORDER, title_color=COLOR_PRIMARY, body_size=12.5):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.adjustments[0] = 0.04
    box.fill.solid()
    box.fill.fore_color.rgb = bg_color
    box.line.color.rgb = border_color
    box.line.width = Pt(1.0)

    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.18)
    tf.margin_right = Inches(0.18)
    tf.margin_top = Inches(0.14)
    tf.margin_bottom = Inches(0.12)
    tf.vertical_anchor = MSO_ANCHOR.TOP

    first = True
    if title:
        p = tf.paragraphs[0]
        first = False
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = title
        set_font(r, size=14, bold=True, color=title_color)

    if bullets:
        for item in bullets:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.space_after = Pt(4)
            p.line_spacing = 1.15
            if isinstance(item, tuple):
                # (bold_prefix, rest_text)
                r1 = p.add_run()
                r1.text = "• " + item[0]
                set_font(r1, size=body_size, bold=True, color=COLOR_TEXT)
                r2 = p.add_run()
                r2.text = item[1]
                set_font(r2, size=body_size, bold=False, color=COLOR_TEXT)
            else:
                r = p.add_run()
                r.text = "• " + item
                set_font(r, size=body_size, bold=False, color=COLOR_TEXT)
    return box


def style_cell(cell, text, size=11, bold=False, color=COLOR_TEXT, bg_color=None, align=PP_ALIGN.CENTER):
    if bg_color is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg_color
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.08)
    cell.margin_right = Inches(0.08)
    cell.margin_top = Inches(0.04)
    cell.margin_bottom = Inches(0.04)
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    set_font(r, size=size, bold=bold, color=color)


def add_picture_fit(slide, img_path, left, top, max_w, max_h):
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    aspect = iw / ih
    if max_w / max_h > aspect:
        h = max_h
        w = h * aspect
    else:
        w = max_w
        h = w / aspect
    # Center inside the box
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    slide.shapes.add_picture(img_path, Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def build_presentation(output_path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: Title Slide
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)

    # Left vertical accent stripe (minimal, clean)
    stripe = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(1.55), Inches(0.12), Inches(4.3))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = COLOR_PRIMARY
    stripe.line.fill.background()

    # Tag
    tb = s1.shapes.add_textbox(Inches(1.1), Inches(1.55), Inches(11.3), Inches(0.45))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "PAPER INTRODUCTION  |  SMART FACTORY · TSN · MEC · DRL"
    set_font(r, size=12, bold=True, color=COLOR_ACCENT)

    # Korean Main Title
    tb = s1.shapes.add_textbox(Inches(1.1), Inches(2.15), Inches(11.3), Inches(1.75))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.line_spacing = 1.2
    r = p.add_run()
    r.text = "스마트 팩토리 환경에서 마감 기한 보장과 드랍 최소화를 위한\nTSN GCL 인지형 심층 강화학습 기반 AI 비전 작업 오프로딩 기법"
    set_font(r, size=29, bold=True, color=COLOR_PRIMARY)

    # Subtitle (English + acronym)
    tb = s1.shapes.add_textbox(Inches(1.1), Inches(4.0), Inches(11.3), Inches(0.95))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.line_spacing = 1.25
    r = p.add_run()
    r.text = "TSN GCL-Aware Deep Reinforcement Learning for Deadline-Guaranteed and\nDrop-Minimized AI Vision Task Offloading in Smart Factories (GCL-D3QN)"
    set_font(r, size=15.5, bold=False, color=COLOR_MUTED)

    # Author / Affiliation placeholder
    tb = s1.shapes.add_textbox(Inches(1.1), Inches(5.35), Inches(11.3), Inches(0.65))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "발표자: [이름 입력]   |   소속: [연구실 / 기관명 입력]   |   2026"
    set_font(r, size=13.5, bold=False, color=COLOR_TEXT)

    # =========================================================================
    # SLIDE 2: Problem Statement
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    add_header(s2, "1. 연구 배경 및 해결하고자 하는 문제", "PROBLEM STATEMENT", 2)

    # Top label
    tb = s2.shapes.add_textbox(Inches(0.6), Inches(1.25), Inches(12.13), Inches(0.35))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = "스마트 팩토리 단일 네트워크 위에서 3종 이종 시간민감형 트래픽이 동시 공존"
    set_font(r, size=14.5, bold=True, color=COLOR_TEXT)

    # Table of 3 Traffic Classes
    rows, cols = 4, 6
    tbl_shape = s2.shapes.add_table(rows, cols, Inches(0.6), Inches(1.68), Inches(12.13), Inches(2.05))
    tbl = tbl_shape.table
    col_widths = [2.1, 2.5, 1.3, 1.8, 1.6, 2.83]
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = Inches(w)

    headers = ["트래픽 클래스", "산업 응용 (TSN PCP 큐)", "기본 비중", "페이로드 (KB)", "마감 기한", "실시간 요구 특성"]
    for c, h in enumerate(headers):
        style_cell(tbl.cell(0, c), h, size=11.5, bold=True, color=RGBColor(255, 255, 255), bg_color=COLOR_PRIMARY)

    t_data = [
        ["Type 1 (Hard RT)", "정밀 로봇·모션 제어 (PCP 7)", "20%", "16 ~ 44", "2.0 ms (고정)", "단 1회 초과도 안전·공정 중단 직결"],
        ["Type 2 (Bounded)", "AI 비전 결함 검사 (PCP 3~5)", "50%", "200 ~ 600", "10 ~ 20 ms", "대용량·고연산 (로컬 평균 36 ms 소요)"],
        ["Type 3 (Soft RT)", "설비 센서 모니터링 (PCP 0~1)", "30%", "50 ~ 200", "50 ~ 100 ms", "상대적 여유, 혼잡 시 우선순위 양보"],
    ]
    for r_idx, row in enumerate(t_data, start=1):
        bg = RGBColor(255, 255, 255) if r_idx % 2 == 1 else COLOR_LIGHT_BG
        for c_idx, val in enumerate(row):
            is_bold = (c_idx == 0) or (c_idx == 4)
            color = COLOR_RED if (r_idx == 1 and c_idx == 4) else COLOR_TEXT
            align = PP_ALIGN.LEFT if c_idx in (0, 1, 5) else PP_ALIGN.CENTER
            style_cell(tbl.cell(r_idx, c_idx), val, size=11, bold=is_bold, color=color, bg_color=bg, align=align)

    # Bottom label
    tb = s2.shapes.add_textbox(Inches(0.6), Inches(3.92), Inches(12.13), Inches(0.35))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = "기존 접근법의 3가지 근본적 한계"
    set_font(r, size=14.5, bold=True, color=COLOR_TEXT)

    # 3 problem cards
    add_card(
        s2, 0.6, 4.35, 3.88, 2.55,
        title="① 단말 단독 처리 (Local-Only)",
        bullets=[
            ("연산 병목: ", "임베디드 단말(2 GHz)에서 AI 비전 추론 시 평균 36 ms 소요"),
            ("대규모 작업 드랍: ", "AI 비전 마감 초과율 99.96%, 제어 작업도 버스트 시 45.42% 드랍"),
            ("높은 에너지 소비: ", "로컬 CPU 풀가동으로 단말 에너지 급증 (0.4196 J)"),
        ],
        title_color=COLOR_RED, body_size=11.5
    )
    add_card(
        s2, 4.72, 4.35, 3.88, 2.55,
        title="② Best-Effort MEC 오프로딩",
        bullets=[
            ("HoL 블로킹 발생: ", "대용량 AI 비전 버스트가 스위치 큐에서 제어 패킷을 차단"),
            ("제어 안정성 붕괴: ", "경성 실시간 제어(Type 1) 마감 초과율 100%, Jitter 폭증(7.25 ms)"),
            ("심각한 슬롯 충돌: ", "TSN 시간 격리 부재로 슬롯 충돌률 98.42% 발생"),
        ],
        title_color=COLOR_RED, body_size=11.5
    )
    add_card(
        s2, 8.85, 4.35, 3.88, 2.55,
        title="③ 기존 TSN / DRL 분리 최적화",
        bullets=[
            ("정적 슬라이싱 한계: ", "고정 자원 분할은 트래픽 변동에 비효율적 (비전 드랍 69.85%)"),
            ("DRL 차원의 저주: ", "복합 이산 행동 공간(70^M)에서 탐색 불안정 및 수렴 저하"),
            ("물리 제약 미반영: ", "일반 DRL은 GCL 슬롯 충돌·마감 임계 시간을 액션 단계에 미반영"),
        ],
        title_color=COLOR_RED, body_size=11.5
    )

    # =========================================================================
    # SLIDE 3: Proposed Method 1 - Cross-Layer Framework & 10ms GCL
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    add_header(s3, "2. 제안 기법 ① — GCL-D3QN 교차 계층 통합 프레임워크", "PROPOSED METHOD", 3)

    # Left: 3 pillars
    add_card(
        s3, 0.6, 1.32, 6.0, 5.55,
        title="TSN · MEC · EEE 단일 교차 계층(Cross-Layer) 공동 최적화",
        bullets=[
            ("IEEE 802.1Qbv TSN GCL 스케줄링: ", "10 ms 주기를 1 ms × 10개 서브 슬롯으로 분할하여 제어 트래픽을 시간 영역에서 완벽 격리하고 비전·센싱은 동적 공유 슬롯에 분산 배정"),
            ("MEC 5단계 부분 오프로딩 (Partial Offloading): ", "단말별 오프로딩 비율 u ∈ {0, 0.25, 0.5, 0.75, 1.0}을 동적 결정하여 로컬·엣지 병렬 실행으로 지연 최소화"),
            ("우선순위 가중 MEC 자원 분배: ", "Type 1(48.0) > Type 2(2.5) > Type 3(1.0) 가중치 기반 동적 연산 배분으로 공정성(Jain's Fairness 1.00) 확보"),
            ("DVFS + IEEE 802.3az EEE 저전력 제어: ", "로컬 여유 시간 기반 CPU 클럭 저감(DVFS) 및 결정론적 GCL 비활성 구간의 초저전력 LPI 슬립(0.05 W) 자동 활성화"),
            ("다목적 보상 설계: ", "마감 초과 시 10배 비대칭 페널티 + TSN 슬롯 준수/충돌 셰이핑 + Jitter 억제 + EEE 절전 보상 통합"),
        ],
        body_size=12
    )

    # Right top: 10ms TSN GCL Cycle visual diagram
    gcl_box = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.85), Inches(1.32), Inches(5.88), Inches(2.55))
    gcl_box.adjustments[0] = 0.04
    gcl_box.fill.solid()
    gcl_box.fill.fore_color.rgb = COLOR_LIGHT_BG
    gcl_box.line.color.rgb = COLOR_BORDER

    tb = s3.shapes.add_textbox(Inches(7.05), Inches(1.42), Inches(5.5), Inches(0.4))
    p = tb.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = "IEEE 802.1Qbv 10 ms GCL 사이클 구조 (1 ms × 10 슬롯)"
    set_font(r, size=13.5, bold=True, color=COLOR_PRIMARY)

    # Draw 10 slots cleanly
    slot_x0 = 7.05
    slot_y = 2.0
    slot_w = 0.53
    slot_gap = 0.02
    slot_h = 0.78
    for i in range(10):
        sx = slot_x0 + i * (slot_w + slot_gap)
        rect = s3.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(sx), Inches(slot_y), Inches(slot_w), Inches(slot_h))
        rect.fill.solid()
        if i <= 1:
            rect.fill.fore_color.rgb = RGBColor(220, 38, 38)   # Protected
        elif i <= 8:
            rect.fill.fore_color.rgb = RGBColor(37, 99, 235)   # Shared
        else:
            rect.fill.fore_color.rgb = RGBColor(107, 114, 128) # Guard
        rect.line.color.rgb = RGBColor(255, 255, 255)
        rect.line.width = Pt(1)
        tf = rect.text_frame
        tf.margin_left = tf.margin_right = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = f"S{i}"
        set_font(r, size=10.5, bold=True, color=RGBColor(255, 255, 255))

    # Legend under slots
    leg_tb = s3.shapes.add_textbox(Inches(7.05), Inches(2.90), Inches(5.55), Inches(0.88))
    ltf = leg_tb.text_frame
    ltf.word_wrap = True
    for idx, (lbl, desc, col) in enumerate([
        ("■ S0~S1 (0~2 ms) Protected Window: ", "Type 1 경성 실시간 제어 전용 격리", RGBColor(220, 38, 38)),
        ("■ S2~S8 (2~9 ms) Shared Slots: ", "Type 2 AI 비전 · Type 3 센싱 동적 분산", RGBColor(37, 99, 235)),
        ("■ S9 (9~10 ms) Guard Band: ", "다음 사이클 제어 윈도우 침범 방지", RGBColor(107, 114, 128)),
    ]):
        p = ltf.paragraphs[0] if idx == 0 else ltf.add_paragraph()
        p.space_after = Pt(2)
        r1 = p.add_run()
        r1.text = lbl
        set_font(r1, size=10.5, bold=True, color=col)
        r2 = p.add_run()
        r2.text = desc
        set_font(r2, size=10.5, bold=False, color=COLOR_TEXT)

    # Right bottom: Architecture summary
    add_card(
        s3, 6.85, 4.08, 5.88, 2.79,
        title="핵심 결합 구조: DRL 장기 최적화 + CNC 실시간 안전망",
        bullets=[
            ("전역 문맥 결합 D3QN (상위 가치 학습): ", "단말 상태 + 전체 평균 전역 문맥(13차원)을 입력받아 장기 지연·지터·에너지 관점의 Q-가치 추정"),
            ("CNC 벡터화 액션 조율기 (하위 안전망): ", "D3QN의 정규화 Q-가이던스 위에 임계 시간(Critical Time Threshold) 및 슬롯 커서 제약을 결합하여 게이트 미스·충돌·드랍 원천 차단"),
        ],
        bg_color=COLOR_HIGHLIGHT_BG, border_color=COLOR_ACCENT, body_size=12
    )

    # =========================================================================
    # SLIDE 4: Proposed Method 2 - Normalized Q-Guidance & CNC Coordination
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    add_header(s4, "2. 제안 기법 ② — 정규화 Q-가이던스 & 임계 시간 기반 CNC 조율", "CORE MECHANISM", 4)

    # Top card: Normalized Q-Guidance
    add_card(
        s4, 0.6, 1.30, 12.13, 1.60,
        title="① 전역 문맥 결합 D3QN & 단말별 Z-score 정규화 Q-가이던스",
        bullets=[
            ("파라미터 공유 Dueling Double DQN: ", "단말별 70개 조인트 행동(u 5단계 × 슬롯 7개 × EEE 2단계)을 선형 복잡도 O(M)으로 추정하여 단말 수 M 확장에 대응"),
            ("Z-score 정규화 Q-가이던스 (λ_Q = 1.5, 범위 [-3.75, +3.75]): ", "원시 Q-값의 큰 분산이 물리적 마감·충돌 차단 페널티(4.5 ~ 18+)를 침범하지 않도록 유계화하면서도, 실현 가능한(Feasible) 후보 간에는 D3QN의 장기 최적 정책(지연·지터·에너지 절감)을 정확히 반영"),
        ],
        bg_color=COLOR_HIGHLIGHT_BG, border_color=COLOR_ACCENT, body_size=12
    )

    # Middle 2 cards: 2-stage Critical Time Threshold CNC coordination
    add_card(
        s4, 0.6, 3.08, 5.92, 2.55,
        title="② 1단계: Type 1 제어 임계 시간 조율 (θ_ctrl = 0.85 w_m)",
        bullets=[
            ("버스트 즉시 보호: ", "로컬 단독 예상 지연 > 0.85 w_m (1.70 ms) 또는 잔여 큐 존재 시 즉시 Protected Window 부분 오프로딩(u = 0.50) 전환"),
            ("제어 드랍 0.00% 보장: ", "15% 안전 마진을 확보하여 외란·버스트 구간에서도 2.0 ms 마감 초과를 원천 차단"),
            ("엣지 자원 기아 예방: ", "경량 제어 작업(≤ 1.70 ms)은 로컬 처리 + EEE 슬립으로 엣지 자원을 AI 비전 단말에 양보"),
        ],
        body_size=11.8
    )
    add_card(
        s4, 6.81, 3.08, 5.92, 2.55,
        title="③ 2단계: Type 2/3 비전·센싱 벡터화 슬롯 커서 조율",
        bullets=[
            ("사전 텐서 벡터화: ", "(M × 4 × 7) 텐서 연산으로 모든 (오프로딩 비율, 공유 슬롯) 조합의 전송·게이트 대기·로컬 지연을 일괄 계산"),
            ("임계 시간 판별 (0.94~0.96 w_m): ", "로컬 초과(> 0.94 w_m) 시 오프로딩 유도, 실시간 슬롯 커서(slot_cursor_ms)와 충돌 카운트를 갱신하며 비충돌·마감 준수 슬롯 배정"),
            ("EEE 슬립 보너스 연동: ", "마감 여유 시(τ + 0.03 ≤ w_m) LPI 슬립 활성화(+2.5 보너스)로 대기 전력 최소화"),
        ],
        body_size=11.8
    )

    # Bottom bar: Real-time complexity & inference time
    add_card(
        s4, 0.6, 5.80, 12.13, 1.15,
        title="실시간 적용 가능성 (계산 복잡도 및 온라인 추론 시간 실측)",
        bullets=[
            ("온라인 추론 복잡도 O(M log M): ", "Python/PyTorch CPU 환경 실측 결과 M=15 기준 1.73 ~ 2.09 ms, 대규모 M=30 환경에서도 2.93 ms 이내 추론 완료 → 10 ms TSN GCL 사이클 내 실시간 스케줄링 적용 입증 (C++/FPGA 구현 시 0.2 ms 미만 단축 가능)"),
        ],
        bg_color=COLOR_LIGHT_BG, border_color=COLOR_PRIMARY, body_size=11.8
    )

    # =========================================================================
    # SLIDE 5: Results 1 - Default Scenario Convergence & Deadline Miss Rate
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    add_header(s5, "3. 성능 평가 ① — 기본 시나리오 학습 수렴성 및 마감 초과율", "RESULTS: DEFAULT", 5)

    img1 = "results/20261207_144410_default/plots/individual/01_reward_convergence.png"
    img2 = "results/20261207_144410_default/plots/individual/03_traffic_class_deadline_miss_rate.png"
    add_picture_fit(s5, img1, 0.6, 1.24, 5.95, 4.02)
    add_picture_fit(s5, img2, 6.78, 1.24, 5.95, 4.02)

    add_card(
        s5, 0.6, 5.36, 12.13, 1.62,
        title="핵심 결과 요약 (default 시나리오, M=15, F_edge=50 GHz, 30회 독립 평가 평균)",
        bullets=[
            ("압도적 수렴 속도 및 보상: ", "150 에피소드 만에 양(+)의 보상 진입, 최종 누적 보상 +841.10 달성 (Vanilla D3QN +279.6 대비 3배 이상, 평가 분산 56.6% 감소)"),
            ("경성 실시간 제어 무손실: ", "Type 1 제어 드랍률 0.00% 완벽 보장 (Best-Effort 100.00%, Local-Only / Greedy-Slot 45.42%)"),
            ("AI 비전 드랍 대폭 절감: ", "전체 마감 초과율 8.01% (AI 비전 15.02%) → Vanilla D3QN(24.52%) 대비 16.51%p ↓, Best-Effort(44.67%) 대비 36.66%p ↓, Local-Only(62.39%) 대비 54.38%p ↓"),
        ],
        bg_color=COLOR_HIGHLIGHT_BG, border_color=COLOR_ACCENT, body_size=11.5
    )

    # =========================================================================
    # SLIDE 6: Results 2 - Latency/Jitter & TSN Slot Compliance/Collision
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    add_header(s6, "3. 성능 평가 ② — 지연·Jitter 안정성 및 TSN 슬롯 충돌 억제", "RESULTS: DEFAULT", 6)

    img3 = "results/20261207_144410_default/plots/individual/11_tsn_gcl_wait_delay_and_jitter.png"
    img4 = "results/20261207_144410_default/plots/individual/10_tsn_gcl_compliance_and_collision.png"
    add_picture_fit(s6, img3, 0.6, 1.24, 5.95, 4.02)
    add_picture_fit(s6, img4, 6.78, 1.24, 5.95, 4.02)

    add_card(
        s6, 0.6, 5.36, 12.13, 1.62,
        title="핵심 결과 요약 (지연·지터 · TSN 규격 준수 · 단말 에너지 효율)",
        bullets=[
            ("전 비교군 최저 지연 & Jitter: ", "평균 완료 지연 7.71 ms, P99 꼬리 지연 15.32 ms, 시간축 Jitter 1.13 ms 달성 — 학습 없는 CNC-Only 대비 P99 지연 16.3% ↓ (-2.98 ms), Jitter 21.5% ↓ (p < 0.001)"),
            ("TSN 슬롯 충돌 획기적 억제: ", "TSN GCL 규격 준수율 97.46%, 슬롯 충돌률 12.68% 달성 (Vanilla D3QN 40.06% 대비 68.3% ↓, Best-Effort 98.42%)"),
            ("단말 에너지 & EEE 절전: ", "단말 에너지 0.0870 J (Local-Only 대비 79.3% ↓, Static Slicing 대비 65.3% ↓, Vanilla D3QN 대비 22.8% ↓), IEEE 802.3az EEE 절전율 84.49%"),
        ],
        bg_color=COLOR_HIGHLIGHT_BG, border_color=COLOR_ACCENT, body_size=11.5
    )

    # =========================================================================
    # SLIDE 7: Results 3 - Cross-Scenario Robustness & Ablation
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    add_header(s7, "3. 성능 평가 ③ — 5종 시나리오 강건성 및 Ablation 검증", "MULTI-SCENARIO", 7)

    img5 = "result_scenarios/20261207_151833_scenario_comparison/plots/individual/01_overall_deadline_miss_rate.png"
    img6 = "result_scenarios/20261207_151833_scenario_comparison/plots/individual/03_latency_and_jitter_stability.png"
    add_picture_fit(s7, img5, 0.6, 1.24, 5.95, 3.78)
    add_picture_fit(s7, img6, 6.78, 1.24, 5.95, 3.78)

    add_card(
        s7, 0.6, 5.12, 12.13, 1.86,
        title="5종 시나리오 교차 비교 (기본 / 고부하 비전 / 엄격 마감 / 엣지 병목 / 대규모 M=30) & Ablation",
        bullets=[
            ("전 시나리오 제어 무손실: ", "5종 환경 모두에서 Type 1 경성 실시간 제어 마감 초과율 0.00% 유지; 대규모(M=30) 환경에서도 전체 미스율 10.78% (Vanilla D3QN 31.97%) 및 최저 지연·지터 달성"),
            ("DRL + CNC 시너지 (vs. CNC-Only): ", "엄격 마감(strict_deadline)에서 누적 보상 +26.9%, 평균 지연 32.8% ↓ (8.44→5.67 ms), Jitter 59.9% ↓ (1.82→0.73 ms); 엣지 병목에서 Jitter 42.5% ↓ (전 시나리오 p < 0.001)"),
            ("Ablation & 3-Seed 재현성: ", "CNC 결합 시 미스율 -16.51%p·충돌 -68.3%, D3QN 결합 시 지연·지터 추가 개선; 3-Seed 독립 학습 결과 누적 보상 +841.23 ± 0.22 (Vanilla D3QN 대비 시드 간 분산 670배 감소)"),
        ],
        bg_color=COLOR_HIGHLIGHT_BG, border_color=COLOR_ACCENT, body_size=11.3
    )

    # =========================================================================
    # SLIDE 8: Conclusion & Summary Table
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    add_header(s8, "4. 결론 및 요약", "CONCLUSION", 8)

    # Compact summary comparison table on top
    tbl_shape = s8.shapes.add_table(6, 7, Inches(0.6), Inches(1.30), Inches(12.13), Inches(2.25))
    tbl = tbl_shape.table
    cws = [2.25, 1.45, 1.65, 1.65, 1.55, 1.58, 2.0]
    for i, w in enumerate(cws):
        tbl.columns[i].width = Inches(w)

    s_headers = ["비교 기법 (default)", "누적 보상", "전체 미스율", "T1 / T2 미스", "평균 지연", "Jitter", "단말 에너지 (EEE)"]
    for c, h in enumerate(s_headers):
        style_cell(tbl.cell(0, c), h, size=11, bold=True, color=RGBColor(255, 255, 255), bg_color=COLOR_PRIMARY)

    s_rows = [
        ["Local-Only", "-9533.5", "62.39%", "45.4% / 100.0%", "21.97 ms", "5.34 ms", "0.4196 J (0%)"],
        ["Decoupled (Best-Effort)", "-2827.9", "44.67%", "100.0% / 46.3%", "14.33 ms", "3.72 ms", "0.1702 J (0%)"],
        ["Vanilla D3QN", "+279.6", "24.52%", "0.0% / 46.0%", "8.75 ms", "1.77 ms", "0.1127 J (64.3%)"],
        ["CNC-Only (No RL)", "+820.2", "7.49%", "0.0% / 14.1%", "8.20 ms", "1.44 ms", "0.0912 J (84.6%)"],
        ["GCL-D3QN (제안 기법)", "+841.1", "8.01%", "0.0% / 15.0%", "7.71 ms", "1.13 ms", "0.0870 J (84.5%)"],
    ]
    for r_i, row in enumerate(s_rows, start=1):
        is_prop = (r_i == 5)
        bg = COLOR_HIGHLIGHT_BG if is_prop else (RGBColor(255, 255, 255) if r_i % 2 == 1 else COLOR_LIGHT_BG)
        for c_i, val in enumerate(row):
            col = COLOR_PRIMARY if is_prop else COLOR_TEXT
            align = PP_ALIGN.LEFT if c_i == 0 else PP_ALIGN.CENTER
            style_cell(tbl.cell(r_i, c_i), val, size=10.8, bold=(is_prop or c_i == 0), color=col, bg_color=bg, align=align)

    # Bottom 2 cards: Key Takeaways & Future Work
    add_card(
        s8, 0.6, 3.80, 6.75, 3.08,
        title="핵심 요약 (Key Takeaways)",
        bullets=[
            ("문제 해결: ", "스마트 팩토리의 제어·AI 비전·센싱 이종 트래픽 공존 시 발생하는 비전 드랍과 제어 간섭 문제 해결"),
            ("제안 기법: ", "TSN 802.1Qbv GCL + MEC 부분 오프로딩 + EEE 저전력을 단일 통합한 GCL-D3QN (정규화 Q-가이던스 + 임계 시간 기반 CNC 조율)"),
            ("정량적 성과: ", "전 시나리오 제어 드랍 0.00%, 기본 환경 전체 드랍 8.01% · 지연 7.71 ms · Jitter 1.13 ms · EEE 절전 84.49% 및 10 ms 주기 내 실시간 추론 입증"),
        ],
        bg_color=COLOR_LIGHT_BG, border_color=COLOR_PRIMARY, body_size=12
    )
    add_card(
        s8, 7.58, 3.80, 5.15, 3.08,
        title="향후 연구 방향 (Future Work)",
        bullets=[
            ("다중 홉 & 무선 TSN 확장: ", "이동형 로봇(AMR) 지원 다중 홉·무선 TSN 환경의 경로 설정 및 게이트 동기화 공동 최적화"),
            ("동적 GCL 주기 재구성: ", "공장 부하 변화에 따라 GCL 주기(T_cycle)와 Protected Window 길이를 동적 조정하는 계층적 RL 확장"),
            ("하드웨어 테스트베드 실증: ", "실제 IEEE 802.1Qbv 지원 TSN 스위치 및 NVIDIA Jetson 기반 임베디드 AI 비전 환경 실증"),
        ],
        bg_color=COLOR_LIGHT_BG, border_color=COLOR_BORDER, body_size=11.8
    )

    prs.save(output_path)
    print(f"Saved presentation successfully to: {output_path}")


if __name__ == "__main__":
    build_presentation("/home/winrain/projects/mynetsim/GCL_D3QN_Paper_Introduction.pptx")
