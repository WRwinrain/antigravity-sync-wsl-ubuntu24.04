import copy
import zipfile
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = f"{{{W_NS}}}"
M = f"{{{M_NS}}}"

SRC_PATH = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v7.docx"
DST_PATH = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v8.docx"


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


def set_p_text(p, text, color=None, bold=None):
    runs = p.findall(f"{W}r")
    tpl = runs[0].find(f"{W}rPr") if runs else None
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


def set_cell_text(tc, text, color="334155", bold=False):
    ps = tc.findall(f"{W}p")
    if not ps:
        return
    p0 = ps[0]
    runs = p0.findall(f"{W}r")
    tpl = runs[0].find(f"{W}rPr") if runs else None
    for extra in ps[1:]:
        tc.remove(extra)
    clear_runs(p0)
    p0.append(make_run(tpl, text, color=color, bold=bold))


def clone_h1(tpl_h1, num_str, title_str):
    p = copy.deepcopy(tpl_h1)
    runs = p.findall(f"{W}r")
    tpl0 = runs[0].find(f"{W}rPr") if len(runs) > 0 else None
    tpl1 = runs[-1].find(f"{W}rPr") if len(runs) > 0 else None
    clear_runs(p)
    p.append(make_run(tpl0, f"{num_str}  ", color="2C5282", bold=True))
    p.append(make_run(tpl1, title_str, color="1B365D", bold=True))
    return p


def clone_h2(tpl_h2, text):
    p = copy.deepcopy(tpl_h2)
    set_p_text(p, text, color="1E4073", bold=True)
    return p


def clone_subhdr(tpl_p, text):
    p = copy.deepcopy(tpl_p)
    runs = p.findall(f"{W}r")
    tpl = runs[0].find(f"{W}rPr") if runs else None
    clear_runs(p)
    p.append(make_run(tpl, "▸ ", color="2563EB", bold=True))
    p.append(make_run(tpl, text, color="1B365D", bold=True))
    return p


