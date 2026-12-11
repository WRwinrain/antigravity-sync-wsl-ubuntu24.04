import copy
import zipfile
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"

SRC_PATH = "/home/winrain/.gemini/antigravity/brain/5607168d-3a11-436c-8052-82959c63452d/scratch/backup_v3_orig.docx"
DST_PATH = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v5.docx"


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


def make_summary_p(template_p, text, label_rPr, body_rPr):
    p = copy.deepcopy(template_p)
    for ch in list(p):
        if ch.tag != f"{W}pPr":
            p.remove(ch)
    pPr = p.find(f"{W}pPr")
    if pPr is not None:
        sp = pPr.find(f"{W}spacing")
        if sp is None:
            sp = etree.SubElement(pPr, f"{W}spacing")
        sp.set(f"{W}before", "60")
        sp.set(f"{W}after", "140")
    p.append(make_run(label_rPr, "[섹션 요약] ", color="1B365D", bold=True))
    p.append(make_run(body_rPr, text, color="1E293B", bold=False))
    return p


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
    # Remove hanging indent if any
    ind = pPr.find(f"{W}ind")
    if ind is not None:
        pPr.remove(ind)
    # Keep with next so question box stays with its answer
    if pPr.find(f"{W}keepNext") is None:
        etree.SubElement(pPr, f"{W}keepNext")

    p0.append(make_run(q_label_rPr, f"Q{q_num}. ", color="1B365D", bold=True))
    p0.append(make_run(q_body_rPr, q_text, color="1E293B", bold=True))
    return tbl


