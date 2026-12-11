import copy
import shutil
import zipfile
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = f"{{{W_NS}}}"
M = f"{{{M_NS}}}"

DOCX_PATH = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v7.docx"
BACKUP_PATH = "/home/winrain/.gemini/antigravity/brain/5607168d-3a11-436c-8052-82959c63452d/scratch/backup_v7_before_patch.docx"


def omml_r(text, roman=False):
    r = etree.Element(f"{M}r")
    if roman:
        rPr = etree.SubElement(r, f"{M}rPr")
        sty = etree.SubElement(rPr, f"{M}sty")
        sty.set(f"{M}val", "p")
    w_rPr = etree.SubElement(r, f"{W}rPr")
    rFonts = etree.SubElement(w_rPr, f"{W}rFonts")
    rFonts.set(f"{W}ascii", "Cambria Math")
    rFonts.set(f"{W}hAnsi", "Cambria Math")
    t = etree.SubElement(r, f"{M}t")
    if text.startswith(" ") or text.endswith(" "):
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    return r


def omml_sub(base_text, sub_text, base_roman=False, sub_roman=True):
    sSub = etree.Element(f"{M}sSub")
    e = etree.SubElement(sSub, f"{M}e")
    e.append(omml_r(base_text, roman=base_roman))
    sub = etree.SubElement(sSub, f"{M}sub")
    sub.append(omml_r(sub_text, roman=sub_roman))
    return sSub


def omml_frac(num_nodes, den_nodes):
    f = etree.Element(f"{M}f")
    num = etree.SubElement(f, f"{M}num")
    for n in num_nodes:
        num.append(n)
    den = etree.SubElement(f, f"{M}den")
    for n in den_nodes:
        den.append(n)
    return f


def make_omath(*nodes):
    om = etree.Element(f"{M}oMath")
    for n in nodes:
        om.append(n)
    return om


def make_run(template_rPr, text, color=None, bold=None):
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
    r.append(rPr)
    t = etree.SubElement(r, f"{W}t")
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    return r


def clear_runs(p):
    for child in list(p):
        if child.tag != f"{W}pPr":
            p.remove(child)


def set_p_text(p, text):
    runs = p.findall(f"{W}r")
    tpl = runs[0].find(f"{W}rPr") if runs else None
    clear_runs(p)
    p.append(make_run(tpl, text))


def set_bullet_lead(p, lead, body_text, bullet="• "):
    runs = p.findall(f"{W}r")
    tpl0 = runs[0].find(f"{W}rPr") if len(runs) > 0 else None
    tpl1 = runs[1].find(f"{W}rPr") if len(runs) > 1 else tpl0
    tpl_body = runs[-1].find(f"{W}rPr") if len(runs) > 0 else tpl0
    clear_runs(p)
    if bullet:
        p.append(make_run(tpl0, bullet, color="2563EB", bold=True))
    if lead:
        p.append(make_run(tpl1, lead, color="1B365D", bold=True))
    if body_text:
        p.append(make_run(tpl_body, body_text, color="1E293B", bold=False))


def clone_p_with_math(tpl_p, bullet, lead, omath_el, body_text):
    new_p = copy.deepcopy(tpl_p)
    runs = new_p.findall(f"{W}r")
    tpl0 = runs[0].find(f"{W}rPr") if len(runs) > 0 else None
    tpl1 = runs[1].find(f"{W}rPr") if len(runs) > 1 else tpl0
    tpl_body = runs[-1].find(f"{W}rPr") if len(runs) > 0 else tpl0
    clear_runs(new_p)
    if bullet:
        new_p.append(make_run(tpl0, bullet, color="2563EB", bold=True))
    if lead:
        new_p.append(make_run(tpl1, lead + " (", color="1B365D", bold=True))
    new_p.append(omath_el)
    new_p.append(make_run(tpl1, "): ", color="1B365D", bold=True))
    if body_text:
        new_p.append(make_run(tpl_body, body_text, color="1E293B", bold=False))
    return new_p


