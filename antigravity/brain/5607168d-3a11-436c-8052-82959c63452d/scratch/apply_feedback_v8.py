import copy
import re
import shutil
import zipfile
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = f"{{{W_NS}}}"
M = f"{{{M_NS}}}"

DOCX_PATH = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v8.docx"
BACKUP_PATH = "/home/winrain/.gemini/antigravity/brain/5607168d-3a11-436c-8052-82959c63452d/scratch/backup_v8_before_feedback.docx"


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


def set_a_header(p, label, title):
    runs = p.findall(f"{W}r")
    tpl = runs[0].find(f"{W}rPr") if runs else None
    clear_runs(p)
    p.append(make_run(tpl, f"{label} ", color="2563EB", bold=True))
    p.append(make_run(tpl, title, color="1E293B", bold=True))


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

    # =========================================================================
    # 1. 문단 단위 정밀 수정 (메인 서사 조정 + 피드백 문장 다듬기)
    # =========================================================================
    for p in body.findall(f"{W}p"):
        txt = "".join(p.itertext()).strip()
        if not txt:
            continue

        # 1-1 요약
        if txt.startswith("• 초기 사전 테스트에서 순수 단안 방식의 정확도가 낮게 나타나 HW 보조 센서 도입 필요성을 예상함"):
            set_p_text(p, "• 초기 사전 테스트에서 순수 단안 방식의 정확도가 낮게 나타나 HW 보조 센서 도입이 필요할 것으로 사전에 판단함.")
        elif txt.startswith("• 논문 정확도보다 오픈소스 코드·공개 가중치 기반 실행 가능성을 중심으로 7종 알고리즘을 선정·검증함"):
            set_p_text(p, "• 기존 논문 성능 분석보다 실제 산업용 카메라 환경에서의 실성능 기준선(Baseline) 확보를 우선으로 7종 알고리즘 검증을 수행함.")
        elif txt.startswith("• 기존 논문(픽셀 단위 깊이 오차 AbsRel)과 본 실험(3D 역투영 물체 길이 오차 MAPE)은 평가 지표가 달라"):
            set_p_text(p, "• 기존 논문(픽셀 단위 깊이 오차 AbsRel)과 본 실험(3D 역투영 물체 길이 오차 MAPE)은 평가 지표가 달라 개략적인 참고 수준으로만 비교가 가능함.")

        # 1-1 A1 지표 차이 안내
        elif txt.startswith("• 지표 차이 및 참고 비교 안내:"):
            set_bullet_lead(
                p,
                "지표 차이 및 비교 시 유의사항: ",
                "위 표의 기존 논문 수치는 이미지 전체 픽셀의 절대 깊이 오차(AbsRel)인 반면, 자체 실험 결과는 3D 역투영으로 계산한 물체 양 끝점 간 길이 오차(MAPE)임. 카메라와 물체가 정면으로 마주 보고 평행하게 놓인 조건이고 경계 번짐이 없는 이상적인 경우에만 두 지표가 같은 비율로 비례하며, 실제 실험에서는 ① 모서리 경계 번짐(Edge Bleeding), ② 비수평 촬영 각도, ③ 수동 계측 세팅 오차, ④ 평가 범위 차이(전체 픽셀 vs 물체 끝점)가 작용하므로 직접적인 성능 비교가 아닌 개략적인 참고 자료로만 활용해야 함(상세 수식·기호 설명은 1-4항 A1 참조).",
            )

        # 1-1 A2
        elif txt.startswith("• 과제 선정 기준: 논문 정확도보다 오픈소스 코드·공개 가중치 기반의 재학습 없는"):
            set_bullet_lead(
                p,
                "검증 추진 방향: ",
                "사전 테스트에서 SW 단독 한계를 확인함에 따라 논문 성능 재현보다 실성능 기준선(Baseline) 확보를 우선으로 7종 알고리즘을 선정·검증함(선정 기준 상세는 1-2항 A1 참조).",
            )
        elif txt.startswith("• 실험 목적: 사전 테스트 결과상 HW 보조 센서 필요성 예상"):
            set_bullet_lead(
                p,
                "실험 목적: ",
                "사전 테스트에서 SW 단독 적용의 한계를 확인해 HW 보조 센서 도입이 필요할 것으로 판단했고, 이에 논문 성능 분석보다 7종 알고리즘의 실성능 기준선(Baseline) 확보 및 센서 결합 근거 마련을 우선으로 수행함.",
            )

        # 1-2 요약
        elif txt.startswith("• 논문 정확도보다 오픈소스 코드·공개 가중치 기반 즉시 실행 가능성을 중심으로 7종 알고리즘을 선정함"):
            set_p_text(p, "• 기존 논문 성능 분석보다 실성능 기준선(Baseline) 확보 및 HW 보조 센서 도입 검토를 우선으로 7종 알고리즘 검증을 수행함.")
        elif txt.startswith("• 논문 정확도 기준의 개선 가능성 사전 검토는 수행하지 않았으며, 사전 테스트 결과를 바탕으로 HW 보조 센서 도입 필요성을 예상함"):
            set_p_text(p, "• 논문 정확도 기준의 개선 가능성 사전 검토는 수행하지 않았으며, 사전 테스트 결과를 바탕으로 HW 보조 센서 도입 필요성을 사전에 판단함.")

        # 1-2 A3 보정 파이프라인 설계
        elif txt.startswith("• 보정 파이프라인 설계: 향후 ToF 센서 기반 절대 스케일 보정 적용 대상"):
            set_bullet_lead(
                p,
                "보정 파이프라인 설계: ",
                "향후 ToF 센서를 결합해 절대 스케일을 보정할 베이스 모델을 선별하고, 보정 전·후 성능을 비교하기 위한 정량적 기준선(Baseline)을 확보함.",
            )

        # 1-3 요약 & A1
        elif "DA3·Metric3D v2 등은 큰 괴리를 보임" in txt:
            set_p_text(p, "• 일부 모델(ZoeDepth 16.09%, NDDepth 17.14%, MetaDepth 22.39%)은 논문 실내 Zero-shot(6~33%)과 유사 대역이나, DA3·Metric3D v2 등은 큰 차이를 보임.")
        elif txt.startswith("• 괴리 발생 모델 및 한계:"):
            set_bullet_lead(
                p,
                "차이가 큰 모델 및 한계: ",
                "Depth Anything V3(Short Range 31.39%, 정면 전체 30.89%)는 논문 대비 +20%p 이상 차이가 발생했고, Metric3D v2(일부 백본 발산) 및 PatchRefiner V2(실외 전용 334.14%)도 큰 차이를 보임. 단, 모서리 경계 번짐(Edge Bleeding)과 수동 세팅 오차가 포함되어 있어 직접적인 성능 차이로 단정하기는 어려움.",
            )
        elif txt.startswith("• 초근접 하한 이탈:"):
            set_bullet_lead(
                p,
                "초근접 거리 추정 한계: ",
                "1.0m 이하 초근접 촬영 시 모델의 근거리 깊이 추론 한계로 스케일 오차가 크게 증가함.",
            )

        # 1-4 A1 수식 설명 (비전공자 표현 제거)
        elif txt.startswith("• 비전공자를 위한 수식 쉬운 이해:"):
            set_bullet_lead(
                p,
                "수식 설명: ",
                "사진 속 물체의 양 끝점 위치(픽셀 좌표)와 AI가 추정한 깊이(Z)를 카메라 렌즈 정보(K)에 대입해 3차원 공간 좌표를 구한 뒤, 두 점 사이의 직선거리(물체 길이)를 계산하는 공식임. 카메라와 물체가 정면으로 마주 보고 평행하게 놓이고 경계 번짐이 없는 이상적인 조건에서는 물체 길이 오차율과 카메라-물체 간 깊이 오차율이 같은 비율로 비례하지만, 실제 촬영에서는 각도 기울어짐과 모서리 경계 번짐이 섞여 두 오차에 차이가 발생함.",
            )

        # 1-4 A2 재계산 한계 (곤란 -> 어려움)
        elif txt.startswith("• 재계산 한계:"):
            set_bullet_lead(
                p,
                "재계산 한계: ",
                "카메라 스탠드 육안 정렬 및 측정기·스탠드 배치 오차로 명목 촬영 거리 자체의 오차가 커 정밀 정렬 재수집 없이는 정확한 재계산이 어려움.",
            )

        # 2-A1 목표 대비 괴리 -> 목표 대비 차이, 대폭 상회 -> 크게 초과함
        elif txt.startswith("• 목표 대비 괴리:"):
            set_bullet_lead(
                p,
                "목표 대비 차이: ",
                "최저 평균 오차조차 16~17% 수준(전체 5% 이내 달성률 최대 14.46%, Short Range 최대 20.61%)으로 요구 기준(5%)을 크게 초과함.",
            )

        # 2-A3 유의미한 -> 일정 수준의
        elif txt.startswith("A3. 유의미한 오차 절감은 기대할 수 있으나"):
            set_a_header(p, "A3.", "일정 수준의 오차 절감은 기대할 수 있으나, 5% 이내 진입 여부를 현시점에서 정량적으로 단정하기는 어려움.")

        # 2-A6 불릿 첫머리 '다만' 제거
        elif txt.startswith("• 근본적 한계 및 판단: 다만 물리적 스케일 기준 없이"):
            set_bullet_lead(
                p,
                "근본적 한계 및 판단: ",
                "물리적 스케일 기준 없이 단일 2D 영상만으로 절대 거리를 유일하게 결정하기 어려운 단안 카메라의 기하학적 모호성이 존재하므로, 순수 SW 방식만으로 5% 미만의 오차율을 상시 유지할 수 있을지는 현시점에서 판단하기 어려움.",
            )

        # 3-1 A3 '그렇음' 제거
        elif txt.startswith("A3. 그렇음"):
            set_a_header(p, "A3.", "ToF 센서의 실측 거리를 기준점(Anchor)으로 활용해 AI 깊이 맵의 스케일을 보정하는 방식임.")

        # 4-A7 '판단 유보 사유' -> '추가 검증 필요 사유'
        elif txt.startswith("• 판단 유보 사유:"):
            set_bullet_lead(
                p,
                "추가 검증 필요 사유: ",
                "현재 도입한 1D 및 8×8 Zone ToF 센서의 전체 거리·다중 모델 결합 검증이 진행 중이므로, 현시점에서 추가 HW 센서 도입 필요 여부를 단정하기는 어려움. 우선 현행 ToF 센서 검증을 마친 뒤 결과에 따라 추가 센서 필요성을 검토할 예정임.",
            )

    # =========================================================================
    # 2. 전체 텍스트 잔여 표현 일괄 정제 (표 헤더·셀 및 본문 잔여 어휘)
    # =========================================================================
    text_replacements = [
        ("비전공자용 쉬운 설명", "설명"),
        ("목표(5% 이내) 대비 괴리", "목표(5% 이내) 대비 차이"),
        ("실제 거리 오차와 괴리 발생", "실제 거리 오차와 차이가 발생"),
        ("근거리 깊이 하한 이탈", "근거리 거리 추정 한계"),
        ("비용을 상회할 가능성", "비용을 초과할 가능성"),
        ("정면 평행 조건", "카메라와 물체가 정면으로 평행하게 놓인 조건"),
        ("간접 참고 비교만", "개략적인 참고 수준의 비교만"),
        ("참고 비교함.", "개략적인 참고 수준으로 비교함."),
        ("참고 비교함(", "개략적인 참고 수준으로 비교함("),
        ("참고 대조함.", "개략적인 참고 수준으로 대조함."),
        ("참고 대조한 결과", "개략적인 참고 수준으로 대조한 결과"),
        ("참고용으로 대조함.", "개략적인 참고 수준으로 대조함."),
        ("참고 비교만 가능함.", "개략적인 참고 수준으로만 비교가 가능함."),
    ]
    for t_el in root.findall(f".//{W}t"):
        if not t_el.text:
            continue
        s = t_el.text
        for old, new in text_replacements:
            if old in s:
                s = s.replace(old, new)
        t_el.text = s

    new_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
    with zipfile.ZipFile(DOCX_PATH, "w", zipfile.ZIP_DEFLATED) as zout:
        for fname, data in other_files.items():
            zout.writestr(fname, data)
        zout.writestr("word/document.xml", new_xml)

    print("SUCCESS: Applied feedback edits to", DOCX_PATH)


if __name__ == "__main__":
    main()