def clone_bullet(tpl_bullet, lead, body_text, bullet="• "):
    p = copy.deepcopy(tpl_bullet)
    set_bullet_lead(p, lead, body_text, bullet=bullet)
    return p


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

    # Find style templates from v7
    tpl_h1 = None
    tpl_h2 = None
    tpl_bullet = None
    tpl_subbullet = None
    tpl_blank = None
    tpl_subhdr = None

    for p in body.findall(f"{W}p"):
        t = "".join(p.itertext()).strip()
        if tpl_h1 is None and t.startswith("5.  향후 연구개발 방향"):
            tpl_h1 = p
        elif tpl_h2 is None and t.startswith("■ 1-1."):
            tpl_h2 = p
        elif tpl_bullet is None and t.startswith("• 동일 도메인"):
            tpl_bullet = p
        elif tpl_subbullet is None and t.startswith("◦ 4) 경계 번짐"):
            tpl_subbullet = p
        elif tpl_subhdr is None and t.startswith("▸ ① 카메라 영상"):
            tpl_subhdr = p
        elif tpl_blank is None and t == "":
            tpl_blank = p

    assert all(x is not None for x in (tpl_h1, tpl_h2, tpl_bullet, tpl_subbullet, tpl_blank, tpl_subhdr)), "Missing template"

    # =========================================================================
    # 1. 기술적 단서 4건 보강
    # =========================================================================
    patched = {"2a4": 0, "32a3": 0, "4a5": 0, "5_4": 0, "13a5": 0}

    for p in body.findall(f"{W}p"):
        t = "".join(p.itertext()).strip()
        # (a-1) 2장 A4
        if t.startswith("• 센서 결합 시 기대 방향: 현시점 Jetson AGX Orin 환경에서 SW 단독으로는"):
            set_bullet_lead(
                p,
                "센서 결합 시 기대 방향: ",
                "현시점 Jetson AGX Orin 환경에서 SW 단독으로는 5% 오차와 5 FPS를 동시에 충족하기 어려울 것으로 판단됨. 다만 향후 ToF 보조 센서 적용 시 오차 개선 폭에 따라 경량 모델(UniDepthV2 vits14/vitb14 등)을 활용하여 5 FPS 수준의 속도 향상을 기대해 볼 수 있음(단, 경량 모델 자체의 상대 깊이 구조 품질에 따라 보정 효과가 달라질 수 있어 실측 검증 필요, 상세 아래 표 참조)",
            )
            patched["2a4"] += 1
        # (a-2) 5장 ④ 한계 및 미검증 사항
        elif t.startswith("• 한계 및 미검증 사항: 전체 거리(0.3~3.0m) 및 다양한 종류의 물체에 대한"):
            set_bullet_lead(
                p,
                "한계 및 미검증 사항: ",
                "전체 거리(0.3~3.0m) 및 다양한 종류의 물체에 대한 보정 성능 검증과, 경량 모델(UniDepthV2 등) 결합 시 상대 깊이 구조 품질에 따른 오차 개선 폭 및 5 FPS·5% 미만 동시 달성 여부에 대한 실측 검증이 필요함",
            )
            patched["5_4"] += 1
        # (b) 3-2 A3 동작 원리
        elif t.startswith("• 동작 원리: ToF 센서가 영상 전체 Z축 절대 스케일 기준값 산출"):
            set_bullet_lead(
                p,
                "동작 원리 및 제약: ",
                "ToF 센서가 영상 전체 Z축 절대 스케일 기준값을 산출하면, 비측정 영역은 AI 고해상도 깊이 추론 결과를 보정 스케일로 변환하여 거리를 산출함. 단, 현재 보정은 전역 선형(Scale/Affine) 기반이므로 ToF 측정 구역과 깊이 차이가 크거나 초근접 비선형 왜곡이 심한 비측정 영역에서는 오차가 커질 수 있음",
            )
            patched["32a3"] += 1
        # (c) 4-A5 형상 정밀도
        elif t.startswith("• 형상 정밀도 (오차 수준): 8×8 ToF+DA3 소규모 샘플(4장) 기초 테스트에서"):
            set_bullet_lead(
                p,
                "형상 정밀도 (오차 수준): ",
                "8×8 ToF+DA3 소규모 샘플(4장, 1.0~1.5m 근거리) 기초 테스트에서 평균 치수 오차 약 1.1 cm(6.73%), ToF 정합 오차(RMSE) 약 2.7~7.8 cm 수준을 확인함. 이를 바탕으로 근거리 기준 수 cm 단위(약 1~5 cm급)의 개략적 외형·치수 및 전면 표면 형상 재구성이 현실적 수준으로 추정되나, 3D 형상 정밀도 자체는 아직 정량 검증하지 않았으며 촬영 거리가 멀어지거나 복잡한 굴곡 형상에서는 오차가 확대될 수 있음(mm 이하급 초정밀 복원은 현 구성만으로 어려움)",
            )
            patched["4a5"] += 1

    # (d) 1-3 A5 표 촬영 각도 변화 셀에 실외 모델 포함 안내 + 통합 중앙값 병기
    for tbl in body.findall(f"{W}tbl"):
        rows = tbl.findall(f"{W}tr")
        for tr in rows:
            tcs = tr.findall(f"{W}tc")
            if len(tcs) == 4 and "".join(tcs[0].itertext()).strip() == "촬영 각도 변화":
                set_cell_text(
                    tcs[2],
                    "상향(Pitch -15°) 및 좌우 외곽(Yaw ±30°)에서 오차 상승 — 통합 중앙값 기준 Pitch -15° 92.62% vs Pitch +30° 58.64%, Yaw ±30° 81~92% vs 정면 79.69% (실외 모델 포함 전체 대표모델 평균 기준 Pitch -15° 178.29% vs +30° 137.79%)",
                )
                patched["13a5"] += 1

    # =========================================================================
    # 2. 5장 하단 기존 '■ 연구진 종합 의견' 박스 제거
    # =========================================================================
    removed_box = 0
    for tbl in list(body.findall(f"{W}tbl")):
        txt = "".join(tbl.itertext())
        if "■ 연구진 종합 의견 (연구 수행 배경·과정 및 향후 확장 의견)" in txt:
            body.remove(tbl)
            removed_box += 1

    # =========================================================================
    # 3. 6장 신설 (sectPr 직전에 삽입)
    # =========================================================================
    sectPr = body.find(f"{W}sectPr")
    insert_pos = list(body).index(sectPr) if sectPr is not None else len(list(body))

    ch6_elements = [
        copy.deepcopy(tpl_blank),
        clone_h1(tpl_h1, "6.", "연구진 종합 의견 및 의사결정 필요사항"),

        # --- 6-1 ---
        clone_h2(tpl_h2, "■ 6-1. 연구진 종합 의견 (수행 배경·경과 및 향후 확장 방향)"),

        clone_subhdr(tpl_subhdr, "1. 연구 수행 배경 및 1차 검증 경과"),
        clone_bullet(
            tpl_bullet,
            "사전 테스트 및 HW 검토 배경: ",
            "과제 본격 수행 전 사전 가능성 테스트에서 Depth Anything V3 기반 사진 내 두 지점 간 절대 거리 추정을 수행한 결과 오차가 매우 높게 나타남. 이에 초기부터 HW 보조 센서 도입을 염두에 두고, 기존 논문 성능의 사전 재현 검증보다 실제 산업용 카메라 환경에서의 실성능 검증을 우선 진행함",
        ),
        clone_bullet(
            tpl_bullet,
            "데이터 수집 기준의 한계: ",
            "초기 과제의 절대 거리 추정을 '사진 내 물체 크기·거리 추정' 중심으로 접근하면서, 데이터 수집 시 보급형 수동 계측 도구(레이저 측정기·줄자·각도기·자)와 카메라 스탠드 육안 정렬을 사용해 카메라–물체 간 정밀 절대 거리(Z) 기준값을 확보하지 못함",
        ),
        clone_bullet(
            tpl_bullet,
            "논문 정확도 참고 비교 방식: ",
            "기존 데이터만으로는 카메라–물체 간 직접 깊이 오차(AbsRel) 산출이 어려워, 정면 구도에서 물체 길이 오차가 깊이 오차에 비례하는 원리를 바탕으로 근거리 물체 길이 오차(MAPE)를 논문 수치와 참고 비교함(단, 모서리 경계 번짐·비수평 각도·수동 세팅 오차·평가 범위 차이가 포함되어 참고용으로만 활용)",
        ),

        clone_subhdr(tpl_subhdr, "2. SW 단독 한계 및 ToF 보조 센서 도입 방향"),
        clone_bullet(
            tpl_bullet,
            "SW 단독 적용 판단 및 조건부 여지: ",
            "1차 검증 결과 현시점에서는 SW 단독으로 5% 이내 달성이 어려울 것으로 판단함. 다만 1차 데이터 수집 환경의 오차 한계를 고려할 때, 정밀 수집 환경이 갖추어지고 타겟 환경이 명확히 한정된다면 모델 파인튜닝·고정 위치 앵커 깊이 확보 등을 통해 SW 단독 5% 미만 달성 가능성을 재검토해 볼 여지는 있음(별도 검증 필요)",
        ),
        clone_bullet(
            tpl_bullet,
            "ToF 센서 선정 및 역할: ",
            "초기 검토한 4종 센서 중 고비용(IR 패턴 프로젝터) 및 카메라 이동 전제(IMU) 센서를 제외하고, 비용·연동 효율이 높은 1D ToF 및 8×8 Zone ToF를 선정해 상시 보정 기반 실시간 결합 테스트를 진행 중임. ToF 센서는 영상 전체의 Z축 절대 기준점(Anchor)을 잡아주는 역할을 수행하며, 8×8 Zone ToF는 단일점(1D)을 다중 영역(64존)으로 확장해 보정 안정성을 높이는 구조임",
        ),
        clone_bullet(
            tpl_bullet,
            "초기 보정 방식의 가능성 및 과제: ",
            "향후 초기 보정 시에만 센서를 활용하거나 센서 없이도 정밀한 Z축 앵커 정보를 확보할 수 있다면 충분한 정확도를 기대해 볼 수 있으나, 시간·환경 변화에 따른 드리프트(오차 재이탈) 유지 여부에 대한 추가 테스트가 선행되어야 함",
        ),

        clone_subhdr(tpl_subhdr, "3. 3D Point Cloud 및 향후 연구 확장 방향"),
        clone_bullet(
            tpl_bullet,
            "단일 시점 3D Point Cloud 기대 수준: ",
            "현재 ToF+AI 결합 구성으로 카메라 가시 영역(전면 표면)에 대해 모델 유효 추론 해상도 기준 약 500×500~600×500급(약 20만~30만 점), 근거리(1~1.5m) 기준 수 cm 단위(약 1~5 cm급)의 개략적 3D Point Cloud 생성이 가능할 것으로 기대됨(단, 3D 형상 정밀도 자체는 미검증이며 촬영 거리 증가 시 오차 확대)",
        ),
        clone_bullet(
            tpl_bullet,
            "표면 법선(Surface Normal) 활용 가능성: ",
            "일부 알고리즘(Metric3D v2, NDDepth 등)은 픽셀별 표면 기울기 방향을 나타내는 표면 법선(Surface Normal) 추정도 지원하므로, 추후 이를 결합하면 국부 표면 형상 복원을 보조할 가능성이 있음(단, 본 과제에서는 미검증 상태이며 입력 해상도 제약상 초정밀 복원에는 한계 존재)",
        ),
        clone_bullet(
            tpl_bullet,
            "권고 연구 확장 로드맵: ",
            "단안 깊이 추정 기반 3D Point Cloud를 여러 각도에서 촬영해 정합(Registration)하는 기술을 연구하면 물체 전체의 3D 복원까지 확장 가능함. 이를 위해 현재 수행 중인 ① HW(8×8 ToF) 실시간 보정 검증 완료 → ② 절대 스케일이 보정된 다중 각도 3D Point Cloud 데이터 수집 및 정합 연구 → ③ 측정 물체 전체 3D Point Cloud 구축 및 3D 형상 복원 순으로 단계적 확장을 제안함",
        ),

        copy.deepcopy(tpl_blank),

        # --- 6-2 ---
        clone_h2(tpl_h2, "■ 6-2. 의사결정 및 논의 필요사항"),

        clone_subhdr(tpl_subhdr, "1. 타겟 적용 환경 및 서비스 범위 구체화"),
        clone_bullet(
            tpl_bullet,
            "현황 및 애로사항: ",
            "현재 고려 중인 적용 대상 환경 범위가 지나치게 광범위하여 객관적인 테스트 기준과 통과 조건을 설정하는 데 어려움이 큼",
        ),
        clone_bullet(
            tpl_bullet,
            "논의 필요사항: ",
            "우선 적용할 대표 타겟 서비스·환경·피사체·작업 거리 조건을 먼저 구체적으로 설정하여 기준 성능을 검증한 뒤, 점진적으로 범용성을 확장하는 방향으로 테스트 기준을 합의할 필요가 있음",
        ),

        clone_subhdr(tpl_subhdr, "2. 연구 추진 트랙 결정 (HW+SW 결합 vs SW 단독 재검증)"),
        clone_bullet(
            tpl_bullet,
            "검토 가능 범위: ",
            "현재는 HW(ToF)+SW 실시간 보정 방식을 중심으로 검증을 진행 중이나, 추가 개발 기간과 구체적인 타겟 환경이 제시된다면 정밀 데이터 기반의 SW 단독 구현 가능성(파인튜닝·고정 앵커 보정 등)도 추가로 검토할 수 있음",
        ),
        clone_bullet(
            tpl_bullet,
            "논의 필요사항: ",
            "단기적으로 HW+SW 결합 방식을 우선 추진할지, 특정 고정 환경 대상 SW 단독 재검증을 병행할지에 대한 방향 결정이 필요함",
        ),

        clone_subhdr(tpl_subhdr, "3. 정밀 데이터 수집 환경 및 계측 도구·지그 구축 (선행 필수)"),
        clone_bullet(
            tpl_bullet,
            "선행 구축 필요성: ",
            "1차 실험에서 보급형 수동 도구와 수작업 절단 마운트 사용으로 기준값 세팅 오차가 크게 발생함. 향후 HW+SW 고도화든 SW 단독 상용화 연구든 깊이 추정 알고리즘 활용 연구를 지속하려면 정밀한 데이터 수집 환경 구축이 최우선으로 선행되어야 함",
        ),
        clone_bullet(
            tpl_bullet,
            "센서–카메라 정밀 마운트 제작: ",
            "기존 직접 절단·조립 방식의 오차를 없애기 위해 3D 프린터(CAD 설계 기반)로 정밀 마운트(지그)를 제작하여 카메라와 ToF 센서 간 오프셋(dx, dy, dz) 및 평행도를 정밀 고정하는 방안을 검토할 필요가 있음",
        ),
        clone_bullet(
            tpl_bullet,
            "정밀 계측 도구 확보 협의: ",
            "정확한 거리·각도 기준값(GT) 확보를 위해 광학 레일/슬라이더, 정밀 각도 조절 스테이지, 고정밀 레이저 거리계, 치수 검증용 표준 기준 타깃 등 정량 평가용 계측 인프라 확보 방안에 대한 논의가 필요함",
        ),
    ]

    for offset, el in enumerate(ch6_elements):
        body.insert(insert_pos + offset, el)

    new_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
    with zipfile.ZipFile(DST_PATH, "w", zipfile.ZIP_DEFLATED) as zout:
        for fname, data in other_files.items():
            zout.writestr(fname, data)
        zout.writestr("word/document.xml", new_xml)

    print(f"SUCCESS: Created {DST_PATH}")
    print("Patched caveats:", patched, "removed_old_box:", removed_box, "added_ch6_elements:", len(ch6_elements))


if __name__ == "__main__":
    main()
