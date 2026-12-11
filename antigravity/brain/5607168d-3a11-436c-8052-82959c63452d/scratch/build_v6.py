import copy
import zipfile
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"

SRC_PATH = "/home/winrain/.gemini/antigravity/brain/5607168d-3a11-436c-8052-82959c63452d/scratch/backup_v3_orig.docx"
DST_PATH = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v6.docx"


def make_run(template_rPr, text, color=None, bold=None, sz=None):
    r = etree.Element(f"{W}r")
    rPr = copy.deepcopy(template_rPr) if template_rPr is not None else etree.Element(f"{W}rPr")
    if color is not None:
        c = rPr.find(f"{W}color")
        if c is None:
            c = etree.SubElement(rPr, f"{W}color")
        c.set(f"{W}val", color)
    if bold is True:
        if rPr.find(f"{W}b") is None:
            etree.SubElement(rPr, f"{W}b")
    elif bold is False:
        for tag in (f"{W}b", f"{W}bCs"):
            el = rPr.find(tag)
            if el is not None:
                rPr.remove(el)
    if sz is not None:
        for tag in (f"{W}sz", f"{W}szCs"):
            el = rPr.find(tag)
            if el is None:
                el = etree.SubElement(rPr, tag)
            el.set(f"{W}val", str(sz))
    r.append(rPr)

    lines = text.split("\n")
    for idx, line in enumerate(lines):
        if idx > 0:
            etree.SubElement(r, f"{W}br")
        t = etree.SubElement(r, f"{W}t")
        if line.startswith(" ") or line.endswith(" ") or "  " in line:
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = line
    return r


def get_first_rPr(p, color_filter=None):
    for r in p.findall(f"{W}r"):
        rPr = r.find(f"{W}rPr")
        if rPr is None:
            continue
        if color_filter is None:
            return rPr
        c = rPr.find(f"{W}color")
        if c is not None and c.get(f"{W}val", "").upper() == color_filter.upper():
            return rPr
    r = p.find(f"{W}r")
    return r.find(f"{W}rPr") if r is not None else None


def make_summary_block(template_p, bullets, label_rPr, body_rPr):
    """Bullet-point section summary: [섹션 요약] header + indented bullet paragraphs."""
    out = []
    p_hdr = copy.deepcopy(template_p)
    for ch in list(p_hdr):
        if ch.tag != f"{W}pPr":
            p_hdr.remove(ch)
    pPr = p_hdr.find(f"{W}pPr")
    if pPr is None:
        pPr = etree.SubElement(p_hdr, f"{W}pPr")
    sp = pPr.find(f"{W}spacing")
    if sp is None:
        sp = etree.SubElement(pPr, f"{W}spacing")
    sp.set(f"{W}before", "60")
    sp.set(f"{W}after", "30")
    if pPr.find(f"{W}keepNext") is None:
        etree.SubElement(pPr, f"{W}keepNext")
    p_hdr.append(make_run(label_rPr, "[섹션 요약]", color="1B365D", bold=True))
    out.append(p_hdr)

    for idx, line in enumerate(bullets):
        p = copy.deepcopy(template_p)
        for ch in list(p):
            if ch.tag != f"{W}pPr":
                p.remove(ch)
        pPr_b = p.find(f"{W}pPr")
        if pPr_b is None:
            pPr_b = etree.SubElement(p, f"{W}pPr")
        sp_b = pPr_b.find(f"{W}spacing")
        if sp_b is None:
            sp_b = etree.SubElement(pPr_b, f"{W}spacing")
        sp_b.set(f"{W}before", "20")
        sp_b.set(f"{W}after", "140" if idx == len(bullets) - 1 else "30")
        sp_b.set(f"{W}line", "285")
        sp_b.set(f"{W}lineRule", "auto")
        ind = pPr_b.find(f"{W}ind")
        if ind is None:
            ind = etree.SubElement(pPr_b, f"{W}ind")
        ind.set(f"{W}left", "260")
        ind.set(f"{W}hanging", "160")
        p.append(make_run(body_rPr, "• ", color="475569", bold=True))
        p.append(make_run(body_rPr, line, color="1E293B", bold=False))
        out.append(p)
    return out


def make_q_box(q_tbl_template, q_num, q_text, q_label_rPr, q_body_rPr):
    tbl = copy.deepcopy(q_tbl_template)
    tc = tbl.find(f".//{W}tc")
    ps = tc.findall(f"{W}p")
    p0 = ps[0]
    for extra in ps[1:]:
        tc.remove(extra)
    for ch in list(p0):
        if ch.tag != f"{W}pPr":
            p0.remove(ch)
    pPr = p0.find(f"{W}pPr")
    if pPr is None:
        pPr = etree.SubElement(p0, f"{W}pPr")
    sp = pPr.find(f"{W}spacing")
    if sp is None:
        sp = etree.SubElement(pPr, f"{W}spacing")
    sp.set(f"{W}before", "20")
    sp.set(f"{W}after", "20")
    sp.set(f"{W}line", "280")
    sp.set(f"{W}lineRule", "auto")
    ind = pPr.find(f"{W}ind")
    if ind is not None:
        pPr.remove(ind)
    if pPr.find(f"{W}keepNext") is None:
        etree.SubElement(pPr, f"{W}keepNext")

    p0.append(make_run(q_label_rPr, f"Q{q_num}. ", color="1B365D", bold=True))
    p0.append(make_run(q_body_rPr, q_text, color="1E293B", bold=True))
    return tbl


def make_a_block(template_p, a_num, headline, bullets, a_label_rPr, title_rPr, body_rPr, has_table=False):
    """Bullet-point answer block: A#. headline + optional indented sub-bullets."""
    out = []
    p_head = copy.deepcopy(template_p)
    for ch in list(p_head):
        if ch.tag != f"{W}pPr":
            p_head.remove(ch)
    pPr = p_head.find(f"{W}pPr")
    if pPr is None:
        pPr = etree.SubElement(p_head, f"{W}pPr")
    sp = pPr.find(f"{W}spacing")
    if sp is None:
        sp = etree.SubElement(pPr, f"{W}spacing")
    sp.set(f"{W}before", "80")
    if bullets:
        sp.set(f"{W}after", "40")
    else:
        sp.set(f"{W}after", "100" if has_table else "180")
    sp.set(f"{W}line", "290")
    sp.set(f"{W}lineRule", "auto")
    ind = pPr.find(f"{W}ind")
    if ind is None:
        ind = etree.SubElement(pPr, f"{W}ind")
    ind.set(f"{W}left", "320")
    ind.set(f"{W}hanging", "320")

    p_head.append(make_run(a_label_rPr, f"A{a_num}. ", color="2563EB", bold=True))
    p_head.append(make_run(body_rPr, headline, color="1E293B", bold=bool(bullets)))
    out.append(p_head)

    for idx, b_item in enumerate(bullets):
        p = copy.deepcopy(template_p)
        for ch in list(p):
            if ch.tag != f"{W}pPr":
                p.remove(ch)
        pPr_b = p.find(f"{W}pPr")
        if pPr_b is None:
            pPr_b = etree.SubElement(p, f"{W}pPr")
        sp_b = pPr_b.find(f"{W}spacing")
        if sp_b is None:
            sp_b = etree.SubElement(pPr_b, f"{W}spacing")
        sp_b.set(f"{W}before", "20")
        is_last = idx == len(bullets) - 1
        sp_b.set(f"{W}after", ("100" if has_table else "180") if is_last else "35")
        sp_b.set(f"{W}line", "290")
        sp_b.set(f"{W}lineRule", "auto")
        ind_b = pPr_b.find(f"{W}ind")
        if ind_b is None:
            ind_b = etree.SubElement(pPr_b, f"{W}ind")

        # Support sub-level bullet prefixed with "  ◦ " or tuple (label, text)
        if isinstance(b_item, tuple):
            lbl, txt = b_item
            ind_b.set(f"{W}left", "460")
            ind_b.set(f"{W}hanging", "160")
            p.append(make_run(body_rPr, "• ", color="475569", bold=True))
            p.append(make_run(title_rPr, f"{lbl}: ", color="1B365D", bold=True))
            p.append(make_run(body_rPr, txt, color="1E293B", bold=False))
        elif b_item.startswith("◦ "):
            ind_b.set(f"{W}left", "660")
            ind_b.set(f"{W}hanging", "180")
            p.append(make_run(body_rPr, "◦ ", color="64748B", bold=True))
            p.append(make_run(body_rPr, b_item[2:], color="1E293B", bold=False))
        else:
            ind_b.set(f"{W}left", "460")
            ind_b.set(f"{W}hanging", "160")
            p.append(make_run(body_rPr, "• ", color="475569", bold=True))
            p.append(make_run(body_rPr, b_item, color="1E293B", bold=False))
        out.append(p)

    return out


