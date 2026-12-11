import copy
import zipfile
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W = f"{{{W_NS}}}"
NS = {"w": W_NS}

SRC_PATH = "/home/winrain/.gemini/antigravity/brain/5607168d-3a11-436c-8052-82959c63452d/scratch/backup_v2_orig.docx"
DST_PATH = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v2.docx"


def make_run(template_rPr, text, color=None, bold=None):
    r = etree.Element(f"{W}r")
    if template_rPr is not None:
        rPr = copy.deepcopy(template_rPr)
    else:
        rPr = etree.Element(f"{W}rPr")
    if color is not None:
        c = rPr.find(f"{W}color")
        if c is None:
            c = etree.SubElement(rPr, f"{W}color")
        c.set(f"{W}val", color)
    if bold is True:
        if rPr.find(f"{W}b") is None:
            etree.SubElement(rPr, f"{W}b")
    elif bold is False:
        b = rPr.find(f"{W}b")
        if b is not None:
            rPr.remove(b)
        bCs = rPr.find(f"{W}bCs")
        if bCs is not None:
            rPr.remove(bCs)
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
    # fallback
    r = p.find(f"{W}r")
    return r.find(f"{W}rPr") if r is not None else None


def clear_runs(p):
    for child in list(p):
        if child.tag != f"{W}pPr":
            p.remove(child)


def set_summary_p(p, body_text, label_rPr, body_rPr):
    clear_runs(p)
    p.append(make_run(label_rPr, "[요약] ", color="1B365D", bold=True))
    p.append(make_run(body_rPr, body_text, color="1E293B", bold=False))


def set_bullet_p(p, title_text, body_text, arrow_rPr, title_rPr, body_rPr):
    clear_runs(p)
    p.append(make_run(arrow_rPr, "▸ ", color="2563EB", bold=True))
    p.append(make_run(title_rPr, title_text, color="1B365D", bold=True))
    if body_text:
        p.append(make_run(body_rPr, body_text, color="1E293B", bold=False))


def set_subbullet_p(p, title_text, body_text, title_rPr, body_rPr):
    clear_runs(p)
    p.append(make_run(body_rPr, "  ◦ ", color="2563EB", bold=True))
    p.append(make_run(title_rPr, title_text, color="1B365D", bold=True))
    p.append(make_run(body_rPr, body_text, color="1E293B", bold=False))