def make_a_p(template_p, a_num, a_text, a_label_rPr, body_rPr, after_twips="180"):
    p = copy.deepcopy(template_p)
    for ch in list(p):
        if ch.tag != f"{W}pPr":
            p.remove(ch)
    pPr = p.find(f"{W}pPr")
    if pPr is None:
        pPr = etree.SubElement(p, f"{W}pPr")
    sp = pPr.find(f"{W}spacing")
    if sp is None:
        sp = etree.SubElement(pPr, f"{W}spacing")
    sp.set(f"{W}before", "80")
    sp.set(f"{W}after", str(after_twips))
    sp.set(f"{W}line", "300")
    sp.set(f"{W}lineRule", "auto")
    ind = pPr.find(f"{W}ind")
    if ind is None:
        ind = etree.SubElement(pPr, f"{W}ind")
    ind.set(f"{W}left", "320")
    ind.set(f"{W}hanging", "320")

    p.append(make_run(a_label_rPr, f"A{a_num}. ", color="2563EB", bold=True))
    p.append(make_run(body_rPr, a_text, color="1E293B", bold=False))
    return p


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

    # Heading paragraph with subtle bottom rule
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

    # Bullet items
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
    """Subtle emphasized callout block for the final recommendation only (left navy bar + soft tint, no full box borders)."""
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

    # Reusable original elements (headers, banners, data tables, templates)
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

    # Data tables preserved verbatim
    tbl_9 = copy.deepcopy(orig_children[9])
    tbl_25 = copy.deepcopy(orig_children[25])
    tbl_44 = copy.deepcopy(orig_children[44])
    tbl_73 = copy.deepcopy(orig_children[73])
    tbl_95 = copy.deepcopy(orig_children[95])

    # Run style templates
    summary_label_rPr = get_first_rPr(orig_children[4], "1B365D")
    summary_body_rPr = get_first_rPr(orig_children[4], "1E293B")
    q_label_rPr = get_first_rPr(orig_children[6], "1B365D")
    q_body_rPr = get_first_rPr(orig_children[6], "1E293B")
    a_label_rPr = get_first_rPr(orig_children[6], "2563EB")
    body_rPr = get_first_rPr(orig_children[6], "1E293B")

    # Define sections with 1:1 Q&A items (optional table after specific answer)
    sections = [
        # =========================================================
        # 1. 기존 논문 및 AI 알고리즘 검증 관련
        # =========================================================
        ("heading", h1_1),
        ("heading", h2_1_1),
        (
            "summary",
            "사전 테스트에서 순수 단안 알고리즘만으로는 요구 정확도(5% 이내) 확보가 어렵고 하드웨어(HW) 보조 센서 도입이 필요할 것으로 예상하고 있었습니다. 본 과제 수행 시에는 논문상 정확도 수치보다 오픈소스 코드와 공개 가중치 기반의 알고리즘 실행 가능성을 주로 검토하여 7종을 선정·검증하였으며, 실성능 분석 결과 역시 SW 단독 적용의 한계를 확인하여 ToF 보조 센서 결합을 검토·테스트하고 있습니다. 아울러 기존 논문은 픽셀 단위 깊이 오차(AbsRel)를, 본 실험은 3D 역투영 기반 물체 길이 오차(MAPE)를 평가하였으므로 두 결과를 단순 직접 비교하는 데에는 한계가 있습니다.",
        ),
        (
            "qa",
            1,
            "이번에 검증한 7종의 AI 알고리즘은 기존 논문 및 공개 연구자료에서 어느 정도의 거리 추정 정확도를 보여주었는가?",
            "절대 스케일(Metric-scale) 모델과 상대 깊이(Relative-depth) 모델군 7종(세부 버전 포함 8종)은 기존 논문 기준 학습 환경과 동일한 In-domain 벤치마크(NYUv2, KITTI, UnrealStereo4K 등)에서 3.2~8.7%의 깊이 오차(AbsRel)를 기록했으나, 학습에 사용되지 않은 실내 환경(Zero-shot: SUN RGB-D, iBims-1, DIODE Indoor, ETH3D)에서는 6.3~43.6%의 오차율을 보임. 알고리즘별 논문 성능과 자체 실험 결과 요약은 아래 표와 같음.",
            tbl_9,
        ),
        (
            "qa",
            2,
            "기존 논문에서 제시한 성능과 이번 실험에서 기대했던 성능은 어느 정도였는가?",
            "기존 논문은 동일 도메인(In-domain) 3.2~8.7%, 미학습 실내(Zero-shot) 6.3~43.6% 수준의 깊이 오차(AbsRel)를 제시함. 다만 본 과제 수행 시에는 논문의 정확도 수치를 기준으로 기대 성능을 설정하기보다, 오픈소스 코드와 공개 가중치가 제공되어 재학습 없이 실제 실행 가능한 알고리즘을 주로 검토하여 7종을 선정함. 아울러 사전 테스트에서 순수 SW 방식의 정확도가 낮게 나타난 점을 바탕으로 HW 보조 센서 도입이 필요할 것으로 예상하고 있었으며, 본 실험은 산업용 카메라 환경에서의 알고리즘별 실성능 기준선(Baseline)과 HW 센서 결합 필요성을 정량 확인하는 데 중점을 두고 수행함.",
            None,
        ),
        (
            "qa",
            3,
            "기존 논문의 결과를 검토했을 때 당사가 요구하는 수준의 거리 추정 정확도를 확보할 수 있다고 판단하였는가?",
            "과제 수행 시 논문상 정확도 검토를 선행하여 달성 가능성을 판단하기보다, 알고리즘의 실제 실행 가능성을 우선 검토하여 검증 대상을 선정함. 또한 사전 테스트에서 결과가 낮게 나온 점을 바탕으로 순수 SW 단독만으로는 당사 요구 수준(오차율 5% 이내) 확보가 어렵고 HW 센서 도입이 필요할 것으로 예상하고 있었음. 이후 7종 알고리즘을 대상으로 본 검증을 수행한 결과에서도 SW 단독 적용의 한계가 확인되어, 현재는 ToF 보조 센서 도입 및 보정 방식을 테스트하고 있음.",
            None,
        ),
        # 1-2
        ("heading", h2_1_2),
        (
            "summary",
            "본 과제 수행 시에는 논문의 공개 정확도보다 오픈소스 코드 및 사전학습 가중치가 공개되어 재학습 없이 즉시 실행 가능한 알고리즘을 중심으로 선정하였으며, 일부 알고리즘(MetaDepth, Depth Anything 등)은 요청에 따라 포함했습니다. 논문 정확도 기반의 개선 가능성 사전 검토는 수행하지 않았으며, 사전 테스트에서 결과가 낮게 나온 점을 바탕으로 HW 센서 도입 필요성을 예상하고 알고리즘별 실성능 기준선(Baseline)과 처리 속도 특성을 파악하기 위해 실험을 수행했습니다.",
        ),
        (
            "qa",
            1,
            "기존 논문에서도 거리 추정 정확도가 낮았다면 해당 알고리즘을 선정하여 검증한 이유는 무엇인가?",
            "과제 수행 시 논문에서의 정확도보다는 오픈소스 코드와 공개 가중치가 존재하여 재학습 없이 바로 실행 가능한 알고리즘 실행 가능성을 주로 검토해 선정했으며, 일부 알고리즘(MetaDepth, Depth Anything 등)은 요청에 따라 검증 대상에 포함함.",
            None,
        ),
        (
            "qa",
            2,
            "당사의 산업용 카메라 및 촬영 환경에서는 기존 논문보다 성능이 개선될 가능성이 있다고 판단한 것인가?",
            "자체 검증을 위한 알고리즘 실행 가능성을 중심으로 선정했기 때문에 논문의 정확도를 기준으로 당사 환경에서의 개선 가능성을 사전 검토한 적은 없음. 다만 사전 테스트에서 결과가 낮게 나온 점을 바탕으로 SW 단독으로는 요구 정확도 확보가 어렵고 HW 센서 도입이 필요할 것으로 예상하고 있었음.",
            None,
        ),
        (
            "qa",
            3,
            "단순히 기존 알고리즘의 기술적 한계를 확인하기 위한 실험이었는가?",
            "단순한 기술적 한계 확인을 넘어 ① Jetson AGX Orin 타겟 보드 기준 추론 속도(FPS) 대비 정확도 트레이드오프 파악, ② 향후 ToF 센서 기반 절대 스케일 보정 파이프라인 설계 및 적용 대상 베이스 모델 선별을 위한 정량적 기준선(Baseline) 확보를 목적으로 수행함.",
            None,
        ),
        # 1-3
        ("heading", h2_1_3),
        (
            "summary",
            "공개 벤치마크 재구동은 수행하지 않았으나, 정면·근거리(2.0~3.0m) 구간의 물체 길이 오차(MAPE)를 깊이 오차(AbsRel)의 근사 상한으로 간접 비교한 결과 일부 모델(ZoeDepth 16.09%, NDDepth 17.14%, MetaDepth 22.39%)은 기존 논문의 실내 Zero-shot 범위(6~33%)에 근접한 수치를 보였습니다. 반면 1.5m 이하 초근접 구간에서는 수동 계측 기준값 세팅 오차와 초근접·단순 배경 도메인 격차가 복합 작용하여 오차가 크게 증가했습니다.",
        ),
        (
            "qa",
            1,
            "기존 논문에서 제시한 결과와 이번 실험 결과 간에 어느 정도의 차이가 발생하였는가?",
            "원근 역투영 수식상 카메라와 물체가 평행한 정면 구도(Z₁ ≈ Z₂)에서는 물체 길이 추정 오차율(MAPE)이 깊이 추정 오차율(AbsRel)에 근사하게 비례하므로, 자체 실험의 근거리(2.0~3.0m) 길이 오차를 깊이 오차(AbsRel)의 근사 상한(Upper Bound)으로 간접 비교함. 그 결과 ZoeDepth(ZoeD_NK, 2.0m 16.09%), NDDepth(NDDepth_N, 2.0m 17.14%), MetaDepth(3.0m 22.39%)는 기존 논문의 실내 Zero-shot 범위(11.9~33.1%)와 유사한 대역에 위치함. 반면 Depth Anything V3(Short Range 31.39%, 정면 Pitch 0°/Yaw 0° 전체 30.89%)는 논문 Zero-shot(10.5~12.8%) 대비 약 +20%p 이상 괴리가 발생했고, Metric3D v2(초점거리 변환 민감도로 일부 백본 발산) 및 PatchRefiner V2(실외 전용 모델, 334.14%)도 큰 격차를 보임.",
            None,
        ),
        (
            "qa",
            2,
            "기존 논문과 동일하거나 유사한 실험 환경에서 해당 성능이 재현되는지 검증하였는가?",
            "공개 벤치마크(NYUv2, KITTI 등) 자체를 재구동하여 논문 성능을 동일 환경에서 재현 검증하지는 않았음. 당사 산업용 카메라 환경의 근거리 길이 오차(MAPE)를 통해 간접 비교만 수행했으며, 이 수치에는 모서리 깊이 번짐(Edge Bleeding)과 수동 세팅 오차가 포함되어 있어 논문 AbsRel과의 1:1 동등 재현 검증으로 단정할 수는 없음.",
            None,
        ),
        (
            "qa",
            3,
            "기존 논문에서는 좋은 성능을 보였으나 당사의 실험에서는 낮은 성능을 보였다면 그 원인은 무엇인가?",
            "1차 실험에서 오차가 높게 나타난 원인은 보급형 수동 계측 도구(레이저 측정기·줄자·각도기·자 등) 및 육안 정렬에 따른 기준값 세팅 오차와 더불어, 일반 모델의 학습 환경과 다른 초근접·단순 배경 조건이 복합적으로 작용한 것으로 분석됨. 구체적으로는 ① 공개 벤치마크와 다른 산업용 카메라 내부 파라미터(K)·렌즈 화각 차이, ② 바닥 소실선·가구 등 원근 시각 단서가 부재한 단색 배경 구도, ③ 1.0m 이하 초근접 촬영 시 모델의 근거리 깊이 하한 이탈이 겹치면서 Z축 절대 스케일 오차가 크게 확대됨.",
            None,
        ),
        (
            "qa",
            4,
            "기존 논문 대비 카메라, 렌즈, 촬영 거리, 촬영 각도, 대상 물체, 조명 등 어떠한 실험 조건을 변경하여 테스트하였는가?",
            "공개 벤치마크 대비 ① 카메라·렌즈(Hikrobot 산업용 글로벌 셔터 + 12mm 렌즈), ② 촬영 거리(Very Short 0.3~1.0m 및 Short 1.5~3.0m 총 8구간), ③ 촬영 각도(Pitch -15°~+30° 4종 × Yaw -30°~+30° 5종, 총 20개 매트릭스), ④ 대상 물체·배경(단색 흰색 파티션 배경 + 무텍스처 소형 박스 단일/다중 3개) 조건을 변경하여 테스트함. 단, 조명 조건은 일반 실내 고정 조명을 사용했으며 조명 변화에 따른 별도 비교 실험은 수행하지 않음.",
            None,
        ),
        (
            "qa",
            5,
            "각 실험 조건의 변화가 성능에 어떠한 영향을 미쳤는가?",
            "각 실험 조건 변화에 따른 구체적 성능 영향 및 주요 원인 분석은 아래 표와 같음.",
            tbl_25,
        ),
        # 1-4
        ("heading", h2_1_4),
        (
            "summary",
            "원근 역투영 수식상 물체 길이 오차는 추정 깊이(Z) 오차에 비례하므로 간접적으로 거리 스케일 정확도를 반영하나, 모서리 깊이 번짐(Edge Bleeding) 오차가 결합되므로 직접 거리 오차와 치수 오차의 분리 검증이 필요합니다. 기존 1차 실험에서는 카메라-물체 간 절대 거리 오차를 별도 산출하지 않았으며, 확인된 한계(초근접 스케일 붕괴, 경계 번짐)는 8×8 Zone ToF 결합 및 전경 우선 추출을 적용한 소규모 샘플(4장) 테스트에서 오차 절감 가능성을 확인했습니다.",
        ),
        (
            "qa",
            1,
            "현재 보고서에서 제시한 물체 크기 추정 오차율이 카메라와 촬영 객체 간 실제 거리 추정 성능을 판단할 수 있는 지표인가?",
            "직접 지표로 단정하기는 어려우나 간접 지표로 활용할 수 있음. 본 지표는 깊이 맵과 카메라 내부 파라미터(K)를 이용해 이미지 내 두 픽셀 좌표 (x₁, y₁), (x₂, y₂)를 3차원 좌표로 역투영한 뒤 두 점 간 직선거리(물체 크기)를 산출함.\n"
            "  • 실제 계산 수식: Pᵢ = [((xᵢ + 0.5) - cₓ)·Zᵢ / fₓ, ((yᵢ + 0.5) - cᵧ)·Zᵢ / fᵧ, Zᵢ]ᵀ (i=1,2), 물체 추정 길이 L_est = ‖P₁ - P₂‖₂\n"
            "  • 역산 관계: 카메라와 물체가 평행한 정면 조건(Z₁ ≈ Z₂ = Z)에서는 L_est ≈ Z_est · √(((x₂ - x₁)/fₓ)² + ((y₂ - y₁)/fᵧ)²)이므로, 동일 픽셀·카메라 조건에서 L_est / L_gt ≈ Z_est / Z_gt가 성립함. 즉, 역으로 추정 거리 Z_est ≈ Z_gt · (L_est / L_gt) 및 거리 오차율 |Z_est - Z_gt| / Z_gt ≈ |L_est - L_gt| / L_gt로 간접 추정이 가능함.\n"
            "  • 다만 촬영 각도가 기울어지거나(Z₁ ≠ Z₂) 물체 모서리에서 배경 깊이가 섞이는 경계 번짐(Edge Bleeding)이 발생하면 ΔZ 오차가 추가되므로, 물체 크기 오차율만으로 실제 거리 정확도를 직접 단정하기는 어려움.",
            None,
        ),
        (
            "qa",
            2,
            "물체 자체의 크기 추정 오차율과 카메라에서 객체까지의 실제 거리 추정 오차율을 구분하여 검증하였는가?",
            "구분하여 검증하지 않음. 데이터 수집 시 레이저 거리 측정기로 촬영 거리를 측정하면서 데이터를 수집하기는 했으나, 카메라와 물체 간의 절대 거리 추정 정확도에 대한 별도 계산은 고려하지 않아 진행하지 않음. 특히 카메라 스탠드의 육안 정렬과 레이저 측정기·스탠드 간 배치 문제로 인해 기존 촬영 거리의 실측값 자체에 오차가 클 것으로 판단되므로, 정밀 정렬 환경에서 데이터를 재수집하지 않는 한 기존 데이터만으로 거리 오차를 정확히 다시 계산하기는 어려움.",
            None,
        ),
        (
            "qa",
            3,
            "이번 실험을 통해 확인한 기술적 한계와 개선 가능성은 무엇인가?",
            "확인된 기술적 한계와 개선 가능성은 다음과 같음.\n"
            "  • 기술적 한계: ① 순수 단안 AI 모델은 1.0m 이하 초근접 구간에서 Z축 절대 스케일이 크게 이탈하며, 단색·무텍스처 배경 및 비수평 촬영 각도에서 오차가 확대됨. ② 물체 외곽선(측정 끝점)에서 배경 깊이가 혼입되는 모서리 경계 번짐(Edge Bleeding)으로 인해 치수 오차가 증폭됨. ③ 1D ToF는 단일 기준점(1×1)만 제공하므로 객체와 배경이 혼재된 장면에서 보정 정밀도에 한계가 있음.\n"
            "  • 개선 가능성: 8×8 Zone ToF(VL53L5CX)의 다중 거리 정보와 3D→2D 시차 정합, RANSAC 기반 이상치 제거 + 타깃 근접 국소 가중 보정, 모서리 전경 우선 깊이 추출(하위 20% 백분위수)을 결합한 기초 샘플 테스트(Depth Anything 3 기준 4장)에서 평균 오차가 23.72%에서 6.73%로 감소(개별 샘플 3.69% 확인)하여 유의미한 개선 가능성을 확인함. 다만 소규모 샘플 기반 결과이므로 전체 거리·다중 알고리즘 대상 정식 검증이 추가로 필요함.",
            None,
        ),
        # =========================================================
        # 2. SW 기반 거리 추정 기술의 실용화 가능성
        # =========================================================
        ("heading", h1_2),
        (
            "summary",
            "현행 순수 SW 단독 파이프라인은 거리 구간별 최저 평균 오차가 약 16~17% 수준(2.0m 구간)으로 목표 기준(5% 이내)을 충족하지 못하며, Jetson AGX Orin 환경에서 5% 오차와 5 FPS를 동시에 만족하는 모델도 부재합니다. 단안 이미지의 근본적인 스케일 모호성 한계를 극복하기 위해서는 독립적인 물리 거리 기준(ToF 센서) 결합이 필수적입니다.",
        ),
        (
            "qa",
            1,
            "현재까지의 실험 결과를 기반으로 SW만으로 당사가 요구하는 거리 추정 정확도를 확보할 수 있다고 판단하는가?",
            "불가능함. 캘리브레이션된 Hikrobot 산업용 카메라 기반 실험에서 전체 구간은 Depth Anything V3(41.32%), 2.0m 구간은 ZoeDepth(ZoeD_NK, 16.09%)·NDDepth(NDDepth_N, 17.14%)가 가장 우수했으나, 거리 구간별 최저 평균 오차조차 약 16~17% 수준(전체 구간 KPI 5% 이내 달성률 최대 14.46%, Short Range 최대 20.61%)으로 요구 기준인 5%를 크게 상회함.",
            None,
        ),
        (
            "qa",
            2,
            "기존 AI 알고리즘의 추가 학습, 최적화 또는 별도의 거리 보정 알고리즘 개발을 통해 정확도를 개선할 수 있는가?",
            "개선 가능함. 자체 실험 결과 Depth Anything V3는 실측 카메라 내부 파라미터(K) 적용 시(Track A 41.32% vs 추정 K Track B 63.88%) 정확도가 향상되었으며, UniDepthV2는 실측 K와 3D 포인트 출력을 함께 적용했을 때(Track C 67.23% vs Track A 130.68%) 큰 폭의 오차 감소를 보임. 또한 선행 연구 문헌(Metric3D V2, ZoeDepth, HyDen 등)에서도 도메인 파인튜닝과 아키텍처 개선을 통해 오차율을 낮출 수 있음이 보고됨. 다만 실제 산업 환경 특화 학습 및 경량화 최적화는 본 연구에서 아직 수행하지 않았으므로 정량적 개선 폭은 추후 검증이 필요함.",
            None,
        ),
        (
            "qa",
            3,
            "당사의 산업용 카메라와 실제 작업 환경에 특화된 학습을 진행한다면 어느 정도의 성능 개선을 기대할 수 있는가?",
            "문헌 분석 기준 데이터셋 특화 파인튜닝은 Metric3D V2의 깊이 오차를 기준선 대비 상대적으로 약 15~25% 감소시킴. 당사 Hikrobot 카메라 및 작업 환경(거리·각도·피사체·조명)에 특화된 학습을 수행하면 유의미한 성능 향상이 기대되나, 현행 오차(17~40%대)에서 5% 이내로 진입하기 위해서는 훨씬 큰 폭의 개선이 필요하며, 실제 개선 수치는 독립적인 산업 현장 테스트 데이터 평가 전까지 정량적 단정이 어려움.",
            None,
        ),
        (
            "qa",
            4,
            "목표 오차율 5% 이내 및 처리 속도 5 FPS를 동시에 달성할 가능성이 있는가?",
            "타겟 하드웨어(Jetson AGX Orin) 실측 결과, 속도와 정확도 간 명확한 트레이드오프가 확인되어 두 조건을 동시에 충족한 구성은 없음. 5 FPS 이상 대역에서는 UniDepthV2(vits14 Track C)가 5.98 FPS(167.22ms)로 목표 속도를 충족했으나 Short Range 오차가 55.75%(전체 113.91%)에 달했고, Metric3D_V2(vit_small)는 4.79 FPS(208.97ms)에 오차 43.23%, UniDepthV2(vitb14 Track C)는 4.01 FPS(249.54ms)에 오차 34.32%를 기록함. 반면 Short Range 정확도가 가장 높은 NDDepth(1.04 FPS, 26.35%)와 ZoeDepth(0.99 FPS, 25.88%)는 약 1 FPS 수준에 머뭄. 경량화(FP16/TensorRT) 및 해상도 조정을 통한 속도 개선 여지는 있으나, 전체 파이프라인 기준 5% 오차와 5 FPS의 동시 달성은 보조 센서 결합 없이는 입증되지 않음.",
            tbl_44,
        ),
        (
            "qa",
            5,
            "실험실 환경이 아닌 실제 산업 및 용접 현장에서도 적용 가능한 기술인가?",
            "통제된 실내 환경에서도 보조 보정 없이는 적용이 어려우며, 실제 용접 현장 적용은 현 단계에서 검증되지 않음. 통제된 실험실에서도 초근거리(0.3~1.0m) 최고 성능 모델(Depth Anything V3 Track A)의 평균 오차가 64.32%(0.3m 98.03% ~ 1.0m 54.42%)에 달했으며, 실제 용접 현장에는 아크 빛(Arc glare), 흄·연기(Smoke), 금속 표면 난반사, 진동 및 가려짐(Occlusion) 등 가혹 변수가 존재하므로 현장 대표 데이터 기반 실증이 선행되어야 함.",
            None,
        ),
        (
            "qa",
            6,
            "SW만으로 목표 성능 달성이 어렵다면 그 이유가 추가적인 기술개발로 극복할 수 있는 문제인지, 단안 카메라 방식의 근본적인 기술적 한계인지?",
            "기술적 요인과 단안 카메라 방식의 근본적 한계가 복합된 문제임. 카메라 캘리브레이션과 도메인 특화 학습으로 체계적 편향 오차는 줄일 수 있으나, 물리적 스케일 기준 없이는 단일 2D 이미지만으로 절대 거리를 유일하게 결정할 수 없음(서로 다른 거리의 다른 크기 물체가 동일한 픽셀 크기로 투영되는 기하학적 스케일 모호성).",
            None,
        ),
        (
            "qa",
            7,
            "최종적으로 SW 기반 기술의 실용화 가능 여부에 대한 연구진의 기술적 판단과 근거를 요청함.",
            "순수 SW 단독 방식만으로는 당사 요구 기준(오차율 5% 이내 및 5 FPS)을 충족하는 실용화가 어렵다고 판단함. 7종 알고리즘 정량 검증에서 최저 구간 오차가 16~17% 수준에 머물렀으며, 속도-정확도 트레이드오프와 단안 카메라의 근본적 스케일 모호성이 존재함. 따라서 기하 규격이 고정된 제한적 환경이 아닌 일반 산업 현장에서 5% 이내 신뢰성을 확보하려면 ToF 등 독립적 거리 기준 센서와의 실시간 결합 아키텍처로 전환하는 것이 타당함.",
            None,
        ),
        # =========================================================
        # 3. ToF 센서 도입 목적 및 향후 테스트 방향
        # =========================================================
        ("heading", h1_3),
        ("heading", h2_3_1),
        (
            "summary",
            "단안 AI 모델 단독 추론 시 발생하는 초근접 Z축(깊이) 스케일 붕괴를 보정하기 위해 저비용·고효율 기준 센서로 ToF를 선정하였으며, 현재 실시간 결합 검증을 우선으로 테스트를 진행 중입니다.",
        ),
        (
            "qa",
            1,
            "기존 AI 알고리즘의 성능 검증 결과를 기반으로 ToF 센서를 도입하려는 구체적인 이유는 무엇인가?",
            "기존 AI 알고리즘 단독 검증 결과 요구 수준(오차율 5% 이내) 대비 오차율이 높게 나타났음. 이에 1D 레이저 거리계, 저해상도 멀티존 ToF, IR 패턴 프로젝터, 관성측정장치(IMU) 총 4종을 초기 검토한 결과, IR 패턴 프로젝터는 도입 비용이 높고 IMU는 카메라 이동이 전제되어 고정형·저비용 환경에 부적합하여 제외함. 최종적으로 비용 효율성과 하드웨어 연동 용이성이 높은 1D ToF 및 8×8 Zone ToF를 도입 대상으로 선정함. (※ 추가 검증을 희망하시는 타 센서가 있을 경우, 장비 지원 시 비교 실험 수행 가능)",
            None,
        ),
        (
            "qa",
            2,
            "ToF 센서를 통해 해결하고자 하는 기술적 문제는 무엇인가?",
            "단안 AI 모델 단독 추론 시 발생하는 절대 스케일 모호성 및 초근접(0.3~1.0m) 구간에서의 Z축(깊이) 스케일 붕괴 문제를 해결하고자 함.",
            None,
        ),
        (
            "qa",
            3,
            "ToF 센서의 실제 거리 측정값을 활용하여 AI 알고리즘의 거리 추정 정확도를 개선하려는 것인가?",
            "그렇음. 영상 전체의 고밀도 상대 깊이 구조는 AI 알고리즘이 담당하고, ToF 센서가 실측한 절대 거리(Z축)를 기준점(Anchor)으로 결합해 AI 깊이 맵의 절대 스케일을 보정함으로써 전체 거리 추정 정확도를 개선하려는 것임.",
            None,
        ),
        (
            "qa",
            4,
            "ToF 센서를 AI 학습 및 초기 보정 목적으로만 활용하려는 것인가, 아니면 최종 제품에도 상시 장착하여 실시간으로 활용하려는 것인가?",
            "현재는 상시 장착을 기준으로 실시간 스케일 보정 성능 검증을 우선으로 테스트를 진행 중이며, 검증 결과에 따라 최종 제품 상시 장착 방식과 초기 캘리브레이션 보정 전용 방식의 적용 효율성을 추가 검토할 예정임.",
            None,
        ),
        # 3-2
        ("heading", h2_3_2),
        (
            "summary",
            "ToF 센서의 절대 Z축 기준값을 AI 깊이 맵에 결합한 소규모 샘플 테스트(4장)에서 평균 오차가 23.72%에서 6.73%까지 절감됨을 확인했으며, 정합 고도화 및 전체 데이터셋 검증을 통해 목표치인 5% 이내 진입 가능성을 검토하고 있습니다.",
        ),
        (
            "qa",
            1,
            "ToF 센서와 AI 알고리즘을 결합할 경우 예상되는 거리 추정 정확도는 어느 정도인가?",
            "Depth Anything 3 기반 소규모 샘플 테스트(각 4장) 수행 결과, 미보정 대비 1D ToF 보정(+전경 추출) 적용 시 평균 오차가 21.42%에서 10.62%(4장 중 2장 5% 미만: 1.92%, 4.04%)로 감소했으며, 8×8 Zone ToF 보정(+전경 추출+RANSAC 국소 가중) 적용 시 평균 오차가 23.72%에서 6.73%(최대 9.95%, 개별 샘플 3.69%)로 절감됨. 이를 바탕으로 외부 파라미터 미세 정합 및 보정 고도화를 거치면 5~10% 이내, 조건 최적화 시 목표 수준인 5% 이내 진입 가능성을 기대하고 있음. 다만 아직 4장 소규모 샘플·단일 모델 기반 기초 결과이므로 대규모 데이터셋 및 타 알고리즘 대상 정식 검증을 통해 최종 확정해야 함.",
            None,
        ),
        (
            "qa",
            2,
            "1D ToF 센서와 8×8 Zone ToF 센서를 각각 검증하는 목적은 무엇인가?",
            "초기 검토한 4종 센서 중 비용 및 고정식 운용 조건에 부합하는 2종을 선정하여 보정 성능을 비교 검증함. 저비용 1D ToF는 단일 기준점(Spot) 보정 효율을 확인하기 위해 도입했으나, AI 모델의 상대 깊이 출력 형식(단순 비율 기반 vs 특정 기준점 기반 등)에 따라 비측정 영역의 정밀 거리 추정에 한계가 있을 수 있음. 반면 8×8 Zone ToF는 64개 다중 영역의 공간 분포 거리를 제공하므로 1D 대비 보정 정밀도가 높을 것으로 기대되어 두 방식의 성능을 비교 검증함.\n"
            "  ◦ 적용된 센서 기반 깊이 보정 방식 (MDV/calibrators 구현 기준):\n"
            "    1) 3D→2D 시차 정합 및 ROI 추출: 유효 상태 코드·유효 거리(0.04~4.0m) 필터링 후 센서 외부 오프셋(dx, dy, dz)과 회전(pitch, yaw, roll)을 반영해 ToF 3D 좌표를 카메라 좌표계로 변환·투영하고, 존 ROI 중심부(1D 60%, 8×8 80%) 내 AI 깊이 맵 중앙값(d_mono)을 센서 실측 거리(Z_tof)와 매칭함.\n"
            "    2) 1D ToF (VL53L1X) 보정: 유효 측정점이 1개이므로 단일 배율 스케일 보정(scale: s = Z_tof / d_mono, D_cal = s·D_mono)을 적용함(Depth Anything V2 등 역깊이 모델은 역수 공간 정렬 inv_affine 적용).\n"
            "    3) 8×8 Zone ToF (VL53L5CX) 보정: 카메라 화각 내 다중 유효 존(약 33~36존)을 활용해 ① 전역 로버스트 Scale-only(s = median(Z_tof / d_mono)), ② Huber-IRLS 기반 Robust Affine(Z ≈ s·d + t, 깊이 분산 부족 또는 s ≤ 0 시 Scale 자동 폴백), ③ 1D RANSAC(비율 허용오차 ±12%) 이상치 제거 + 타깃 선분 근접 가우시안 가중치(σ = 0.20·W)를 결합한 국소 보정(ransac_local_scale / ransac_local_affine)을 비교 적용함.\n"
            "    4) 경계 번짐(Edge Bleeding) 완화: 측정 끝점 국소 패치에서 중앙값 대신 하위 20% 백분위수(가까운 전경 표면) 깊이를 추출하는 전경 우선 추출(foreground)을 병행함.",
            None,
        ),
        (
            "qa",
            3,
            "ToF 센서가 직접 측정하지 않는 영상 내 다른 영역에 대해서도 정확한 거리 추정이 가능한가?",
            "가능함. ToF 센서는 영상 전체 Z축의 절대 스케일 기준값을 잡아주는 역할을 수행하며, 직접 센싱되지 않는 영상 내 다른 영역은 AI 모델의 고해상도 깊이 추론 결과를 보정된 스케일로 변환하여 거리를 산출함.",
            None,
        ),
        (
            "qa",
            4,
            "ToF 센서만 사용하는 방식 대비 AI 알고리즘을 함께 사용함으로써 얻을 수 있는 기술적 이점은 무엇인가?",
            "저해상도 ToF 센서 단독으로는 물체의 정밀 경계나 다수 픽셀의 거리를 알 수 없으나, AI 알고리즘과 결합함으로써 고밀도(Dense) 3D 깊이 정보 확보, 객체 모서리·치수 계측 및 전체 거리 추정 정확도 향상을 동시에 달성할 수 있음.",
            None,
        ),
        (
            "qa",
            5,
            "ToF 센서를 적용하더라도 목표 정확도 및 처리 속도를 확보하지 못할 경우 대안은 무엇인가?",
            "현재 센서 결합으로 목표 정확도 및 속도 미달 시 ① 타 사양 보조 센서 추가 검증, ② 대상 환경 및 초근접 구간 특화 AI 모델 파인튜닝(튜닝) 및 추론 경량화(FP16/TensorRT 등)를 순차적으로 검토함.",
            None,
        ),
        # 3-3
        ("heading", h2_3_3),
        (
            "summary",
            "현행 ToF 센서는 단독 측정용으로 활용이 불가하므로 SW·HW 실시간 결합 방식을 중심으로 기존 SW 단독 방식과 동일 조건에서 정량 비교 검증을 수행합니다.",
        ),
        (
            "qa",
            1,
            "향후 진행할 테스트는 기존 AI 알고리즘(SW)과 ToF 센서(HW)를 결합하여 진행하는 것인가, 아니면 ToF 센서(HW)만을 단독으로 검증하는 것인가?",
            "향후 테스트는 기존 AI 알고리즘(SW)과 ToF 센서(HW)를 실시간 결합하는 방식으로 진행함. 현행 저해상도(1D, 8×8) ToF 센서는 단독으로 물체 치수·전 영역 계측을 수행할 수 없으므로 HW 단독 검증은 제외함.",
            None,
        ),
        (
            "qa",
            2,
            "HW 단독 테스트라면 센서 자체의 측정 성능을 확인하기 위한 기초 검증인지, SW 기반 거리 추정 기술을 대체하기 위한 검증인지?",
            "HW 단독 테스트는 수행하지 않음. 현재 도입한 저해상도 ToF 센서는 SW 기반 거리·치수 추정 기술을 대체하기 위한 장비가 아니라, AI 깊이 맵의 절대 스케일 보정을 위한 보조 기준 센서로 활용함.",
            None,
        ),
        (
            "qa",
            3,
            "SW와 HW를 결합하는 테스트라면 구체적으로 어떠한 방식으로 AI 알고리즘과 센서 데이터를 결합할 계획인가?",
            "센서-카메라 외부 파라미터 기반 3D→2D 시차 정합을 통해 각 ToF 존을 이미지 평면에 투영하고, 해당 ROI 내 AI 깊이 맵 중앙값과 센서 실측 Z값을 매칭하여 Scale·Affine·RANSAC 국소 가중 보정 및 전경 우선 깊이 추출을 적용하는 방식으로 결합함. (세부 보정 수식 및 로직은 3-2항 Q2 답변 참조)",
            None,
        ),
        (
            "qa",
            4,
            "기존 SW 단독 방식, HW 단독 방식, SW·HW 결합 방식에 대해 동일한 실험 조건 및 평가 기준으로 성능을 비교할 계획이 있는가?",
            "기존 SW 단독 방식(기준선)과 SW·HW 결합 방식(주력)에 대해 동일한 실험 조건 및 평가 기준으로 성능 비교 검증을 진행할 예정임. 단, HW 단독 방식은 요구 기능 수행이 불가하므로 비교 검증에서 제외함.",
            tbl_73,
        ),
        (
            "qa",
            5,
            "각 방식에 대한 거리 추정 정확도, 처리 속도, 측정 가능 범위 및 실제 산업 현장 적용 가능성을 비교할 수 있는가?",
            "SW 단독 방식과 SW·HW 결합 방식 간 거리 추정 정확도, 처리 속도(FPS), 측정 가능 범위의 정량 비교는 가능함. 실제 산업 현장 적용 가능성은 현장별 요구 기준에 따라 상이하나, 당초 제안된 목표 기준(오차율 5% 미만)을 기준으로 평가할 때 현재 단계에서는 즉시 현장 적용 가능성이 낮아 보정 고도화 및 정식 검증이 필요함.",
            None,
        ),
        (
            "qa",
            6,
            "HW 단독 방식으로 목표 성능을 충족할 경우에도 AI 알고리즘을 결합해야 하는 기술적 이유가 있는가?",
            "현재 검토 중인 저해상도(1D, 8×8) ToF 센서로는 단독 거리·형상 측정 자체가 불가능하므로, 영상 기반 객체 영역 인식 및 고밀도 깊이 추정을 위해 AI 알고리즘 결합이 필수적임.",
            None,
        ),
        (
            "qa",
            7,
            "향후 테스트별 목적, 예상 결과, 성능 평가 기준 및 세부 일정을 어떻게 수립하고 있는가?",
            "테스트별 목적, 예상 결과, 평가 기준 및 단계별 추진 계획은 5번 항목의 개발 방향별 검증 계획 및 최종 권고안에 통합 제시함.",
            None,
        ),
        # =========================================================
        # 4. HW 센서 기반 기술의 확장 가능성
        # =========================================================
        ("heading", h1_4),
        (
            "summary",
            "현재 검토 중인 ToF+AI 결합 기술은 절대 거리 측정 및 단일 시점 기준 객체의 치수·표면 형상 재구성까지 확장이 가능하나, 로봇 용접급 고정밀 3D 스캐닝은 고사양 GPU(VRAM) 요구량으로 인해 하드웨어 비용 대비 효율성(ROI) 검토가 필요합니다.",
        ),
        (
            "qa",
            1,
            "HW 센서를 활용하는 최종 목적이 단순한 절대 거리 측정인가?",
            "현재 진행 중인 연구의 1차 주된 목적은 절대 거리 측정 정확도 확보에 있음. 이를 기반으로 향후 치수 계측 및 3D 형상 데이터 생성으로의 확장 가능성을 함께 검토 중임.",
            None,
        ),
        (
            "qa",
            2,
            "영상 내 여러 지점의 거리 정보를 산출하여 객체의 표면 형상 및 3차원 좌표를 생성할 수 있는가?",
            "가능함. ToF로 스케일이 보정된 AI 깊이 맵과 카메라 내부 파라미터(K)를 이용해 영상 내 여러 지점의 3차원 좌표(X, Y, Z)를 산출할 수 있으며, 가시 영역에 대한 기본적인 표면 형상 생성이 가능함.",
            None,
        ),
        (
            "qa",
            3,
            "거리 정보를 기반으로 객체의 가로, 세로, 높이, 굴곡 및 표면 형상 등을 재구성할 수 있는가?",
            "객체의 가로·세로·높이 치수 재구성은 가능함. 다만 객체의 미세 굴곡 및 정밀 표면 형상 복원은 일부 알고리즘에서 지원하나 현재 검증 범위에는 포함되어 있지 않아 정밀도 판별이 어려움. 현행 AI 알고리즘들이 추론 시 낮은 입력 해상도만 지원하여 고해상도 이미지를 다운스케일 처리하고 출력 결과 역시 이에 맞춰 산출되므로, 미세 굴곡까지 포함한 초정밀 형상 복원에는 한계가 있음.",
            None,
        ),
        (
            "qa",
            4,
            "ToF 센서와 AI 알고리즘을 결합하여 3D Point Cloud 또는 3D 형상 데이터를 생성할 수 있는가?",
            "생성 가능함. 다만 앞서 언급한 입력 해상도 제한으로 인해 초정밀 3D Point Cloud 구성은 어려울 것으로 판단되며, 고해상도 추론을 시도할 경우 요구 VRAM이 급격히 증가하므로 하드웨어 비용 대비 효율성 검토가 필요함.",
            None,
        ),
        (
            "qa",
            5,
            "현재 검토 중인 ToF 센서의 해상도와 정확도로 어느 정도 수준의 3D 형상 재구성이 가능한가?",
            "현재 센서의 정밀도 검증이 진행 중이므로 구체적인 3D 재구성 오차 수치는 추후 확정되어야 하나, 카메라 영상에 촬영된 가시 영역(전면 표면)에 대한 기본적인 치수 및 형상 재구성은 가능할 것으로 판단됨.",
            None,
        ),
        (
            "qa",
            6,
            "카메라에서 보이는 객체의 표면만 재구성할 수 있는 것인지, 여러 시점의 데이터를 활용하여 객체 전체의 3D 형상 재구성까지 가능한 것인지?",
            "현재 구성으로는 카메라 시야에 보이는 객체의 전면 표면만 재구성할 수 있음. 객체 전체(후면 포함)의 3D 형상 복원을 위해서는 다중 시점 정합(Multi-view Registration) 또는 별도의 전체 형상 복원 AI 알고리즘이 추가로 필요함.",
            None,
        ),
        (
            "qa",
            7,
            "3D 형상 재구성을 위해 현재 검토 중인 ToF 센서 외에 추가적인 HW 센서가 필요한가?",
            "현 단계에서는 절대 거리 정확도를 목표 수준(5% 이내)으로 확보하는 것이 우선이므로, 3D 형상 재구성을 위한 추가 HW 센서 도입 필요 여부는 현재 보정 검증이 완료된 이후 판단할 수 있음.",
            None,
        ),
        (
            "qa",
            8,
            "향후 당사의 3D 스캐닝 및 로봇 용접 관련 제품에 적용할 수 있는 수준으로 기술 확장이 가능한가?",
            "기술적 확장 자체는 가능할 것으로 판단되나, 현세대 AI 모델의 고해상도 추론 연산 요구 사양(고성능 GPU 비용)이 기존 상용 3D 스캐너 하드웨어 구매 비용을 상회할 가능성이 있으므로 경제성 및 하드웨어 사양 대비 효율성(ROI) 검토가 선행되어야 함.",
            None,
        ),
        # =========================================================
        # 5. 향후 연구개발 방향에 대한 종합 의견 요청
        # =========================================================
        ("heading", h1_5),
        (
            "summary",
            "현재까지의 1차 SW 단독 검증과 ToF 보정 소규모 샘플 테스트 결과를 바탕으로 5가지 개발 방향(①~⑤)을 검토한 결과, 현 단계에서는 ④ HW 센서(8×8 Zone ToF)와 AI 알고리즘의 실시간 결합 방식이 목표 오차율(5% 이내) 달성에 가장 현실적인 대안으로 판단됩니다. 다만 처리 속도(5 FPS) 동시 달성 여부와 실제 산업·용접 현장 적용성은 아직 미검증 상태이므로, 단기적으로 전체 거리·다중 모델 결합 검증을 완료한 뒤 제품화 및 3D 형상 재구성 확장 여부를 단계적으로 결정할 것을 권고합니다.",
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
                        ("현황 및 예상 성능", "7종 알고리즘 검증 결과 Short Range(1.5~3.0m) 최저 오차 25.88%(2.0m 16.09%), 초근접(0.3~1.0m) 64.32% 이상으로 목표 기준(5% 이내) 미달"),
                        ("한계점", "단안 카메라의 근본적인 절대 스케일 모호성 및 초근접 구간 오차 폭증을 순수 SW 단독으로 극복 불가"),
                        ("추가 필요사항 및 개발 기간 판단", "현장 특화 대규모 데이터 구축 및 도메인 파인튜닝이 필요하나 5% 이내 일관 보장이 불확실하여 현 단계에서 단독 개발 기간 산정 및 추진은 비권고"),
                        ("구체적 검증 계획", "1차 검증에서 단독 5% 달성 불가가 확인되었으므로 추가 단독 검증은 계획하지 않으며, SW·HW 결합 방식의 성능 개선 폭을 비교하는 기준선(Baseline)으로만 활용"),
                    ],
                    False,
                ),
                (
                    "② HW 센서를 학습 및 초기 보정용으로 활용한 SW 기반 거리 추정",
                    "[실현 가능성: 조건부 가능 · 고정 환경 한정]",
                    [
                        ("현황 및 예상 성능", "카메라 위치·작업 거리·조명·피사체 조건이 고정된 환경에서는 초기 캘리브레이션 및 도메인 파인튜닝용 기준값 확보 수단으로 활용 가능"),
                        ("한계점", "작업 거리나 환경이 수시로 변하는 현장에서는 스케일 재이탈 위험이 있어 주기적 재보정이 필요하며, 실제 파인튜닝 성능은 현재 미검증 상태"),
                        ("추가 필요사항 및 개발 기간 판단", "초기 보정 파이프라인 구축 및 현장 특화 파인튜닝 데이터 수집이 선행되어야 하며, 실제 개발 기간은 대상 현장 조건 확정 후 산정 필요"),
                        ("구체적 검증 계획", "고정 환경 적용이 요구될 경우 초기 보정 이후 작업 거리·조명 변화에 따른 오차 드리프트(재이탈) 발생 여부를 검증 (현 단계에서는 ④번 실시간 결합 검증이 우선)"),
                    ],
                    False,
                ),
                (
                    "③ HW 센서만을 활용한 단독 거리 측정",
                    "[실현 가능성: 불가 · 현행 ToF 센서 기준]",
                    [
                        ("현황 및 예상 성능", "현재 도입·검토 중인 1D ToF(1×1) 및 8×8 Zone ToF(64존)는 저해상도 기준 센서로 단독 계측 기능 수행 불가"),
                        ("한계점", "공간 해상도가 극히 낮아 물체의 정밀 경계 인식 및 가로·세로 치수 계측을 단독으로 수행할 수 없음"),
                        ("추가 필요사항 및 개발 기간 판단", "HW 단독 충족을 위해서는 고해상도 3D 스캐너·LiDAR·구조광 센서 등으로 전면 교체해야 하며, 센서 선정 및 하드웨어 단가 검토가 선행되어야 함"),
                        ("구체적 검증 계획", "현행 저해상도 ToF 단독 검증은 제외하며, 향후 고해상도 3D 센서 도입 및 장비 지원이 결정될 경우 별도 비교 검증 검토"),
                    ],
                    False,
                ),
                (
                    "④ HW 센서와 AI 알고리즘을 실시간으로 결합한 거리 추정",
                    "[실현 가능성: 높음 · ★ 1순위 권고안]",
                    [
                        ("현황 및 예상 성능", "8×8 Zone ToF + Depth Anything 3 소규모 샘플(4장) 기초 테스트에서 평균 오차를 23.72%에서 6.73%(개별 샘플 3.69%)로 절감하며 유효성 확인"),
                        ("한계 및 미검증 사항", "전체 거리(0.3~3.0m)·다중 각도 정식 검증, 경량 모델 5 FPS 동시 달성 여부 및 실제 산업·용접 현장 환경은 추가 검증 필요"),
                        ("추가 필요사항 및 개발 기간 판단", "외부 파라미터 정밀 정합 고도화, 경량 모델(UniDepthV2 vits14/vitb14 등) 결합 검증 및 Jetson AGX Orin 추론 최적화(FP16/TensorRT) 필요 (정식 결합 검증 완료 후 제품화 소요 기간 확정)"),
                        ("구체적 검증 계획", "1단계로 8×8 ToF 정합 고도화 및 전체 거리·경량 모델 대상 오차율(5% 이내)·처리 속도(5 FPS) 동시 정량 검증을 수행하고, 2단계로 Orin 최적화 및 실제 산업·용접 현장 실증 진행"),
                    ],
                    True,
                ),
                (
                    "⑤ HW 센서와 AI 알고리즘을 활용한 3D 형상 재구성",
                    "[실현 가능성: 중장기 검토 과제]",
                    [
                        ("현황 및 예상 성능", "현재 구성으로도 단일 시점(전면 표면) 기준 3D Point Cloud 및 기본 치수 산출은 가능"),
                        ("한계점", "AI 모델 입력 해상도 제한으로 미세 굴곡·초정밀 복원에 한계가 있으며, 고해상도 추론 시 고사양 GPU(VRAM) 비용이 상용 3D 스캐너를 상회할 수 있고 전체 형상 복원에는 다중 시점 정합이 추가 필요"),
                        ("추가 필요사항 및 개발 기간 판단", "절대 거리 정확도 확보 이후 다중 시점 정합 기술 및 고해상도 추론 인프라 검토가 필요하며, 상용 3D 스캐너 대비 경제성(ROI) 검토 후 추진 여부 결정"),
                        ("구체적 검증 계획", "④번 방식의 1단계 절대 거리 정확도(5% 이내) 확보 후, 단일 시점 표면 형상 복원 정밀도 측정 및 상용 3D 스캐너 대비 비용·성능(ROI) 비교 검증 수행"),
                    ],
                    False,
                ),
            ],
            (
                "연구진 최종 권고안 및 단계별 종합 추진 계획",
                "[최종 권고: ④ HW + AI 실시간 결합 1순위 추진]",
                [
                    ("1단계 (단기 — 결합 검증)", "8×8 Zone ToF 외부 파라미터 정합 고도화 및 전체 거리(0.3~3.0m)·다중 알고리즘(경량 모델 포함) 대상 SW·HW 실시간 결합 정량 검증을 수행하여 오차율 5% 이내 및 처리 속도(5 FPS) 달성 가능성을 확정"),
                    ("2단계 (중기 — 현장 실증)", "1단계 통과 구성을 대상으로 Jetson AGX Orin 타겟 보드 추론 최적화(FP16/TensorRT 등) 및 실제 산업·용접 현장 환경(금속 반사·조명·아크·진동 등) 실증 테스트 수행"),
                    ("3단계 (장기 — 제품화/확장)", "현장 실증 결과를 바탕으로 상시 장착형 제품 적용 여부 및 ⑤ 3D 형상 재구성 확장(상용 3D 스캐너 대비 경제성 비교 포함) 결정"),
                ],
                True,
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

    # Insert banner + spacer
    append_el(banner_tbl)
    append_el(make_spacer_p(answer_p_tpl, after_twips="100"))

    q_count = 0
    for item in sections:
        kind = item[0]
        if kind == "heading":
            append_el(item[1])
        elif kind == "summary":
            append_el(make_summary_p(summary_p_tpl, item[1], summary_label_rPr, summary_body_rPr))
        elif kind == "section5_unified":
            _, q_lines, cards, rec_card, opt_tbl = item
            q_count += 1
            append_el(make_unified_q_box(q_tbl_tpl, q_lines, q_label_rPr, q_body_rPr))
            # Explicit [검토 답변] label to separate question box from answer cards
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
            sp_ah.set(f"{W}after", "80")
            if pPr_ah.find(f"{W}keepNext") is None:
                etree.SubElement(pPr_ah, f"{W}keepNext")
            p_ans_hdr.append(make_run(summary_label_rPr, "[검토 답변]", color="1B365D", bold=True))
            append_el(p_ans_hdr)
            for c_title, c_badge, c_items, is_rec in cards:
                for p_el in make_strategy_paragraphs(answer_p_tpl, c_title, c_badge, c_items, a_label_rPr, q_label_rPr, body_rPr):
                    append_el(p_el)
            append_el(make_spacer_p(answer_p_tpl, after_twips="60"))
            r_title, r_badge, r_items, r_rec = rec_card
            append_el(make_recommendation_callout(q_tbl_tpl, r_title, r_badge, r_items, q_label_rPr, body_rPr))
            append_el(make_spacer_p(answer_p_tpl, after_twips="140"))
            if opt_tbl is not None:
                append_el(opt_tbl)
                append_el(make_spacer_p(answer_p_tpl, after_twips="120"))
        elif kind == "qa":
            _, q_num, q_text, a_text, opt_tbl = item
            q_count += 1
            append_el(make_q_box(q_tbl_tpl, q_num, q_text, q_label_rPr, q_body_rPr))
            after_sp = "100" if opt_tbl is not None else "180"
            append_el(make_a_p(answer_p_tpl, q_num, a_text, a_label_rPr, body_rPr, after_twips=after_sp))
            if opt_tbl is not None:
                append_el(opt_tbl)
                append_el(make_spacer_p(answer_p_tpl, after_twips="120"))

    new_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
    with zipfile.ZipFile(DST_PATH, "w", zipfile.ZIP_DEFLATED) as zout:
        for fname, data in other_files.items():
            zout.writestr(fname, data)
        zout.writestr("word/document.xml", new_xml)

    print(f"SUCCESS: Rebuilt {DST_PATH} with {q_count} 1:1 Q&A pairs.")


if __name__ == "__main__":
    main()
