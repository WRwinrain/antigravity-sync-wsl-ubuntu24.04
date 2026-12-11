import zipfile, sys, copy, re
from lxml import etree

SRC = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v16.docx'
DST = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17.docx'
DRY = '--dry' in sys.argv

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
M = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'
q = lambda t: '{%s}%s' % (W, t)

# Complete v17 rules (v16 -> v17): 9 Mandatory items + 16 Optional items
# Each tuple: (old, new, expected_count) or (old, new, expected_count, {'exact': True})
# Client questions (Q\d+. / [질의 원문]) are strictly protected.
R = [
    # ========================================================================
    # PART 1: 필수 9건
    # ========================================================================

    # 1. [신규] 3-2 A1 6.73% 보정 방식 명칭 정정
    ('(다중 구역 강건 회귀 보정)',
     '(다중 구역 RANSAC·근접 가중 배율 보정)', 1, {}),

    # 2. [A-1] 2차 테스트 8종 구성 문구 전면 통일 + 1-2 A1 목록 명시 (+ B-5)
    ('기존 7종(실행 가능한 상대 깊이 모델 포함)에 Marigold [15]를 추가한 총 8종의 AI 모델과',
     '1차 7종 알고리즘(상대 깊이 버전을 지원하는 Depth Anything V2/V3·MetaDepth의 실행 가능 모델 포함)에 상대 깊이 전용 모델 Marigold [15]를 추가한 총 8종과', 1, {}),
    ('기존 7종(상대 깊이 모델 포함)에 확산 기반 상대 깊이 모델 Marigold를 더한 총 8종과',
     '1차 7종(상대 깊이 지원 세부 모델 포함)에 확산 기반 상대 깊이 전용 모델 Marigold를 더한 총 8종과', 1, {}),
    ('8종 AI(기존 7종에 실행 가능한 상대 깊이 모델과 Marigold를 추가한 구성)와',
     '8종 AI(1차 7종 알고리즘—상대 깊이 지원 세부 모델 포함—에 Marigold를 추가한 구성)와', 1, {}),
    ('1차에서는 상대 깊이 전용 모델을 제외했으나, ToF 보정 도입으로 상대 깊이 출력도 실제 거리로 변환할 수 있게 되어 2차 테스트에서는 기존 7종(실행 가능한 상대 깊이 모델 전부 포함)에 확산 모델 기반 상대 깊이 알고리즘인 Marigold를 더해 총 8종을 비교 검증 중임.',
     '초기부터 보조 센서 결합을 함께 검토했으나, 1차 테스트는 SW 단독 기준선 확보가 목적이므로 변환 절차 없이 m 단위를 출력하는 절대 깊이 지원 모델로 한정함. 이후 ToF 보정 도입으로 상대 깊이 출력도 실제 거리로 변환할 수 있게 되어 2차 테스트에서는 1차 7종 알고리즘(UniDepthV2, Metric3D v2, ZoeDepth, Depth Anything V2/V3, NDDepth, PatchRefiner V2, MetaDepth — 이 중 Depth Anything V2/V3·MetaDepth는 실행 가능한 상대 깊이 버전 포함)에 확산 기반 상대 깊이 전용 모델 Marigold를 더해 총 8종을 비교 검증 중임.', 1, {}),
    ('총 8종 AI(기존 7종+실행 가능한 상대 깊이 모델+Marigold)와',
     '총 8종 AI(1차 7종—상대 깊이 지원 세부 모델 포함—및 Marigold)와', 1, {}),
    ('1차 7종(기존 절대 깊이 + 실행 가능한 상대 깊이 모델 전부)에 확산(Diffusion) 기반 상대 깊이 전용 모델 Marigold를 추가한 총 8종 검증.',
     '1차 7종 알고리즘(절대 깊이 모델 및 상대 깊이 지원 세부 모델 포함)에 확산(Diffusion) 기반 상대 깊이 전용 모델 Marigold를 추가한 총 8종 검증.', 1, {}),

    # 3. [A-4] 기대 성능 약 4%~8%와 목표 5%의 관계 명시 (+ A-3 3-3 A7 구간 보수화)
    ('안정 구간에서 약 4%~8% 수준의 절대거리 오차율을 기대하며, 2차 테스트에서 동일 조건의 절대거리 및 깊이 오차율을 정량적으로 확인할 예정임.',
     '안정 구간에서 약 4%~8% 수준의 절대거리 오차율을 기대하며, 목표 기준(5% 이내) 충족 여부와 충족 구간은 2차 테스트에서 동일 조건의 절대거리 및 깊이 오차율과 함께 정량적으로 판정할 예정임.', 1, {}),
    ('위치·각도 정합을 보완하면 약 4%~8% 수준의 오차율이 기대됨. 동일 이미지 조건에서의 1D·8×8 비교와 깊이 오차율 검증은 2차 테스트에서 확정할 예정임.',
     '위치·각도 정합을 보완하면 약 4%~8% 수준의 오차율이 기대되며, 5% 이내 목표 충족 여부와 동일 이미지 조건의 1D·8×8 비교·깊이 오차율 검증은 2차 테스트에서 확정할 예정임.', 1, {}),
    ('2차 테스트에서는 1.0~3.0m 중심 구간에서 약 4%~8% 수준의 절대거리 오차율 달성과 함께 경량·중형 모델 기반 5 FPS 충족 후보 조합을 도출할 것으로 기대함.',
     '2차 테스트에서는 1.5~3.0m 근거리 구간 중심으로 약 4%~8% 수준의 절대거리 오차율을 예상하며, 이 중 평균 5% 이내를 충족하는 연속 구간(권장 작업 거리)과 경량·중형 모델 기반 5 FPS 충족 후보 조합을 도출할 것으로 기대함.', 1, {}),
    ('정합 보완 시 약 4%~8% 수준이 기대되며, 2차 테스트에서 단일 이미지 기준 전체 연산 시간(전처리~최종 절대거리 산출)을 FPS로 환산해 5 FPS 이상 처리 가능성을 검증할 예정임.',
     '정합 보완 시 약 4%~8% 수준이 기대되며, 2차 테스트에서 5% 이내 충족 구간과 단일 이미지 기준 전체 연산 시간(전처리~최종 절대거리 산출)으로 환산한 5 FPS 이상 처리 가능성을 함께 검증할 예정임.', 1, {}),

    # 4. [A-5] ToF 샘플 저속·고정밀 모델 명시 + 2 A7 단정 완화
    ('Depth Anything V3 기반 샘플(약 1.5m, 센서별로 4장씩)에 ToF 보정을 적용한 결과,',
     'Depth Anything V3 초대형 모델(0.15 FPS, 고정밀·저속 기준) 샘플(약 1.5m, 센서별로 4장씩)에 ToF 보정을 적용한 결과,', 1, {}),
    ('AI 모델은 Depth Anything V3(da3nested-giant-large)를 사용했으며,',
     'AI 모델은 Depth Anything V3 초대형(da3nested-giant-large, 0.15 FPS)을 사용했으며,', 1, {}),
    ('저비용 ToF 센서로 실제 거리 기준을 보정하면 경량·중형 모델에서도 정확도를 크게 높일 수 있으므로, 2차 테스트에서 8종 AI × 1D·8×8 Zone ToF 조합을 최우선으로 검증하고,',
     '저비용 ToF 센서로 실제 거리 기준을 보정하면 경량·중형 모델에서도 유사한 정확도 개선이 기대되므로, 2차 테스트에서 8종 AI × 1D·8×8 Zone ToF 조합의 실제 개선 효과를 최우선으로 검증하고,', 1, {}),

    # 5. [A-6] 깊이 오차 기준값(GT) 통일 + ToF 자체 편차 점검 (+ 15번 3-3 A4 중복 압축)
    ('보정 전(SW 단독) 깊이 오차는 물체·벽면의 ToF 실측 거리와 동일 영역 AI 깊이 중앙값을 비교함. 보정 후(SW·HW 결합) 깊이 오차는 물체 표면 ToF 값으로 보정한 뒤, 보정에 쓰지 않은 독립 기준 지점(정확히 1.5m로 고정한 배경 벽면 또는 보정에서 제외한 8×8 Zone ToF 검증 구역)의 AI 보정 깊이를 실측 기준 거리와 비교해 객관적으로 검증함.',
     '보정 전(SW 단독)과 보정 후(SW·HW 결합) 깊이 오차는 모두 동일한 독립 기준 지점(정확히 1.5m 등으로 고정한 배경 벽면의 실측 거리)을 기준으로 AI 깊이 중앙값을 비교해 일관성 있게 평가함. 아울러 보정에 사용하지 않은 8×8 Zone ToF 검증 구역과의 비교를 병행하며, 고정 배경 벽면에서 ToF 센서 자체의 측정 편차도 함께 점검함.', 1, {}),
    ('깊이 오차율(ToF 실측 대비 AI 깊이 중앙값) 및 추론 속도 산출.',
     '독립 기준 깊이 오차율(고정 기준 벽면 실측 거리 기준 AI 깊이 중앙값) 및 추론 속도 산출.', 1, {}),
    ('ToF 실측값을 깊이 오차의 기준값으로 활용하되, 보정에 사용한 지점에서 보정 후 깊이 오차를 다시 평가하는 순환 검증 문제를 피하기 위해 배경 벽면을 정확한 기준 거리(예: 1.5m)에 고정하고 앞에 물체를 배치함. 물체 표면에 해당하는 ToF 측정 영역의 값으로 보정한 뒤 보정에 사용하지 않은 독립 기준 지점(고정 1.5m 벽면 또는 보정 제외 검증 구역)의 보정 깊이를 기준 거리와 비교해 정확도를 객관적으로 검증함.',
     '순환 검증과 센서 오차 혼입을 피하기 위해, 보정 전·후 모두 고정 배경 벽면(예: 1.5m) 실측 거리를 공통 기준값으로 삼아 AI 깊이를 평가하고 ToF 센서 자체 편차도 함께 점검함(세부 절차 1-4 A2 참조).', 1, {}),

    # 6. [A-7] 1D ToF × 상대/역깊이 모델 실제 구현(b=0 Scale-only) 명시
    ('1D ToF는 단일 기준점으로 전체 배율을 보정함(깊이의 역수 형태로 출력하는 역깊이 모델은 기존 정렬 방식 [12]에 따라 깊이로 변환해 적용하며, 기준점이 하나뿐이므로 배율과 오프셋을 동시에 추정하지는 않음). 8×8 Zone ToF는 최대 64개 유효 구역을 이용해 다중 구역 강건 회귀 보정(Huber-IRLS [11])과 이상값 제거(RANSAC [10], ToF와 AI 깊이 비율이 기준 비율과 12% 이상 차이 나는 구역 제외)를 적용하고, 배경 혼입을 줄이기 위해 측정 대상에 인접한 구역의 값에 더 큰 가중치를 부여함.',
     '1D ToF는 단일 기준점만 제공하므로 오프셋을 0으로 고정한 배율(Scale-only) 보정만 적용함(상대 깊이·역깊이 모델 역시 오프셋을 0으로 고정한 배율 변환 또는 역수 공간 배율 복원을 적용하며 [12], 배율과 오프셋을 동시에 추정하는 보정은 다중 기준점이 있는 8×8 Zone ToF에서 수행함). 8×8 Zone ToF는 최대 64개 유효 구역을 이용해 이상값 제거(RANSAC [10], ToF와 AI 깊이 비율이 기준 비율과 12% 이상 차이 나는 구역 제외) 및 다중 구역 배율·강건 회귀 보정(Huber-IRLS [11])을 적용하고, 배경 혼입을 줄이기 위해 측정 대상에 인접한 구역의 값에 더 큰 가중치를 부여함.', 1, {}),

    # 7. [B-4] 3-3 Q4·Q5 HW 단독 비교 누락 보완
    ('HW 단독 방식은 ToF 실측값을 깊이 오차 산출의 기준값으로 활용하며, 임의 두 지점 간 치수 계측 비교에는 제약이 있음.',
     'HW 단독 방식은 영상 내 임의 두 지점 간 절대거리(치수)를 산출할 수 없어 동일 오차 비교 대상에서는 제외하되, 센서 사양(측정 범위·측정 속도)과 고정 기준 벽면에서의 실측 편차를 참고 지표로 함께 정리할 예정임.', 1, {}),
    ('센서 측정 구역의 실측 깊이를 깊이 오차 검증 기준값으로 활용함. 영상 내 임의 두 지점 간 거리 계측에는 제약이 있어 필요 시 단독 정량 시험을 추가 검토.',
     '임의 두 지점 간 치수 산출이 불가해 동일 오차 비교에서 제외. 센서 사양(최대 약 4m 등) 및 고정 기준 벽면에서의 실측 편차를 참고 정리하며, 단독 정량 시험은 필요 시 별도 협의.', 1, {}),
    ('깊이 기준값 활용',
     '사양·실측 편차 참고', 1, {}),
    ('ToF 실측값을 깊이 오차 기준값 및 보정 입력으로 활용하고',
     'ToF 실측값을 AI 깊이 보정 입력 및 참고 비교 지표로 활용하고', 1, {}),
    ("권장 작업 거리'를 정량 비교할 수 있음. 실제 산업 현장 적용 가능성은",
     "권장 작업 거리'를 정량 비교할 수 있음. HW 단독 방식은 치수 계측이 불가해 동일 오차 비교에서는 제외하되, 측정 가능 범위(최대 약 4m)와 센서 출력 속도 등 데이터시트 기반 사양을 비교표에 참고 병기할 예정임. 실제 산업 현장 적용 가능성은", 1, {}),

    # 8. [B-6] 1차 결과 인과 시점 역전 2건 교정
    ('사전 테스트에서 SW 단독의 거리 편차(9.16%~58.83%)를 이미 확인했으므로, 산업용 글로벌 셔터 카메라 환경의 보정 전 기본 오차율과 K 적용 효과(예: Depth Anything V3 63.88%→41.32%)를 정량적으로 파악한 뒤 HW 보정으로 나아가는 단계적 검증 전략을 수립함.',
     '사전 테스트에서 SW 단독의 거리 편차(9.16%~58.83%)를 이미 확인했으므로, 1차 테스트로 산업용 글로벌 셔터 카메라 환경의 보정 전 기본 오차율과 실측 K 적용 효과를 먼저 파악한 뒤 HW 보정으로 나아가는 단계적 검증 전략을 수립함(실제 1차 테스트에서 Depth Anything V3의 오차가 63.88%→41.32%로 감소함을 확인함).', 1, {}),
    ('1차 테스트를 통해 SW 단독 방식의 초근접 오차 급증(64.32% 이상), 경계 번짐, 각도·다중 물체 편차라는 기술적 한계를 확인함과 동시에, 실측 카메라 내부 파라미터(K) 적용과 ToF 센서 보정으로 절대거리 오차를 크게 줄일 수 있음을 파악함.',
     '1차 테스트를 통해 SW 단독 방식의 초근접 오차 급증(64.32% 이상), 경계 번짐, 각도·다중 물체 편차라는 기술적 한계와 실측 카메라 내부 파라미터(K) 적용 효과를 확인했으며, 이어진 ToF 보정 샘플 테스트를 통해 ToF 센서 보정으로 절대거리 오차를 크게 줄일 수 있음을 파악함.', 1, {}),

    # 9. [B-10] 1D 샘플 범위(1.92%~18.65%, 2/4장) 및 8×8(1/4장) 공정 표기
    ('(최저 1.92%, 4.04% 사례 포함)',
     '(4장 범위 1.92%~18.65%, 5% 이내 2장)', 1, {}),
    ('(4장 범위 3.69%~9.95%, 최저 3.69%)',
     '(4장 범위 3.69%~9.95%, 5% 이내 1장)', 1, {}),
    ('(최저 오차율은 각각 1.92% 및 3.69%)',
     '(4장 범위 1D 1.92%~18.65%·5% 이내 2장, 8×8 3.69%~9.95%·5% 이내 1장)', 1, {}),
    ('1D ToF는 평균 21.42%→10.62%(최저 1.92%), 8×8 Zone ToF는 23.72%→6.73%(최저 3.69%)',
     '1D ToF는 평균 21.42%→10.62%(범위 1.92%~18.65%, 5% 이내 2/4장), 8×8 Zone ToF는 23.72%→6.73%(범위 3.69%~9.95%, 5% 이내 1/4장)', 2, {}),

    # ========================================================================
    # PART 2: 선택 16건 (전체 반영)
    # ========================================================================

    # 선택 2. [B-1] UniDepthV2 63.45%p 개선 기준 병기
    ('오차를 크게 줄였으나(최대 63.45%p 개선),',
     '오차를 크게 줄였으나(단순 깊이+실측 K 대비 최대 63.45%p, 기본 추정 K+깊이 대비 37.55%p 개선),', 1, {}),
    ('결합 효과(최대 63.45%p 개선)와',
     '결합 효과(실측 K+깊이 대비 최대 63.45%p, 기본 설정 대비 37.55%p 개선)와', 1, {}),
    ('함께 결합한 결과 67.23%로 63.45%p 개선되어',
     '함께 결합한 결과 67.23%로 단순 깊이+실측 K(130.68%) 대비 63.45%p(기본 추정 K+깊이 104.78% 대비 37.55%p) 개선되어', 1, {}),

    # 선택 3. [B-2] 5 FPS 유력 후보군 -> 근접 후보군(최적화 전제)
    ('5 FPS 달성 유력 후보군임.',
     '5 FPS 근접 후보군(최적화 전제)임.', 1, {}),

    # 선택 4. [B-3] 최종 산출 FPS에 취득·동기화 별도 명시
    ("최종 절대거리 산출'까지의 전체 처리 시간을 측정한 뒤 FPS로 환산함.",
     "최종 절대거리 산출'까지의 전체 처리 시간을 측정한 뒤 FPS로 환산함(카메라 취득·ToF 측정·동기화 시간은 현재 오프라인 1:1 매칭 검증 구조상 별도임).", 1, {}),

    # 선택 6. [B-7a] 공개 데이터셋 재현 시험 생략 사유 보강
    ('사전 테스트에서 SW 단독의 거리 편차(9.16% vs 58.83%)를 이미 확인했기 때문에, 공개 벤치마크 데이터셋 재현 시험보다는',
     '공개 벤치마크 수치는 원 논문 및 후속 연구에서 이미 검증되었고 사전 테스트에서 SW 단독 편차(9.16% vs 58.83%)도 확인했으므로, 공개 데이터셋 재현 시험보다는', 1, {}),

    # 선택 7. [B-7b] 렌즈 편차 완화 + IMU·패턴 프로젝터 표 정리
    ('단안 깊이 추정에 편차가 발생함.',
     '단안 깊이 추정에 편차가 발생했을 가능성이 큼.', 1, {}),
    ('정지 상태에서 대상 물체까지의 실제 거리 기준을',
     '대상 물체까지의 실제 거리 기준을', 1, {}),
    ('장비 비용·부피 및 용접 광원 간섭 부담이 큼.',
     '장비 비용·부피 및 시스템 구성 복잡도 부담이 큼.', 1, {}),

    # 선택 8. [B-7c] 2 A3 추가 학습 참고 사례 개선
    ('ZoeDepth 논문에서는 실내·실외 통합 모델(NYUv2 AbsRel 7.7%) 대비 실내 전용 학습 모델이 7.5%를 기록하는 등 학습 데이터 구성에 따른 차이를 보고함 [3]. 다만 이는 공개 실내 데이터셋 간 비교이므로 산업용 용접·계측 환경의 기대 개선 폭으로 직접 환산할 수는 없음.',
     '공개 연구에서도 미학습 환경(Zero-shot) 대비 대상 도메인 데이터로 추가 학습(Fine-tuning)을 수행했을 때 깊이 오차율이 뚜렷하게 개선되는 사례가 보고됨 [1, 3]. 다만 이는 공개 실내 벤치마크 기준 결과이므로 산업용 용접·계측 환경의 기대 개선 폭으로 직접 환산할 수는 없음.', 1, {}),

    # 선택 9. [B-8·B-9] 약 1주일 작업 기간 명시 + δ1 정의 + 4.68%~8.7% 범위 명시 (+ 선택 10: 1-1 A2 기대 성능 직접 답변)
    ('(선택 검토, 약 1주일 예상)',
     '(선택 검토, 작업 기간 약 1주일 예상)', 1, {}),
    ('약 1주일간 보정값의 유지 안정성을 추가로 검증할 수 있음.',
     '작업 기간 약 1주일 규모로 보정값의 유지 안정성에 대한 기초 검증을 추가로 수행할 수 있음.', 1, {}),
    ('기초 검증에는 약 1주일이 소요될 것으로 예상함.',
     '기초 검증에는 작업 기간 기준 약 1주일이 소요될 것으로 예상함.', 1, {}),
    ('약 1주일 규모로 추가 검증할 수 있음.',
     '작업 기간 약 1주일 규모로 추가 검증할 수 있음.', 1, {}),
    (', 오차 ±25% 이내 픽셀 비율)',
     ', 추정·실제 비율 1.25배 이내·오차 −20%~+25% 픽셀 비율)', 1, {}),
    ('학습 도메인 깊이 오차율은 4.68%~8.7% 수준으로 보고되었으나,',
     '실제 실내 학습 도메인 깊이 오차율은 4.68%~8.7%(합성 데이터셋 기준 PatchRefiner V2 3.2% 제외) 수준으로 보고되었으나,', 1, {}),
    ('산업용 카메라 환경의 SW 단독 성능을 사전에 특정 목표치로 단정하지 않고 1차 테스트를 통해 보정 전 비교 기준을 실측하는 데 초점을 두었음.',
     '공개 연구의 미학습 수준(10%~30%대)과 사전 테스트 편차를 고려해 SW 단독으로 5% 이내를 달성하기는 어렵다고 보았으며, 특정 수치를 사전에 단정하기보다 1차 테스트를 통해 보정 전 비교 기준을 실측하는 데 초점을 두었음.', 1, {}),

    # 선택 11. 첫 문장 직접 결론 (2 A7, 4 A1; 3-1 A3는 파란 런 분리 함수에서 함께 처리)
    ('현재 확인된 성능 근거상 일반 산업 환경에서 SW 단독 실용화를 우선 추진하기보다 ToF 센서 보정을 결합하는 방식(SW·HW 결합)을 추진하는 것이 가장 합리적이라고 판단함.',
     '현재까지의 성능 근거상 일반 산업 환경에서 SW 단독 실용화는 어렵다고 판단하며, ToF 센서 보정을 결합하는 방식(SW·HW 결합)을 우선 추진하는 것이 가장 합리적임.', 1, {}),
    ('단기 최우선 목적은 ToF 센서로 AI 깊이 지도의 거리 기준을 보정하여',
     '아니다. 단기 최우선 목적은 ToF 센서로 AI 깊이 지도의 거리 기준을 보정하여', 1, {}),

    # 선택 12. 5-④ 제목 '실시간으로' 복원 (+ 종합 권고 문단은 표 아래 별도 삽입)
    ('▸ ④ HW 센서와 AI 알고리즘을 결합한 거리 추정',
     '▸ ④ HW 센서와 AI 알고리즘을 실시간으로 결합한 거리 추정', 1, {}),

    # 선택 13. 2 A1 충돌 해소 + 최고 달성 모델 기준 표현
    ('HW(ToF) 보정 결합이 필수적임.',
     '일반 산업 환경에서는 HW(ToF) 보정 결합이 필수적임.', 1, {}),
    ('5% 이내 달성률은 근거리 구간에서 최대 20.61%, 전체 구간에서 14.46%에 그쳤음.',
     '5% 이내 달성률은 최고 달성 모델 기준으로 근거리 구간 20.61%, 전체 구간 14.46%에 그쳤음.', 1, {}),
    ('5% 이내 달성률은 전체 구간에서 최대 14.46%(근거리 구간에서는 20.61%)에 그쳤으며,',
     '5% 이내 달성률은 최고 달성 모델 기준 전체 구간 14.46%(근거리 구간 20.61%)에 그쳤으며,', 1, {}),

    # 선택 14. 표 정비 (0장 3단계 시기, 1-3 A1 표 순위 번호 1~8, 5장 표 ① 권고 강도)
    ('보정 기능 개발', '1차 테스트 후', 1, {}),
    ('4-2. Depth Anything V3', '4. Depth Anything V3', 1, {'exact': True}),
    ('4-1. Depth Anything V2', '5. Depth Anything V2', 1, {'exact': True}),
    ('5. Metric3D v2', '6. Metric3D v2', 1, {'exact': True}),
    ('6. MetaDepth (HyDen)', '7. MetaDepth (HyDen)', 1, {'exact': True}),
    ('7. PatchRefiner V2', '8. PatchRefiner V2', 1, {'exact': True}),
    ('2차 기준선 산출 완료 후 종료 권고 (추가 학습은 후순위)',
     '2차 기준선 산출 후 보류 권고 (추가 학습은 후순위)', 1, {}),

    # 선택 16. 6장 의사결정 요청 시점 추가
    ('주토스의 제품 적용 조건에 맞추어 아래 3가지 방향을 협의·확정해야 함.',
     '2027년 1월 6일 2차 테스트 판정 직후, 주토스의 제품 적용 조건에 맞추어 아래 3가지 방향을 협의·확정해야 함.', 1, {}),
    ('3D 표면 정밀도 기준에 대한 협의가 필요함.',
     '3D 표면 정밀도 기준에 대해 2차 테스트 판정 결과 공유 시점(2027년 1월 초)에 함께 협의할 필요가 있음.', 1, {}),
    ('향후 실제 작업·용접 환경 데이터 제공에 대한 협의가 필요함.',
     '향후 실제 작업·용접 환경 데이터 제공에 대해 2차 테스트 완료 전후로 사전 협의가 필요함.', 1, {}),
]