def set_cell_text(tc, text, color=None, bold=None):
    ps = tc.findall(f"{W}p")
    if not ps:
        return
    p0 = ps[0]
    tpl_rPr = get_first_rPr(p0)
    # remove extra paragraphs
    for extra_p in ps[1:]:
        tc.remove(extra_p)
    clear_runs(p0)
    p0.append(make_run(tpl_rPr, text, color=color, bold=bold))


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
    children = [c for c in body if c.tag in (f"{W}p", f"{W}tbl")]

    # Grab standard rPr templates from existing well-styled paragraphs (P4, P6)
    p4 = children[4]
    p6 = children[6]
    summary_label_rPr = get_first_rPr(p4, "1B365D")
    summary_body_rPr = get_first_rPr(p4, "1E293B")
    arrow_rPr = get_first_rPr(p6, "2563EB")
    title_rPr = get_first_rPr(p6, "1B365D")
    body_rPr = get_first_rPr(p6, "1E293B")

    # =========================================================
    # 1-1. 알고리즘 선정 배경 및 예상 결과
    # =========================================================
    set_summary_p(
        children[4],
        "초기 단계에서 논문 성능을 사전에 검토하기보다, 산업용 카메라 환경에서 단일 알고리즘의 절대 거리 추정 가능성 실성능 테스트를 우선 진행하였습니다. 사전 테스트에서 목표 정확도(5% 이내) 대비 확연히 낮은 성능을 확인한 뒤, 총 7종 알고리즘으로 검증 대상을 확대해 실성능을 정량 분석한 결과 순수 SW 단독 방식만으로는 요구 정확도 확보가 어렵다는 결론에 도달하여 ToF 보조 센서 도입을 검토·테스트하고 있습니다. 아울러 기존 논문은 픽셀 단위 깊이 오차(AbsRel)를, 본 실험은 3D 역투영 기반 물체 길이 오차(MAPE)를 평가하였으므로 두 결과를 단순 직접 비교하는 데에는 한계가 있습니다.",
        summary_label_rPr,
        summary_body_rPr,
    )

    set_bullet_p(
        children[7],
        "이번 실험의 추진 경과 및 기대 성능: ",
        "초기 단계에서는 기존 논문의 공개 성능을 먼저 검토하여 기대치를 설정하기보다, 실제 산업용 카메라 환경에서의 실성능을 직접 확인하기 위한 실험부터 진행함. 먼저 단일 알고리즘을 대상으로 절대 거리 추정 가능성 사전 테스트를 수행한 결과, 요구 정확도(5% 이내) 대비 확연히 떨어지는 정확도를 확인함. 이에 타 알고리즘 7종으로 대상을 확대하여 실제 거리·각도 조건별 실성능을 정량 분석하고, 순수 SW 단독 적용의 한계를 확인하여 HW(ToF) 보조 센서 도입을 적극 검토하기 위한 근거 자료를 확보하고자 본 실험을 수행함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[8],
        "요구 정확도(5% 이내) 확보 가능성 판단: ",
        "앞서 설명한 바와 같이 초기에는 논문 검토를 선행하지 않고 단일 알고리즘의 절대 거리 추정 가능성 테스트부터 진행하였으며, 해당 사전 테스트 결과에서 소프트웨어 단독만으로는 목표 정확도(5% 이내) 확보가 어려울 것으로 추측함. 이후 7종 알고리즘으로 확대 적용해 테스트한 결과 역시 알고리즘 단독 적용이 어렵다는 결론이 도출되어, 현재는 ToF 보조 센서 도입 및 보정 방식을 테스트하고 있음.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    # TABLE 9 (11/18 기준 데이터 통일)
    tbl9 = children[9]
    rows9 = tbl9.findall(f"{W}tr")
    # R3: ZoeDepth 2.0m 16.09% (11/18 chart4 ZoeD_NK 정확 수치)
    set_cell_text(rows9[3].findall(f"{W}tc")[3], "25.88% (ZoeD_NK, 2.0m 16.09%)", color="334155")

    # =========================================================
    # 1-2. 기존 논문의 성능이 좋지 않았을 경우
    # =========================================================
    set_summary_p(
        children[13],
        "본 검증은 논문의 공개 정확도보다 오픈소스 코드 및 사전학습 가중치가 공개되어 재학습 없이 즉시 자체 검증이 가능한 알고리즘을 중심으로 선정하였으며, 일부 알고리즘(MetaDepth, Depth Anything 등)은 요청에 따라 포함했습니다. 논문 정확도 기반의 개선 가능성 사전 검토는 별도로 수행하지 않았으며, 사전 테스트에서 SW 단독 적용의 한계를 확인한 뒤 알고리즘별 실성능 기준선(Baseline)과 처리 속도 특성을 파악하여 HW(ToF) 센서 결합 방향을 검토하기 위해 실험을 수행했습니다.",
        summary_label_rPr,
        summary_body_rPr,
    )

    set_bullet_p(
        children[15],
        "선정 배경 및 기술적 사유: ",
        "자체 검증을 진행하는 것을 염두에 두고 선정하여 논문에서의 정확도보다는 오픈소스 코드와 공개 가중치가 존재하여 재학습 없이 바로 실행 가능한 알고리즘을 위주로 선정했으며, 일부 알고리즘(MetaDepth, Depth Anything 등)은 요청에 따라 선정함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[16],
        "당사 환경에서의 개선 가능성 판단: ",
        "자체 검증을 염두에 두고 진행하여 논문의 정확도를 기준으로 개선 가능성을 사전 검토한 적은 없음. 다만 사전 테스트에서 SW 단독으로는 요구 정확도 확보가 어려울 것으로 미리 예측하고 있었기 때문에 HW 센서 도입을 적극적으로 고려하고 있었음.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[17],
        "실험의 핵심 목적: ",
        "단순한 기술적 한계 확인을 넘어 ① Jetson AGX Orin 타겟 보드 기준 추론 속도(FPS) 대비 정확도 트레이드오프 파악, ② 향후 ToF 센서 기반 절대 스케일 보정 파이프라인 설계 및 적용 대상 베이스 모델 선별을 위한 정량적 기준선(Baseline) 확보를 목적으로 수행함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    # =========================================================
    # 1-3. 기존 논문의 성능이 좋았을 경우
    # =========================================================
    set_summary_p(
        children[20],
        "공개 벤치마크 재구동은 수행하지 않았으나, 정면·근거리(2.0~3.0m) 구간의 물체 길이 오차(MAPE)를 깊이 오차(AbsRel)의 근사 상한으로 간접 비교한 결과 일부 모델(ZoeDepth 16.09%, NDDepth 17.14%, MetaDepth 22.39%)은 기존 논문의 실내 Zero-shot 범위(6~33%)에 근접한 수치를 보였습니다. 반면 1.5m 이하 초근접 구간에서는 수동 계측 기준값 세팅 오차와 초근접·단순 배경 도메인 격차가 복합 작용하여 오차가 크게 증가했습니다.",
        summary_label_rPr,
        summary_body_rPr,
    )

    set_bullet_p(
        children[22],
        "논문 대비 결과 차이 및 재현성 검증: ",
        "공개 벤치마크(NYUv2, KITTI) 자체를 재구동하지는 않았음. 다만 원근 역투영 수식상 카메라와 물체가 평행한 정면 구도(Z₁ ≈ Z₂)에서는 물체 길이 추정 오차율(MAPE)이 깊이 추정 오차율(AbsRel)에 근사하게 비례하므로, 자체 실험 데이터의 근거리(2.0~3.0m) 길이 오차를 깊이 오차(AbsRel)의 근사 상한(Upper Bound)으로 간접 비교함. 그 결과 ZoeDepth(ZoeD_NK, 2.0m 16.09%), NDDepth(NDDepth_N, 2.0m 17.14%), MetaDepth(3.0m 22.39%)는 기존 논문의 실내 Zero-shot 오차 범위(11.9~33.1%)와 유사한 대역에 위치함을 확인함. 반면 Depth Anything V3(Short Range 31.39%, 정면 Pitch 0°/Yaw 0° 전체 30.89%)는 논문 Zero-shot(10.5~12.8%) 대비 약 +20%p 이상 괴리가 발생했고, Metric3D v2(초점거리 변환 민감도로 일부 백본 발산) 및 PatchRefiner V2(실외 전용 모델)도 큰 격차를 보임. 단, 본 역산 근사는 모서리 깊이 번짐(Edge Bleeding)과 수동 세팅 오차가 포함된 상한 추정치이므로 논문 AbsRel과의 1:1 동등 재현 검증으로 단정할 수는 없음.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[23],
        "성능 저하의 핵심 원인: ",
        "1차 실험에서 오차가 높게 나타난 원인은 보급형 수동 계측 도구(레이저 측정기·줄자·각도기·자 등) 및 육안 정렬에 따른 기준값 세팅 오차와 더불어, 일반 모델의 학습 환경과 다른 초근접·단순 배경 조건이 복합적으로 작용한 것으로 분석됨. 구체적으로는 ① 공개 벤치마크와 다른 산업용 카메라 내부 파라미터(K)·렌즈 화각 차이, ② 바닥 소실선·가구 등 원근 시각 단서가 부재한 단색 배경 구도, ③ 1.0m 이하 초근접 촬영 시 모델의 근거리 깊이 하한 이탈이 겹치면서 Z축 절대 스케일 오차가 크게 확대됨.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[24],
        "변경된 실험 조건 및 성능 영향: ",
        "카메라·렌즈, 촬영 거리(0.3~3.0m 8단계), 촬영 각도(Pitch 4종 × Yaw 5종 20개 매트릭스), 대상 물체(단일 vs 다중 3개) 변경에 따른 구체적 성능 영향은 아래 표와 같음(조명 조건 변화 실험은 별도 미수행).",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    # TABLE 25 (11/18 기준 데이터 통일 + 조명 미수행 사실 반영)
    tbl25 = children[25]
    rows25 = tbl25.findall(f"{W}tr")
    set_cell_text(rows25[0].findall(f"{W}tc")[2], "자체 실험 조건", color="FFFFFF", bold=True)
    set_cell_text(
        rows25[2].findall(f"{W}tc")[3],
        "1.0m 이하 초근접 구간에서 전 모델 오차가 크게 증가(대표 모델 기준 64.32%~1,325.49%, DA3가 0.3~1.0m 평균 64.32%로 최선 방어), 2.0~3.0m 구간에서 상대적으로 안정",
        color="334155",
    )
    set_cell_text(
        rows25[4].findall(f"{W}tc")[3],
        "배경 단서 소실로 Z축 스케일 저하; 다중 배치(1.0~3.0m 기준) 시 객체 간 가림·간섭으로 NDDepth(+16.31%p), ZoeDepth(+13.35%p), UniDepthV2(+4.77%p) 오차 증가(1.5~3.0m 기준 NDDepth +5.28%p, UniDepthV2 +6.38%p)",
        color="334155",
    )
    set_cell_text(rows25[5].findall(f"{W}tc")[2], "일반 실내 고정 조명 (조명 변수 비교 미수행)", color="334155")
    set_cell_text(
        rows25[5].findall(f"{W}tc")[3],
        "조명 조건 변화에 따른 정량 비교 실험은 별도로 수행하지 않음 (향후 실제 현장 적용 시 금속 반사·그림자 등 조명 변수 영향 추가 검증 필요)",
        color="334155",
    )

    # =========================================================
    # 1-4. 실험 결과의 유효성
    # =========================================================
    set_summary_p(
        children[29],
        "원근 역투영 수식상 물체 길이 오차는 추정 깊이(Z) 오차에 비례하므로 간접적으로 거리 스케일 정확도를 반영하나, 모서리 깊이 번짐(Edge Bleeding) 오차가 결합되므로 직접 거리 오차와 치수 오차의 분리 검증이 필요합니다. 기존 1차 실험에서는 카메라-물체 간 절대 거리 오차를 별도 산출하지 않았으며, 확인된 한계(초근접 스케일 붕괴, 경계 번짐)는 8×8 Zone ToF 결합 및 전경 우선 추출을 적용한 소규모 샘플(4장) 테스트에서 오차 절감 가능성을 확인했습니다.",
        summary_label_rPr,
        summary_body_rPr,
    )

    set_bullet_p(
        children[31],
        "물체 크기 추정 오차율의 지표 유효성: ",
        "본 지표는 절대 깊이 추정 알고리즘으로 얻은 깊이 맵과 카메라 내부 파라미터(K)를 이용해 이미지 내 두 픽셀 좌표 (x₁, y₁), (x₂, y₂)를 3차원 좌표로 역투영한 뒤 두 점 간 직선거리(물체 크기)를 산출하는 방식임.\n"
        "  • 실제 계산 수식: Pᵢ = [((xᵢ + 0.5) - cₓ)·Zᵢ / fₓ, ((yᵢ + 0.5) - cᵧ)·Zᵢ / fᵧ, Zᵢ]ᵀ (i=1,2), 물체 추정 길이 L_est = ‖P₁ - P₂‖₂\n"
        "  • 역산 관계: 카메라와 물체가 평행한 정면 조건(Z₁ ≈ Z₂ = Z)에서는 L_est ≈ Z_est · √(((x₂ - x₁)/fₓ)² + ((y₂ - y₁)/fᵧ)²)이므로, 동일 픽셀·카메라 조건에서 L_est / L_gt ≈ Z_est / Z_gt가 성립함. 즉, 역으로 추정 거리 Z_est ≈ Z_gt · (L_est / L_gt) 및 거리 오차율 |Z_est - Z_gt| / Z_gt ≈ |L_est - L_gt| / L_gt로 간접 추정이 가능함.\n"
        "  • 다만 촬영 각도가 기울어지거나(Z₁ ≠ Z₂) 물체 모서리에서 배경 깊이가 섞이는 경계 번짐(Edge Bleeding)이 발생하면 ΔZ 오차가 추가되므로, 물체 크기 오차율만으로 카메라-물체 간 실제 거리 정확도를 직접 단정하기는 어렵고 간접 지표로 판단해야 함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[32],
        "거리 오차와 크기 오차의 구분 검증 현황: ",
        "데이터 수집 시 레이저 거리 측정기로 촬영 거리를 측정하면서 데이터를 수집하기는 했으나, 카메라와 물체 간의 절대 거리 추정 정확도에 대한 별도 계산은 고려하지 않아 진행하지 않음. 특히 카메라 스탠드의 육안 정렬과 레이저 측정기·스탠드 간 배치 문제로 인해 기존 촬영 거리의 실측값 자체에 오차가 클 것으로 판단되므로, 정밀 정렬 환경에서 데이터를 재수집하지 않는 한 기존 데이터만으로 거리 오차를 정확히 다시 계산하기는 어려움.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[33],
        "확인된 기술적 한계 및 개선 가능성: ",
        "\n  • 기술적 한계: ① 순수 단안 AI 모델은 1.0m 이하 초근접 구간에서 Z축 절대 스케일이 크게 이탈하며, 단색·무텍스처 배경 및 비수평 촬영 각도에서 오차가 확대됨. ② 물체 외곽선(측정 끝점)에서 배경 깊이가 혼입되는 모서리 경계 번짐(Edge Bleeding)으로 인해 치수 오차가 증폭됨. ③ 1D ToF는 단일 기준점(1×1)만 제공하므로 객체와 배경이 혼재된 장면에서 보정 정밀도에 한계가 있음.\n"
        "  • 개선 가능성: 8×8 Zone ToF(VL53L5CX)의 다중 거리 정보와 3D→2D 시차 정합, RANSAC 기반 이상치 제거 + 타깃 근접 국소 가중 보정, 모서리 전경 우선 깊이 추출(하위 20% 백분위수)을 결합한 기초 샘플 테스트(Depth Anything 3 기준 4장)에서 평균 오차가 23.72%에서 6.73%로 감소(개별 샘플 3.69% 확인)하여 유의미한 개선 가능성을 확인함. 다만 소규모 샘플 기반 결과이므로 전체 거리·다중 알고리즘 대상 정식 검증이 추가로 필요함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    # =========================================================
    # 2. SW 기반 거리 추정 기술의 실용화 가능성 (AGX Orin FPS 메인, 오차율 기준 통일)
    # =========================================================
    set_summary_p(
        children[36],
        "현행 순수 SW 단독 파이프라인은 거리 구간별 최저 평균 오차가 약 16~17% 수준(2.0m 구간)으로 목표 기준(5% 이내)을 충족하지 못하며, Jetson AGX Orin 환경에서 5% 오차와 5 FPS를 동시에 만족하는 모델도 부재합니다. 단안 이미지의 근본적인 스케일 모호성 한계를 극복하기 위해서는 독립적인 물리 거리 기준(ToF 센서) 결합이 필수적입니다.",
        summary_label_rPr,
        summary_body_rPr,
    )

    set_bullet_p(
        children[38],
        "SW 단독 목표 정확도 확보 가능성: ",
        "불가능함. 캘리브레이션된 Hikrobot 산업용 카메라 기반 실험에서 전체 구간은 Depth Anything V3(41.32%), 2.0m 구간은 ZoeDepth(ZoeD_NK, 16.09%)·NDDepth(NDDepth_N, 17.14%)가 가장 우수했으나, 거리 구간별 최저 평균 오차조차 약 16~17% 수준(전체 구간 KPI 5% 이내 달성률 최대 14.46%, Short Range 최대 20.61%)으로 요구 기준인 5%를 크게 상회함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[39],
        "추가 학습, 최적화 및 보정을 통한 개선 가능성: ",
        "개선 가능함. 자체 실험 결과 Depth Anything V3는 실측 카메라 내부 파라미터(K) 적용 시(Track A 41.32% vs 추정 K Track B 63.88%) 정확도가 향상되었으며, UniDepthV2는 실측 K와 3D 포인트 출력을 함께 적용했을 때(Track C 67.23% vs Track A 130.68%) 큰 폭의 오차 감소를 보임. 또한 선행 연구 문헌(Metric3D V2, ZoeDepth, HyDen 등)에서도 도메인 파인튜닝과 아키텍처 개선을 통해 오차율을 낮출 수 있음이 보고됨. 다만 실제 산업 환경 특화 학습 및 경량화 최적화는 본 연구에서 아직 수행하지 않았으므로 정량적 개선 폭은 추후 검증이 필요함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[41],
        "목표 오차(5% 이내) 및 처리 속도(5 FPS) 동시 달성 가능성: ",
        "타겟 하드웨어(Jetson AGX Orin) 실측 결과, 속도와 정확도 간 명확한 트레이드오프가 확인되어 두 조건을 동시에 충족한 구성은 없음. 5 FPS 이상 대역에서는 UniDepthV2(vits14 Track C)가 5.98 FPS(167.22ms)로 목표 속도를 충족했으나 Short Range 오차가 55.75%(전체 113.91%)에 달했고, Metric3D_V2(vit_small)는 4.79 FPS(208.97ms)에 오차 43.23%, UniDepthV2(vitb14 Track C)는 4.01 FPS(249.54ms)에 오차 34.32%를 기록함. 반면 Short Range 정확도가 가장 높은 NDDepth(1.04 FPS, 26.35%)와 ZoeDepth(0.99 FPS, 25.88%)는 약 1 FPS 수준에 머뭄. 경량화(FP16/TensorRT) 및 해상도 조정을 통한 속도 개선 여지는 있으나, 전체 파이프라인 기준 5% 오차와 5 FPS의 동시 달성은 보조 센서 결합 없이는 입증되지 않음.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[42],
        "실제 산업 및 용접 현장 적용 가능성: ",
        "통제된 실내 환경에서도 보조 보정 없이는 적용이 어려우며, 실제 용접 현장 적용은 현 단계에서 검증되지 않음. 통제된 실험실에서도 초근거리(0.3~1.0m) 최고 성능 모델(Depth Anything V3 Track A)의 평균 오차가 64.32%(0.3m 98.03% ~ 1.0m 54.42%)에 달했으며, 실제 용접 현장에는 아크 빛(Arc glare), 흄·연기(Smoke), 금속 표면 난반사, 진동 및 가려짐(Occlusion) 등 가혹 변수가 존재하므로 현장 대표 데이터 기반 실증이 선행되어야 함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    # TABLE 44 (AGX Orin 메인, PC 최신 참고, 오차율 11/18 기준)
    tbl44 = children[44]
    rows44 = tbl44.findall(f"{W}tr")
    hdr44 = [
        "모델 및 백본 구성",
        "Jetson AGX Orin FPS (추론시간)",
        "참고 PC FPS",
        "Short Range 오차 (전체 오차)",
        "목표(5 FPS / 5%) 충족 평가",
    ]
    for ci, txt in enumerate(hdr44):
        set_cell_text(rows44[0].findall(f"{W}tc")[ci], txt, color="FFFFFF", bold=True)

    data44 = [
        ("UniDepthV2 (vits14, Track C)", "5.98 FPS (167.22 ms)", "6.55 FPS", "55.75% (전체 113.91%)", "속도 충족 / 정확도 미달"),
        ("Metric3D_V2 (vit_small, Track A)", "4.79 FPS (208.97 ms)", "7.39 FPS", "43.23% (전체 118.68%)", "속도 근접 / 정확도 미달"),
        ("UniDepthV2 (vitb14, Track C)", "4.01 FPS (249.54 ms)", "6.17 FPS", "34.32% (전체 83.83%)", "속도-정확도 준실시간 균형점"),
        ("UniDepthV2 (vitl14, Track C)", "2.56 FPS (390.06 ms)", "2.86 FPS", "29.45% (전체 67.23%)", "속도·오차 기준 미달"),
        ("NDDepth (NDDepth_N, Track A)", "1.04 FPS (957.49 ms)", "1.69 FPS", "26.35% (2.0m 17.14%)", "정확도 상위 / 속도·오차 미달"),
        ("ZoeDepth (ZoeD_NK, Track A)", "0.99 FPS (1,014.75 ms)", "1.76 FPS", "25.88% (2.0m 16.09%)", "정확도 최상위 / 속도·오차 미달"),
    ]
    for ri, row_vals in enumerate(data44, start=1):
        tcs = rows44[ri].findall(f"{W}tc")
        set_cell_text(tcs[0], row_vals[0], color="1B365D", bold=True)
        for ci in range(1, 5):
            set_cell_text(tcs[ci], row_vals[ci], color="334155", bold=False)

    # =========================================================
    # 3-1, 3-2, 3-3 문구 다듬기 및 ToF 보정 방식 추가
    # =========================================================
    set_bullet_p(
        children[51],
        "도입 배경 및 해결 과제: ",
        "기존 AI 알고리즘 단독 검증 결과 요구 수준(오차율 5% 이내) 대비 오차율이 높게 나타났으며, 주요 원인은 초근접 구간에서의 Z축 절대 스케일 붕괴로 분석됨. 이를 보완하기 위해 영상 전체의 깊이 구조는 AI가 담당하고, 실제 절대 거리(Z축)의 기준점(Anchor)을 보정할 수 있는 보조 센서로 ToF 도입을 검토함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_summary_p(
        children[56],
        "ToF 센서의 절대 Z축 기준값을 AI 깊이 맵에 결합한 소규모 샘플 테스트(4장)에서 평균 오차가 23.72%에서 6.73%까지 절감됨을 확인했으며, 정합 고도화 및 전체 데이터셋 검증을 통해 목표치인 5% 이내 진입 가능성을 검토하고 있습니다.",
        summary_label_rPr,
        summary_body_rPr,
    )

    set_bullet_p(
        children[58],
        "예상 거리 추정 정확도: ",
        "Depth Anything 3 기반 소규모 샘플 테스트(각 4장) 수행 결과, 미보정 대비 1D ToF 보정(+전경 추출) 적용 시 평균 오차가 21.42%에서 10.62%(4장 중 2장 5% 미만: 1.92%, 4.04%)로 감소했으며, 8×8 Zone ToF 보정(+전경 추출+RANSAC 국소 가중) 적용 시 평균 오차가 23.72%에서 6.73%(최대 9.95%, 개별 샘플 3.69%)로 절감됨. 이를 바탕으로 외부 파라미터 미세 정합 및 보정 고도화를 거치면 5~10% 이내, 조건 최적화 시 목표 수준인 5% 이내 진입 가능성을 기대하고 있음. 다만 아직 4장 소규모 샘플·단일 모델 기반 기초 결과이므로 대규모 데이터셋 및 타 알고리즘 대상 정식 검증을 통해 최종 확정해야 함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[70],
        "항목별 비교 및 현장 적용 가능성 판단: ",
        "SW 단독 방식과 SW·HW 결합 방식 간 거리 추정 정확도, 처리 속도(FPS), 측정 가능 범위의 정량 비교는 가능함. 실제 산업 현장 적용 가능성은 현장별 요구 기준에 따라 상이하나, 당초 제안된 목표 기준(오차율 5% 미만)을 기준으로 평가할 때 현재 단계에서는 즉시 현장 적용 가능성이 낮아 보정 고도화 및 정식 검증이 필요함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    # P60 (파란 글씨 "하위항목으로 보정 방식에 대한 설명을 넣어줘" 대체 -> 실제 구현된 보정 방식 상세)
    set_subbullet_p(
        children[60],
        "적용된 센서 기반 깊이 보정 방식 (MDV/calibrators 구현 기준): ",
        "\n    1) 3D→2D 시차 정합 및 ROI 추출: 유효 상태 코드·유효 거리(0.04~4.0m) 필터링 후 센서 외부 오프셋(dx, dy, dz)과 회전(pitch, yaw, roll)을 반영해 ToF 3D 좌표를 카메라 좌표계로 변환·투영하고, 존 ROI 중심부(1D 60%, 8×8 80%) 내 AI 깊이 맵 중앙값(d_mono)을 센서 실측 거리(Z_tof)와 매칭함.\n"
        "    2) 1D ToF (VL53L1X) 보정: 유효 측정점이 1개이므로 단일 배율 스케일 보정(scale: s = Z_tof / d_mono, D_cal = s·D_mono)을 적용함(Depth Anything V2 등 역깊이 모델은 역수 공간 정렬 inv_affine 적용).\n"
        "    3) 8×8 Zone ToF (VL53L5CX) 보정: 카메라 화각 내 다중 유효 존(약 33~36존)을 활용해 ① 전역 로버스트 Scale-only(s = median(Z_tof / d_mono)), ② Huber-IRLS 기반 Robust Affine(Z ≈ s·d + t, 깊이 분산 부족 또는 s ≤ 0 시 Scale 자동 폴백), ③ 1D RANSAC(비율 허용오차 ±12%) 이상치 제거 + 타깃 선분 근접 가우시안 가중치(σ = 0.20·W)를 결합한 국소 보정(ransac_local_scale / ransac_local_affine)을 비교 적용함.\n"
        "    4) 경계 번짐(Edge Bleeding) 완화: 측정 끝점 국소 패치에서 중앙값 대신 하위 20% 백분위수(가까운 전경 표면) 깊이를 추출하는 전경 우선 추출(foreground)을 병행함.",
        title_rPr,
        body_rPr,
    )

    # =========================================================
    # 4. HW 센서 기반 기술의 확장 가능성 (오타 및 문체 정리)
    # =========================================================
    set_bullet_p(
        children[80],
        "다지점 3차원 좌표 및 객체 치수·형상 재구성: ",
        "영상 내 여러 지점의 거리 정보를 산출하여 객체의 3차원 좌표 및 가로·세로·높이 치수 재구성이 가능함. 객체의 미세 굴곡 및 표면 형상 복원은 일부 알고리즘에서 지원하나 현재 검증 범위에는 포함되어 있지 않아 정밀도 판별이 어려우며, 초정밀 3D Point Cloud 구성은 어려울 것으로 판단됨. 이유는 알고리즘들이 추론 시 낮은 해상도의 입력만 지원하여 고해상도 이미지는 다운스케일을 수행하게 되며, 출력 결과 역시 입력 크기에 맞는 해상도로 산출되므로 정밀한 형상 복원에는 한계가 있기 때문임. 참고로 고해상도 추론을 시도할 경우 요구 VRAM이 급격하게 증가하므로 하드웨어 비용 대비 효율성 검토가 필요함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    # =========================================================
    # 5. 향후 연구개발 방향에 대한 종합 의견 요청 (사실 기반 작성)
    # =========================================================
    set_summary_p(
        children[87],
        "현재까지의 1차 SW 단독 검증과 ToF 보정 소규모 샘플 테스트 결과를 바탕으로 5가지 개발 방향(①~⑤)을 검토한 결과, 현 단계에서는 ④ HW 센서(8×8 Zone ToF)와 AI 알고리즘의 실시간 결합 방식이 목표 오차율(5% 이내) 달성에 가장 현실적인 대안으로 판단됩니다. 다만 처리 속도(5 FPS) 동시 달성 여부와 실제 산업·용접 현장 적용성은 아직 미검증 상태이므로, 단기적으로 전체 거리·다중 모델 결합 검증을 완료한 뒤 제품화 및 3D 형상 재구성 확장 여부를 단계적으로 결정할 것을 권고합니다.",
        summary_label_rPr,
        summary_body_rPr,
    )

    # P88: [검토 답변 - 작성 예정] -> [검토 답변]
    p88 = children[88]
    clear_runs(p88)
    p88.append(make_run(summary_label_rPr, "[검토 답변]", color="1B365D", bold=True))

    set_bullet_p(
        children[89],
        "① 카메라 영상 및 SW 알고리즘만을 활용한 거리 추정: ",
        "실현 가능성 낮음(목표 5% 이내 단독 달성 불가). 7종 알고리즘 검증 결과 Short Range(1.5~3.0m) 최저 오차가 25.88%(2.0m 16.09%), 초근접(0.3~1.0m)은 64.32% 이상으로 단안 카메라의 근본적 절대 스케일 모호성을 단독으로 극복하지 못함. 추가 도메인 파인튜닝으로 오차 절감은 기대할 수 있으나 5% 이내 일관 보장은 불확실함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[90],
        "② HW 센서를 학습 및 초기 보정용으로 활용한 SW 기반 거리 추정: ",
        "조건부 가능(고정 환경 한정). 카메라 위치·작업 거리·조명·피사체 조건이 고정된 환경에서는 초기 캘리브레이션 및 도메인 파인튜닝용 기준값 확보 수단으로 활용 가능함. 다만 작업 거리나 환경이 변하는 현장에서는 스케일 재이탈 위험이 있어 재보정이 필요하며, 본 방식의 실제 파인튜닝 성능은 현재 미검증 상태임.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[91],
        "③ HW 센서만을 활용한 단독 거리 측정: ",
        "현행 센서 기준 불가. 현재 도입·검토 중인 1D ToF(1×1) 및 8×8 Zone ToF(64존)는 공간 해상도가 극히 낮아 물체의 정밀 경계 인식 및 가로·세로 치수 계측을 단독으로 수행할 수 없음. HW 단독으로 요구 기능을 충족하려면 고해상도 3D 스캐너·LiDAR·구조광 센서 등으로 전환해야 하며, 하드웨어 단가 상승에 대한 별도 검토가 필요함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[92],
        "④ HW 센서와 AI 알고리즘을 실시간으로 결합한 거리 추정 (1순위 권고안): ",
        "실현 가능성 높음(현재 검증 진행 중). 8×8 Zone ToF + Depth Anything 3 소규모 샘플(4장) 기초 테스트에서 평균 오차를 23.72%에서 6.73%(개별 샘플 3.69%)로 절감하며 유효성을 확인함. 다만 ① 전체 거리(0.3~3.0m)·다중 각도 데이터셋에서의 정식 성능 검증, ② 5 FPS 충족을 위한 경량 모델(UniDepthV2 vits14/vitb14 등) + ToF 결합 검증 및 추론 최적화, ③ 센서-카메라 외부 파라미터 정밀 정합 고도화가 추가로 필요함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[93],
        "⑤ HW 센서와 AI 알고리즘을 활용한 3D 형상 재구성: ",
        "중장기 검토 과제. 현재 구성으로도 단일 시점(전면 표면) 기준 3D Point Cloud 및 기본 치수 산출은 가능하나, AI 모델 입력 해상도 제한으로 미세 굴곡·초정밀 복원에는 한계가 있음. 고해상도 추론 시 고사양 GPU(VRAM) 비용이 상용 3D 스캐너 비용을 상회할 수 있으며, 전체 형상 복원에는 다중 시점 정합이 추가 필요하므로 절대 거리 정확도 확보 이후 경제성(ROI)을 검토해 추진하는 것이 타당함.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    set_bullet_p(
        children[94],
        "연구진 최종 권고안 및 종합 검증 계획: ",
        "\n  • 1단계(단기 — 결합 검증): 8×8 Zone ToF 외부 파라미터 정합 고도화 및 전체 거리(0.3~3.0m)·다중 알고리즘(경량 모델 포함) 대상 SW·HW 실시간 결합 정량 검증을 수행하여 오차율 5% 이내 및 처리 속도(5 FPS) 달성 가능성을 확정.\n"
        "  • 2단계(중기 — 현장 실증): 1단계 통과 구성을 대상으로 Jetson AGX Orin 타겟 보드 추론 최적화(FP16/TensorRT 등) 및 실제 산업·용접 현장 환경(금속 반사·조명·아크·진동 등) 실증 테스트 수행.\n"
        "  • 3단계(장기 — 제품화/확장): 현장 실증 결과를 바탕으로 상시 장착형 제품 적용 여부 및 3D 형상 재구성 확장(상용 3D 스캐너 대비 경제성 비교 포함) 결정.",
        arrow_rPr,
        title_rPr,
        body_rPr,
    )

    # TABLE 95 (5번 요약 표 채우기)
    tbl95 = children[95]
    rows95 = tbl95.findall(f"{W}tr")
    data95 = [
        ("① SW 단독 거리 추정", "낮음 (5% 단독 불가)", "Short Range 최저 25.88%(2.0m 16.09%) / 절대 스케일 모호성 및 초근접 오차 폭증", "현장 특화 대규모 데이터 구축 및 파인튜닝 필요 (단, 5% 일관 보장 불확실)"),
        ("② HW 초기 보정 + SW", "조건부 가능 (고정 환경)", "고정 환경에서 초기 보정 유효 / 작업 거리·조명·배치 변경 시 스케일 재이탈 위험", "초기 보정 파이프라인 및 도메인 파인튜닝 검증 필요 (현재 미검증)"),
        ("③ HW 단독 거리 측정", "불가 (현행 ToF 기준)", "현행 저해상도(1D, 8×8) ToF로는 객체 경계·치수 계측 불가", "고해상도 3D 센서·스캐너로 HW 전면 교체 및 단가 검토 필요"),
        ("④ HW + AI 실시간 결합 (권고)", "높음 (기초 검증 중)", "8×8 ToF+DA3 샘플(4장) 평균 6.73%(개별 3.69%) 확인 / 경량 모델 속도·현장 환경 추가 검증 필요", "외부 파라미터 정합 고도화, 전체 거리·경량 모델 결합 검증 및 추론 최적화"),
        ("⑤ HW + AI 3D 재구성", "중장기 검토", "단일 시점 전면 표면 복원 가능 / 입력 해상도 한계 및 고사양 GPU 비용 이슈", "1단계 거리 정확도 확보 후 다중 시점 정합 및 상용 스캐너 대비 ROI 검토"),
    ]
    for ri, row_vals in enumerate(data95, start=1):
        tcs = rows95[ri].findall(f"{W}tc")
        set_cell_text(tcs[0], row_vals[0], color="1B365D", bold=True)
        for ci in range(1, 4):
            set_cell_text(tcs[ci], row_vals[ci], color="334155", bold=False)

    # Write updated docx
    new_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
    with zipfile.ZipFile(DST_PATH, "w", zipfile.ZIP_DEFLATED) as zout:
        for fname, data in other_files.items():
            zout.writestr(fname, data)
        zout.writestr("word/document.xml", new_xml)

    print("SUCCESS: Updated", DST_PATH)


if __name__ == "__main__":
    main()
