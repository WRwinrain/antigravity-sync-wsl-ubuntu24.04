import os
import re
import shutil
import zipfile
import xml.etree.ElementTree as ET

SRC = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17.docx"
BACKUP = "/home/winrain/.gemini/antigravity/brain/fa66145b-ef2e-455c-be05-476cb629e99d/scratch/v17_before_A.docx"
TMP_OUT = "/home/winrain/.gemini/antigravity/brain/fa66145b-ef2e-455c-be05-476cb629e99d/scratch/v17_after_A.docx"

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"

if not os.path.exists(BACKUP):
    shutil.copy2(SRC, BACKUP)

with zipfile.ZipFile(BACKUP, "r") as zin:
    doc_bytes = zin.read("word/document.xml")

# Preserve exact namespace prefixes from original document.xml
doc_str_orig = doc_bytes.decode("utf-8")
for prefix, uri in re.findall(r'xmlns:([a-zA-Z0-9_]+)="([^"]+)"', doc_str_orig[:2000]):
    ET.register_namespace(prefix, uri)

root = ET.fromstring(doc_bytes)


def get_p_text(p):
    return "".join(
        n.text for n in p.iter() if n.tag in (f"{{{W}}}t", f"{{{M}}}t") and n.text
    )


def replace_in_wt(p, old, new):
    """Replace exact substring inside a single w:t element without disturbing run formatting or OMML."""
    hits = 0
    for t in p.iter(f"{{{W}}}t"):
        if t.text and old in t.text:
            t.text = t.text.replace(old, new)
            if t.text.startswith(" ") or t.text.endswith(" "):
                t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            hits += 1
    assert hits == 1, f"Expected 1 hit for {old!r}, got {hits} in {get_p_text(p)!r}"


