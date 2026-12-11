import copy
import zipfile
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = f"{{{W_NS}}}"
M = f"{{{M_NS}}}"

SRC_PATH = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v6.docx"
DST_PATH = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v7.docx"


# =========================================================================
# Word OMML (<m:oMath>) 빌더 헬퍼
# =========================================================================
def omml_r(text, roman=False):
    r = etree.Element(f"{M}r")
    if roman:
        rPr = etree.SubElement(r, f"{M}rPr")
        sty = etree.SubElement(rPr, f"{M}sty")
        sty.set(f"{M}val", "p")  # plain (upright)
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


# =========================================================================
# Word 문단/표 헬퍼
# =========================================================================
def get_first_rPr(p):
    for r in p.findall(f"{W}r"):
        rPr = r.find(f"{W}rPr")
        if rPr is not None:
            return rPr
    return None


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
    lines = text.split("\n")
    for idx, line in enumerate(lines):
        if idx > 0:
            etree.SubElement(r, f"{W}br")
        t = etree.SubElement(r, f"{W}t")
        if line.startswith(" ") or line.endswith(" ") or "  " in line:
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        t.text = line
    return r


def clear_runs(p):
    for child in list(p):
        if child.tag != f"{W}pPr":
            p.remove(child)


def set_p_text(p, text, color=None, bold=None):
    tpl = get_first_rPr(p)
    clear_runs(p)
    if text:
        p.append(make_run(tpl, text, color=color, bold=bold))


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


def clone_p_with_lead(tpl_p, lead, body_text, bullet="• "):
    new_p = copy.deepcopy(tpl_p)
    set_bullet_lead(new_p, lead, body_text, bullet=bullet)
    return new_p


def clone_p_with_math(tpl_p, bullet, lead, omath_el, body_text):
    """'◦ 굵은머리 (' + <m:oMath> + '): 본문' 형식 단락 생성."""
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


def clone_p_plain(tpl_p, text, color=None, bold=None):
    new_p = copy.deepcopy(tpl_p)
    set_p_text(new_p, text, color=color, bold=bold)
    return new_p


def set_cell_content(tc, val, color=None, bold=None):
    """val이 str이면 텍스트, lxml Element(<m:oMath>)이면 수식, list이면 혼합 삽입."""
    ps = tc.findall(f"{W}p")
    if not ps:
        return
    p0 = ps[0]
    tpl_rPr = get_first_rPr(p0)
    for extra in ps[1:]:
        tc.remove(extra)
    clear_runs(p0)
    if isinstance(val, str):
        p0.append(make_run(tpl_rPr, val, color=color, bold=bold))
    elif isinstance(val, etree._Element):
        p0.append(val)
    elif isinstance(val, list):
        for item in val:
            if isinstance(item, str):
                p0.append(make_run(tpl_rPr, item, color=color, bold=bold))
            else:
                p0.append(item)


