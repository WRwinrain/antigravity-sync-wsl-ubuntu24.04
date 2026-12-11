import zipfile, sys, copy, re
from lxml import etree

SRC = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v15.docx'
DST = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v16.docx'
DRY = '--dry' in sys.argv

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
M = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'
q = lambda t: '{%s}%s' % (W, t)

# Each rule: (old, new, expected_count, options_dict)
# Options:
#   keep_indices: set of 1-based occurrence indices to KEEP unchanged
# Note: Paragraphs starting with Q\d+. or [질의 원문] are ALWAYS protected (never modified).
R = [
    # ---------- 용어 표 / 약어 표 ----------
    ('모델이 카메라 정면(광축, Z축) 방향 깊이를 출력하는 경우 카메라 원점과의 직선 거리와 구분함.',
     '일반적으로 카메라 정면(광축, Z축) 방향의 거리 성분을 의미하며, 카메라 원점에서 대상 지점까지의 직선 거리와는 구분함.', 1, {}),
    ('1차 테스트와 샘플 테스트의 핵심 정량 평가 항목임',
     '1차 테스트와 ToF 보정 샘플 테스트의 핵심 정량 평가 항목임', 1, {}),
    ('3D 형상은 점군 정합 및 표면 재구성 결과',
     '3D 형상은 Point Cloud 정합 및 표면 재구성 결과', 1, {}),
    ('— 단안 깊이 추정 딥러닝 알고리즘',
     '— 본 답변서에서는 단안 깊이 추정 딥러닝 알고리즘을 지칭함', 1, {}),
    ('— AI 알고리즘과 ToF 거리 센서 구분',
     '— 본 답변서에서 SW는 AI 알고리즘, HW는 ToF 거리 센서를 지칭함', 1, {}),
    ('(1D: 단일 구역, 8×8 Zone: 64개 격자 구역)',
     '(1D ToF: 단일 구역, 8×8 Zone ToF: 64개 격자 구역)', 1, {}),
    ('1초당 처리 가능한 이미지 수',
     '초당 처리 가능한 이미지 수', 1, {}),
    ('카메라 보정으로 구한 렌즈 초점거리와 광축 중심 좌표 특성값',
     '카메라 보정으로 구한 초점거리와 광축 중심점 좌표로 구성된 3×3 행렬', 1, {}),
    ('튀는 이상값을 자동 제외하는 기법',
     '크게 벗어난 이상값을 자동 제외하는 기법', 1, {}),

    # ---------- 중복 표현 및 용어 통일 (전역) ----------
    ('약 1.5m 내외', '약 1.5m', 8, {}),
    ('Marigold [15]', 'Marigold', 9, {'keep_indices': {1, 4}}),  # 테스트 단계 표(#1) + 본문 첫 등장 1-1 A1(#4) 유지
    ('HW·AI 결합', 'SW·HW 결합', 3, {}),
    ('HW + AI 결합', 'SW·HW 결합', 1, {}),
    ('⑤ HW + AI', '⑤ SW·HW 기반', 1, {}),
    ('3D 좌표', '3차원 좌표', 5, {}),

    # 8×8 Zone ToF / 1D·8×8 Zone ToF 통일 (질문 3-2 Q2 용어 기준)
    ('1D(VL53L1X) 및 8×8 Zone(VL53L5CX) ToF 센서의', '1D ToF(VL53L1X) 및 8×8 Zone ToF(VL53L5CX) 센서의', 1, {}),
    ('1D(VL53L1X) 및 8×8 Zone(VL53L5CX) ToF는', '1D ToF(VL53L1X) 및 8×8 Zone ToF(VL53L5CX)는', 1, {}),
    ('1D(VL53L1X) 및 8×8 Zone(VL53L5CX) ToF의', '1D ToF(VL53L1X) 및 8×8 Zone ToF(VL53L5CX)의', 1, {}),
    ('1D는 단일 구역, 8×8 Zone은 최대 64개 구역', '1D ToF는 단일 구역, 8×8 Zone ToF는 최대 64개 구역', 1, {}),
    ('8×8 ToF', '8×8 Zone ToF', 17, {}),  # 1D·8×8 ToF(10), 1D 및 8×8 ToF(1), 1D / 8×8 ToF(1), 단독 8×8 ToF(5)

    # 기타 용어 통일 (참고문헌 [11]은 원문 '강건 선형 회귀 보정 수식 Huber-IRLS' 유지)
    ('카메라 내부 정보(K) 및 3차원 좌표 출력 결합', '카메라 내부 파라미터(K)와 3차원 좌표 출력 결합', 1, {}),
    ('다점 선형 보정이 가능한 주력 후보로 적합함', '다중 구역 강건 회귀 보정이 가능한 핵심 후보로 적합함', 1, {}),
    ('다중 위치 선형 보정(Huber-IRLS)', '다중 구역 강건 회귀 보정(Huber-IRLS)', 1, {}),
    ('(다중 구역 강건 회귀)', '(다중 구역 강건 회귀 보정)', 1, {}),
    ('보정 성능 검증을 주력으로 수행함', '보정 성능 검증을 중점적으로 수행 중임', 1, {}),
    ('센서 특성상 주력 범위에서 제외함', '센서 특성상 주요 시험 범위에서 제외함', 1, {}),
    ('포함 (주력 검증)', '포함 (핵심 검증)', 1, {}),
    ('① 주력 운용 방식 선택', '① 우선 운용 방식 선택', 1, {}),
    ('• 샘플 테스트 구성 및 실측 결과:', '• ToF 보정 샘플 테스트 구성 및 실측 결과:', 1, {}),
    ('샘플 테스트에서 확인된 오차 감소 폭', 'ToF 보정 샘플 테스트에서 확인된 오차 감소 폭', 1, {}),
    ('Depth Anything V3 기반 샘플 테스트(', 'Depth Anything V3 기반 ToF 보정 샘플 테스트(', 1, {}),

    # 점군 -> Point Cloud 통일 (첫 정의 P26 '점 집합(점군)'만 유지)
    ('표면 점군까지', '표면 Point Cloud까지', 1, {}),
    ('3차원 점군을 생성하며', '3D Point Cloud를 생성하며', 1, {}),
    ('점군을 이용해 개략적인', 'Point Cloud를 이용해 개략적인', 1, {}),
    ('점군(Point Cloud)에서 3D 형상(Mesh)으로의 확장', 'Point Cloud에서 3D 형상(Mesh)으로의 확장', 1, {}),
    ('3차원 점군으로 변환', '3D Point Cloud로 변환', 1, {}),
    ('표면 메쉬 재구성', '표면 Mesh 재구성', 1, {}),
    ('점군 밀도 및 정밀도 판단 기준', 'Point Cloud 밀도 및 정밀도 판단 기준', 1, {}),
    ('점군을 정합하는', 'Point Cloud를 정합하는', 1, {}),
    ('단일 시점 점군 생성 기반', '단일 시점 Point Cloud 생성 기반', 1, {}),

    # 띄어쓰기·활용형 통일
    ('저하폭', '저하 폭', 1, {}),
    ('증가폭', '증가 폭', 4, {}),
    ('개선폭', '개선 폭', 1, {}),
    ('평가하였으며,', '평가했으며,', 1, {}),
    ('사용하였으며,', '사용했으며,', 1, {}),
    ('기능을 구현 완료함.', '기능 구현을 완료함.', 1, {}),

    # ---------- 0장 ----------
    ('1D·8×8 Zone ToF를 동일 조건에서 비교함.',
     '1D·8×8 Zone ToF를 동일 조건에서 비교 검증 중임.', 1, {}),
    ('실측값인 55cm 및 54.5cm와 비교했을 때 각각 60.04cm(9.16%) 및 22.44cm(58.83%)로 나타나 편차를 확인함.',
     '실측값 55cm와 54.5cm에 대해 각각 60.04cm(오차율 9.16%)와 22.44cm(오차율 58.83%)로 추정되어 물체 간 오차 편차가 큼을 확인함.', 1, {}),
    ('배경 벽면 고정 기반 독립 깊이 오차율', '고정 배경 벽면을 기준으로 한 깊이 오차율', 1, {}),
    ('후속 작업의 방향을 두 가지로 나누어 진행함.',
     '후속 작업의 방향을 두 가지로 나누어 진행할 예정임.', 1, {}),
    ('시간이 지나거나 환경이 변하더라도', '시간이 지나거나 주변 조건이 변하더라도', 1, {}),
    ('3차원 좌표 기반을 토대로', '3차원 좌표를 토대로', 1, {}),

    # ---------- 1장 ----------
    ('주토스와의 협의 요청을 반영해 포함함. 특히 PatchRefiner V2는 실내 전용 가중치가 공개되지 않아 실외 주행 모델(cityscapes)로 시험했으며, 나머지',
     '주토스의 요청을 반영해 포함함. 이 중 PatchRefiner V2는 실내 전용 가중치가 공개되지 않아 실외 주행 모델(cityscapes)로 시험함. 나머지', 1, {}),
    ('총 8종을 비교 검증함.', '총 8종을 비교 검증 중임.', 1, {}),
    ('실외 전용 시험 모델인 PatchRefiner V2는', '실외 전용 가중치로 시험한 PatchRefiner V2는', 1, {}),
    ('깊이 오차율 자체의 직접 비교는 2차 테스트에서 독립 산출함.',
     '깊이 오차율은 2차 테스트에서 별도로 산출하여 비교할 예정임.', 1, {}),
    ('소비자용 RGB-D 카메라로 촬영된 일반 실내 공간이어서',
     '소비자용 RGB-D 카메라로 일반 실내 공간을 촬영한 데이터여서', 1, {}),
    ('2차 테스트에서 깊이 오차율과 절대거리 오차율을 독립 평가함.',
     '2차 테스트에서 깊이 오차율과 절대거리 오차율을 독립 평가할 예정임.', 1, {}),
    ('AI가 절대 거리를 가늠하기 어려운 환경임', 'AI가 실제 거리(깊이)를 가늠하기 어려운 환경임', 1, {}),
    ('12mm 렌즈를 고정 장착하고 촬영 거리를 8개 구간으로 나누고 상하·좌우 촬영 각도를 20개 조합으로 설정했으며, 단일·다중 물체 배치를 체계적으로 변화시켜 시험함.',
     '12mm 렌즈를 고정 장착하여 시험함. 촬영 거리는 8개 구간, 상하·좌우 촬영 각도는 20개 조합으로 설정했으며, 단일·다중 물체 배치를 체계적으로 변화시킴.', 1, {}),
    ('상대적 안정이나', '상대적으로 안정적이나', 1, {}),
    ('육안으로 각도를 맞춘 한계가 커서, 실제 각도의 영향과 계측·정렬 오차가 함께 반영되어 있음에 유의해야 함.',
     '육안으로 각도를 맞춘 한계가 있어, 실제 각도의 영향과 계측·정렬 오차가 함께 반영되어 있다는 점에 유의해야 함.', 1, {}),
    ('2차 테스트에서 깊이 오차율을 독립 산출함.',
     '2차 테스트에서 깊이 오차율을 독립 산출할 예정임.', 1, {}),
    ('카메라 설정값과 물체 양 끝점의 위치가 정확하고',
     '카메라 설정값(내부 파라미터)과 물체 양 끝점의 위치가 정확하고', 1, {}),
    ('2차 테스트에서는 깊이 오차율과 절대거리 오차율을 각각 분리 측정함.',
     '2차 테스트에서는 깊이 오차율과 절대거리 오차율을 각각 분리 측정할 예정임.', 1, {}),
    ('2차 테스트에서는 두 지표를 명확히 구분하여 모두 독립 검증함.',
     '2차 테스트에서는 두 지표를 명확히 구분하여 모두 독립 검증할 예정임.', 1, {}),
    ('기술적 한계를 확인한 동시에, 실측 카메라 내부 파라미터(K) 적용과 ToF 센서 보정을 통해 절대거리 오차를 크게 줄일 수 있음을 확인함.',
     '기술적 한계를 확인함과 동시에, 실측 카메라 내부 파라미터(K) 적용과 ToF 센서 보정으로 절대거리 오차를 크게 줄일 수 있음을 파악함.', 1, {}),
    ('(가장 가까운 20% 구간의 깊이값, 하위 20% 백분위수 적용)과 ToF 보정 기능을 결합하여 2차 테스트에서 전체 8종 AI의 절대거리 및 깊이 정확도 개선 폭을 검증함.',
     '(끝점 주변에서 카메라에 가장 가까운 하위 20% 깊이값 사용)과 ToF 보정 기능을 결합하여 2차 테스트에서 전체 8종 AI의 절대거리 및 깊이 정확도 개선 폭을 검증할 예정임.', 1, {}),

    # ---------- 2장 ----------
    ('함께 결합하자 67.23%로', '함께 결합한 결과 67.23%로', 1, {}),
    ('다만 기존 속도는 AI 깊이 추론 구간만 측정한 값이므로', '다만 1차 테스트의 속도는 AI 깊이 추론 구간만 측정한 값이므로', 1, {}),
    ('전체 연산 시간을 환산한 FPS', '전체 연산 시간으로 환산한 FPS', 1, {}),
    ('추가 시험 및 검증과 보호 대책이 반드시 필요함.', '추가 검증과 보호 대책이 반드시 필요함.', 1, {}),
    ('용접 시 발생하는 극심한 빛으로', '용접 시 발생하는 강한 빛으로', 1, {}),
    ('용접 전·후 비아크 구간 계측', '아크가 발생하지 않는 용접 전·후 구간의 계측', 1, {}),
    ('가장 확실한 해결책임', '가장 현실적인 해결책임', 1, {}),

    # ---------- 3장 ----------
    ('패턴 투사와 영상 분석의 동시 구성이 필요하고', '패턴 투사기와 별도 적외선 카메라를 함께 구성해야 하고', 1, {}),
    ('I2C 소형 통신', 'I2C 통신', 1, {}),
    ('이를 통해 상대 깊이 모델은 실제 단위로 변환하고, 절대 깊이 모델은 기존 거리 편차를 교정함.',
     '이를 통해 상대 깊이 모델의 출력은 실제 단위로 변환하고, 절대 깊이 모델의 출력은 기존 거리 편차를 교정함.', 1, {}),
    ('현재 2차 테스트에서 상시 보정 성능을 최우선 검증함.',
     '현재 2차 테스트에서 상시 보정 성능을 최우선 검증 중임.', 1, {}),
    ('SW만으로 운용할 수 있는지 2차 테스트 이후', 'SW만으로 운용할 수 있는지 확인하기 위해, 2차 테스트 이후', 1, {}),
    ('1차 테스트 종이 상자 등 3종으로 구성함', '1차 테스트 종이 상자의 3종으로 구성함', 1, {}),
    ('동일한 이미지 조건에서의 1D와 8×8 비교와 깊이 오차율 검증은 2차 테스트에서 확정함.',
     '동일 이미지 조건에서의 1D·8×8 비교와 깊이 오차율 검증은 2차 테스트에서 확정할 예정임.', 1, {}),
    ('2차 테스트에서 독립 기준 지점으로 정확도를 검증함.',
     '2차 테스트에서 독립 기준 지점으로 정확도를 검증할 예정임.', 1, {}),
    ('별도 검증 구역으로 정확도를 확인함.',
     '별도 검증 구역으로 정확도를 확인할 예정임.', 1, {}),
    ('현재까지 수행한 HW 단독 확인은 1D ToF(VL53L1X) 및 8×8 Zone ToF(VL53L5CX) 센서의 거리값 출력과 통신이 정상적으로 이루어지는지 확인한 기초 작동 시험임.',
     '현재까지 수행한 HW 단독 시험은 1D ToF(VL53L1X) 및 8×8 Zone ToF(VL53L5CX) 센서의 거리값 출력과 통신이 정상 작동하는지 점검한 기초 작동 검증임.', 1, {}),
    ('현재 구성은 1D 중심부 60%, 8×8 중심부 80% 영역의 대표값을 활용함.',
     '현재 구성은 ToF 측정 구역을 영상에 투영한 영역 중 1D는 중심부 60%, 8×8은 중심부 80% 영역의 대표값을 활용해 배경 혼입을 줄임.', 1, {}),
    ('(역깊이 출력 모델은 스케일·시프트 정렬 기준 [12]에 맞추어 변환하며, 단일 기준점만으로 배율과 오프셋을 동시에 독립 추정하지 않음)',
     '(깊이의 역수 형태로 출력하는 역깊이 모델은 기존 정렬 방식 [12]에 따라 깊이로 변환해 적용하며, 기준점이 하나뿐이므로 배율과 오프셋을 동시에 추정하지는 않음)', 1, {}),
    ('강건 선형 회귀(Huber-IRLS [11])와 이상값 제거(RANSAC ±12% [10])를 적용하고',
     '다중 구역 강건 회귀 보정(Huber-IRLS [11])과 이상값 제거(RANSAC [10], ToF와 AI 깊이 비율이 기준 비율과 12% 이상 차이 나는 구역 제외)를 적용하고', 1, {}),
    ('거리값이 작은 하위 20% 구간의 표면 깊이(하위 20% 백분위수)를 우선 활용해',
     '카메라에 가장 가까운 하위 20% 깊이값(20번째 백분위수)을 물체 표면 깊이로 우선 활용해', 1, {}),
    ('절대거리 오차율, 깊이 오차율 및 처리 속도를 동일 기준으로 직접 비교함.',
     '절대거리 오차율, 깊이 오차율 및 처리 속도를 동일 기준으로 직접 비교할 예정임.', 1, {}),
    ('③ Jetson AGX Orin 단일 이미지 최종 절대거리 산출까지의 처리 속도(FPS)',
     '③ Jetson AGX Orin에서 단일 이미지 기준 최종 절대거리 산출까지의 처리 속도(FPS)', 1, {}),
    ('모두 하나의 표로 비교함.', '모두 하나의 표로 비교할 예정임.', 1, {}),
    ('Jetson AGX Orin에서 최종 절대거리를 산출하는 데 걸리는 전체 처리 시간을 기준으로 환산한 5 FPS 이상임',
     'Jetson AGX Orin에서 최종 절대거리 산출까지의 전체 처리 시간 기준 5 FPS 이상(1장당 200ms 이하)임', 1, {}),

    # ---------- 4장 & 5장 ----------
    # (4 A3 '보이지 않는 뒷면...'은 v15 원문 유지)
    ('거리 보정 한계를 1차적으로 확인한 뒤', '거리 보정 한계를 우선 확인한 뒤', 1, {}),
    ('SW 단독 깊이 오차율은 2차 테스트에서 기준선으로 함께 산출함.',
     'SW 단독 깊이 오차율은 2차 테스트에서 기준선으로 함께 산출할 예정임.', 1, {}),
    ('FPS로 환산해 5 FPS 이상 처리 가능성을 검증함.',
     'FPS로 환산해 5 FPS 이상 처리 가능성을 검증할 예정임.', 1, {}),
    ('원인 분석·대안 도출)를 수행함.',
     '원인 분석·대안 도출)를 수행할 예정임.', 1, {}),
    ('단일 시점 관측 표면의 3D Point Cloud 생성의 기반을 확보함.',
     '단일 시점에서 관측한 표면의 3D Point Cloud 생성 기반을 확보함.', 1, {}),
]