# Exact replacements: (paragraph_index, old_text, new_text, label)
EDITS = [
    # A-13: 테스트 단계 명칭표
    (
        43,
        "1D ToF와 8×8 Zone ToF에 대해 센서별로 서로 다른 이미지 4장씩(약 1.5m)을 사용하여",
        "1D ToF와 8×8 Zone ToF에 대해 약 1.5m 거리에서 센서별로 서로 다른 이미지 4장씩을 사용하여",
        "A-13 테스트 단계 명칭표 어순",
    ),
    # A-3: 0장 핵심 요약 고정밀·저속 기준
    (
        80,
        "Depth Anything V3 초대형 모델(0.15 FPS, 고정밀·저속 기준)",
        "Depth Anything V3 초대형 모델(0.15 FPS, 저속 모델 기준)",
        "A-3 0장 핵심 요약 '고정밀·저속 기준' 순화",
    ),
    # A-14: 0장 2절 후속 작업 방향
    (
        106,
        "후속 작업의 방향을 두 가지로 나누어 진행할 예정임.",
        "목표 달성 여부에 따라 후속 작업을 두 방향으로 나누어 진행할 예정임.",
        "A-14 0장 2절 후속 작업 문장 자연화",
    ),
    # A-15 & A-2: 1-1 A2 명사 나열 교정 + 미학습 수준 범위 통일
    (
        164,
        "공개 연구에서 실제 실내 학습 도메인 깊이 오차율은 4.68%~8.7%(합성 데이터셋 기준 PatchRefiner V2 3.2% 제외) 수준으로 보고되었으나,",
        "공개 연구의 실제 실내 데이터셋 학습 도메인에서 보고된 깊이 오차율은 4.68%~8.7%(합성 데이터셋 기준 PatchRefiner V2 3.2% 제외) 수준이었으나,",
        "A-15 1-1 A2 6중 명사 나열 교정",
    ),
    (
        164,
        "공개 연구의 미학습 수준(10%~30%대)과",
        "공개 연구의 미학습 환경 오차율(약 7%~30%대)과",
        "A-2 1-1 A2 미학습 오차율 범위 통일",
    ),
    # A-12: 1-1 A3, 1-3 A1, 1-3 A5 거리표 목표 오차 초과 통일·순화
    (
        171,
        "목표(5%)를 크게 상회함.",
        "목표 오차(5%)를 크게 초과함.",
        "A-12a 1-1 A3 목표 오차 초과 통일",
    ),
    (
        250,
        "모든 모델이 목표 기준(5%)을 크게 초과했으며,",
        "모든 모델이 목표 오차(5%)를 크게 초과했으며,",
        "A-12b 1-3 A1 목표 오차 초과 명확화",
    ),
    (
        285,
        "목표 기준(5%) 대폭 초과",
        "목표 오차(5%) 크게 초과",
        "A-12c 1-3 A5 표 '대폭 초과' → '크게 초과' 순화",
    ),
    # A-10a: 2 A4 수식 방향 교정
    (
        410,
        "전체 연산 시간으로 환산한 FPS와",
        "전체 연산 시간을 기준으로 환산한 FPS와",
        "A-10a 2 A4 '시간으로 환산한 FPS' 교정",
    ),
    # A-9: 2 A5 ② 피사동 중복 교정
    (
        486,
        "실제보다 가까운 거리로 잘못 측정되게 할 수 있음.",
        "실제보다 가까운 거리로 오측정될 수 있음.",
        "A-9 2 A5 ② 이중 피사동 교정",
    ),
    # A-4: 2 A7 지시 대상 명확화
    (
        500,
        "경량·중형 모델에서도 유사한 정확도 개선이 기대되므로,",
        "경량·중형 모델에서도 샘플 테스트와 유사한 정확도 개선이 기대되므로,",
        "A-4 2 A7 지시 대상 보완",
    ),
    # A-6a: 3-1 A3 단답형('그렇다.') 제거 + 근거 결합
    (
        536,
        "그렇다. AI 알고리즘은 영상 전체의 세밀한 깊이 정보를 추정하고, ToF 센서는 실제 물리 거리 측정값을 제공하여 AI 깊이 지도를 실제 거리 단위(m·cm)로 보정하는 역할을 분담함.",
        "AI 알고리즘이 영상 전체의 세밀한 깊이 정보를 추정하고, ToF 센서가 실제 물리 거리 측정값을 제공해 AI 깊이 지도를 실제 거리 단위(m·cm)로 보정함으로써 거리 추정 정확도를 개선하는 방식임.",
        "A-6a 3-1 A3 단답형('그렇다.') 제거 및 근거 결합",
    ),
    # A-8: 3-1 A4 어순 교정
    (
        544,
        "초기 설치 시 ToF로 1회 보정 계수를 구한 뒤",
        "초기 설치 시 ToF로 보정 계수를 1회 산출한 뒤",
        "A-8 3-1 A4 '1회 보정 계수' 어순 교정",
    ),
    # A-5: 3-2 A1 표 헤더 정합화
    (
        556,
        "주요 개선 결과 (최저·범위)",
        "주요 개선 결과 (범위·5% 이내)",
        "A-5 3-2 A1 표 헤더 일치",
    ),
    # A-7: 3-2 A4 어순 교정
    (
        580,
        "고밀도 영상 전체 깊이 지도 생성,",
        "영상 전체의 고밀도 깊이 지도 생성,",
        "A-7 3-2 A4 '고밀도 영상 전체 깊이 지도' 어순 교정",
    ),
    # A-1: 3-3 A7 KPI 실시간 FPS 범위 명시
    (
        654,
        "카메라–물체 간 깊이 오차율 역시 독립 기준 지점으로 함께 측정하여 보정 신뢰성을 병행 검증함.",
        "카메라–물체 간 깊이 오차율 역시 독립 기준 지점으로 함께 측정하여 보정 신뢰성을 병행 검증함. 한편 2차 테스트의 FPS는 카메라 영상과 ToF 데이터가 취득·매칭된 이후의 연산 처리 속도 기준이며, 실제 제품 적용 시 카메라 취득·ToF 측정·동기화 시간을 포함한 전체 시스템 처리 속도는 별도 검증이 필요함.",
        "A-1 3-3 A7 KPI 오프라인 매칭 FPS 범위 명시",
    ),
    # A-6b: 4 A1 단답형('아니다.') 제거 + 근거 결합
    (
        659,
        "아니다. 단기 최우선 목적은 ToF 센서로 AI 깊이 지도의 거리 기준을 보정하여 절대거리 오차율 5% 이내(권장 작업 거리 기준) 및 최종 산출 5 FPS 이상을 확보하는 것임.",
        "HW 센서의 활용 목적은 단순한 절대거리 측정에 한정되지 않으며, 단기적으로는 ToF 센서로 AI 깊이 지도의 거리 기준을 보정해 절대거리 오차율 5% 이내(권장 작업 거리 기준)와 최종 산출 5 FPS 이상을 확보하는 데 우선 초점을 둠.",
        "A-6b 4 A1 단답형('아니다.') 제거 및 근거 결합",
    ),
    # A-6c: 4 A2 단답형('가능함.') 제거 + <X, Y, Z> 앞 공백 보완
    (
        664,
        "가능함. 보정된 깊이 지도와 실측 카메라 내부 파라미터(",
        "보정된 깊이 지도와 실측 카메라 내부 파라미터(",
        "A-6c 4 A2 단답형('가능함.') 제거",
    ),
    (
        664,
        "모든 유효 픽셀에 대해 3차원 좌표",
        "모든 유효 픽셀에 대해 3차원 좌표 ",
        "A-6c-2 4 A2 수식 앞 공백 1칸 보완",
    ),
    # A-6d: 4 A4 단답형('기술적으로 가능함.') 제거 + 근거 결합
    (
        674,
        "기술적으로 가능함. ToF로 거리 척도를 보정한 깊이 지도를 3차원 좌표로 변환하거나 3차원 좌표 직접 출력 모델(UniDepthV2·MetaDepth)에 보정을 적용해 3D Point Cloud를 생성할 수 있음.",
        "ToF로 거리 척도를 보정한 깊이 지도를 3차원 좌표로 변환하거나 3차원 좌표 직접 출력 모델(UniDepthV2·MetaDepth)에 보정을 적용하면 기술적으로 3D Point Cloud를 생성할 수 있음.",
        "A-6d 4 A4 단답형('기술적으로 가능함.') 제거 및 근거 결합",
    ),
    # A-11: 4 A5 목적어 정확성 교정
    (
        679,
        "AI 유효 출력 해상도(약 500×500~600×500)를 3차원 점으로 변환하면",
        "AI 유효 출력 해상도(약 500×500~600×500)의 깊이 지도를 3차원 점으로 변환하면",
        "A-11 4 A5 '해상도를 3차원 점으로' 교정",
    ),
    # A-10b: 5-④ 수식 방향 교정
    (
        718,
        "단일 이미지 기준 전체 연산 시간(전처리~최종 절대거리 산출)으로 환산한 5 FPS 이상 처리 가능성을",
        "단일 이미지 기준 전체 연산 시간(전처리~최종 절대거리 산출)을 기준으로 환산한 5 FPS 이상 처리 가능성을",
        "A-10b 5-④ '연산 시간으로 환산한 5 FPS' 교정",
    ),
]