def text_nodes(p):
    return [t for t in p.iter(q('t'))
            if not any(a.tag.startswith('{%s}' % M) for a in t.iterancestors())]


def para_text(p):
    return ''.join(n.text or '' for n in text_nodes(p))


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
    if opts.get('exact'):
        if full.strip() != old:
            return 0
    elif old not in full:
        return 0
    starts, pos = [], 0
    for t in texts:
        starts.append(pos); pos += len(t)
    occ = [m.start() for m in re.finditer(re.escape(old), full)]
    done = 0
    for a in reversed(occ):
        state['idx'] += 1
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


def main():
    zin = zipfile.ZipFile(SRC)
    root = etree.fromstring(zin.read('word/document.xml'))
    pars = list(root.iter(q('p')))
    ok = True
    total_warn = 0
    for old, new, exp, opts in R:
        state = {'idx': 0, 'warn': 0}
        n = sum(replace_in_par(p, old, new, state, opts) for p in pars)
        found = state['idx']
        total_warn += state['warn']
        flag = '' if found == exp else '   <-- MISMATCH (expected %s)' % exp
        if flag:
            ok = False
        print('%3d found / %3d replaced : %s%s' % (found, n, old[:55], flag))

    # Fix 3-1 A3 (선택 11: '그렇다.' + blue label / dark body run split)
    a3_hits = [p for p in pars if para_text(p).startswith('A3. AI 알고리즘은 영상 전체의')]
    if len(a3_hits) != 1:
        print('3-1 A3 NOT FOUND UNIQUE:', len(a3_hits)); ok = False
    else:
        p = a3_hits[0]
        runs = p.findall(q('r'))
        assert len(runs) == 2, f'Unexpected runs in 3-1 A3: {len(runs)}'
        t0 = runs[0].find(q('t'))
        t1 = runs[1].find(q('t'))
        body = t0.text[len('A3. '):]
        t0.text = 'A3. '
        t0.set(XML_SPACE, 'preserve')
        t1.text = '그렇다. ' + body
        t1.set(XML_SPACE, 'preserve')
        print('fixed 3-1 A3 (run split + 그렇다.)')

    # Restore v14-origin run-collapse formatting bugs (10 paragraphs: 3 blue A-body, 5 all-bold bullets, 2 all-bold numbered items)
    SPLIT_PREFIXES = [
        '• 1차 검증 결론(SW 단독 한계 확인): ',
        '• 1차 테스트 확인 결과 및 후속 방향: ',
        '• 타깃 보드 실행성 및 속도 검증: ',
        '① 확인된 한계: ',
        'A1. 현재까지의 1차 테스트 결과를 기준으로 볼 때,',
        '• 정확도 근거: ',
        'A1. 1차 테스트에서 SW 단독 방식의 절대거리 오차율은',
        '① AI 알고리즘의 역할(고밀도 상대 구조 파악): ',
        'A1. ToF 보정 샘플 테스트(약 1.5m,',
        '• 현황 및 예상 성능: 1차 테스트에서 대표 모델 중',
    ]
    fixed_fmt = 0
    for p in pars:
        runs = p.findall(q('r'))
        if len(runs) != 2:
            continue
        t0 = runs[0].find(q('t'))
        t1 = runs[1].find(q('t'))
        if t0 is None or t1 is None or (t1.text or '') != '':
            continue
        s0 = t0.text or ''
        for pref in SPLIT_PREFIXES:
            if s0.startswith(pref):
                if pref.startswith('A1. '):
                    split_at = len('A1. ')
                elif pref.startswith('• 현황 및 예상 성능: '):
                    split_at = len('• 현황 및 예상 성능: ')
                else:
                    split_at = len(pref)
                t0.text = s0[:split_at]
                t0.set(XML_SPACE, 'preserve')
                t1.text = s0[split_at:]
                t1.set(XML_SPACE, 'preserve')
                fixed_fmt += 1
                print('restored run split:', repr(t0.text), '|', repr(t1.text[:30]))
                break
    if fixed_fmt != 10:
        print('EXPECTED 10 FORMAT RESTORES, GOT:', fixed_fmt); ok = False

    # Insert footnote under 1-3 A5 multi-object table (선택 1: A-3)
    fn_proto = next((p for p in pars if para_text(p).startswith('※ 각 알고리즘 대표 모델')), None)
    anchor_322 = next((p for p in pars if para_text(p).startswith('• 나머지 4종 요약 및 원인 해석:')), None)
    if fn_proto is None or anchor_322 is None:
        print('FOOTNOTE ANCHOR MISSING'); ok = False
    else:
        new_fn = copy.deepcopy(fn_proto)
        runs = new_fn.findall(q('r'))
        for r_extra in runs[1:]:
            new_fn.remove(r_extra)
        t = runs[0].find(q('t'))
        t.text = '※ 다중 물체(3개) 촬영이 가능한 1.0~3.0m 5개 거리(1.0m, 1.5m, 2.0m, 2.5m, 3.0m) 기준 비교 결과임.'
        t.set(XML_SPACE, 'preserve')
        anchor_322.addprevious(new_fn)
        print('inserted footnote before 1-3 A5 나머지 4종 요약')

    # Insert 종합 권고 right after Section 5 summary table (선택 12)
    bullet_proto = next((p for p in pars if para_text(p).startswith('• 검증 계획 및 권고: 2차 테스트에서는 ToF 실측값을')), None)
    sec6_heading = next((p for p in pars if para_text(p).strip().startswith('6.') and '의사결정 필요 사항' in para_text(p)), None)
    if bullet_proto is None or sec6_heading is None:
        print('SEC5 SUMMARY ANCHOR MISSING'); ok = False
    else:
        new_rec = copy.deepcopy(bullet_proto)
        runs = new_rec.findall(q('r'))
        assert len(runs) >= 2
        for r_extra in runs[2:]:
            new_rec.remove(r_extra)
        t0 = runs[0].find(q('t'))
        t1 = runs[1].find(q('t'))
        t0.text = '• 연구진 종합 권고: '
        t0.set(XML_SPACE, 'preserve')
        t1.text = (
            '④번(SW·HW 결합)을 최우선으로 추진해 2027년 1월 6일까지 2차 테스트에서 목표(5% 이내·5 FPS 이상) 달성 여부를 판정한 뒤, '
            '적용처 조건에 따라 ②번(고정 환경 초기 보정 후 SW 운용)을 작업 기간 약 1주일 규모로 선택 검증하고 ⑤번(3D 형상 재구성)을 중장기 과제로 확장할 것을 권고함. '
            '①번(SW 단독)과 ③번(HW 단독)은 현행 목표 기준상 후순위로 보류함.'
        )
        t1.set(XML_SPACE, 'preserve')
        # give nice top/bottom spacing so it breathes after the table and before Section 6
        ppr = new_rec.find(q('pPr'))
        sp = ppr.find(q('spacing')) if ppr is not None else None
        if sp is not None:
            sp.set(q('before'), '70')
            sp.set(q('after'), '90')
        sec6_heading.addprevious(new_rec)
        print('inserted 연구진 종합 권고 before Section 6')

    print('TOTAL FORMAT-SPAN WARNINGS:', total_warn)
    if total_warn > 0:
        ok = False
    if DRY or not ok:
        print('DRY RUN' if (DRY and ok) else 'ABORTED')
        return
    data = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    with zipfile.ZipFile(DST, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            buf = data if item.filename == 'word/document.xml' else zin.read(item.filename)
            zout.writestr(item, buf)
    print('WROTE', DST)


if __name__ == '__main__':
    main()