NEW_ROWS = [  # (삽입 기준 행의 첫 칸 텍스트, 용어, 설명)
    ('깊이 오차율 / 절대거리 오차율', '독립 기준 깊이 오차율',
     '보정에 사용하지 않은 기준 지점(고정 배경 벽면 또는 보정에서 제외한 8×8 Zone ToF 검증 구역)에서 측정한 깊이 오차율임. 보정에 쓴 값으로 다시 평가하는 순환 검증을 피하기 위한 지표임.'),
    ('독립 기준 깊이 오차율', '권장 작업 거리',
     '거리 구간별 평균 절대거리 오차율이 5% 이내를 안정적으로 충족하는 연속 촬영 거리 구간으로, 2차 테스트 결과를 바탕으로 도출함.'),
    ('데이터 매칭', '외부 파라미터 / 역깊이',
     '외부 파라미터는 카메라와 ToF 센서 간 설치 위치(이동)와 기울기(회전) 차이를 나타내는 값이며, 역깊이(Inverse Depth)는 일부 상대 깊이 모델이 깊이의 역수(1/깊이) 형태로 출력하는 값임.'),
]


def text_nodes(p):
    return [t for t in p.iter(q('t'))
            if not any(a.tag.startswith('{%s}' % M) for a in t.iterancestors())]