def main():
    shutil.copy2(DOCX_PATH, BACKUP_PATH)
    with zipfile.ZipFile(DOCX_PATH, "r") as zin:
        xml_bytes = zin.read("word/document.xml")
        other_files = {
            item.filename: zin.read(item.filename)
            for item in zin.infolist()
            if item.filename != "word/document.xml"
        }

    root = etree.fromstring(xml_bytes)
    body = root.find(f"{W}body")
    ps = body.findall(f"{W}p")

    # 1. Patch 2-A7 (title & 최종 판단)
    patched_a7 = 0
    for p in ps:
        txt = "".join(p.itertext()).strip()
        if txt.startswith("A7. 현시점 기준 순수 SW 단독 상용화는 불가능하나"):
            set_p_text(p, "A7. 일반 가변 환경 기준 현시점 순수 SW 단독 상용화는 불가능하나 개선 여지는 있으며, 완전 고정 환경에서는 조건부 활용 가능성을 검토할 수 있음")
            patched_a7 += 1
        elif txt.startswith("• 최종 판단: 위 근거를 종합할 때 현시점 기준으로는 SW 단독 상용화는 불가능하나"):
            set_bullet_lead(
                p,
                "최종 판단: ",
                "위 근거를 종합할 때 일반 가변 환경 기준 현시점에서는 SW 단독 상용화는 불가능하나, 데이터셋 정밀화 및 추가 학습 등을 통한 개선의 여지는 있음. 다만 발주처에서 언급하신 바와 같이 카메라·측정 대상·거리가 완전히 고정된 환경이라면 초기 보정 기반으로 활용 가능성을 검토해 볼 수 있으며(상세 5장 ②번 참조), 일반 환경에서 단기적으로 5% 이내 신뢰성을 확보하기 위해서는 ToF 등 독립 거리 센서와의 실시간 결합 방식을 우선 검토하는 것이 현실적 대안으로 판단됨",
            )
            patched_a7 += 1

    # 2. Patch 3-2 A2 (merge duplicated 4-step + easy explanations into single clean 4-step with OMML)
    children = list(body)
    hdr_idx = None
    for idx, el in enumerate(children):
        if el.tag == f"{W}p" and "적용된 센서 기반 깊이 보정 방식 (MDV/calibrators 구현 기준)" in "".join(el.itertext()):
            hdr_idx = idx
            break

    assert hdr_idx is not None, "Could not find 3-2 A2 header paragraph"
    hdr_p = children[hdr_idx]

    # Find all paragraphs between hdr_p and the symbol table (<w:tbl>)
    to_remove = []
    tpl_sub = None
    for el in children[hdr_idx + 1:]:
        if el.tag == f"{W}tbl":
            break
        if el.tag == f"{W}p":
            if tpl_sub is None and "".join(el.itertext()).strip().startswith("◦"):
                tpl_sub = copy.deepcopy(el)
            to_remove.append(el)

    assert tpl_sub is not None and len(to_remove) >= 5, f"Unexpected 3-2 A2 structure: {len(to_remove)}"

    set_bullet_lead(hdr_p, "적용된 센서 기반 깊이 보정 방식 (MDV/calibrators 구현 기준): ", "아래 4단계 파이프라인으로 센서의 실제 거리를 AI 사진 깊이에 맞춤(이후 항목에서는 본 절 참조)")

    p_step1 = clone_p_with_math(
        tpl_sub, "◦ ", "1) 3D→2D 좌표 정합 및 ROI 추출",
        make_omath(omml_sub("P", "cam"), omml_r(" = ", True), omml_r("R"), omml_r(" · ", True), omml_sub("P", "tof"), omml_r(" + ", True), omml_r("t")),
        "유효 상태·거리(0.04~4.0m) 필터링 후, 카메라와 센서 간 위치·각도 차이(외부 파라미터)를 반영해 ToF가 잰 3D 지점을 카메라 사진 픽셀에 투영함. 투영된 구역 중심부(1D 60%, 8×8 80%) 내 AI 깊이 중앙값과 센서 실측 거리를 짝지어 매칭함",
    )
    p_step2 = clone_p_with_math(
        tpl_sub, "◦ ", "2) 1D ToF 단일 배율 보정",
        make_omath(
            omml_r("s"), omml_r(" = ", True),
            omml_frac([omml_sub("Z", "tof")], [omml_sub("d", "mono")]),
            omml_r(",  ", True),
            omml_sub("D", "cal"), omml_r(" = ", True), omml_r("s"), omml_r(" · ", True), omml_sub("D", "mono"),
        ),
        "측정점이 1개이므로 센서가 잰 실제 거리와 AI 추정 거리의 비율(배수)을 구해 사진 전체 AI 깊이 맵에 똑같이 곱해 크기를 맞춤(DA2 등 역깊이 출력 모델은 직선 보정 후 역수를 취해 미터 거리로 변환)",
    )
    p_step3 = clone_p_with_math(
        tpl_sub, "◦ ", "3) 8×8 Zone ToF 다중 지점 보정",
        make_omath(omml_sub("D", "cal"), omml_r(" = ", True), omml_r("s"), omml_r(" · ", True), omml_sub("D", "mono"), omml_r(" + ", True), omml_r("t")),
        "카메라 화각 내 유효 존(약 33~36존)을 활용해 ① 튀는 값을 뺀 중간 배율만 곱하거나(Scale-only), ② 배율과 일정하게 밀린 거리 오차(오프셋)를 함께 직선으로 맞추고(Huber-IRLS Affine, 불안정 시 Scale 자동 전환), ③ 배경이 섞인 이상치 구역을 걸러낸 뒤(1D RANSAC ±12%) 측정 대상 물체와 가까운 구역에 더 큰 비중을 두어 보정(국소 가중)함",
    )
    p_step4 = copy.deepcopy(tpl_sub)
    set_bullet_lead(
        p_step4,
        "4) 경계 번짐(Edge Bleeding) 완화: ",
        "물체 모서리(측정 끝점) 주변 패치에서 배경 깊이가 섞이는 현상을 줄이기 위해 중앙값 대신 하위 20% 백분위수(가까운 전경 표면) 깊이를 추출하는 전경 우선 추출(foreground) 방식을 병행함",
        bullet="◦ ",
    )

    pos = list(body).index(hdr_p) + 1
    for offset, new_p in enumerate([p_step1, p_step2, p_step3, p_step4]):
        body.insert(pos + offset, new_p)
    for old_p in to_remove:
        body.remove(old_p)

    new_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
    with zipfile.ZipFile(DOCX_PATH, "w", zipfile.ZIP_DEFLATED) as zout:
        for fname, data in other_files.items():
            zout.writestr(fname, data)
        zout.writestr("word/document.xml", new_xml)

    print(f"SUCCESS: patched_a7={patched_a7}, removed_dup_ps={len(to_remove)}, total_oMath={len(root.findall(f'.//{M}oMath'))}")


if __name__ == "__main__":
    main()