def make_spacer_p(template_p, after_twips="80"):
    p = etree.Element(f"{W}p")
    pPr = etree.SubElement(p, f"{W}pPr")
    sp = etree.SubElement(pPr, f"{W}spacing")
    sp.set(f"{W}before", "0")
    sp.set(f"{W}after", str(after_twips))
    sp.set(f"{W}line", "120")
    sp.set(f"{W}lineRule", "auto")
    return p


def make_unified_q_box(q_tbl_template, lines, q_label_rPr, q_body_rPr):
    tbl = copy.deepcopy(q_tbl_template)
    tc = tbl.find(f".//{W}tc")
    ps = tc.findall(f"{W}p")
    p_tpl = copy.deepcopy(ps[0])
    for old_p in ps:
        tc.remove(old_p)

    for idx, (prefix, text, is_bold) in enumerate(lines):
        p = copy.deepcopy(p_tpl)
        for ch in list(p):
            if ch.tag != f"{W}pPr":
                p.remove(ch)
        pPr = p.find(f"{W}pPr")
        if pPr is None:
            pPr = etree.SubElement(p, f"{W}pPr")
        ind = pPr.find(f"{W}ind")
        if ind is not None:
            pPr.remove(ind)
        sp = pPr.find(f"{W}spacing")
        if sp is None:
            sp = etree.SubElement(pPr, f"{W}spacing")
        sp.set(f"{W}before", "20" if idx == 0 else "30")
        sp.set(f"{W}after", "20")
        sp.set(f"{W}line", "280")
        sp.set(f"{W}lineRule", "auto")
        if idx == len(lines) - 1 and pPr.find(f"{W}keepNext") is None:
            etree.SubElement(pPr, f"{W}keepNext")
        if prefix:
            p.append(make_run(q_label_rPr, prefix, color="1B365D", bold=True))
        p.append(make_run(q_body_rPr, text, color="1E293B", bold=is_bold))
        tc.append(p)
    return tbl


def make_strategy_paragraphs(template_p, title, badge, items, arrow_rPr, title_rPr, body_rPr):
    """Box-free strategy block: bold heading with thin bottom divider + 4 indented bullet items."""
    out = []

    p_hdr = copy.deepcopy(template_p)
    for ch in list(p_hdr):
        if ch.tag != f"{W}pPr":
            p_hdr.remove(ch)
    pPr = p_hdr.find(f"{W}pPr")
    if pPr is None:
        pPr = etree.SubElement(p_hdr, f"{W}pPr")
    ind = pPr.find(f"{W}ind")
    if ind is not None:
        pPr.remove(ind)
    sp = pPr.find(f"{W}spacing")
    if sp is None:
        sp = etree.SubElement(pPr, f"{W}spacing")
    sp.set(f"{W}before", "160")
    sp.set(f"{W}after", "60")
    sp.set(f"{W}line", "280")
    sp.set(f"{W}lineRule", "auto")
    if pPr.find(f"{W}keepNext") is None:
        etree.SubElement(pPr, f"{W}keepNext")

    pBdr = pPr.find(f"{W}pBdr")
    if pBdr is None:
        pBdr = etree.SubElement(pPr, f"{W}pBdr")
    btm = pBdr.find(f"{W}bottom")
    if btm is None:
        btm = etree.SubElement(pBdr, f"{W}bottom")
    btm.set(f"{W}val", "single")
    btm.set(f"{W}sz", "6")
    btm.set(f"{W}space", "4")
    btm.set(f"{W}color", "CBD5E1")

    clean_badge = badge.strip("[] ")
    p_hdr.append(make_run(arrow_rPr, "▸ ", color="1B365D", bold=True))
    p_hdr.append(make_run(title_rPr, title, color="1B365D", bold=True))
    p_hdr.append(make_run(body_rPr, f"   |   {clean_badge}", color="475569", bold=True))
    out.append(p_hdr)

    for idx, (lbl, val) in enumerate(items):
        p_it = copy.deepcopy(template_p)
        for ch in list(p_it):
            if ch.tag != f"{W}pPr":
                p_it.remove(ch)
        pPr_i = p_it.find(f"{W}pPr")
        if pPr_i is None:
            pPr_i = etree.SubElement(p_it, f"{W}pPr")
        sp_i = pPr_i.find(f"{W}spacing")
        if sp_i is None:
            sp_i = etree.SubElement(pPr_i, f"{W}spacing")
        sp_i.set(f"{W}before", "30")
        sp_i.set(f"{W}after", "100" if idx == len(items) - 1 else "40")
        sp_i.set(f"{W}line", "290")
        sp_i.set(f"{W}lineRule", "auto")
        ind_i = pPr_i.find(f"{W}ind")
        if ind_i is None:
            ind_i = etree.SubElement(pPr_i, f"{W}ind")
        ind_i.set(f"{W}left", "360")
        ind_i.set(f"{W}hanging", "160")

        p_it.append(make_run(body_rPr, "• ", color="475569", bold=True))
        p_it.append(make_run(title_rPr, f"{lbl}: ", color="1B365D", bold=True))
        p_it.append(make_run(body_rPr, val, color="1E293B", bold=False))
        out.append(p_it)

    return out


def make_recommendation_callout(q_tbl_template, title, badge, items, title_rPr, body_rPr):
    """Subtle emphasized callout block for the final recommendation only."""
    tbl = copy.deepcopy(q_tbl_template)
    tc = tbl.find(f".//{W}tc")
    tr = tbl.find(f".//{W}tr")
    trPr = tr.find(f"{W}trPr")
    if trPr is None:
        trPr = etree.Element(f"{W}trPr")
        tr.insert(0, trPr)
    if trPr.find(f"{W}cantSplit") is None:
        etree.SubElement(trPr, f"{W}cantSplit")

    tcPr = tc.find(f"{W}tcPr")
    if tcPr is None:
        tcPr = etree.Element(f"{W}tcPr")
        tc.insert(0, tcPr)

    shd = tcPr.find(f"{W}shd")
    if shd is None:
        shd = etree.SubElement(tcPr, f"{W}shd")
    shd.set(f"{W}val", "clear")
    shd.set(f"{W}color", "auto")
    shd.set(f"{W}fill", "F1F5F9")

    tcBorders = tcPr.find(f"{W}tcBorders")
    if tcBorders is None:
        tcBorders = etree.SubElement(tcPr, f"{W}tcBorders")
    for side in ("top", "bottom", "right", "left"):
        b = tcBorders.find(f"{W}{side}")
        if b is None:
            b = etree.SubElement(tcBorders, f"{W}{side}")
        if side == "left":
            b.set(f"{W}val", "single")
            b.set(f"{W}sz", "24")
            b.set(f"{W}space", "0")
            b.set(f"{W}color", "1B365D")
        else:
            b.set(f"{W}val", "none")
            b.set(f"{W}sz", "0")
            b.set(f"{W}space", "0")
            b.set(f"{W}color", "auto")

    tcMar = tcPr.find(f"{W}tcMar")
    if tcMar is None:
        tcMar = etree.SubElement(tcPr, f"{W}tcMar")
    for side, val in (("top", "120"), ("bottom", "120"), ("left", "180"), ("right", "140")):
        m = tcMar.find(f"{W}{side}")
        if m is None:
            m = etree.SubElement(tcMar, f"{W}{side}")
        m.set(f"{W}w", val)
        m.set(f"{W}type", "dxa")

    ps = tc.findall(f"{W}p")
    p_tpl = copy.deepcopy(ps[0])
    for old_p in ps:
        tc.remove(old_p)

    p_hdr = copy.deepcopy(p_tpl)
    for ch in list(p_hdr):
        if ch.tag != f"{W}pPr":
            p_hdr.remove(ch)
    pPr = p_hdr.find(f"{W}pPr")
    if pPr is None:
        pPr = etree.SubElement(p_hdr, f"{W}pPr")
    ind = pPr.find(f"{W}ind")
    if ind is not None:
        pPr.remove(ind)
    sp = pPr.find(f"{W}spacing")
    if sp is None:
        sp = etree.SubElement(pPr, f"{W}spacing")
    sp.set(f"{W}before", "0")
    sp.set(f"{W}after", "70")
    sp.set(f"{W}line", "280")
    sp.set(f"{W}lineRule", "auto")

    p_hdr.append(make_run(title_rPr, "■ " + title + "  ", color="1B365D", bold=True))
    p_hdr.append(make_run(title_rPr, badge, color="475569", bold=True))
    tc.append(p_hdr)

    for idx, (lbl, val) in enumerate(items):
        p_it = copy.deepcopy(p_tpl)
        for ch in list(p_it):
            if ch.tag != f"{W}pPr":
                p_it.remove(ch)
        pPr_i = p_it.find(f"{W}pPr")
        if pPr_i is None:
            pPr_i = etree.SubElement(p_it, f"{W}pPr")
        sp_i = pPr_i.find(f"{W}spacing")
        if sp_i is None:
            sp_i = etree.SubElement(pPr_i, f"{W}spacing")
        sp_i.set(f"{W}before", "20")
        sp_i.set(f"{W}after", "0" if idx == len(items) - 1 else "50")
        sp_i.set(f"{W}line", "280")
        sp_i.set(f"{W}lineRule", "auto")
        ind_i = pPr_i.find(f"{W}ind")
        if ind_i is None:
            ind_i = etree.SubElement(pPr_i, f"{W}ind")
        ind_i.set(f"{W}left", "200")
        ind_i.set(f"{W}hanging", "140")

        p_it.append(make_run(body_rPr, "• ", color="1B365D", bold=True))
        p_it.append(make_run(title_rPr, f"{lbl}: ", color="1B365D", bold=True))
        p_it.append(make_run(body_rPr, val, color="1E293B", bold=False))
        tc.append(p_it)

    return tbl