def is_protected_question(s):
    st = s.strip()
    return bool(re.match(r'^Q\d+\.', st) or st.startswith('[질의 원문]'))


def replace_in_par(p, old, new, state, opts):
    nodes = text_nodes(p)
    if not nodes:
        return 0
    texts = [n.text or '' for n in nodes]
    full = ''.join(texts)
    if is_protected_question(full):
        return 0
    if old not in full:
        return 0
    starts, pos = [], 0
    for t in texts:
        starts.append(pos); pos += len(t)
    occ = [m.start() for m in re.finditer(re.escape(old), full)]
    keep = opts.get('keep_indices', set())
    apply = []
    for a in occ:
        state['idx'] += 1
        if state['idx'] in keep:
            continue
        apply.append(a)
    done = 0
    for a in reversed(apply):
        b = a + len(old)
        si = max(i for i, s in enumerate(starts) if s <= a)
        ei = max(i for i, s in enumerate(starts) if s < b)
        ta = texts[si]; la = a - starts[si]
        if si != ei:
            def rpr(n):
                r = n.getparent(); x = r.find(q('rPr'))
                return etree.tostring(x) if x is not None else b''
            fm = {rpr(nodes[k]) for k in range(si, ei + 1) if texts[k]}
            if len(fm) > 1:
                print('   FORMAT-SPAN WARNING:', repr(old[:40]), [texts[k] for k in range(si, ei + 1)])
                state['warn'] += 1
        if si == ei:
            texts[si] = ta[:la] + new + ta[b - starts[si]:]
        else:
            texts[si] = ta[:la] + new
            for k in range(si + 1, ei):
                texts[k] = ''
            texts[ei] = texts[ei][b - starts[ei]:]
        for k in range(si, ei + 1):
            nodes[k].text = texts[k]
            nodes[k].set(XML_SPACE, 'preserve')
        done += 1
    return done