paragraphs = list(root.iter(f"{{{W}}}p"))
before_texts = {idx: get_p_text(paragraphs[idx]) for idx in sorted(set(e[0] for e in EDITS))}

for idx, old, new, label in EDITS:
    replace_in_wt(paragraphs[idx], old, new)
    print(f"[OK] P{idx:03d} | {label}")

new_doc_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
# Keep standalone='yes' matching original header
new_doc_bytes = new_doc_bytes.replace(
    b"<?xml version='1.0' encoding='utf-8'?>",
    b"<?xml version='1.0' encoding='UTF-8' standalone='yes'?>",
    1,
)

# Verify no ns0: prefixes and valid XML
new_doc_str = new_doc_bytes.decode("utf-8")
assert "ns0:" not in new_doc_str, "ERROR: ns0: prefix found!"
ET.fromstring(new_doc_bytes)

# Write updated docx
with zipfile.ZipFile(BACKUP, "r") as zin, zipfile.ZipFile(TMP_OUT, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        if item.filename == "word/document.xml":
            zout.writestr(item, new_doc_bytes)
        else:
            zout.writestr(item, zin.read(item.filename))

# Comprehensive verification vs backup
with zipfile.ZipFile(BACKUP) as z1, zipfile.ZipFile(TMP_OUT) as z2:
    r1 = ET.fromstring(z1.read("word/document.xml"))
    r2 = ET.fromstring(z2.read("word/document.xml"))

p1 = list(r1.iter(f"{{{W}}}p"))
p2 = list(r2.iter(f"{{{W}}}p"))
assert len(p1) == len(p2), f"Paragraph count mismatch: {len(p1)} vs {len(p2)}"

o1 = [ET.tostring(x, encoding="unicode") for x in r1.iter(f"{{{M}}}oMath")]
o2 = [ET.tostring(x, encoding="unicode") for x in r2.iter(f"{{{M}}}oMath")]
assert len(o1) == len(o2) == 29 and o1 == o2, "OMML equations changed!"

q_count = 0
changed_ps = []
for i, (a, b) in enumerate(zip(p1, p2)):
    ta, tb = get_p_text(a), get_p_text(b)
    if re.match(r"^(Q\d+\.|\[질의 원문\])", ta.strip()):
        q_count += 1
        assert ta == tb, f"Client question modified at P{i}: {ta} -> {tb}"
    if ta != tb:
        changed_ps.append((i, ta, tb))

expected_p_set = sorted(set(e[0] for e in EDITS))
actual_p_set = [i for i, _, _ in changed_ps]
assert actual_p_set == expected_p_set, f"Changed P mismatch: {actual_p_set} vs {expected_p_set}"
assert q_count == 46, f"Expected 46 client questions, got {q_count}"

# Check for any accidental formatting regressions (empty 2nd run or all-blue body)
for i in expected_p_set:
    runs = p2[i].findall(f"{{{W}}}r")
    assert len(runs) == len(p1[i].findall(f"{{{W}}}r")), f"Run count changed at P{i}"
    for ra, rb in zip(p1[i].findall(f"{{{W}}}r"), runs):
        rpr_a = ET.tostring(ra.find(f"{{{W}}}rPr"), encoding="unicode") if ra.find(f"{{{W}}}rPr") is not None else ""
        rpr_b = ET.tostring(rb.find(f"{{{W}}}rPr"), encoding="unicode") if rb.find(f"{{{W}}}rPr") is not None else ""
        assert rpr_a == rpr_b, f"Run style changed at P{i}"

shutil.copy2(TMP_OUT, SRC)
print(f"\nALL CHECKS PASSED! Updated {SRC}")
print(f"Changed paragraphs: {len(changed_ps)} | Client questions preserved: {q_count}/46 | OMML equations preserved: 29/29")
for i, ta, tb in changed_ps:
    print(f"\n--- P{i:03d} ---")
    print("BEFORE:", ta)
    print("AFTER :", tb)