def build_styled_table(tpl_tbl, headers, rows_data, col_widths=None):
    tbl = copy.deepcopy(tpl_tbl)
    trs = tbl.findall(f"{W}tr")
    hdr_tr = copy.deepcopy(trs[0])
    body_tr_tpl = copy.deepcopy(trs[1])

    for tr in trs:
        tbl.remove(tr)

    n_cols = len(headers)
    if col_widths is not None:
        grid = tbl.find(f"{W}tblGrid")
        if grid is not None:
            for gc in list(grid):
                grid.remove(gc)
            for w in col_widths:
                gc = etree.SubElement(grid, f"{W}gridCol")
                gc.set(f"{W}w", str(w))

    def _fit_row_cells(tr, vals, is_header=False):
        tcs = tr.findall(f"{W}tc")
        while len(tcs) < n_cols:
            tr.append(copy.deepcopy(tcs[-1]))
            tcs = tr.findall(f"{W}tc")
        while len(tcs) > n_cols:
            tr.remove(tcs[-1])
            tcs = tr.findall(f"{W}tc")
        for ci, val in enumerate(vals):
            tc = tcs[ci]
            if col_widths is not None:
                tcPr = tc.find(f"{W}tcPr")
                if tcPr is not None:
                    tcW = tcPr.find(f"{W}tcW")
                    if tcW is not None:
                        tcW.set(f"{W}w", str(col_widths[ci]))
            if is_header:
                set_cell_content(tc, val, color="FFFFFF", bold=True)
            else:
                set_cell_content(tc, val, color="1B365D" if ci == 0 else "334155", bold=(ci == 0))
        return tr

    tbl.append(_fit_row_cells(hdr_tr, headers, is_header=True))
    for row_vals in rows_data:
        tr_new = copy.deepcopy(body_tr_tpl)
        tbl.append(_fit_row_cells(tr_new, row_vals, is_header=False))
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
    C = [c for c in body if c.tag in (f"{W}p", f"{W}tbl")]

    tpl_sec_h2 = C[3]
    tpl_bullet = C[11]
    tpl_subbullet = C[170]
    tpl_blank = C[1]
    tpl_tbl4 = C[14]
    tpl_tbl3 = C[196]
    tpl_box = C[268]

    # =========================================================================
    # STEP 1: 기존 단락·표 내용 수정
    # =========================================================================

    # --- 1-1 ---
    set_p_text(C[5], "• 초기 사전 테스트에서 순수 단안 방식의 정확도가 낮게 나타나 HW 보조 센서 도입 필요성을 예상함")
    set_p_text(C[6], "• 논문 정확도보다 오픈소스 코드·공개 가중치 기반 실행 가능성을 중심으로 7종 알고리즘을 선정·검증함")
    set_p_text(C[7], "• 실성능 분석 결과 현 단계에서 SW 단독 적용에는 한계가 있는 것으로 판단되어 ToF 보조 센서 결합 보정 방식을 테스트 중임")
    set_p_text(C[8], "• 기존 논문(픽셀 단위 깊이 오차 AbsRel)과 본 실험(3D 역투영 물체 길이 오차 MAPE)은 평가 지표가 달라 참고 비교만 가능함")

    set_p_text(C[13], "• 세부 비교: 알고리즘별 논문 성능(AbsRel) 및 자체 실험 결과(물체 길이 MAPE, 1.5~3.0m)는 아래 표 참조")
    t14_r0 = C[14].findall(f"{W}tr")[0].findall(f"{W}tc")
    set_cell_content(t14_r0[3], "자체 실험 결과\n(물체 길이 MAPE, 1.5~3.0m)", color="FFFFFF", bold=True)

    set_p_text(C[22], "A3. 사전 테스트 결과상 SW 단독으로는 목표 정확도(5% 이내) 확보가 어려울 것으로 예상됨")
    set_bullet_lead(C[23], "사전 판단: ", "논문 정확도 사전 검토보다 실행 가능성 중심으로 선정했으며, 사전 테스트에서 낮은 정확도가 확인됨에 따라 HW 보조 센서 도입 필요성을 예상함")
    set_bullet_lead(C[24], "본 검증 결과: ", "7종 확대 검증에서도 순수 SW 단독으로는 목표 정확도 확보에 한계가 확인되어, 현재 ToF 보조 센서 결합 보정 방식을 테스트 중임")

    # --- 1-2 ---
    set_p_text(C[27], "• 논문 정확도보다 오픈소스 코드·공개 가중치 기반 즉시 실행 가능성을 중심으로 7종 알고리즘을 선정함(MetaDepth, Depth Anything 등 일부는 요청 반영)")
    set_p_text(C[28], "• 논문 정확도 기준의 개선 가능성 사전 검토는 수행하지 않았으며, 사전 테스트 결과를 바탕으로 HW 보조 센서 도입 필요성을 예상함")
    set_p_text(C[29], "• 알고리즘별 Jetson AGX Orin 추론 속도(FPS)·정확도 트레이드오프 파악 및 ToF 보정용 기준선(Baseline) 확보를 목적으로 수행함")

    # --- 1-3 ---
    set_p_text(C[44], "• 공개 벤치마크 재구동은 수행하지 않았으며, 지표 차이를 고려해 근거리(2.0~3.0m) 물체 길이 오차(MAPE)를 논문 AbsRel과 참고 대조함")
    set_p_text(C[45], "• 일부 모델(ZoeDepth 16.09%, NDDepth 17.14%, MetaDepth 22.39%)은 논문 실내 Zero-shot(6~33%)과 유사 대역이나, DA3·Metric3D v2 등은 큰 괴리를 보임")
    set_p_text(C[46], "• 자체 실험 조건 변화 분석 결과, 초근접(1.0m 이하)·외곽 각도(Yaw ±30°, Pitch -15°)·다중 물체 배치에서 오차가 크게 증가함")

    set_p_text(C[48], "A1. 평가 지표 차이를 고려해 근거리(2.0~3.0m) 물체 길이 오차를 참고 대조한 결과, 모델별 편차가 상이함")
    set_bullet_lead(C[49], "오차 비교 방식: ", "기존 논문은 픽셀 단위 깊이 오차(AbsRel), 본 실험은 3D 역투영 물체 길이 오차(MAPE)로 평가 지표가 달라 1:1 직접 비교는 어려움. 이에 초근접 스케일 이탈 영향이 적은 근거리(2.0~3.0m) 최적 구간의 물체 길이 오차를 논문 실내 Zero-shot(AbsRel) 수치와 참고용으로 대조함")
    set_bullet_lead(C[50], "유사 대역 모델: ", "ZoeDepth(ZoeD_NK, 2.0m 16.09%), NDDepth(NDDepth_N, 2.0m 17.14%), MetaDepth(3.0m 22.39%)는 논문 실내 Zero-shot(11.9~33.1%)과 유사한 대역에 위치함")
    set_bullet_lead(C[51], "괴리 발생 모델 및 한계: ", "Depth Anything V3(Short Range 31.39%, 정면 전체 30.89%)는 논문 대비 +20%p 이상 괴리가 발생했고, Metric3D v2(일부 백본 발산) 및 PatchRefiner V2(실외 전용 334.14%)도 큰 차이를 보임. 단, 모서리 경계 번짐(Edge Bleeding)과 수동 세팅 오차가 포함되어 있어 직접적인 성능 차이로 단정하기는 어려움")

    set_p_text(C[53], "A2. 공개 벤치마크(NYUv2, KITTI 등) 동일 환경 재구동 검증은 수행하지 않음")
    set_bullet_lead(C[54], "검증 현황: ", "당사 산업용 카메라 환경에서 수집한 근거리 물체 길이 오차(MAPE)를 바탕으로 논문 수치와 간접 참고 비교만 수행함")
    set_bullet_lead(C[55], "해석 한계: ", "모서리 깊이 번짐(Edge Bleeding) 및 수동 계측 세팅 오차가 포함되어 있으므로, 논문 AbsRel과의 1:1 동등 재현 여부를 판단하기는 어려움")

    set_p_text(C[70], "A5. 자체 실험 내 촬영 거리·촬영 각도·물체 수 변화에 따른 정량적 성능 변화는 아래 표와 같음")
    t71_rows = C[71].findall(f"{W}tr")
    t71_hdr = ["실험 조건 항목", "자체 실험 변화 범위", "성능 변화 결과 (물체 길이 MAPE)", "주요 원인 및 해석"]
    for ci, txt in enumerate(t71_hdr):
        set_cell_content(t71_rows[0].findall(f"{W}tc")[ci], txt, color="FFFFFF", bold=True)
    t71_data = [
        (
            "촬영 거리 변화",
            "Very Short(0.3~1.0m, 4구간) vs Short(1.5~3.0m, 4구간)",
            "1.0m 이하 초근접 구간에서 전 모델 오차 급증(대표 모델 평균 64.32%~1,325.49%, DA3가 64.32%로 최선). 2.0~3.0m 구간에서 가장 안정(ZoeDepth 2.0m 16.09%, NDDepth 2.0m 17.14%)",
            "초근접 촬영 시 단안 모델의 근거리 깊이 하한 이탈과 배경 단서 감소가 겹쳐 Z축 스케일 오차가 크게 확대됨",
        ),
        (
            "촬영 각도 변화",
            "Pitch(-15°~+30°, 4종) × Yaw(-30°~+30°, 5종) 총 20개 조합",
            "상향(Pitch -15°) 및 좌우 외곽(Yaw ±30°)에서 오차 상승(전체 대표모델 평균 Pitch -15° 178.29% vs Pitch +30° 137.79%, Yaw ±30° 160~164% vs 정면 148.15%)",
            "비수평·측면 구도에서는 원근 왜곡과 양 끝점 깊이 차(ΔZ)가 커져 오차가 증가하며, 하향 부각(Pitch +30°) 시 바닥 단서 확보로 오차가 상대적으로 감소함",
        ),
        (
            "대상 물체 수 변화",
            "단일 물체(1개) vs 다중 물체(3개 배치), 1.0~3.0m 구간",
            "다중 배치 시 NDDepth(+16.31%p), ZoeDepth(+13.35%p), UniDepthV2(+4.77%p) 오차 증가(1.5~3.0m 구간 기준 NDDepth +5.28%p, UniDepthV2 +6.38%p)",
            "인접 물체 간 가림(Occlusion) 및 경계 깊이 간섭으로 모서리 깊이 추정이 불안정해짐",
        ),
        (
            "카메라·렌즈 (고정)",
            "Hikrobot 산업용 카메라 + 12mm 렌즈 (단일 고정 조건)",
            "동일 카메라 조건에서 실측 K 적용 시 DA3 오차 감소(Track A 41.32% vs 추정 K 63.88%), UniDepthV2는 실측 K+3D 포인트 결합 시 크게 개선(Track C 67.23%)",
            "타 카메라·렌즈와의 교체 비교는 미수행하였으며, 카메라 내부 파라미터(K) 제공 여부에 따른 영향만 검증함",
        ),
        (
            "조명 조건 (고정)",
            "일반 실내 고정 조명 (조건 변화 비교 미수행)",
            "조명 변수 변화에 따른 정량 비교 데이터 없음",
            "조명 조건 변화 실험은 별도로 수행하지 않음(향후 반사·그림자 등 조명 변화 영향은 추가 검토 필요)",
        ),
    ]
    for ri, row_vals in enumerate(t71_data, start=1):
        tcs = t71_rows[ri].findall(f"{W}tc")
        set_cell_content(tcs[0], row_vals[0], color="1B365D", bold=True)
        for ci in range(1, 4):
            set_cell_content(tcs[ci], row_vals[ci], color="334155", bold=False)

    # --- 1-4 ---
    set_p_text(C[75], "• 원근 역투영 수식상 물체 길이 오차는 추정 깊이(Z) 오차를 간접적으로 반영하나, 경계 번짐(Edge Bleeding) 등이 결합되어 직접 지표로 단정하기는 어려움")
    set_p_text(C[76], "• 1차 실험에서는 카메라-물체 간 절대 거리 오차를 별도 산출하지 않았으며, 수동 정렬·배치 오차로 기존 데이터 재계산에는 한계가 있음")
    set_p_text(C[77], "• 확인된 한계(초근접 스케일 이탈·경계 번짐)는 8×8 Zone ToF 결합 및 전경 우선 추출을 적용한 소규모 샘플(4장) 테스트에서 오차 절감 가능성을 확인함")
    set_p_text(C[79], "A1. 물체 길이 오차는 정면 조건에서 거리 정확도를 간접 반영하나, 직접 지표로 단정하기는 어려움")
    set_p_text(C[84], "A2. 별도의 구분 검증은 수행하지 않았으며, 기존 데이터만으로 정확한 재계산은 어려움")

    # --- 2장 ---
    set_p_text(C[95], "• 현행 순수 SW 단독 방식은 구간별 최저 평균 오차가 약 16~17%(2.0m) 수준으로, 현시점에서 목표 기준(5% 이내)을 충족하기는 어려움")
    set_p_text(C[96], "• Jetson AGX Orin 기준 SW 단독으로 5% 오차와 5 FPS를 동시 달성하기는 어려우나, ToF 센서 결합 시 경량 모델을 통한 속도 향상을 기대해 볼 수 있음")
    set_p_text(C[97], "• 추가 학습·데이터 정밀화를 통한 개선 여지는 있으나, 단기적으로 5% 이내 신뢰성 확보를 위해서는 ToF 보조 센서 결합 검토가 현실적 대안으로 판단됨")

    set_p_text(C[99], "A1. 현시점 실험 결과 기준 SW 단독만으로는 목표 정확도(5% 이내) 확보가 어려울 것으로 판단됨")

    set_p_text(C[103], "A2. 선행 연구의 파인튜닝 개선 사례 및 자체 실험 결과를 볼 때 추가 개선 여지는 충분히 있을 것으로 판단됨")
    set_bullet_lead(C[104], "자체 실험 근거: ", "실측 카메라 내부 파라미터(K) 적용 시 Depth Anything V3의 오차가 감소(Track A 41.32% vs Track B 63.88%)했고, UniDepthV2는 실측 K와 3D 포인트 결합 시 큰 폭의 오차 감소를 보임(Track C 67.23% vs Track A 130.68%)")
    set_bullet_lead(C[105], "선행 논문 근거: ", "Metric3D V2, ZoeDepth, HyDen 등 기존 논문에서 파인튜닝(Fine-tuning)을 통해 깊이 추정 성능이 유의미하게 개선된 결과가 보고됨")
    set_bullet_lead(C[106], "종합 판단: ", "이러한 결과를 고려할 때 추가 학습 및 보정 알고리즘 적용을 통한 정확도 개선 여지는 충분히 있을 것으로 보이나, 본 과제에서 파인튜닝은 아직 수행하지 않아 구체적인 개선 폭은 추후 검증이 필요함")

    set_p_text(C[108], "A3. 유의미한 오차 절감은 기대할 수 있으나, 5% 이내 진입 여부를 현시점에서 정량적으로 단정하기는 어려움")
    set_bullet_lead(C[110], "판단 한계: ", "현행 오차(16~40%대)에서 5% 이내로 진입하려면 큰 폭의 개선이 필요하며, 실제 개선 수치는 독립 테스트 데이터 평가 전까지 단정하기 어려움")

    set_p_text(C[112], "A4. Jetson AGX Orin 기준 SW 단독 동시 달성은 어려울 것으로 판단되나, 센서 결합 시 경량 모델을 통한 속도 향상을 기대해 볼 수 있음")
    set_bullet_lead(C[116], "센서 결합 시 기대 방향: ", "현시점 Jetson AGX Orin 환경에서 SW 단독으로는 5% 오차와 5 FPS를 동시에 충족하기 어려울 것으로 판단됨. 다만 향후 ToF 보조 센서 적용 시 오차 개선 폭에 따라 경량 모델(UniDepthV2 vits14/vitb14 등)을 활용하여 5 FPS 수준의 속도 향상을 기대해 볼 수 있음(상세 아래 표 참조)")

    set_p_text(C[120], "A5. 현 단계에서는 실제 산업·용접 현장 적용 검증이 이루어지지 않아 즉시 적용은 어려울 것으로 판단됨")
    set_bullet_lead(C[122], "현장 변수 미검증: ", "아크 빛(Arc glare), 흄·연기(Smoke), 금속 난반사, 진동, 가려짐(Occlusion) 등 실험실에 없는 변수가 다수 존재하므로, 실제 적용 전 현장 조건을 반영한 추가 검증이 필요함")

    set_p_text(C[124], "A6. 기술적 요인·데이터셋 수집 환경 오차·단안 기하 한계가 복합된 문제로, 개선 여지는 있으나 5% 미만 상시 유지는 불확실함")
    set_bullet_lead(C[125], "기술적 개선 가능 영역 및 데이터셋 한계: ", "1차 실험 데이터셋 수집 과정에서 보급형 수동 계측 도구 및 육안 정렬에 따른 기준값 오차가 적지 않았으며, 정밀 데이터셋 재구축·카메라 캘리브레이션·추가 학습 등을 통해 성능을 개선할 여지는 충분히 있음")
    set_bullet_lead(C[126], "근본적 한계 및 판단: ", "다만 물리적 스케일 기준 없이 단일 2D 영상만으로 절대 거리를 유일하게 결정하기 어려운 단안 카메라의 기하학적 모호성이 존재하므로, 순수 SW 방식만으로 5% 미만의 오차율을 상시 유지할 수 있을지는 현시점에서 판단하기 어려움")

    set_p_text(C[128], "A7. 일반 가변 환경 기준 현시점 순수 SW 단독 상용화는 불가능하나 개선 여지는 있으며, 완전 고정 환경에서는 조건부 활용 가능성을 검토할 수 있음")
    set_bullet_lead(C[129], "판단 근거 ① 정확도 미달: ", "7종 정량 검증에서 구간별 최저 평균 오차가 16~17% 수준으로 요구 기준(5% 이내)에 미치지 못함")
    set_bullet_lead(C[130], "판단 근거 ② 속도·환경 한계: ", "Jetson AGX Orin 기준 속도-정확도 트레이드오프가 뚜렷하며, 1차 데이터셋 수집 오차와 단안 카메라의 근본적 스케일 모호성이 존재함")
    set_bullet_lead(C[131], "최종 판단: ", "위 근거를 종합할 때 일반 가변 환경 기준 현시점에서는 SW 단독 상용화는 불가능하나, 데이터셋 정밀화 및 추가 학습 등을 통한 개선의 여지는 있음. 다만 발주처에서 언급하신 바와 같이 카메라·측정 대상·거리가 완전히 고정된 환경이라면 초기 보정 기반으로 활용 가능성을 검토해 볼 수 있으며(상세 5장 ②번 참조), 일반 환경에서 단기적으로 5% 이내 신뢰성을 확보하기 위해서는 ToF 등 독립 거리 센서와의 실시간 결합 방식을 우선 검토하는 것이 현실적 대안으로 판단됨")

    # --- 3장 ---
    set_p_text(C[135], "• 단안 AI 단독 추론 시 발생하는 초근접 Z축 스케일 이탈을 보완하기 위해 비용·연동 효율이 높은 ToF(1D, 8×8) 센서를 선정함")
    set_p_text(C[136], "• 현재 상시 장착 기반의 실시간 스케일 보정 성능 검증을 우선적으로 진행하고 있음")

    set_p_text(C[154], "• ToF 절대 Z축 기준값과 AI 깊이 맵을 결합한 소규모 샘플 테스트(4장)에서 평균 오차가 23.72%에서 6.73%로 절감됨을 확인함")
    set_p_text(C[155], "• 향후 외부 파라미터 정합 고도화 및 전체 데이터셋·다중 알고리즘 검증을 통해 5% 이내 진입 가능성을 확인할 예정임")

    set_p_text(C[172], "A3. ToF 절대 스케일 보정 계수를 영상 전체 AI 깊이 맵에 적용함으로써 비측정 영역도 거리 추정이 가능할 것으로 판단됨")
    set_bullet_lead(C[176], "ToF 단독 한계: ", "저해상도(1D, 8×8) 센서 단독으로는 물체의 정밀 경계 및 다수 픽셀의 거리를 파악하기 어려움")
    set_p_text(C[179], "A5. 타 사양 보조 센서 추가 검증 및 대상 환경 특화 모델 파인튜닝을 순차적으로 검토할 예정임")
    set_bullet_lead(C[181], "대안 ②: ", "대상 환경 및 초근접 구간에 특화된 AI 모델 파인튜닝 적용 검토")

    set_p_text(C[184], "• 현행 저해상도 ToF 센서는 단독 계측에 한계가 있어 SW·HW 실시간 결합 방식을 중심으로 검증을 진행함")
    set_p_text(C[185], "• 이미지와 센서 데이터가 함께 수집된 동일 데이터셋에서 SW 단독 추론 결과와 SW·HW 결합 추론 결과를 정량 비교함")

    set_p_text(C[187], "A1. 기존 AI(SW)와 ToF(HW)의 실시간 결합 방식으로 진행하며, HW 단독 검증은 제외함")
    set_bullet_lead(C[188], "제외 사유: ", "현행 저해상도(1D, 8×8) ToF 센서는 물체 치수·전 영역 계측을 단독으로 수행하기 어려움")

    set_p_text(C[192], "A3. 외부 파라미터 기반 3D→2D 시차 정합 후 ROI 매칭 및 Scale·Affine·RANSAC 보정·전경 추출을 결합함")
    set_bullet_lead(C[193], "결합 절차: ", "센서와 카메라의 외부 파라미터를 이용해 ToF 측정 존을 카메라 이미지에 투영한 뒤, ROI 내 AI 깊이 중앙값과 센서 실측 Z값을 매칭해 보정 모델을 적용함(세부 수식 및 해설은 3-2항 A2 참조)")

    set_p_text(C[195], "A4. 이미지·센서 동시 수집 데이터셋을 활용해 SW 단독(기준선)과 SW·HW 결합(주력) 결과를 동일 기준으로 비교 검증함(HW 단독 제외)")
    t196_rows = C[196].findall(f"{W}tr")
    t196_data = [
        ("SW 단독 방식", "포함 (기준선)", "센서 데이터와 이미지 데이터가 함께 수집된 동일 데이터셋에서 이미지만 입력해 SW 단독으로 추론한 결과를 기준선(Baseline)으로 산출"),
        ("SW·HW 결합 방식", "포함 (주력)", "동일 데이터셋에서 이미지와 ToF 센서 데이터를 함께 입력해 보정 추론을 수행하고, SW 단독 결과와 동일 평가 기준으로 정확도·속도·측정 범위를 비교 분석"),
        ("HW 단독 방식", "제외 (적용 어려움)", "현행 저해상도(1D, 8×8) ToF 센서만으로는 객체 영역 인식 및 모서리 길이 계측 등 요구 기능을 단독 수행하기 어려움"),
    ]
    for ri, row_vals in enumerate(t196_data, start=1):
        tcs = t196_rows[ri].findall(f"{W}tc")
        set_cell_content(tcs[0], row_vals[0], color="1B365D", bold=True)
        set_cell_content(tcs[1], row_vals[1], color="334155", bold=False)
        set_cell_content(tcs[2], row_vals[2], color="334155", bold=False)

    set_p_text(C[199], "A5. 동일 데이터셋 기반 SW 단독 vs SW·HW 결합 간 정량 비교가 가능함(현장 적용은 보정 고도화 후 판단 필요)")
    set_p_text(C[203], "A6. 현행 저해상도 ToF 단독으로는 객체 경계·고밀도 거리 계측이 어려우므로 AI 알고리즘 결합이 필요함")
    set_p_text(C[205], "A7. [수행 일정 별도 기입 예정]")

    # --- 4장 ---
    set_p_text(C[208], "• 현행 ToF+AI 결합 기술은 절대 거리 측정 및 단일 시점 기준 약 500×500~600×500급·수 cm 단위 수준의 전면 표면 형상 재구성까지 확장이 가능할 것으로 보임")
    set_p_text(C[209], "• 다만 mm 이하급 초정밀 3D 스캐닝은 입력 해상도 제약과 고사양 GPU 비용 이슈가 있어 상용 3D 스캐너 대비 경제성(ROI) 검토가 선행되어야 함")

    set_p_text(C[213], "A2. 보정된 깊이 맵과 카메라 내부 파라미터(K)를 기반으로 다지점 3차원 좌표(X, Y, Z) 및 가시 영역 표면 형상 생성이 가능할 것으로 판단되나, 입력 해상도 및 단일 시점 제약이 존재함")
    set_p_text(C[215], "A3. 다지점 3D 좌표를 통해 가로·세로·높이 치수 재구성은 가능할 것으로 보이나, 미세 굴곡 및 초정밀 표면 복원에는 한계가 있음")
    set_bullet_lead(C[217], "미세 굴곡 한계: ", "일부 알고리즘에서 지원하나 현재 검증 범위에 포함되지 않아 정밀도를 판단하기 어려움")
    set_p_text(C[220], "A4. 보정된 깊이 맵 역투영을 통해 3D Point Cloud 및 기본 형상 데이터 생성은 가능할 것으로 보이나, 초정밀 복원 및 고해상도 추론 시 VRAM 비용 제약이 존재함")
    set_bullet_lead(C[222], "고해상도 제약: ", "모델 입력 해상도 제한으로 초정밀 복원은 어려우며, 고해상도 추론 시 요구 VRAM이 급증하므로 하드웨어 비용 대비 효율성 검토가 필요함")
    set_p_text(C[224], "A5. 모델 유효 추론 해상도 기준 약 500×500~600×500급(약 20만~30만 포인트), 정밀도는 수 cm 단위(약 1~5 cm급)의 단일 시점 전면 표면 형상 재구성이 가능할 것으로 판단됨")
    set_p_text(C[230], "A7. 현 단계에서는 도입한 ToF 센서의 검증이 완료되지 않아 추가적인 HW 센서가 필요할지 여부를 판단하기 어려움")
    set_p_text(C[232], "A8. 절대 거리 보정 기반의 기술적 확장은 가능할 것으로 보이나, 고성능 GPU 비용 대비 상용 3D 스캐너의 경제성(ROI) 검토가 선행되어야 함")

    # --- 5장 ---
    set_p_text(C[237], "• 현재까지의 1차 SW 단독 검증(종료)과 ToF 보정 소규모 샘플 결과를 바탕으로 5가지 개발 방향(①~⑤)의 실현 가능성과 한계를 검토함")
    set_p_text(C[238], "• 현 단계에서 목표 오차율(5% 이내) 달성에 가장 현실적인 대안은 ④ HW 센서(8×8 Zone ToF) + AI 실시간 결합 방식으로 판단됨(현재 검증 진행 중, 1월 중순 종료 예정)")
    set_p_text(C[239], "• 향후 ④번 검증 결과를 바탕으로 고정 환경 초기 보정 드리프트 검증, 3D 형상 복원 확장 여부 등을 단계적으로 검토할 예정임")

    set_p_text(C[242], "▸ ① 카메라 영상 및 SW 알고리즘만을 활용한 거리 추정 (수행종료)   |   실현 가능성: 낮음 · 현시점 5% 이하 확보 어려움")
    set_bullet_lead(C[245], "추가 필요사항 및 개발 기간 판단: ", "대규모 데이터셋 정밀 구축 및 도메인 파인튜닝을 통해 개선 여지는 있으나, 순수 SW만으로 5% 이내 오차를 일관되게 보장하기는 불확실함")
    set_bullet_lead(C[246], "구체적 검증 계획: ", "1차 검증에서 단독 5% 달성이 어려움이 확인되었으므로 추가 단독 검증은 계획하지 않으며, SW·HW 결합 방식의 성능 개선 폭을 비교하는 기준선(Baseline)으로 활용함")

    set_p_text(C[247], "▸ ② HW 센서를 학습 및 초기 보정용으로 활용한 SW 기반 거리 추정   |   실현 가능성: 조건부 가능 · 고정 환경 한정")
    set_bullet_lead(C[248], "현황 및 예상 성능: ", "카메라 위치·작업 거리·조명·피사체 조건이 고정된 환경에서는 현재 센서 보정 알고리즘이 실제 깊이 기준점을 잡는 방식으로 동작하므로 초기 보정용 SW 기반 거리 추정은 충분히 가능할 것으로 보임. 다만 초기 보정 성능이 지속적으로 유지되는지는 추가 테스트가 필요함")
    set_bullet_lead(C[249], "한계점: ", "작업 거리나 환경이 수시로 변하는 조건에서는 스케일 재이탈(드리프트) 위험이 있어 주기적 재보정이 필요하며, 초기 보정 이후 성능 유지 여부에 대한 검증이 선행되어야 함")
    set_bullet_lead(C[250], "추가 필요사항 및 개발 기간 판단: ", "적용 대상 환경 데이터(카메라 고정 여부, 측정 대상 종류, 물체 이동 여부에 따른 샘플 이미지 및 센서 데이터 등)가 필요함. ④번 실시간 결합 검증이 종료된 이후 대상 환경 데이터만 확보된다면 약 1주일 내로 초기 보정 드리프트 성능 검증이 가능할 것으로 보임")

    set_p_text(C[252], "▸ ③ HW 센서만을 활용한 단독 거리 측정   |   실현 가능성: 현행 ToF 센서 기준 적용 어려움")
    set_bullet_lead(C[253], "현황 및 예상 성능: ", "현재 도입·검토 중인 1D ToF(1×1) 및 8×8 Zone ToF(64존)는 저해상도 기준 센서로 단독 계측 기능 수행이 어려움")

    set_p_text(C[257], "▸ ④ HW 센서와 AI 알고리즘을 실시간으로 결합한 거리 추정 (현재 수행 중)   |   실현 가능성: 높음")
    set_bullet_lead(C[259], "한계 및 미검증 사항: ", "전체 거리(0.3~3.0m) 및 다양한 종류의 물체에 대한 보정 성능 검증과, 경량 모델 결합 시 5 FPS 및 오차율 5% 미만 동시 달성 여부에 대한 추가 검증이 필요함")
    set_bullet_lead(C[260], "추가 필요사항 및 개발 기간 판단: ", "외부 파라미터 정밀 정합 고도화 및 경량 모델(UniDepthV2 vits14/vitb14 등) 결합 검증을 현재 수행 중이며, 1월 중순 중으로 1차 결합 검증이 종료될 수 있을 것으로 보임")
    set_bullet_lead(C[261], "구체적 검증 계획: ", "8×8 Zone ToF 정합 고도화 및 전체 거리(0.3~3.0m)·다중 물체·경량 모델 대상 오차율(5% 이내)과 처리 속도(5 FPS) 정량 비교 검증을 우선 완료함")

    set_bullet_lead(C[264], "한계점: ", "AI 모델 입력 해상도 제한으로 미세 굴곡·초정밀 복원에 한계가 있어 정밀한 3D 형상 재구성은 어려움")

    t270_rows = C[270].findall(f"{W}tr")
    t270_data = [
        ("① SW 단독 거리 추정 (종료)", "낮음 (단독 5% 어려움)", "Short Range 최저 25.88%(2.0m 16.09%) / 절대 스케일 모호성 및 초근접 오차 증가", "정밀 데이터 구축 및 파인튜닝으로 개선 여지는 있으나 5% 상시 유지 불확실"),
        ("② HW 초기 보정 + SW", "조건부 가능 (고정 환경)", "고정 환경 초기 보정 가능성 확인 / 환경 변화 시 드리프트(재이탈) 유지 여부 미검증", "대상 환경 샘플 데이터 확보 시 ④번 종료 후 약 1주일 내 드리프트 검증 가능"),
        ("③ HW 단독 거리 측정", "적용 어려움 (현행 ToF)", "현행 저해상도(1D, 8×8) ToF로는 객체 경계·치수 계측 단독 수행 어려움", "고해상도 3D 센서·스캐너로 HW 교체 및 단가 검토 필요"),
        ("④ HW + AI 실시간 결합 (수행 중)", "높음 (1순위 검토)", "8×8 ToF+DA3 샘플(4장) 평균 6.73%(개별 3.69%) 확인 / 전체 거리·다중 물체·경량 모델 검증 진행 중", "외부 파라미터 정합 고도화 및 전체 거리·경량 모델 결합 검증 (1월 중순 종료 예정)"),
        ("⑤ HW + AI 3D 재구성", "중장기 검토", "단일 시점 전면 표면(약 500×500급·수 cm 수준) 복원 가능 / 초정밀 복원·GPU 비용 제약", "④번 절대 거리 정확도 확보 후 다중 시점 정합 및 상용 스캐너 대비 ROI 검토"),
    ]
    for ri, row_vals in enumerate(t270_data, start=1):
        tcs = t270_rows[ri].findall(f"{W}tc")
        set_cell_content(tcs[0], row_vals[0], color="1B365D", bold=True)
        for ci in range(1, 4):
            set_cell_content(tcs[ci], row_vals[ci], color="334155", bold=False)

    # =========================================================================
    # STEP 2: 새 단락·표 삽입 (Word 네이티브 OMML 수식 + 간결한 약어 표)
    # =========================================================================
    def insert_after(ref_el, new_els):
        parent = ref_el.getparent()
        pos = list(parent).index(ref_el) + 1
        for offset, el in enumerate(new_els):
            parent.insert(pos + offset, el)

    def insert_before(ref_el, new_els):
        parent = ref_el.getparent()
        pos = list(parent).index(ref_el)
        for offset, el in enumerate(new_els):
            parent.insert(pos + offset, el)

    # 2-1. 5장 하단 종합 의견 틀 추가 & 기존 C[268] 제거
    new_box = copy.deepcopy(tpl_box)
    box_tc = new_box.findall(f"{W}tr")[0].findall(f"{W}tc")[0]
    box_ps = box_tc.findall(f"{W}p")
    box_title_tpl = copy.deepcopy(box_ps[0])
    box_item_tpl = copy.deepcopy(box_ps[1])
    for bp in box_ps:
        box_tc.remove(bp)

    set_p_text(box_title_tpl, "■ 연구진 종합 의견 (연구 수행 배경·과정 및 향후 확장 의견)", color="1B365D", bold=True)
    box_tc.append(box_title_tpl)

    for lead, desc in [
        ("1. 연구 수행 기준 및 배경: ", "[작성 가이드] 초기 단일 알고리즘 사전 테스트에서 확인된 단안 방식의 한계 → 오픈소스·공개 가중치 기반 7종 실성능 기준선(Baseline) 확보 → 저비용 ToF 보조 센서 결합 검토로 전환한 기술적 배경과 판단 기준을 정리"),
        ("2. 현재까지의 수행 과정 및 현황: ", "[작성 가이드] ① 1차 SW 단독 검증(종료) → ② 1D/8×8 Zone ToF 시차 정합·보정 파이프라인 구축 및 소규모 샘플 검증(평균 오차 23.72% → 6.73%) → ③ 전체 거리(0.3~3.0m)·다중 물체·경량 모델 실시간 결합 검증 진행 중(1월 중순 종료 예정)"),
        ("3. 추가적으로 검토·확장 가능한 항목 (의견): ", "[작성 가이드] ④번 실시간 결합 검증 완료 후 추가로 추진 가능한 항목을 정리 — 예: (a) 고정 환경 초기 보정 드리프트 검증(데이터 확보 시 약 1주 소요), (b) 다중 카메라 확장·정합 기초 검토, (c) 3D Point Cloud 기초 형상 복원 가능성 및 상용 3D 스캐너 대비 경제성(ROI) 검토 등"),
    ]:
        bp = copy.deepcopy(box_item_tpl)
        set_bullet_lead(bp, lead, desc, bullet="• ")
        box_tc.append(bp)

    insert_after(C[270], [copy.deepcopy(tpl_blank), new_box])
    C[268].getparent().remove(C[268])

    # 2-2. 4-A5, 4-A7 상세 불릿
    insert_after(C[224], [
        clone_p_with_lead(tpl_bullet, "형상 해상도 (포인트 밀도): ", "ToF 센서 자체는 8×8 저해상도 기준 센서이나, AI 깊이 맵과 결합하면 모델 내부 유효 추론 해상도 기준 약 500×500~600×500급(약 20만~30만 포인트 수준)의 단일 시점 전면 표면 3D Point Cloud 생성이 가능함(원본 2448×2048 이미지를 내부 다운스케일 후 업샘플링하는 구조이며, 1024×1024급 이상 고해상도 추론 시 VRAM·연산량 부담이 급증하는 제약 존재)"),
        clone_p_with_lead(tpl_bullet, "형상 정밀도 (오차 수준): ", "8×8 ToF+DA3 소규모 샘플(4장) 기초 테스트에서 평균 치수 오차 약 1.1 cm(6.73%), ToF 정합 오차(RMSE) 약 2.7~7.8 cm 수준을 확인함. 이를 고려할 때 현 단계에서는 수 cm 단위(약 1~5 cm급)의 개략적 외형·치수 및 전면 표면 형상 재구성이 현실적 수준으로 판단되며, mm 이하급 미세 굴곡·초정밀 표면 복원은 현 구성만으로는 어려울 것으로 보임(구체적 정밀도는 별도 3D 검증 후 확정 필요)"),
    ])
    insert_after(C[230], [
        clone_p_with_lead(tpl_bullet, "판단 유보 사유: ", "현재 도입한 1D 및 8×8 Zone ToF 센서의 전체 거리·다중 모델 결합 검증이 진행 중이므로, 현시점에서 추가 HW 센서 도입 필요 여부를 단정하기는 어려움. 우선 현행 ToF 센서 검증을 마친 뒤 결과에 따라 추가 센서 필요성을 검토할 예정임"),
    ])

    # 2-3. 3-3 A3 외부 파라미터 설명
    insert_after(C[193], [
        clone_p_with_lead(tpl_bullet, "외부 파라미터(Extrinsics)란: ", "카메라 렌즈 중심과 ToF 센서 중심은 물리적으로 서로 떨어져 나란히 장착되므로, 두 장비 사이의 물리적 위치 차이(가로 dx, 세로 dy, 앞뒤 dz — mm 단위)와 바라보는 방향 차이(상하 pitch, 좌우 yaw, 기울기 roll — 도(°) 단위)를 수치로 나타낸 값임. 이 값을 정확히 알아야 센서가 측정한 3D 거리 지점을 카메라 사진 위의 정확한 픽셀 위치로 옮겨 짝지을 수 있음(근거리 시차 보정)"),
    ])

    # 2-4. 3-2 A2 보정 방식 4단계 + Word 네이티브 OMML 수식 + 쉬운 해설 통합 (중복 제거) & 기호 설명 표
    set_bullet_lead(C[165], "적용된 센서 기반 깊이 보정 방식 (MDV/calibrators 구현 기준): ", "아래 4단계 파이프라인으로 센서의 실제 거리를 AI 사진 깊이에 맞춤(이후 항목에서는 본 절 참조)")

    p_32_step1 = clone_p_with_math(
        tpl_subbullet, "◦ ", "1) 3D→2D 좌표 정합 및 ROI 추출",
        make_omath(omml_sub("P", "cam"), omml_r(" = ", True), omml_r("R"), omml_r(" · ", True), omml_sub("P", "tof"), omml_r(" + ", True), omml_r("t")),
        "유효 상태·거리(0.04~4.0m) 필터링 후, 카메라와 센서 간 위치·각도 차이(외부 파라미터)를 반영해 ToF가 잰 3D 지점을 카메라 사진 픽셀에 투영함. 투영된 구역 중심부(1D 60%, 8×8 80%) 내 AI 깊이 중앙값과 센서 실측 거리를 짝지어 매칭함",
    )
    p_32_step2 = clone_p_with_math(
        tpl_subbullet, "◦ ", "2) 1D ToF 단일 배율 보정",
        make_omath(
            omml_r("s"), omml_r(" = ", True),
            omml_frac([omml_sub("Z", "tof")], [omml_sub("d", "mono")]),
            omml_r(",  ", True),
            omml_sub("D", "cal"), omml_r(" = ", True), omml_r("s"), omml_r(" · ", True), omml_sub("D", "mono"),
        ),
        "측정점이 1개이므로 센서가 잰 실제 거리와 AI 추정 거리의 비율(배수)을 구해 사진 전체 AI 깊이 맵에 똑같이 곱해 크기를 맞춤(DA2 등 역깊이 출력 모델은 직선 보정 후 역수를 취해 미터 거리로 변환)",
    )
    p_32_step3 = clone_p_with_math(
        tpl_subbullet, "◦ ", "3) 8×8 Zone ToF 다중 지점 보정",
        make_omath(omml_sub("D", "cal"), omml_r(" = ", True), omml_r("s"), omml_r(" · ", True), omml_sub("D", "mono"), omml_r(" + ", True), omml_r("t")),
        "카메라 화각 내 유효 존(약 33~36존)을 활용해 ① 튀는 값을 뺀 중간 배율만 곱하거나(Scale-only), ② 배율과 일정하게 밀린 거리 오차(오프셋)를 함께 직선으로 맞추고(Huber-IRLS Affine, 불안정 시 Scale 자동 전환), ③ 배경이 섞인 이상치 구역을 걸러낸 뒤(1D RANSAC ±12%) 측정 대상 물체와 가까운 구역에 더 큰 비중을 두어 보정(국소 가중)함",
    )
    p_32_step4 = clone_p_with_lead(
        tpl_subbullet,
        "4) 경계 번짐(Edge Bleeding) 완화: ",
        "물체 모서리(측정 끝점) 주변 패치에서 배경 깊이가 섞이는 현상을 줄이기 위해 중앙값 대신 하위 20% 백분위수(가까운 전경 표면) 깊이를 추출하는 전경 우선 추출(foreground) 방식을 병행함",
        bullet="◦ ",
    )
    tbl_32_sym = build_styled_table(
        tpl_tbl4,
        ["기호", "명칭", "단위", "비전공자용 쉬운 설명"],
        [
            (make_omath(omml_sub("P", "tof"), omml_r(", ", True), omml_sub("P", "cam")), "센서 / 카메라 3D 좌표", "m", "ToF 센서 기준 3D 위치를 카메라 기준 3D 위치로 변환한 좌표"),
            (make_omath(omml_r("R"), omml_r(", ", True), omml_r("t")), "외부 파라미터 (회전·이동)", "°, mm", "카메라와 ToF 센서 사이의 각도 차이(R)와 물리적 장착 거리 차이(t)"),
            (make_omath(omml_sub("Z", "tof")), "ToF 센서 실측 거리", "m", "ToF 센서가 직접 빛의 왕복 시간으로 측정한 실제 거리"),
            (make_omath(omml_sub("d", "mono")), "AI 추정 깊이 (ROI 중앙값)", "m (상대값)", "ToF 측정 구역에 해당하는 카메라 사진 영역에서 AI가 추정한 깊이 대표값"),
            (make_omath(omml_sub("D", "mono"), omml_r(", ", True), omml_sub("D", "cal")), "원본 / 보정 AI 깊이 맵", "m", "보정 전 AI 전체 깊이 지도와 센서로 보정한 최종 깊이 지도"),
            (make_omath(omml_r("s"), omml_r(", ", True), omml_r("t")), "스케일 배율 / 거리 오프셋", "무차원, m", "AI 깊이에 곱해 크기를 맞추는 배율(s)과 전체적으로 밀린 거리를 더하는 보정값(t)"),
            (make_omath(omml_r("a"), omml_r(", ", True), omml_r("b")), "역깊이 선형 보정 계수", "1/m", "역깊이(1/거리) 출력 모델(DA2 등)을 직선 정렬할 때 쓰는 계수"),
        ],
        col_widths=[1800, 2100, 1100, 4000],
    )
    insert_after(C[165], [p_32_step1, p_32_step2, p_32_step3, p_32_step4, tbl_32_sym])
    for old_idx in (166, 167, 168, 169, 170):
        C[old_idx].getparent().remove(C[old_idx])

    # 2-5. 1-4 A1 비전공자용 수식 해설 + 기호 설명 표 (Word 네이티브 OMML 기호)
    p_14_easy = clone_p_with_lead(
        tpl_bullet,
        "비전공자를 위한 수식 쉬운 이해: ",
        "사진 속 물체의 양 끝점 위치(픽셀 좌표)와 AI가 추정한 깊이(Z)를 카메라 렌즈 정보(K)에 대입해 3차원 공간 좌표를 구한 뒤, 두 점 사이의 직선거리(물체 길이)를 계산하는 공식임. 카메라와 물체가 정면으로 평행하고 경계 번짐이 없는 이상적 조건에서는 물체 길이 오차율과 카메라-물체 간 깊이 오차율이 같은 비율로 비례하지만, 실제 촬영에서는 각도 기울어짐과 모서리 경계 번짐이 섞여 두 오차에 차이가 발생함",
    )
    tbl_14_sym = build_styled_table(
        tpl_tbl4,
        ["기호", "명칭", "단위", "비전공자용 쉬운 설명"],
        [
            (make_omath(omml_sub("P", "1"), omml_r(", ", True), omml_sub("P", "2")), "역투영 3D 좌표", "m", "카메라를 원점으로 했을 때 물체 양 끝점의 실제 3차원 공간 위치 [X, Y, Z]"),
            (make_omath(omml_r("(", True), omml_sub("x", "i", sub_roman=False), omml_r(", ", True), omml_sub("y", "i", sub_roman=False), omml_r(")", True)), "이미지 픽셀 좌표", "px", "사진 위에서 물체의 시작점(i=1)과 끝점(i=2) 위치 (+0.5는 픽셀 중앙 보정)"),
            (make_omath(omml_sub("f", "x", sub_roman=False), omml_r(", ", True), omml_sub("f", "y", sub_roman=False)), "카메라 초점거리", "px", "카메라 캘리브레이션으로 구한 렌즈의 가로·세로 확대 배율 특성"),
            (make_omath(omml_sub("c", "x", sub_roman=False), omml_r(", ", True), omml_sub("c", "y", sub_roman=False)), "카메라 주점(광학 중심)", "px", "카메라 렌즈 중심이 사진에 맺히는 기준 픽셀 좌표"),
            (make_omath(omml_sub("Z", "i", sub_roman=False)), "끝점 추정 깊이", "m", "AI 모델이 물체 양 끝점 픽셀에서 추정한 카메라로부터의 직선 거리"),
            (make_omath(omml_sub("Z", "est"), omml_r(", ", True), omml_sub("Z", "gt")), "추정 거리 / 실제 거리", "m", "AI가 추정한 카메라-물체 간 거리와 실제 기준 거리"),
            (make_omath(omml_sub("L", "est"), omml_r(", ", True), omml_sub("L", "gt")), "추정 길이 / 실제 길이", "m", "수식으로 계산한 물체 추정 길이와 자로 잰 실제 물체 길이"),
            (make_omath(omml_r("Δ", True), omml_r("Z")), "양 끝점 깊이 차이", "m", "두 끝점의 추정 깊이 차이. 각도 기울어짐이나 경계 번짐 시 커짐"),
        ],
        col_widths=[1600, 2000, 900, 4500],
    )
    insert_after(C[82], [p_14_easy, tbl_14_sym])

    # 2-6. 1-1 A1 지표 차이 안내
    insert_after(C[14], [
        clone_p_with_lead(
            tpl_bullet,
            "지표 차이 및 참고 비교 안내: ",
            "위 표의 기존 논문 수치는 이미지 전체 픽셀의 절대 깊이 오차(AbsRel)인 반면, 자체 실험 결과는 3D 역투영으로 계산한 물체 양 끝점 간 길이 오차(MAPE)임. 정면 평행이고 경계 번짐이 없는 이상 조건에서만 두 지표가 같은 비율로 비례하며, 실제 실험에서는 ① 모서리 경계 번짐(Edge Bleeding), ② 비수평 촬영 각도, ③ 수동 계측 세팅 오차, ④ 평가 범위 차이(전체 픽셀 vs 물체 끝점)가 작용하므로 직접 비교가 아닌 참고용 비교로만 활용해야 함(상세 수식·기호 설명은 1-4항 A1 참조)",
        )
    ])

    # 2-7. 문서 처음 약어 표 (긴 설명 삭제 -> 깔끔한 2열 간단 표!)
    p_abbr_title = clone_p_plain(tpl_sec_h2, "■ 주요 약어 정리")
    tbl_abbr = build_styled_table(
        tpl_tbl3,
        ["약어 / 기호", "원어 (한글명)"],
        [
            ("AbsRel", "Absolute Relative Error (절대 상대 깊이 오차)"),
            ("MAPE", "Mean Absolute Percentage Error (평균 절대 백분율 오차)"),
            ("ToF", "Time of Flight (광비행시간 거리 센서)"),
            ("FPS", "Frames Per Second (초당 처리 프레임 수)"),
            ("K", "Camera Intrinsic Matrix (카메라 내부 파라미터 행렬)"),
            ("Extrinsics", "Camera-Sensor Extrinsics (카메라-센서 외부 파라미터)"),
            ("FOV", "Field of View (시야각)"),
            ("ROI", "Region of Interest (관심 영역)"),
            ("RANSAC", "Random Sample Consensus (이상치 제거 추정 알고리즘)"),
            ("Huber-IRLS", "Iteratively Reweighted Least Squares (반복 가중 최소제곱)"),
            ("KPI", "Key Performance Indicator (핵심 성과 지표)"),
            ("VRAM", "Video Random Access Memory (GPU 그래픽 메모리)"),
            ("CSTM", "Canonical Camera Space Transformation (표준 카메라 공간 변환)"),
            ("Track A~D", "Evaluation Track A~D (K·출력 조합별 평가 트랙)"),
            ("SW / HW", "Software / Hardware (소프트웨어 / 하드웨어)"),
        ],
        col_widths=[2400, 6600],
    )
    insert_before(C[2], [p_abbr_title, tbl_abbr, copy.deepcopy(tpl_blank)])

    # Write v7 docx
    new_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
    with zipfile.ZipFile(DST_PATH, "w", zipfile.ZIP_DEFLATED) as zout:
        for fname, data in other_files.items():
            zout.writestr(fname, data)
        zout.writestr("word/document.xml", new_xml)

    print("SUCCESS: Updated", DST_PATH)


if __name__ == "__main__":
    main()