def main():
    with zipfile.ZipFile(SRC_PATH, "r") as zin:
        xml_bytes = zin.read("word/document.xml")
        other_files = {
            item.filename: zin.read(item.filename)
            for item in zin.infolist()
            if item.filename != "word/document.xml"
        }

    root = etree.fromstring(xml_bytes)
    body = root.find(f"{W}body")
    orig_children = [c for c in body if c.tag in (f"{W}p", f"{W}tbl")]
    sectPr = body.find(f"{W}sectPr")

    banner_tbl = copy.deepcopy(orig_children[0])
    h1_1 = copy.deepcopy(orig_children[1])
    h2_1_1 = copy.deepcopy(orig_children[2])
    h2_1_2 = copy.deepcopy(orig_children[11])
    h2_1_3 = copy.deepcopy(orig_children[18])
    h2_1_4 = copy.deepcopy(orig_children[27])
    h1_2 = copy.deepcopy(orig_children[34])
    h1_3 = copy.deepcopy(orig_children[46])
    h2_3_1 = copy.deepcopy(orig_children[47])
    h2_3_2 = copy.deepcopy(orig_children[54])
    h2_3_3 = copy.deepcopy(orig_children[64])
    h1_4 = copy.deepcopy(orig_children[75])
    h1_5 = copy.deepcopy(orig_children[85])

    q_tbl_tpl = orig_children[3]
    summary_p_tpl = orig_children[4]
    answer_p_tpl = orig_children[6]

    tbl_9 = copy.deepcopy(orig_children[9])
    tbl_25 = copy.deepcopy(orig_children[25])
    tbl_44 = copy.deepcopy(orig_children[44])
    tbl_73 = copy.deepcopy(orig_children[73])
    tbl_95 = copy.deepcopy(orig_children[95])

    summary_label_rPr = get_first_rPr(orig_children[4], "1B365D")
    summary_body_rPr = get_first_rPr(orig_children[4], "1E293B")
    q_label_rPr = get_first_rPr(orig_children[6], "1B365D")
    q_body_rPr = get_first_rPr(orig_children[6], "1E293B")
    a_label_rPr = get_first_rPr(orig_children[6], "2563EB")
    body_rPr = get_first_rPr(orig_children[6], "1E293B")

    sections = [
        # =========================================================
        # 1. 기존 논문 및 AI 알고리즘 검증 관련
        # =========================================================
        ("heading", h1_1),
        ("heading", h2_1_1),
        (
            "summary",
            [
                "사전 테스트에서 순수 단안 방식의 정확도가 낮게 나타나 HW 보조 센서 도입 필요성을 예상",
                "본 과제 수행 시 논문 정확도보다 오픈소스 코드·공개 가중치 기반 실행 가능성을 중심으로 7종 알고리즘 선정·검증",
                "실성능 분석 결과 SW 단독 적용 한계 확인 → ToF 보조 센서 결합 보정 방식 테스트 진행 중",
                "기존 논문(픽셀 단위 깊이 오차 AbsRel)과 본 실험(3D 역투영 물체 길이 오차 MAPE)의 평가 지표 차이로 직접 비교 한계 존재",
            ],
        ),
        (
            "qa",
            1,
            "이번에 검증한 7종의 AI 알고리즘은 기존 논문 및 공개 연구자료에서 어느 정도의 거리 추정 정확도를 보여주었는가?",
            "검증 대상 7종(세부 버전 포함 8종)의 기존 논문 기준 깊이 오차(AbsRel) 요약",
            [
                ("동일 도메인(In-domain)", "NYUv2, KITTI, UnrealStereo4K 등 학습 환경 기준 3.2~8.7% 오차 기록"),
                ("미학습 실내(Zero-shot)", "SUN RGB-D, iBims-1, DIODE Indoor, ETH3D 기준 6.3~43.6% 오차 기록"),
                ("세부 비교", "알고리즘별 논문 성능 및 자체 실험 결과(1.5~3.0m 최적 구간)는 아래 표 참조"),
            ],
            tbl_9,
        ),
        (
            "qa",
            2,
            "기존 논문에서 제시한 성능과 이번 실험에서 기대했던 성능은 어느 정도였는가?",
            "논문 수치 기반 기대치 설정보다 산업용 카메라 실성능 기준선(Baseline) 확보에 중점",
            [
                ("기존 논문 제시 성능", "In-domain 3.2~8.7%, 미학습 실내 Zero-shot 6.3~43.6%(AbsRel)"),
                ("과제 선정 기준", "논문 정확도보다 오픈소스 코드·공개 가중치 기반의 재학습 없는 실행 가능성 우선 검토"),
                ("실험 목적", "사전 테스트 결과상 HW 보조 센서 필요성 예상 → 7종 실성능 정량화 및 센서 결합 근거 확보"),
            ],
            None,
        ),
        (
            "qa",
            3,
            "기존 논문의 결과를 검토했을 때 당사가 요구하는 수준의 거리 추정 정확도를 확보할 수 있다고 판단하였는가?",
            "사전 테스트 결과상 SW 단독으로는 목표 정확도(5% 이내) 확보 불가 예상",
            [
                ("사전 판단", "논문 정확도 사전 검토보다 실행 가능성 중심으로 선정했으며, 사전 테스트 저정확도 확인 후 HW 센서 도입 필요성 예상"),
                ("본 검증 결과", "7종 확대 검증에서도 SW 단독 적용 한계 확인 → 현재 ToF 보조 센서 결합 보정 테스트 진행 중"),
            ],
            None,
        ),
        # 1-2
        ("heading", h2_1_2),
        (
            "summary",
            [
                "과제 수행 시 논문 정확도보다 오픈소스 코드·공개 가중치 기반 즉시 실행 가능성 중심으로 알고리즘 선정(일부 MetaDepth, Depth Anything 등은 요청 반영)",
                "논문 정확도 기준의 개선 가능성 사전 검토 미수행, 사전 테스트 저정확도 기반 HW 센서 도입 필요성 예상",
                "알고리즘별 추론 속도(FPS)·정확도 트레이드오프 및 ToF 보정용 베이스 모델 기준선(Baseline) 확보 목적 수행",
            ],
        ),
        (
            "qa",
            1,
            "기존 논문에서도 거리 추정 정확도가 낮았다면 해당 알고리즘을 선정하여 검증한 이유는 무엇인가?",
            "논문 정확도보다 재학습 없는 자체 검증 실행 가능성을 우선 기준으로 선정",
            [
                ("주요 선정 기준", "오픈소스 코드 및 사전학습 가중치가 공개되어 즉시 실행 가능한 알고리즘 위주 선정"),
                ("요청 모델 포함", "일부 알고리즘(MetaDepth, Depth Anything 등)은 요청에 따라 검증 대상에 포함"),
            ],
            None,
        ),
        (
            "qa",
            2,
            "당사의 산업용 카메라 및 촬영 환경에서는 기존 논문보다 성능이 개선될 가능성이 있다고 판단한 것인가?",
            "논문 정확도 기준의 개선 가능성 사전 검토 미수행",
            [
                ("선정 배경", "자체 검증 실행 가능성 중심으로 선정하여 논문 대비 성능 개선 여부를 사전 검토하지 않음"),
                ("사전 예상", "사전 테스트에서 정확도가 낮게 나타난 점을 바탕으로 SW 단독 한계 및 HW 센서 도입 필요성 예상"),
            ],
            None,
        ),
        (
            "qa",
            3,
            "단순히 기존 알고리즘의 기술적 한계를 확인하기 위한 실험이었는가?",
            "단순 한계 확인을 넘어 속도·정확도 기준선 및 센서 보정 기반 설계 목적 수행",
            [
                ("추론 속도 벤치마킹", "Jetson AGX Orin 타겟 보드 기준 추론 속도(FPS) 대비 정확도 트레이드오프 파악"),
                ("보정 파이프라인 설계", "향후 ToF 센서 기반 절대 스케일 보정 적용 대상 베이스 모델 선별용 정량 기준선(Baseline) 확보"),
            ],
            None,
        ),
        # 1-3
        ("heading", h2_1_3),
        (
            "summary",
            [
                "공개 벤치마크 재구동 미수행, 정면·근거리(2.0~3.0m) 물체 길이 오차(MAPE)를 깊이 오차(AbsRel) 근사 상한으로 간접 비교",
                "ZoeDepth(16.09%), NDDepth(17.14%), MetaDepth(22.39%)는 논문 실내 Zero-shot 범위(6~33%) 근접, DA3·Metric3D v2 등은 큰 괴리 발생",
                "1.5m 이하 초근접 구간은 수동 계측 기준값 세팅 오차와 초근접·단순 배경 도메인 격차 복합 작용으로 오차 급증",
            ],
        ),
        (
            "qa",
            1,
            "기존 논문에서 제시한 결과와 이번 실험 결과 간에 어느 정도의 차이가 발생하였는가?",
            "정면·근거리(2.0~3.0m) 길이 오차를 AbsRel 근사 상한으로 간접 비교 시 모델별 편차 상이",
            [
                ("근사 비교 원리", "정면 구도(Z₁ ≈ Z₂)에서 물체 길이 오차(MAPE)는 깊이 오차(AbsRel)에 근사 비례(상한 추정치)"),
                ("논문 범위 근접 모델", "ZoeDepth(ZoeD_NK, 2.0m 16.09%), NDDepth(NDDepth_N, 2.0m 17.14%), MetaDepth(3.0m 22.39%) — 논문 Zero-shot(11.9~33.1%) 유사 대역"),
                ("괴리 발생 모델", "Depth Anything V3(Short Range 31.39%, 정면 전체 30.89%로 논문 대비 +20%p 이상 괴리), Metric3D v2(일부 백본 발산), PatchRefiner V2(실외 전용 334.14%)"),
            ],
            None,
        ),
        (
            "qa",
            2,
            "기존 논문과 동일하거나 유사한 실험 환경에서 해당 성능이 재현되는지 검증하였는가?",
            "공개 벤치마크(NYUv2, KITTI 등) 동일 환경 재구동 검증 미수행",
            [
                ("검증 현황", "당사 산업용 카메라 환경의 근거리 길이 오차(MAPE) 기반 간접 비교만 수행"),
                ("해석 한계", "모서리 깊이 번짐(Edge Bleeding) 및 수동 세팅 오차 포함 → 논문 AbsRel과의 1:1 동등 재현 검증으로 단정 불가"),
            ],
            None,
        ),
        (
            "qa",
            3,
            "기존 논문에서는 좋은 성능을 보였으나 당사의 실험에서는 낮은 성능을 보였다면 그 원인은 무엇인가?",
            "수동 계측 기준값 세팅 오차와 초근접·단순 배경 도메인 격차의 복합 작용",
            [
                ("기준값 세팅 오차", "보급형 수동 계측 도구(레이저 측정기·줄자·각도기·자) 및 육안 정렬에 따른 기준값 오차"),
                ("카메라·렌즈 도메인 차이", "공개 벤치마크와 다른 산업용 카메라 내부 파라미터(K) 및 12mm 렌즈 화각 특성"),
                ("배경 단서 부재", "바닥 소실선·가구 등 원근 시각 단서가 없는 단색 배경 구도로 Z축 스케일 저하"),
                ("초근접 하한 이탈", "1.0m 이하 초근접 촬영 시 모델의 근거리 깊이 추론 한계로 스케일 오차 폭증"),
            ],
            None,
        ),
        (
            "qa",
            4,
            "기존 논문 대비 카메라, 렌즈, 촬영 거리, 촬영 각도, 대상 물체, 조명 등 어떠한 실험 조건을 변경하여 테스트하였는가?",
            "카메라·거리·각도·대상 물체 4개 조건 변경 테스트 수행(조명 변수 비교 미수행)",
            [
                ("카메라·렌즈", "Hikrobot 산업용 글로벌 셔터 카메라 + 12mm 렌즈"),
                ("촬영 거리", "Very Short(0.3~1.0m) 및 Short(1.5~3.0m) 총 8구간"),
                ("촬영 각도", "Pitch(-15°~+30° 4종) × Yaw(-30°~+30° 5종) 총 20개 매트릭스"),
                ("대상 물체·배경", "단색 흰색 파티션 배경 + 무텍스처 소형 박스(단일 / 다중 3개)"),
                ("조명", "일반 실내 고정 조명 사용(조명 변화별 비교 실험 미수행)"),
            ],
            None,
        ),
        (
            "qa",
            5,
            "각 실험 조건의 변화가 성능에 어떠한 영향을 미쳤는가?",
            "항목별 실험 조건 변화에 따른 성능 영향 및 주요 원인 분석(아래 표 참조)",
            [],
            tbl_25,
        ),
        # 1-4
        ("heading", h2_1_4),
        (
            "summary",
            [
                "원근 역투영 수식상 물체 길이 오차는 추정 깊이(Z) 오차에 비례해 간접 지표로 활용 가능하나, 경계 번짐(Edge Bleeding) 결합으로 직접 단정 불가",
                "1차 실험에서 카메라-물체 간 절대 거리 오차 별도 미산출(수동 정렬·배치 오차로 기존 데이터 재계산 한계)",
                "8×8 Zone ToF 결합 및 전경 우선 추출을 적용한 소규모 샘플(4장) 테스트에서 오차 절감 가능성 확인(정식 검증 필요)",
            ],
        ),
        (
            "qa",
            1,
            "현재 보고서에서 제시한 물체 크기 추정 오차율이 카메라와 촬영 객체 간 실제 거리 추정 성능을 판단할 수 있는 지표인가?",
            "직접 지표로 단정 불가하나, 정면 조건에서 간접 지표로 활용 가능",
            [
                ("실제 계산 수식", "Pᵢ = [((xᵢ + 0.5) - cₓ)·Zᵢ / fₓ, ((yᵢ + 0.5) - cᵧ)·Zᵢ / fᵧ, Zᵢ]ᵀ (i=1,2), 추정 길이 L_est = ‖P₁ - P₂‖₂"),
                ("역산 관계", "정면 평행 조건(Z₁ ≈ Z₂ = Z)에서 L_est / L_gt ≈ Z_est / Z_gt 성립 → Z_est ≈ Z_gt · (L_est / L_gt) 및 |Z_est - Z_gt|/Z_gt ≈ |L_est - L_gt|/L_gt 간접 추정 가능"),
                ("직접 판단 한계", "비수평 각도(Z₁ ≠ Z₂) 및 모서리 배경 번짐(Edge Bleeding) 시 ΔZ 오차 혼입으로 실제 거리 오차와 괴리 발생"),
            ],
            None,
        ),
        (
            "qa",
            2,
            "물체 자체의 크기 추정 오차율과 카메라에서 객체까지의 실제 거리 추정 오차율을 구분하여 검증하였는가?",
            "구분 검증 미수행(기존 데이터 기반 재계산 한계 존재)",
            [
                ("미수행 사유", "데이터 수집 시 레이저 거리 측정기를 사용했으나, 카메라-물체 간 절대 거리 정확도 별도 산출은 고려·진행하지 않음"),
                ("재계산 한계", "카메라 스탠드 육안 정렬 및 측정기·스탠드 배치 오차로 명목 촬영 거리 자체의 오차가 커 정밀 정렬 재수집 없이는 정확한 재계산 곤란"),
            ],
            None,
        ),
        (
            "qa",
            3,
            "이번 실험을 통해 확인한 기술적 한계와 개선 가능성은 무엇인가?",
            "초근접 스케일 붕괴·경계 번짐 한계 확인, 8×8 ToF 결합 기반 개선 가능성 확인",
            [
                ("한계 ① 초근접 스케일 이탈", "1.0m 이하 초근접, 단색·무텍스처 배경, 비수평 각도에서 Z축 절대 스케일 오차 급증"),
                ("한계 ② 모서리 경계 번짐", "측정 끝점(외곽선)에 배경 깊이가 혼입되는 Edge Bleeding으로 치수 오차 증폭"),
                ("한계 ③ 1D ToF 단일점 한계", "단일 기준점(1×1)만 제공해 객체·배경 혼재 장면에서 보정 정밀도 제한"),
                ("개선 가능성", "8×8 Zone ToF(VL53L5CX) 3D→2D 시차 정합 + RANSAC 국소 가중 + 전경 우선 추출(하위 20%) 적용 시 DA3 4장 샘플 평균 오차 23.72% → 6.73%(개별 3.69%) 감소 확인(전체 거리·다중 모델 정식 검증 필요)"),
            ],
            None,
        ),
        # =========================================================
        # 2. SW 기반 거리 추정 기술의 실용화 가능성
        # =========================================================
        ("heading", h1_2),
        (
            "summary",
            [
                "현행 순수 SW 단독 방식은 구간별 최저 평균 오차 약 16~17%(2.0m)로 목표 기준(5% 이내) 미달",
                "Jetson AGX Orin 기준 5% 오차와 5 FPS를 동시 충족하는 모델 부재",
                "단안 영상의 근본적 스케일 모호성 극복을 위해 ToF 등 독립 물리 거리 센서 결합 필수",
            ],
        ),
        (
            "qa",
            1,
            "현재까지의 실험 결과를 기반으로 SW만으로 당사가 요구하는 거리 추정 정확도를 확보할 수 있다고 판단하는가?",
            "확보 불가",
            [
                ("최적 구간 성능", "전체 구간 Depth Anything V3 41.32%, 2.0m 구간 ZoeDepth(ZoeD_NK) 16.09%·NDDepth(NDDepth_N) 17.14%"),
                ("목표 대비 괴리", "최저 평균 오차조차 16~17% 수준(전체 5% 이내 달성률 최대 14.46%, Short Range 최대 20.61%)으로 요구 기준(5%) 대폭 상회"),
            ],
            None,
        ),
        (
            "qa",
            2,
            "기존 AI 알고리즘의 추가 학습, 최적화 또는 별도의 거리 보정 알고리즘 개발을 통해 정확도를 개선할 수 있는가?",
            "개선 가능(단, 도메인 학습·최적화는 현재 미수행으로 추후 정량 검증 필요)",
            [
                ("자체 실험 근거", "DA3 실측 K 적용 시 오차 감소(Track A 41.32% vs Track B 63.88%), UniDepthV2 실측 K+3D 포인트 결합 시 대폭 개선(Track C 67.23% vs Track A 130.68%)"),
                ("선행 문헌 근거", "Metric3D V2, ZoeDepth, HyDen 등에서 도메인 파인튜닝 및 아키텍처 개선을 통한 오차 절감 보고"),
                ("현황 한계", "실제 산업 현장 특화 학습 및 경량화 최적화는 아직 미수행 → 정량 개선 폭은 추후 검증 필요"),
            ],
            None,
        ),
        (
            "qa",
            3,
            "당사의 산업용 카메라와 실제 작업 환경에 특화된 학습을 진행한다면 어느 정도의 성능 개선을 기대할 수 있는가?",
            "유의미한 오차 절감 기대 가능하나 5% 이내 진입 정량 단정 불가",
            [
                ("문헌 참고치", "데이터셋 특화 파인튜닝 시 Metric3D V2 깊이 오차 기준선 대비 상대적 약 15~25% 감소"),
                ("한계 판단", "현행 오차(17~40%대)에서 5% 이내 진입에는 훨씬 큰 개선이 필요하며, 실제 수치는 독립 현장 데이터 평가 전 단정 불가"),
            ],
            None,
        ),
        (
            "qa",
            4,
            "목표 오차율 5% 이내 및 처리 속도 5 FPS를 동시에 달성할 가능성이 있는가?",
            "Jetson AGX Orin 실측 기준 동시 충족 구성 부재(보조 센서 결합 없이 미입증)",
            [
                ("5 FPS 이상 대역", "UniDepthV2(vits14 Track C) 5.98 FPS(167.22ms)이나 Short Range 오차 55.75%(전체 113.91%)"),
                ("준실시간 대역", "Metric3D_V2(vit_small) 4.79 FPS(오차 43.23%), UniDepthV2(vitb14 Track C) 4.01 FPS(오차 34.32%)"),
                ("고정확도 대역", "NDDepth(1.04 FPS, 26.35%), ZoeDepth(0.99 FPS, 25.88%) — 약 1 FPS 수준"),
                ("개선 여지", "FP16/TensorRT 경량화·해상도 조정으로 속도 향상 가능하나, 보조 센서 없이 5%·5 FPS 동시 달성 미입증(상세 아래 표 참조)"),
            ],
            tbl_44,
        ),
        (
            "qa",
            5,
            "실험실 환경이 아닌 실제 산업 및 용접 현장에서도 적용 가능한 기술인가?",
            "현 단계 검증 미완료(실제 용접 현장 즉시 적용 불가)",
            [
                ("실험실 한계", "통제 환경에서도 초근접(0.3~1.0m) 최고 성능 모델(DA3 Track A) 평균 오차 64.32%(0.3m 98.03% ~ 1.0m 54.42%)"),
                ("현장 가혹 변수", "아크 빛(Arc glare), 흄·연기(Smoke), 금속 난반사, 진동, 가려짐(Occlusion) 등 미검증 변수 다수 → 현장 대표 데이터 실증 선행 필수"),
            ],
            None,
        ),
        (
            "qa",
            6,
            "SW만으로 목표 성능 달성이 어렵다면 그 이유가 추가적인 기술개발로 극복할 수 있는 문제인지, 단안 카메라 방식의 근본적인 기술적 한계인지?",
            "기술적 요인과 단안 카메라의 근본적 기하 한계가 복합된 문제",
            [
                ("기술적 개선 가능 영역", "카메라 캘리브레이션 및 도메인 특화 학습을 통한 체계적 편향(Bias) 오차 축소"),
                ("근본적 한계", "물리적 스케일 기준 없이 단일 2D 영상만으로 절대 거리 유일 결정 불가(상이한 거리·크기 물체의 동일 픽셀 투영 모호성)"),
            ],
            None,
        ),
        (
            "qa",
            7,
            "최종적으로 SW 기반 기술의 실용화 가능 여부에 대한 연구진의 기술적 판단과 근거를 요청함.",
            "순수 SW 단독 방식 실용화 불가 판단 → ToF 보조 센서 실시간 결합 아키텍처 전환 타당",
            [
                ("판단 근거 ① 정확도 미달", "7종 정량 검증 최저 구간 오차 16~17%로 요구 기준(5% 이내) 미충족"),
                ("판단 근거 ② 속도·한계", "속도-정확도 트레이드오프 및 단안 카메라의 근본적 스케일 모호성 존재"),
                ("권고 방향", "기하 규격 고정 환경이 아닌 일반 산업 현장에서 5% 신뢰성 확보를 위해 독립 거리 센서(ToF) 실시간 결합 필수"),
            ],
            None,
        ),
        # =========================================================
        # 3. ToF 센서 도입 목적 및 향후 테스트 방향
        # =========================================================
        ("heading", h1_3),
        ("heading", h2_3_1),
        (
            "summary",
            [
                "단안 AI 단독 추론 시 발생하는 초근접 Z축 스케일 붕괴 보정을 위해 저비용·고효율 기준 센서로 ToF(1D, 8×8) 선정",
                "현재 상시 장착 기반 실시간 스케일 보정 성능 검증을 우선 진행 중",
            ],
        ),
        (
            "qa",
            1,
            "기존 AI 알고리즘의 성능 검증 결과를 기반으로 ToF 센서를 도입하려는 구체적인 이유는 무엇인가?",
            "단독 검증 오차 초과 해결 및 비용·연동 효율이 우수한 보조 센서 확보 목적",
            [
                ("도입 배경", "기존 AI 단독 검증 결과 요구 수준(오차 5% 이내) 대비 높은 오차 발생"),
                ("후보 센서 비교(4종)", "IR 패턴 프로젝터(고비용 제외), IMU(카메라 이동 전제로 고정형 부적합 제외) → 1D 레이저 거리계·멀티존 ToF 선정"),
                ("최종 선정", "비용 효율성·하드웨어 연동 용이성이 높은 1D ToF 및 8×8 Zone ToF 채택(※ 타 센서 장비 지원 시 추가 비교 실험 가능)"),
            ],
            None,
        ),
        (
            "qa",
            2,
            "ToF 센서를 통해 해결하고자 하는 기술적 문제는 무엇인가?",
            "단안 AI의 절대 스케일 모호성 및 초근접(0.3~1.0m) Z축 스케일 붕괴 문제 해결",
            [],
            None,
        ),
        (
            "qa",
            3,
            "ToF 센서의 실제 거리 측정값을 활용하여 AI 알고리즘의 거리 추정 정확도를 개선하려는 것인가?",
            "그렇음 — AI 상대 깊이 구조와 ToF 절대 거리 기준점(Anchor) 결합",
            [
                ("역할 분담", "AI 알고리즘은 영상 전체의 고밀도 상대 깊이 구조 추론, ToF 센서는 실측 절대 거리(Z축) 기준점 제공"),
                ("개선 방식", "ToF 실측 Z값으로 AI 깊이 맵 전체 스케일을 보정하여 거리 추정 정확도 향상"),
            ],
            None,
        ),
        (
            "qa",
            4,
            "ToF 센서를 AI 학습 및 초기 보정 목적으로만 활용하려는 것인가, 아니면 최종 제품에도 상시 장착하여 실시간으로 활용하려는 것인가?",
            "상시 장착 실시간 보정 우선 검증 후, 초기 보정 전용 방식 효율성 추가 검토",
            [
                ("현재 검증", "상시 장착 기준 실시간 스케일 보정 성능 검증 우선 수행"),
                ("향후 검토", "검증 결과에 따라 상시 장착형과 초기 캘리브레이션 보정 전용 방식의 적용 효율성 비교 판단 예정"),
            ],
            None,
        ),
        # 3-2
        ("heading", h2_3_2),
        (
            "summary",
            [
                "ToF 절대 Z축 기준값과 AI 깊이 맵 결합 소규모 샘플 테스트(4장)에서 평균 오차 23.72% → 6.73% 절감 확인",
                "외부 파라미터 정합 고도화 및 전체 데이터셋·다중 알고리즘 정식 검증을 통해 5% 이내 진입 가능성 검토 중",
            ],
        ),
        (
            "qa",
            1,
            "ToF 센서와 AI 알고리즘을 결합할 경우 예상되는 거리 추정 정확도는 어느 정도인가?",
            "소규모 샘플(4장) 기준 6~10%대 절감 확인, 정합 고도화 시 5% 이내 진입 기대(정식 검증 필요)",
            [
                ("1D ToF 샘플(4장, DA3)", "미보정 21.42% → Scale 보정+전경 추출 10.62%(2/4장 5% 미만: 1.92%, 4.04%)"),
                ("8×8 ToF 샘플(4장, DA3)", "미보정 23.72% → Scale+전경 추출+RANSAC 국소 가중 6.73%(최대 9.95%, 개별 3.69%)"),
                ("기대 및 한계", "외부 파라미터 미세 정합·보정 고도화 시 5% 이내 진입 기대되나, 소규모·단일 모델 결과이므로 대규모·다중 알고리즘 정식 검증 후 확정 필요"),
            ],
            None,
        ),
        (
            "qa",
            2,
            "1D ToF 센서와 8×8 Zone ToF 센서를 각각 검증하는 목적은 무엇인가?",
            "단일 기준점(1D) 대비 다중 공간 분포(8×8) 보정 정밀도·효율 비교 검증 목적",
            [
                ("1D ToF (VL53L1X)", "저비용 단일 기준점(Spot) 보정 효율 확인 — 단, 모델 상대 깊이 출력 형식에 따라 비측정 영역 정밀 추정 한계 가능"),
                ("8×8 Zone ToF (VL53L5CX)", "64개 다중 영역 공간 분포 거리 제공으로 1D 대비 높은 보정 정밀도 기대"),
                ("적용된 센서 기반 깊이 보정 방식 (MDV/calibrators 구현 기준)", "아래 4단계 파이프라인 적용"),
                ("◦ 1) 3D→2D 시차 정합 및 ROI 추출: 유효 상태·거리(0.04~4.0m) 필터링 후 외부 오프셋(dx, dy, dz)·회전(pitch, yaw, roll) 반영 투영, 존 ROI 중심부(1D 60%, 8×8 80%) AI 깊이 중앙값(d_mono)과 Z_tof 매칭"),
                ("◦ 2) 1D ToF 보정: 단일 배율 스케일 보정(scale: s = Z_tof / d_mono, D_cal = s·D_mono) 적용(DA2 등 역깊이 모델은 역수 정렬 inv_affine 적용)"),
                ("◦ 3) 8×8 Zone ToF 보정: 유효 존(약 33~36존) 기반 ① 전역 Scale-only(median), ② Huber-IRLS Robust Affine(분산 부족·s≤0 시 Scale 폴백), ③ 1D RANSAC(±12%) 이상치 제거+타깃 근접 가우시안 가중(σ=0.20·W) 국소 보정 비교"),
                ("◦ 4) 경계 번짐(Edge Bleeding) 완화: 측정 끝점 국소 패치 하위 20% 백분위수 추출(foreground 모드) 병행"),
            ],
            None,
        ),
        (
            "qa",
            3,
            "ToF 센서가 직접 측정하지 않는 영상 내 다른 영역에 대해서도 정확한 거리 추정이 가능한가?",
            "가능 — ToF 절대 스케일 보정 계수를 영상 전체 AI 깊이 맵에 적용",
            [
                ("동작 원리", "ToF 센서가 영상 전체 Z축 절대 스케일 기준값 산출 → 비측정 영역은 AI 고해상도 깊이 추론 결과를 보정 스케일로 변환하여 거리 산출"),
            ],
            None,
        ),
        (
            "qa",
            4,
            "ToF 센서만 사용하는 방식 대비 AI 알고리즘을 함께 사용함으로써 얻을 수 있는 기술적 이점은 무엇인가?",
            "저해상도 ToF의 공간 해상도 한계 극복 및 고밀도 3D 계측 동시 달성",
            [
                ("ToF 단독 한계", "저해상도(1D, 8×8) 센서 단독으로는 물체 정밀 경계 및 다수 픽셀 거리 파악 불가"),
                ("AI 결합 이점", "고밀도(Dense) 3D 깊이 정보 확보, 객체 모서리·치수 계측 및 전체 거리 추정 정확도 동시 향상"),
            ],
            None,
        ),
        (
            "qa",
            5,
            "ToF 센서를 적용하더라도 목표 정확도 및 처리 속도를 확보하지 못할 경우 대안은 무엇인가?",
            "타 사양 보조 센서 검증 및 대상 환경 특화 모델 튜닝·경량화 순차 검토",
            [
                ("대안 ①", "타 사양 보조 거리 센서 추가 도입 및 비교 검증"),
                ("대안 ②", "대상 환경·초근접 구간 특화 AI 모델 파인튜닝 및 추론 경량화(FP16/TensorRT 등) 적용"),
            ],
            None,
        ),
        # 3-3
        ("heading", h2_3_3),
        (
            "summary",
            [
                "현행 저해상도 ToF 단독 측정 불가 → SW·HW 실시간 결합 방식 중심으로 테스트 진행",
                "기존 SW 단독 방식(기준선)과 SW·HW 결합 방식을 동일 조건·평가 기준으로 정량 비교 검증 수행",
            ],
        ),
        (
            "qa",
            1,
            "향후 진행할 테스트는 기존 AI 알고리즘(SW)과 ToF 센서(HW)를 결합하여 진행하는 것인가, 아니면 ToF 센서(HW)만을 단독으로 검증하는 것인가?",
            "기존 AI(SW) + ToF(HW) 실시간 결합 방식으로 진행(HW 단독 검증 제외)",
            [
                ("제외 사유", "현행 저해상도(1D, 8×8) ToF 센서는 물체 치수·전 영역 계측 단독 수행 불가"),
            ],
            None,
        ),
        (
            "qa",
            2,
            "HW 단독 테스트라면 센서 자체의 측정 성능을 확인하기 위한 기초 검증인지, SW 기반 거리 추정 기술을 대체하기 위한 검증인지?",
            "HW 단독 테스트 미수행 — 현행 ToF는 SW 대체용이 아닌 절대 스케일 보정 보조 센서",
            [],
            None,
        ),
        (
            "qa",
            3,
            "SW와 HW를 결합하는 테스트라면 구체적으로 어떠한 방식으로 AI 알고리즘과 센서 데이터를 결합할 계획인가?",
            "3D→2D 시차 정합 ROI 매칭 + Scale/Affine/RANSAC 보정 + 전경 우선 추출 결합",
            [
                ("결합 절차", "외부 파라미터 기반 ToF 존 이미지 투영 → ROI 내 AI 깊이 중앙값과 센서 Z값 매칭 → 보정 모델 적용(세부 로직 3-2항 Q2 참조)"),
            ],
            None,
        ),
        (
            "qa",
            4,
            "기존 SW 단독 방식, HW 단독 방식, SW·HW 결합 방식에 대해 동일한 실험 조건 및 평가 기준으로 성능을 비교할 계획이 있는가?",
            "SW 단독(기준선)과 SW·HW 결합(주력) 동일 조건 비교 진행(HW 단독 제외, 아래 표 참조)",
            [],
            tbl_73,
        ),
        (
            "qa",
            5,
            "각 방식에 대한 거리 추정 정확도, 처리 속도, 측정 가능 범위 및 실제 산업 현장 적용 가능성을 비교할 수 있는가?",
            "SW 단독 vs SW·HW 결합 간 정량 비교 가능(단, 현 단계 즉시 현장 적용은 보정 고도화 선행 필요)",
            [
                ("정량 비교 항목", "거리 추정 정확도(MAPE), 처리 속도(FPS), 측정 가능 범위 동일 기준 비교 가능"),
                ("현장 적용성 판단", "현장별 요구 기준에 따라 상이하나, 5% 미만 목표 기준 현 단계 즉시 적용 가능성 낮음 → 보정 고도화·정식 검증 필요"),
            ],
            None,
        ),
        (
            "qa",
            6,
            "HW 단독 방식으로 목표 성능을 충족할 경우에도 AI 알고리즘을 결합해야 하는 기술적 이유가 있는가?",
            "현행 저해상도 ToF 단독 계측 불가 → 객체 영역 인식·고밀도 깊이 추정을 위해 AI 결합 필수",
            [],
            None,
        ),
        (
            "qa",
            7,
            "향후 테스트별 목적, 예상 결과, 성능 평가 기준 및 세부 일정을 어떻게 수립하고 있는가?",
            "5번 항목의 개발 방향별 검증 계획 및 최종 권고안(1~3단계 로드맵)에 통합 제시",
            [],
            None,
        ),
        # =========================================================
        # 4. HW 센서 기반 기술의 확장 가능성
        # =========================================================
        ("heading", h1_4),
        (
            "summary",
            [
                "현행 ToF+AI 결합 기술은 절대 거리 측정 및 단일 시점 기준 객체 치수·표면 형상 재구성까지 확장 가능",
                "로봇 용접급 고정밀 3D 스캐닝은 입력 해상도 한계 및 고사양 GPU(VRAM) 비용 이슈로 상용 스캐너 대비 경제성(ROI) 검토 선행 필요",
            ],
        ),
        (
            "qa",
            1,
            "HW 센서를 활용하는 최종 목적이 단순한 절대 거리 측정인가?",
            "1차 주된 목적은 절대 거리 측정 정확도 확보, 향후 치수·3D 형상 확장성 병행 검토",
            [],
            None,
        ),
        (
            "qa",
            2,
            "영상 내 여러 지점의 거리 정보를 산출하여 객체의 표면 형상 및 3차원 좌표를 생성할 수 있는가?",
            "가능 — 보정된 깊이 맵과 카메라 K 기반 다지점 3차원 좌표(X, Y, Z) 및 가시 영역 표면 형상 생성",
            [],
            None,
        ),
        (
            "qa",
            3,
            "거리 정보를 기반으로 객체의 가로, 세로, 높이, 굴곡 및 표면 형상 등을 재구성할 수 있는가?",
            "가로·세로·높이 치수 재구성 가능, 미세 굴곡·초정밀 표면 복원은 한계 존재",
            [
                ("치수 재구성", "영상 내 다지점 3D 좌표 기반 객체 가로·세로·높이 치수 산출 가능"),
                ("미세 굴곡 한계", "일부 알고리즘에서 지원하나 현재 검증 범위 미포함으로 정밀도 판별 불가"),
                ("해상도 제약", "AI 모델 저해상도 입력 제한에 따른 다운스케일 처리 및 출력 해상도 저하로 초정밀 형상 복원 한계"),
            ],
            None,
        ),
        (
            "qa",
            4,
            "ToF 센서와 AI 알고리즘을 결합하여 3D Point Cloud 또는 3D 형상 데이터를 생성할 수 있는가?",
            "생성 가능(단, 초정밀 Point Cloud 구성 및 고해상도 추론 시 VRAM 비용 이슈 존재)",
            [
                ("생성 여부", "보정 깊이 맵 역투영을 통한 3D Point Cloud 및 기본 형상 데이터 생성 가능"),
                ("고해상도 제약", "입력 해상도 제한으로 초정밀 복원 곤란, 고해상도 추론 시 요구 VRAM 급증 → 하드웨어 비용 대비 효율성 검토 필요"),
            ],
            None,
        ),
        (
            "qa",
            5,
            "현재 검토 중인 ToF 센서의 해상도와 정확도로 어느 정도 수준의 3D 형상 재구성이 가능한가?",
            "가시 영역(전면 표면) 기본 치수·형상 재구성 가능(구체 오차 수치는 정밀도 검증 후 확정)",
            [],
            None,
        ),
        (
            "qa",
            6,
            "카메라에서 보이는 객체의 표면만 재구성할 수 있는 것인지, 여러 시점의 데이터를 활용하여 객체 전체의 3D 형상 재구성까지 가능한 것인지?",
            "현 구성은 단일 시점 전면 표면만 복원 가능(전체 형상 복원에는 다중 시점 정합 등 추가 필요)",
            [
                ("현재 범위", "단일 카메라 시야에 촬영된 객체 전면 표면 재구성"),
                ("전체 복원 조건", "후면 포함 전체 3D 복원을 위해서는 다중 시점 정합(Multi-view Registration) 또는 별도 전체 형상 복원 AI 추가 필요"),
            ],
            None,
        ),
        (
            "qa",
            7,
            "3D 형상 재구성을 위해 현재 검토 중인 ToF 센서 외에 추가적인 HW 센서가 필요한가?",
            "현 단계 절대 거리 정확도(5% 이내) 확보 우선 → 보정 검증 완료 후 추가 센서 필요 여부 판단",
            [],
            None,
        ),
        (
            "qa",
            8,
            "향후 당사의 3D 스캐닝 및 로봇 용접 관련 제품에 적용할 수 있는 수준으로 기술 확장이 가능한가?",
            "기술적 확장 가능하나, 고성능 GPU 비용 대비 상용 3D 스캐너 경제성(ROI) 검토 선행 필수",
            [
                ("확장성", "절대 거리 보정 기반 3D 스캐닝·로봇 용접 응용 확장 자체는 기술적으로 가능"),
                ("경제성 이슈", "현세대 AI 고해상도 추론 요구 사양(고성능 GPU) 비용이 상용 3D 스캐너 구매 비용을 상회할 가능성 → ROI 검토 선행 필요"),
            ],
            None,
        ),
        # =========================================================
        # 5. 향후 연구개발 방향에 대한 종합 의견 요청
        # =========================================================
        ("heading", h1_5),
        (
            "summary",
            [
                "1차 SW 단독 검증 및 ToF 보정 소규모 샘플 테스트 결과 기반 5가지 개발 방향(①~⑤) 검토 완료",
                "현 단계 목표 오차율(5% 이내) 달성의 가장 현실적 대안: ④ HW 센서(8×8 Zone ToF) + AI 실시간 결합",
                "5 FPS 동시 달성 및 실제 산업·용접 현장 적용성 미검증 → 단기 정식 결합 검증 완료 후 제품화·3D 확장 단계적 결정 권고",
            ],
        ),
        (
            "section5_unified",
            [
                ("[질의 원문] ", "현재까지의 실험 결과를 바탕으로 아래 개발 방향별 기술적 실현 가능성, 예상 성능, 한계점, 추가 개발 기간 및 필요사항을 검토하여 연구진의 의견을 제시해 주기 바람.", True),
                ("", "  ① 카메라 영상 및 SW 알고리즘만을 활용한 거리 추정", False),
                ("", "  ② HW 센서를 학습 및 초기 보정용으로 활용한 SW 기반 거리 추정", False),
                ("", "  ③ HW 센서만을 활용한 단독 거리 측정", False),
                ("", "  ④ HW 센서와 AI 알고리즘을 실시간으로 결합한 거리 추정", False),
                ("", "  ⑤ HW 센서와 AI 알고리즘을 활용한 3D 형상 재구성", False),
                ("", "각 방식에 대한 구체적인 검증 계획과 연구진의 권고안을 요청함.", True),
            ],
            [
                (
                    "① 카메라 영상 및 SW 알고리즘만을 활용한 거리 추정",
                    "[실현 가능성: 낮음 · 5% 단독 불가]",
                    [
                        ("현황 및 예상 성능", "7종 검증 결과 Short Range(1.5~3.0m) 최저 오차 25.88%(2.0m 16.09%), 초근접(0.3~1.0m) 64.32% 이상으로 목표(5% 이내) 미달"),
                        ("한계점", "단안 카메라의 근본적 절대 스케일 모호성 및 초근접 오차 폭증 단독 극복 불가"),
                        ("추가 필요사항 및 개발 기간 판단", "현장 특화 대규모 데이터·파인튜닝 필요하나 5% 일관 보장 불확실 → 단독 개발 기간 산정·추진 비권고"),
                        ("구체적 검증 계획", "추가 단독 검증 미계획, SW·HW 결합 방식의 개선 폭 비교용 기준선(Baseline)으로만 유지"),
                    ],
                ),
                (
                    "② HW 센서를 학습 및 초기 보정용으로 활용한 SW 기반 거리 추정",
                    "[실현 가능성: 조건부 가능 · 고정 환경 한정]",
                    [
                        ("현황 및 예상 성능", "카메라 위치·작업 거리·조명·피사체 고정 환경에서 초기 캘리브레이션 및 파인튜닝 기준값 확보 수단으로 활용 가능"),
                        ("한계점", "작업 거리·환경 변경 시 스케일 재이탈 위험(주기적 재보정 필요), 실제 파인튜닝 성능 현재 미검증"),
                        ("추가 필요사항 및 개발 기간 판단", "초기 보정 파이프라인·현장 데이터 수집 선행 필요, 개발 기간은 대상 현장 조건 확정 후 산정"),
                        ("구체적 검증 계획", "고정 환경 적용 요구 시 초기 보정 후 거리·조명 변화에 따른 오차 드리프트 검증(현 단계 ④번 우선)"),
                    ],
                ),
                (
                    "③ HW 센서만을 활용한 단독 거리 측정",
                    "[실현 가능성: 불가 · 현행 ToF 센서 기준]",
                    [
                        ("현황 및 예상 성능", "현행 1D ToF(1×1) 및 8×8 Zone ToF(64존)는 저해상도 기준 센서로 단독 계측 수행 불가"),
                        ("한계점", "극저해상도로 물체 정밀 경계 인식 및 가로·세로 치수 계측 단독 수행 불가"),
                        ("추가 필요사항 및 개발 기간 판단", "고해상도 3D 스캐너·LiDAR·구조광 센서 전면 교체 필요 → 센서 선정·단가 검토 선행"),
                        ("구체적 검증 계획", "현행 저해상도 ToF 단독 검증 제외, 고해상도 3D 센서 도입·지원 결정 시 별도 비교 검증 검토"),
                    ],
                ),
                (
                    "④ HW 센서와 AI 알고리즘을 실시간으로 결합한 거리 추정",
                    "[실현 가능성: 높음 · ★ 1순위 권고안]",
                    [
                        ("현황 및 예상 성능", "8×8 Zone ToF + DA3 소규모 샘플(4장) 평균 오차 23.72% → 6.73%(개별 3.69%) 절감 확인"),
                        ("한계 및 미검증 사항", "전체 거리(0.3~3.0m)·다중 각도 정식 검증, 경량 모델 5 FPS 동시 달성 및 실제 산업·용접 현장 미검증"),
                        ("추가 필요사항 및 개발 기간 판단", "외부 파라미터 정밀 정합 고도화, 경량 모델(UniDepthV2 vits14/vitb14 등) 결합 검증 및 Jetson AGX Orin 최적화 필요(정식 검증 후 제품화 기간 확정)"),
                        ("구체적 검증 계획", "1단계 정합 고도화·전체 거리·경량 모델 5%/5 FPS 동시 정량 검증 → 2단계 Orin 최적화·현장 실증"),
                    ],
                ),
                (
                    "⑤ HW 센서와 AI 알고리즘을 활용한 3D 형상 재구성",
                    "[실현 가능성: 중장기 검토 과제]",
                    [
                        ("현황 및 예상 성능", "현 구성으로 단일 시점(전면 표면) 기준 3D Point Cloud 및 기본 치수 산출 가능"),
                        ("한계점", "AI 입력 해상도 제한으로 미세 굴곡·초정밀 복원 한계, 고해상도 추론 시 GPU 비용이 상용 스캐너 상회 가능, 전체 복원 시 다중 시점 정합 추가 필요"),
                        ("추가 필요사항 및 개발 기간 판단", "절대 거리 정확도 확보 후 다중 시점 정합·고해상도 인프라 검토 및 상용 스캐너 대비 ROI 검토 후 결정"),
                        ("구체적 검증 계획", "④번 1단계 5% 이내 확보 후 단일 시점 표면 복원 정밀도 측정 및 상용 3D 스캐너 대비 ROI 비교 검증"),
                    ],
                ),
            ],
            (
                "연구진 최종 권고안 및 단계별 종합 추진 계획",
                "[최종 권고: ④ HW + AI 실시간 결합 1순위 추진]",
                [
                    ("1단계 (단기 — 결합 검증)", "8×8 Zone ToF 외부 파라미터 정합 고도화 및 전체 거리(0.3~3.0m)·경량 모델 포함 실시간 결합 정량 검증(5% 이내·5 FPS 달성 확정)"),
                    ("2단계 (중기 — 현장 실증)", "1단계 통과 구성 대상 Jetson AGX Orin 추론 최적화(FP16/TensorRT 등) 및 실제 산업·용접 현장(반사·조명·아크·진동) 실증"),
                    ("3단계 (장기 — 제품화/확장)", "현장 실증 결과 기반 상시 장착형 제품 적용 여부 및 ⑤ 3D 형상 재구성 확장(상용 스캐너 대비 ROI 비교) 최종 결정"),
                ],
            ),
            tbl_95,
        ),
    ]

    # Clear body except sectPr
    for child in list(body):
        if child is not sectPr:
            body.remove(child)

    def append_el(el):
        if sectPr is not None:
            sectPr.addprevious(el)
        else:
            body.append(el)

    append_el(banner_tbl)
    append_el(make_spacer_p(answer_p_tpl, after_twips="100"))

    q_count = 0
    for item in sections:
        kind = item[0]
        if kind == "heading":
            append_el(item[1])
        elif kind == "summary":
            for p_s in make_summary_block(summary_p_tpl, item[1], summary_label_rPr, summary_body_rPr):
                append_el(p_s)
        elif kind == "qa":
            _, q_num, q_text, a_head, a_bullets, opt_tbl = item
            q_count += 1
            append_el(make_q_box(q_tbl_tpl, q_num, q_text, q_label_rPr, q_body_rPr))
            for p_a in make_a_block(
                answer_p_tpl, q_num, a_head, a_bullets, a_label_rPr, q_label_rPr, body_rPr, has_table=(opt_tbl is not None)
            ):
                append_el(p_a)
            if opt_tbl is not None:
                append_el(opt_tbl)
                append_el(make_spacer_p(answer_p_tpl, after_twips="120"))
        elif kind == "section5_unified":
            _, q_lines, cards, rec_card, opt_tbl = item
            q_count += 1
            append_el(make_unified_q_box(q_tbl_tpl, q_lines, q_label_rPr, q_body_rPr))
            p_ans_hdr = copy.deepcopy(summary_p_tpl)
            for ch in list(p_ans_hdr):
                if ch.tag != f"{W}pPr":
                    p_ans_hdr.remove(ch)
            pPr_ah = p_ans_hdr.find(f"{W}pPr")
            if pPr_ah is None:
                pPr_ah = etree.SubElement(p_ans_hdr, f"{W}pPr")
            sp_ah = pPr_ah.find(f"{W}spacing")
            if sp_ah is None:
                sp_ah = etree.SubElement(pPr_ah, f"{W}spacing")
            sp_ah.set(f"{W}before", "140")
            sp_ah.set(f"{W}after", "60")
            if pPr_ah.find(f"{W}keepNext") is None:
                etree.SubElement(pPr_ah, f"{W}keepNext")
            p_ans_hdr.append(make_run(summary_label_rPr, "[검토 답변]", color="1B365D", bold=True))
            append_el(p_ans_hdr)

            for c_title, c_badge, c_items in cards:
                for p_el in make_strategy_paragraphs(answer_p_tpl, c_title, c_badge, c_items, a_label_rPr, q_label_rPr, body_rPr):
                    append_el(p_el)
            append_el(make_spacer_p(answer_p_tpl, after_twips="60"))
            r_title, r_badge, r_items = rec_card
            append_el(make_recommendation_callout(q_tbl_tpl, r_title, r_badge, r_items, q_label_rPr, body_rPr))
            append_el(make_spacer_p(answer_p_tpl, after_twips="140"))
            if opt_tbl is not None:
                append_el(opt_tbl)
                append_el(make_spacer_p(answer_p_tpl, after_twips="120"))

    new_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
    with zipfile.ZipFile(DST_PATH, "w", zipfile.ZIP_DEFLATED) as zout:
        for fname, data in other_files.items():
            zout.writestr(fname, data)
        zout.writestr("word/document.xml", new_xml)

    print(f"SUCCESS: Rebuilt {DST_PATH} (bullet-point style, {q_count} Q&A blocks).")


if __name__ == "__main__":
    main()