def set_cell_text(tc, text):
    ps = tc.findall(q('p'))
    for extra in ps[1:]:
        tc.remove(extra)
    p = ps[0]
    runs = p.findall(q('r'))
    for r in runs[1:]:
        p.remove(r)
    r = runs[0]
    for child in list(r):
        if child.tag != q('rPr'):
            r.remove(child)
    t = etree.SubElement(r, q('t'))
    t.text = text
    t.set(XML_SPACE, 'preserve')


def cell_text(tc):
    return ''.join(t.text or '' for t in tc.iter(q('t')))


def restripe_table(tbl):
    rows = tbl.findall(q('tr'))
    for idx, tr in enumerate(rows[1:], start=1):  # skip header row 0
        fill = 'FFFFFF' if idx % 2 == 1 else 'F8FAFC'
        for tc in tr.findall(q('tc')):
            shd = tc.find('.//' + q('shd'))
            if shd is not None:
                shd.set(q('fill'), fill)


def main():
    zin = zipfile.ZipFile(SRC)
    root = etree.fromstring(zin.read('word/document.xml'))
    assert root.find('.//' + q('del')) is None and root.find('.//' + q('ins')) is None, 'tracked changes present'
    pars = list(root.iter(q('p')))
    ok = True
    total_warn = 0
    for old, new, exp, opts in R:
        state = {'idx': 0, 'warn': 0}
        n = sum(replace_in_par(p, old, new, state, opts) for p in pars)
        found = state['idx']
        total_warn += state['warn']
        flag = '' if (exp is None or found == exp) else '   <-- MISMATCH (expected %s)' % exp
        if flag:
            ok = False
        print('%3d found / %3d replaced : %s%s' % (found, n, old[:55], flag))

    glossary_tbl = None
    for anchor, term, desc in NEW_ROWS:
        target = None
        for tbl in root.iter(q('tbl')):
            for tr in tbl.findall(q('tr')):
                tcs = tr.findall(q('tc'))
                if len(tcs) == 2 and cell_text(tcs[0]).strip() == anchor:
                    target = tr
                    glossary_tbl = tbl
                    break
            if target is not None:
                break
        if target is None:
            print('ROW ANCHOR NOT FOUND:', anchor)
            ok = False
            continue
        nr = copy.deepcopy(target)
        tcs = nr.findall(q('tc'))
        set_cell_text(tcs[0], term)
        set_cell_text(tcs[1], desc)
        target.addnext(nr)
        print('row added after:', anchor, '->', term)

    if glossary_tbl is not None:
        restripe_table(glossary_tbl)
        print('re-striped glossary table')

    print('TOTAL FORMAT-SPAN WARNINGS:', total_warn)
    if total_warn > 0:
        ok = False

    if DRY or not ok:
        print('DRY RUN' if (DRY and ok) else 'ABORTED due to mismatch/warning')
        return
    data = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    with zipfile.ZipFile(DST, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            buf = data if item.filename == 'word/document.xml' else zin.read(item.filename)
            zout.writestr(item, buf)
    print('WROTE', DST)


if __name__ == '__main__':
    main()
