# MDPI *Sensors* Peer Review Report & Grayscale Print Readability Audit

> [!IMPORTANT]
> **Editorial Decision Recommendation:** **Major Revision**
> 본 논문은 산업용 사물인터넷(IIoT) 유선 결정론적 센서 네트워크(IEEE 802.1Qbv TSN + MEC 부분 오프로딩 + 병렬 슬랙 DVFS + IEEE 802.3az EEE)를 통합한 매우 탄탄한 연구이며, 5-시드·5-시나리오 통계 검증, 1,000-에피소드 PPO 심층 진단, 제한적 MINLP 오라클, CRN 제로샷 강건성 평가 등 실험 설계 수준이 우수합니다. 다만, **(1) Ablation 결과와 제안 모델("Full") 간의 구조적 불일치 및 표 보고 누락**, **(2) 수식 목적함수·보고 지표·베이스라인 구현 간 정합성 미비**, **(3) 흑백 출력 시 다수 그림의 치명적 범례/곡선 판별 불능 및 인쇄 폰트 과소 축소**, **(4) 일부 통계 수치 오기 및 MDPI 투고 조판(ACS 참고문헌·OMML 수식) 미준수**를 반드시 수정한 후 재심사가 필요합니다.

---

## 1. Manuscript Overview & MDPI *Sensors* Evaluation Scorecard

- **Journal / Section**: *Sensors* (MDPI, ISSN 1424-8220) — Section: *Sensor Networks*
- **Reviewed Manuscript**: [TSN_GCL_D3QN_Sensors_Draft_en_v3.docx](file:///home/winrain/projects/mynetsim/TSN_GCL_D3QN_Sensors_Draft_en_v3.docx) (원천 스크립트: [build_manuscript_en_v3.py](file:///home/winrain/projects/mynetsim/paper_scripts/build_manuscript_en_v3.py), 국문 동기화본: [TSN_GCL_D3QN_Sensors_Draft_kr_v3.docx](file:///home/winrain/projects/mynetsim/TSN_GCL_D3QN_Sensors_Draft_kr_v3.docx))
- **Title**: *TSN GCL-Aware Deep Reinforcement Learning for Joint Scheduling and Offloading in IIoT Networks*
- **Manuscript Scale**: Abstract 183 words (≤200 words 준수), 본문 7,858 words + 표 2,448 words, 7 Figures, 10 Tables + Algorithm 1, 16 Equations, 54 References (엄격한 순차 인용 `[1]`–`[54]`).

### MDPI Official Review Rating Matrix

| Evaluation Criterion | Rating | Reviewer Assessment |
| :--- | :---: | :--- |
| **Scope & Journal Fit** | **High** | 이종 산업 센서(서보/힘-토크 제어, GigE Vision 카메라, 진동·음향·열 모니터링)와 유선 TSN-MEC 제어의 결합으로 *Sensors (Sensor Networks)* 섹션에 매우 적합함. |
| **Novelty / Originality** | **Above Average** | 10-행동 계층 분해(DRL + 결정론적 CNC 쉴드/슬롯 매퍼), 병렬 슬랙 DVFS, 802.3az EEE, Lindley 이월 큐 통합과 온-폴리시 PPO의 IPDV 국소 최적 함정 규명이 참신함. |
| **Significance of Content** | **Above Average** | 25/25 시드-시나리오 전승, 제어 센서 0.00% 드랍 보장 및 분석적 안전 마진 규칙(θ_ctrl ≤ 1 − δ_max) 도출은 실무적 가치가 큼. |
| **Scientific Soundness** | **Average** *(개선 필요)* | 5-시드 쌍체 통계와 CRN 강건성 설계는 우수하나, Ablation에서 경량/무마스크 변형이 Full을 능가하는 현상 해명 부족, 수식-보고 지표 불일치, 단일 홉 추상화 한계, 수치 오기 2건이 존재함. |
| **Quality of Presentation** | **Average → Low (B&W Print)** | 문장력과 논리 전개는 명료하나, **흑백 출력 시 Figures 2b, 3, 4, 5c의 심각한 대비 붕괴**, 인쇄 유효 폰트 2.9–3.8 pt 축소, 표 폰트(6.9–7.2 pt) 과소, ACS 참고문헌 서식 누락이 치명적임. |
| **Interest to the Readers** | **High** | TSN-IIoT 및 엣지 인공지능 연구자들에게 높은 관심과 재현 가치를 제공함. |
| **English Language & Style** | **Fine** | 전반적으로 학술 영어 수준이 우수하고 간결함(소수의 기호/약어 일관성 정비만 필요). |

---

## 2. Major Comments (학술적·방법론적 핵심 수정 요구사항)

### Major 1. Ablation 결과와 제안 모델("Full") 간 구조적 모순 및 Table 8 보고 편향 (Sec. 4.2, 5.4, Table 8)

1. **`w/o Global Context` (10-dim)가 주 제안 모델 `Full` (19-dim)을 통계적으로 유의하게 능가함**:
   - Table 8 및 실제 5-시드 데이터([p1_supplementary_report.json](file:///home/winrain/projects/mynetsim/result_scenarios/20261214_final_5seed_factored/p1_supplementary_report.json))에서 `default` 시나리오의 `w/o Global Context`는 `−3.58 ± 0.28` (T2M `11.96%`)로, `Full` (`−3.94 ± 0.28`, T2M `12.10%`) 대비 **5/5 시드 전승 및 통계적 유의 우위**($p_{\text{seed}} = 0.0095$)를 보입니다.
   - `congested_edge`에서도 `w/o Global Context` (`−19.20 ± 2.06`, T2M `47.77%`, EdgeQ `1.94 ms`)와 `Full` (`−18.93 ± 2.40`, T2M `47.98%`, EdgeQ `2.03 ms`)은 통계적으로 동률($p_{\text{seed}} = 0.794$)이며 오히려 분산과 T2M, EdgeQ가 더 양호합니다.
   - 본문(Sec. 4.2, 5.4)에서 "10-dim 변형이 임베디드 CNC용 경량 옵션으로 유용하다"고 언급했으나, 리뷰어 입장에서는 **더 단순하고 파라미터가 적으며 `default`에서 유의하게 더 좋은 10-dim 인코더를 왜 제안 모델의 기본 구조로 채택하지 않았는지**에 대한 명확한 과학적 근거가 부족합니다.
2. **Table 8의 `congested_edge` 블록에서 `w/o Shielded Mask` 행 누락(선택적 보고 우려)**:
   - 실제 5-시드 실험 결과에서 `congested_edge`의 `w/o Shielded Mask`는 **`R = −18.01 ± 1.41`, `T2M = 45.98 ± 3.25%`, `T2P99 = 22.62 ms`, `EdgeQ = 1.82 ms`**로 `Full` (`−18.93 ± 2.40`, `47.98%`, `23.48 ms`, `2.03 ms`)보다 **모든 평균 지표와 시드 간 분산에서 우수**합니다.
   - 그럼에도 [build_manuscript_en_v3.py](file:///home/winrain/projects/mynetsim/paper_scripts/build_manuscript_en_v3.py#L1115-L1130)의 Table 8 `congested_edge` 블록에는 `Full`이 유리한 `w/o Coop`과 `w/o Global Ctx`만 정식 행으로 넣고, `w/o Shielded Mask`는 각주 한 줄로 축소했습니다. 이는 심사 과정에서 **선택적 보고(selective reporting)** 지적을 받을 가능성이 매우 높습니다.
   - 또한 [cnc_coordinator.py](file:///home/winrain/projects/mynetsim/agents/cnc_coordinator.py#L262-L280)를 보면 `compute_ctrl10_safety_masks()`는 Type 2/3 노드에 대해 10개 행동을 전부 `True`로 두고 **오직 Type 1 제어 노드만 단일 행동으로 마스킹**합니다. Type 1은 실행 시 어차피 CNC 쉴드가 강제 덮어쓰기하므로, Shielded Bellman Masking이 정책 성능에 미치는 영향은 공유 인코더 내 Type 1 TD 오차의 간접적 정규화 효과에 국한됩니다.
3. **수정 권고**:
   - Table 8의 `congested_edge` 섹션에 `GCL-D3QN (w/o Shielded Mask)` 행을 정식으로 추가하고, 5-시드 대응표본 검정 결과를 투명하게 병기하십시오.
   - Section 4.2에 안전 마스크 $M_{t+1,m}$이 실제로는 Type 1 노드에만 제약적으로 적용되고 Type 2/3에는 전 행동 허용임을 명확히 기술하십시오.
   - 19-dim 전역 평균 문맥을 유지해야 하는 타 시나리오(`heavy_vision`, `large_scale`)에서의 실익을 검증하거나, 실익이 없다면 10-dim 인코더로 아키텍처를 단순화하는 방안을 검토하십시오.

---

### Major 2. 수식 (P1) 목적함수(Eq. 10)와 실험 보고 지표(`Reward`) 간 정의 불일치 (Sec. 3.5, 4.1, 5.2–5.5)

1. **목적함수 vs. 보고 보상 스케일 불일치**:
   - Equation (10)은 문제 (P1)을 할인합·노드합·미스케일 비용 최소화로 정의합니다:
     $$\min_{\pi}\;\mathbb{E}\left[\sum_{t=1}^{T}\gamma^{t-1}\sum_{m=1}^{M}\left(\tau_{\text{tot},m} + \alpha E_{\text{tot},m} + w_{\text{jit}}\text{IPDV}_m + \Phi_{\text{miss},m} - \Psi_{\text{tsn},m} - \Psi_{\text{eee},m} - \Psi_{\text{idle},m}\right)\right]$$
   - 그러나 실제 환경([tsn_edge_env.py](file:///home/winrain/projects/mynetsim/envs/tsn_edge_env.py#L351-L507)) 및 평가 루프([runner.py](file:///home/winrain/projects/mynetsim/utils/runner.py#L322))에서 계산되어 Tables 5–9와 Figures 3–7에 보고된 `Reward` (예: `−3.94`)는 **비할인($\gamma = 1$), 노드 평균($\frac{1}{M}\sum_{m=1}^{M}$), $0.01$ 스케일링**된 40-사이클 누적 보상입니다:
     $$R_{\text{ep}} = \sum_{t=1}^{40} \frac{1}{M}\sum_{m=1}^{M} r_m(t)$$
   - 독자는 "지연이 11 ms인데 15개 노드 × 40 사이클 누적 보상이 왜 −3.94인가?"라는 의문을 즉시 갖게 됩니다. Section 4.1 또는 5.1에 보고 지표 $R_{\text{ep}}$의 정확한 수식과 Eq. (10)과의 관계를 명시해야 합니다.
2. **Eq. (13)의 로컬 실행 시 `comp_m` 정의 누락**:
   - Section 3.4에서 `comp_m = 1`은 "GCL-compliant transmission (no gate miss and $O_m \le 10^{-4}$)"으로 정의되었으나, 실제 구현([tsn_switch.py](file:///home/winrain/projects/mynetsim/envs/tsn_switch.py#L48), [tsn_edge_env.py](file:///home/winrain/projects/mynetsim/envs/tsn_edge_env.py#L336-L338))에서는 오프로딩하지 않는 노드($u_m = 0$)에도 `comp_m = 1`이 부여되어 $\Psi_{\text{idle},m} = \beta = 8$을 수령합니다. Eq. (13) 또는 Section 3.4에 `comp_m = 1 when u_m = 0` 조건을 명시하여 수식의 완결성을 확보하십시오.
3. **Section 5.5 Shifted-Cost Gap 분모의 자의성**:
   - 단일 사이클 MINLP 비교에서 사용한 $(R_{\text{oracle}} - R)/(1 - R_{\text{oracle}})$ 지표는 보상이 양수/음수를 가로지를 때 분모 `1`이라는 임의 상수에 따라 백분율(`3.69%`, `13.53%`)이 크게 변합니다. Table 9처럼 **절대 보상차($\Delta R$)**를 주 지표로 두고, 정규화 갭을 쓸 경우 상한 상수 `1`의 물리적 의미(또는 최대 가능 단일 스텝 보너스 기준)를 명확히 밝혀야 합니다.

---

### Major 3. 베이스라인(`Decoupled (BE)`) 명세 불투명성 및 네트워크 추상화 한계 (Sec. 3.1, 3.3, 5.1)

1. **`Decoupled (BE)` 베이스라인의 실제 설정 누락**:
   - Section 5.1은 `Decoupled (BE)`를 단순히 `"unisolated FIFO with matching 0.10 backlog factor"`로만 설명하고, `u_m` 선택 규칙이나 DVFS/EEE/MEC 공유 정책을 누락했습니다.
   - 실제 코드([baselines.py](file:///home/winrain/projects/mynetsim/agents/baselines.py#L46-L59), [tsn_edge_env.py](file:///home/winrain/projects/mynetsim/envs/tsn_edge_env.py#L161-L270))에서는 Type 1에 $u=0.50$, Type 2에 $u=1.00$, Type 3에 $u=0$을 고정 부여하며 **DVFS 비활성화, EEE 비활성화, 비가중(unweighted) MEC 프로세서 공유, Type 1 이월 큐 대기 허용**이 동시에 적용됩니다. 이러한 차이를 본문에 명확히 기재해야 공정 비교의 투명성이 확보됩니다.
2. **추상화 모델의 민감도 검증 보강 필요**:
   - Section 6에서 단일 홉 토폴로지와 MTU 분할 오버플로우 대리항 `1.5·O_m`, 패킷 단위 802.1Qbu 선점 미구현을 솔직하게 한계로 인정한 점은 긍정적입니다. 다만 *Sensors* 심사 기준에서는 최소한 **(a) 대리 계수 `1.5` 변화(예: 1.0–2.5)에 따른 순위 불변성 민감도** 또는 **(b) Type 1 보호창(Slots 0–1)이 실제 802.1Qbv 단일 연속 2 ms 게이트로 모델링된 점([tsn_switch.py](file:///home/winrain/projects/mynetsim/envs/tsn_switch.py#L168-L171))**을 본문 Section 3.3에 정확히 명시하는 것이 필요합니다.
3. **최신 외부 TSN-DRL/TSN-MEC 비교군 논의 보완**:
   - Table 1에 인용된 최신 연구(예: MH-DQN [48], FA-DORS [49])를 직접 구현하지 않은 사유를 Section 5.1에 제시했으나, 동일 환경에서 온-폴리시 PPO 외에 **오프-폴리시 연속/이산 최신 대조군(예: SAC-Discrete 또는 C51/Rainbow 계열)** 혹은 **GCL-PPO에 Type 3 초기 행동 편향/보상 클리핑을 적용해도 함정에 빠지는지에 대한 짧은 보충 검증**이 있다면 "구조적 온-폴리시 실패" 주장이 훨씬 강력해집니다.

---

### Major 4. 실시간 추론 지연(WCET/P99) 측정 프로토콜 불일치 및 Look-Ahead 인과성 (Sec. 3.1, 5.2–5.4, Tables 5–6)

1. **추론 시간 측정 환경 혼재 및 꼬리 지연(P99/Max) 누락**:
   - Tables 5–6의 `Inf.†` (`default` 1.96 ms, `large_scale` 2.60 ms)는 멀티워커 CPU 경합 환경에서 측정된 값이고, Figure 5(b) (`1.51 ± 0.02 ms` vs CNC-Only `2.47 ± 0.06 ms`)는 단독 4-스레드 환경 측정값입니다. 동일 논문 내에서 두 체계가 혼용되면 독자에게 혼란을 줍니다.
   - 결정론적 10 ms 하이퍼사이클 실시간성(`≤ 10 ms`)을 주장하려면 **평균(Mean)뿐 아니라 P99 및 최악 실행 시간(WCET, Max)**을 단독 프로세스 통일 조건으로 전 시나리오(특히 $M=30$)에서 보고해야 합니다.
2. **Look-Ahead 메타데이터 수집 지연 및 비동기 버스트 전환**:
   - Figure 1(b)와 Section 3.1은 사이클 $t-1$ 말미에 사이클 $t$의 페이로드·도착 오프셋·버스트 플래그(`b_burst`)를 미리 확보한다고 가정합니다. Section 5.6의 ±20% 페이로드 오차 검증은 매우 훌륭하나, **이벤트 기반 비전 버스트가 사이클 $t$ 도중 발생하여 `b_burst(t)`가 1-스텝 지연 관측(`b_burst(t-1)`)되는 경우**와 센서-CNC 간 제어 패킷 시그널링 대역폭/지연(e.g., 802.1Qcc 제어 평면 오버헤드)에 대한 정량적 추산을 Section 3.1 또는 5.6에 추가할 것을 권고합니다.

---

### Major 5. 수치·통계 검정 불일치 및 MDPI 투고 조판/참고문헌 미준수 (Sec. 1, 5.4, Tables 5–8, References)

실제 저장된 실험 원천 데이터([merged_full_report.json](file:///home/winrain/projects/mynetsim/result_scenarios/20261214_final_5seed_factored/merged_full_report.json), [p1_supplementary_report.json](file:///home/winrain/projects/mynetsim/result_scenarios/20261214_final_5seed_factored/p1_supplementary_report.json), [merged_per_seed.csv](file:///home/winrain/projects/mynetsim/result_scenarios/20261214_final_5seed_factored/merged_per_seed.csv)) 및 생성된 DOCX를 대조 검증한 결과, 다음의 **명확한 수치 오기 및 양식 미준수**가 확인되었습니다:

| 위치 | 본문 기재 내용 | 실제 데이터 / 검증 결과 | 수정 필요 사항 |
| :--- | :--- | :--- | :--- |
| **Sec. 1** ([build_manuscript_en_v3.py](file:///home/winrain/projects/mynetsim/paper_scripts/build_manuscript_en_v3.py#L429)) | Vanilla D3QN TSN compliance `"70.0–86.4%"` | `heavy_vision` 70.0%, `large_scale` 73.6%, `default` 84.7%, `congested_edge` 86.4%, **`strict_deadline` 90.3%** | **`70.0–90.3%`**로 정정 |
| **Sec. 5.4 & Table 8 Note** ([build_manuscript_en_v3.py](file:///home/winrain/projects/mynetsim/paper_scripts/build_manuscript_en_v3.py#L1078-L1085)) | `congested_edge` Full vs `w/o Shield Mask` `p_seed = 0.245`, vs `w/o Global Ctx` `p_seed = 0.811` | 시드 `[42,100,2024,7,123]` 정합 쌍체 $t$-검정 재계산 결과: 각각 **`p_seed = 0.287`** ($t=-1.226$), **`p_seed = 0.794`** ($t=0.280$) | 정확한 시드 정합 paired $t$-test 값으로 정정 |
| **Sec. 5.3** ([build_manuscript_en_v3.py](file:///home/winrain/projects/mynetsim/paper_scripts/build_manuscript_en_v3.py#L960)) | `large_scale` EdgeQ 감소율 `"62.5%"` | 반올림 표 값(`0.40→0.15`) 기준 62.5%, 원시 JSON(`0.3996→0.1539`) 기준 **61.5%** | 원시 데이터 기반 계산으로 전 절 일관화 |
| **Table 7** ([build_manuscript_en_v3.py](file:///home/winrain/projects/mynetsim/paper_scripts/build_manuscript_en_v3.py#L1025-L1034)) | `p_seed / p_ep,Holm` 열 | `p_seed`는 Holm 미보정 `p_t_seed`, `p_ep,Holm`만 보정값 출력 (JSON에는 `p_t_seed_holm`이 별도 존재) | `p_seed`가 미보정 값인지 명시하거나 `p_t_seed_holm` 병기 |
| **References [1]–[54]** ([build_manuscript_en_v3.py](file:///home/winrain/projects/mynetsim/paper_scripts/build_manuscript_en_v3.py#L1426-L1429)) | 54개 전 항목 평문(plain text) 출력 | MDPI ACS 스타일 필수 서식(**저널/학회명 *이탤릭*, 연도 **볼드**, 권수 *이탤릭***) 전면 미적용 | MDPI ACS 리치 텍스트 런 포매팅 적용 필수 |
| **Equations (1)–(16)** ([build_manuscript_en_v3.py](file:///home/winrain/projects/mynetsim/paper_scripts/build_manuscript_en_v3.py#L234-L272)) | 표 안의 평문 `Cambria Math` (`8.7 pt`), 인라인 `/` 나눗셈, 본문 변수 직립체 | MDPI 투고 규정은 Word OMML(`m:oMath`)/MathType 수식과 본문 라틴 수학 변수 *이탤릭체* 권장 | 주요 분수·합 수식 OMML 변환 및 본문 변수 이탤릭 처리 |
| **References 편중 점검** ([references_registry.py](file:///home/winrain/projects/mynetsim/paper_scripts/references_registry.py#L181-L271)) | `song2026`, `sam2025`, `iv2026`, `riel2026` 4편 동일 연구그룹 집중 | FL 클라이언트 선택 논문(`sam2025`, `iv2026`)은 유선 802.1Qbv TSN과 직접 연관성이 약함 | 과도한 자기인용 오해 방지를 위해 관련성 근거 보강 또는 선별 축소 |

---

## 3. 흑백 출력(Grayscale Print) 가독성 전수 심층 평가 (Figures 1–7 & Tables 1–10)

MDPI *Sensors*의 많은 심사위원과 독자는 논문을 **모노크롬 레이저 프린터(BT.601 휘도 변환: $L = 0.299R + 0.587G + 0.114B$)**로 인쇄하거나 전자잉크/흑백 PDF 모드로 검토합니다. 본 심사에서는 제출된 7개 그림 전체와 표 음영·텍스트 색상을 BT.601 흑백 휘도로 변환하고, DOCX 삽입 폭(`width_in`) 기준 **실제 인쇄 유효 폰트 크기(Effective Print Font Size)**까지 정량 측정했습니다.

> [!CAUTION]
> **흑백 출력 종합 판정: 부적합 (Major Redesign Required for Figs. 2b, 3, 4, 5c & Table Highlights)**
> 현재 그림 팔레트([fig_style.py](file:///home/winrain/projects/mynetsim/paper_figures/fig_style.py#L18-L34))는 컬러 색맹 안전성(colorblind-safe)은 고려했으나, **흑백 휘도 분리(luminance separation)와 비색상 중복 인코딩(hatching, linestyle, marker)**이 크게 부족합니다. 또한 10.1–12.6 in 폭 캔버스를 5.10–6.80 in로 축소 삽입하여 **인쇄 시 다수 텍스트가 2.9–3.8 pt로 붕괴**합니다.

### 3.1. 정량 흑백 휘도 충돌 분석 (BT.601 Luminance, 0 = Black, 255 = White)

| 요소 / 기법 | Hex 코드 | BT.601 휘도 (%) | 흑백 출력 시 문제점 (충돌 쌍) |
| :--- | :---: | :---: | :--- |
| **CNC-Only (Deep Indigo)** | `#283593` | `59.8` (**23.5%**) | 전체 기법 중 가장 어두워 제안 기법(`GCL-D3QN`)보다 시선을 더 강하게 끔 |
| **Fig. 2b Type 2 P99** | `#0D47A1` | `63.9` (**25.1%**) | 어두운 배경(25.1%) 위에 어두운 검정 해칭(`#263238`, 19%)을 올려 줄무늬 대비가 극히 낮음 |
| **Table Crimson 강조 텍스트** | `#B71C1C` | `74.3` (**29.2%**) | 일반 검정 텍스트(0%)보다 **오히려 흐린 회색**으로 출력됨 |
| **GCL-D3QN (Proposed)** | `#C62828` | `87.2` (**34.2%**) | ⚠️ **`MINLP` (36.4%, Δ2.2%p) 및 `GCL-PPO` (37.0%, Δ2.8%p)와 흑백에서 사실상 동일 회색!** |
| **MINLP Oracle** | `#2E7D32` | `92.8` (**36.4%**) | `GCL-D3QN`·`GCL-PPO`와 2%p 이내 충돌 (Fig. 6a는 해칭으로 방어했으나 Fig. 7a `★`은 충돌) |
| **GCL-PPO (SOTA PG)** | `#00897B` | `94.4` (**37.0%**) | ⚠️ **Fig. 3 막대 및 Fig. 4 실선에서 `GCL-D3QN`과 완전히 겹침!** |
| **Fig. 2b Type 1 / Type 2 / Type 3** | `#D32F2F` / `#1976D2` / `#00897B` | **37.7% / 39.5% / 37.0%** | 🚨 **3개 인접 막대가 해칭 없이 2.5%p 폭에 집중 → 흑백에서 완벽히 동일한 회색 막대 3개!** |
| **Fig. 5a DQN / DDQN** | `#546E7A` / `#0288D1` | **40.6% / 40.9%** | Δ0.3%p로 완전히 동일한 회색 |
| **Fig. 5a w/o Mask / w/o Coop** | `#E57373` / `#F06292` | **58.5% / 57.2%** | Δ1.3%p로 완전히 동일한 회색 |
| **Fig. 5c & 6b Safe / Breach 배경** | `#E8F5E9` / `#FFEBEE` | **94.0% / 94.6%** | 🚨 **Δ0.6%p! 녹색(안전) vs 적색(위반) 영역 구분이 흑백에서 100% 소멸!** |
| **EN 표 헤더 / 강조 행 / 줄무늬** | `#F2F4F8` / `#FDF2F2` / `#FAFAFA` | **95.6% / 96.2% / 98.0%** | 🚨 **제안 기법 강조 음영(`#FDF2F2`)이 흰색(100%)과 흑백 레이저 인쇄에서 구분 불가!** |

### 3.2. 인쇄 시 그림 축소율 및 유효 폰트 크기 진단

MDPI *Sensors* 인쇄 기준(A4 본문 5.45 in / 전폭 6.80 in)에서 권장되는 최소 그림 내 폰트는 **6.0–7.0 pt**입니다.

| Figure | 원본 크기 (@300 DPI) | DOCX 삽입 폭 | 축소 배율 | 코드 내 최소 폰트 | **실제 인쇄 유효 폰트** | 판정 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Figure 1** | 10.47 × 6.78 in | 5.45 in *(본문폭)* | **0.521×** | 6.25–6.7 pt | **3.26–3.49 pt** | 🚨 **과소 (판독 극난)** |
| **Figure 2** | 10.70 × 7.10 in | 5.15 in *(본문폭)* | **0.481×** | 7.0–7.6 pt | **3.37–3.66 pt** | 🚨 **과소** |
| **Figure 3** | 10.90 × 7.71 in | 5.15 in *(본문폭)* | **0.472×** | 6.9–7.4 pt | **3.26–3.49 pt** | 🚨 **과소** |
| **Figure 4** | 9.71 × 7.06 in | 5.10 in *(본문폭)* | **0.525×** | 7.2–8.5 pt | **3.78–4.46 pt** | ⚠️ **작음** |
| **Figure 5** | 12.62 × 4.35 in | 6.80 in *(전폭)* | **0.539×** | 6.0–6.5 pt | **3.23–3.50 pt** | 🚨 **과소** |
| **Figure 6** | 10.12 × 4.48 in | 5.45 in *(본문폭)* | **0.538×** | 6.9–7.5 pt | **3.71–4.04 pt** | ⚠️ **작음** |
| **Figure 7** | 11.22 × 4.38 in | 6.80 in *(전폭)* | **0.606×** | 6.6–8.0 pt | **4.00–4.85 pt** | ⚠️ **보통~작음** |

> [!TIP]
> **인쇄 폰트 해결 핵심 전략**: (1) Figures 1, 2, 3, 4, 6 역시 `full_width=True` (`6.80 in`)로 확장 배치하면 별도 코드 수정 없이도 즉시 폰트가 **+25–32%** 커집니다. (2) 동시에 Matplotlib `figsize`를 실제 출력 폭(예: 2×2 그림 `9.0 × 6.2 in`, 1×3 그림 `10.5 × 3.5 in`)에 근접하게 줄이고 기본 폰트를 `9.5–11 pt`로 맞추면 인쇄 시 **6.5–8.5 pt**의 교과서적인 선명도를 확보할 수 있습니다.

---

### 3.3. 그림별 컬러 vs. 흑백(BT.601) 비교 평가 및 구체적 수정 처방

#### Figure 1 — 시스템 아키텍처 및 GCL 타임라인 (`흑백 판정: Marginal / 폰트: Fail`)

````carousel
![Figure 1 (Original Color)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig1_system_architecture_gcl.png)
<!-- slide -->
![Figure 1 (Simulated Grayscale BT.601)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig1_system_architecture_gcl_gray.png)
````

- **장점**: 평면 비교차(non-crossing) 화살표 배치와 여백 구성이 매우 깔끔하여 구조 자체는 우수함.
- **흑백 출력 문제점**:
  1. Panel (a)의 6개 서브시스템 박스(Type 1/2/3, Upper D3QN, Lower CNC, TSN Switch, MEC Server)가 흑백에서 모두 92–96%의 **거의 동일한 연회색 배경 + 동일한 실선 테두리**로 평탄화됨.
  2. Panel (b)의 `Slots 0–1 (Protected Window)`, `Slots 2–8 (Shared)`, `Slot 9 (Guard Band)` 세 블록이 유사한 중간 회색으로 뭉개져 슬롯 역할 구분이 직관적이지 않음.
  3. 본문 폭(`5.45 in`) 축소 시 내부 수식(`f_edge,m`, `tau_tot,m(t-1)`, `D_edge,q`)이 **3.3 pt**로 줄어 흑백 출력 시 첨자가 번져 판독 불가.
- **개선 처방**: `full_width=True (6.80 in)`로 확대 + Panel (b) `Guard Band`에 사선 해칭(`///`), `Protected Window`에 굵은 실선 테두리(`lw=2.0`) + 중간 음영, `Shared Window`에 밝은 배경(흰색/극연회색)을 적용하여 3구간의 흑백 명암·패턴 대비를 극대화할 것.

---

#### Figure 2 — Default 시나리오 다목적 비교 (`흑백 판정: FAIL — Panel (b) 치명적`)

````carousel
![Figure 2 (Original Color)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig2_default_multimetric.png)
<!-- slide -->
![Figure 2 (Simulated Grayscale BT.601)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig2_default_multimetric_gray.png)
````

- **흑백 출력 문제점**:
  1. **Panel (b) 치명적 붕괴**: 범례의 `Type 1 Mean` (37.7%), `Type 2 Mean` (39.5%), `Type 3 Mean` (37.0%)이 흑백에서 **완벽하게 동일한 짙은 회색 3개**로 보입니다. 또한 `Type 2 P99`는 짙은 남색(`#0D47A1`, 25.1%) 위에 짙은 회색 해칭을 겹쳐 줄무늬가 거의 묻힙니다.
  2. **Panel (a, c, d)**: `CNC-Only` 막대(23.5% 흑색)가 제안 기법 `GCL-D3QN`(34.2% 회색)보다 더 어둡게 강조되어 시각적 위계가 뒤집히며, `GCL-PPO`(37.0%)와 `GCL-D3QN`(34.2%)이 사실상 같은 톤입니다. Panel (d)의 `"24.0%"` 텍스트가 `Greedy-Slot` 막대 몸통을 가로막고 있습니다.
  3. **Panel (c, d) 이중축**: 좌/우 y축 라벨의 색상 구분이 흑백에서 사라집니다.
- **개선 처방**:
  - **Panel (b)**: 4개 막대에 **고유 명도 단계 + 고유 해칭** 부여 — 예: `Type 1 Mean` (흰색/극연회색 `#F5F5F5` + 검정 테두리), `Type 2 Mean` (밝은 파랑 `#90CAF9` / 휘도 76% + `..` 도트 해칭), `Type 2 P99` (중간 파랑 `#42A5F5` / 휘도 60% + 굵은 흰색 또는 검정 `///` 해칭), `Type 3 Mean` (진한 청록 `#004D40` / 휘도 22% + `xxx` 해칭).
  - **Panel (a, c, d)**: `GCL-D3QN (Proposed)` 막대에만 고유한 대각선 해칭(`///` 또는 `\\\\`)과 두꺼운 검정 테두리(`lw=1.8`)를 추가하고, 좌/우 y축 라벨에 `(bars)` / `(line, ◆)` 또는 `(dashed, ●)` 표기를 병기할 것.

---

#### Figure 3 — 5-시나리오 교차 일반화 비교 (`흑백 판정: FAIL — 치명적`)

````carousel
![Figure 3 (Original Color)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig3_cross_scenario_performance.png)
<!-- slide -->
![Figure 3 (Simulated Grayscale BT.601)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig3_cross_scenario_performance_gray.png)
````

- **흑백 출력 문제점**:
  1. **상단 범례 및 전 패널(a–d) 치명적 붕괴**: 5개 비교 기법의 막대에 **해칭 패턴이 단 하나도 없어**, 흑백 범례에서 5개 박스가 유사한 중간~짙은 회색으로 뭉개집니다. 특히 **`GCL-PPO (37.0%)`와 `GCL-D3QN (34.2%)`은 흑백에서 완전히 구별 불가**합니다.
  2. **Panel (d) 특수 혼란**: `Greedy-Slot` (`< 0.07 ms`) 막대가 축 바닥에 납작하게 눌려 사실상 4개 막대만 보이므로, 흑백 독자가 범례 순서(좌→우 5개)로 막대를 대조하기조차 어렵습니다. 또한 `"2.32× faster"` 화살표 끝이 `Large Scale`의 `CNC-Only` 오차막대 상단과 맞닿아 있으며, `CNC-Only` 숫자와 `GCL-D3QN` 숫자의 색상 구분(남색 vs 적색)이 흑백에서 사라집니다.
- **개선 처방**:
  - 5개 기법에 **명도 그라데이션 + 5종 해칭 패턴**을 전 논문(Fig. 2, 3, 5, 6) 공통 표준으로 통일 적용하십시오:
    - `Greedy-Slot`: 밝은 톤 (`#B39DDB`, L≈67%) + `...` (점)
    - `Vanilla D3QN`: 중간-밝은 톤 (`#FFB74D`, L≈75%) + `---` (가로선)
    - `GCL-PPO`: 중간 톤 (`#4DB6AC`, L≈63%) + `xxx` (교차선)
    - `CNC-Only`: 어두운 톤 (`#3949AB`, L≈32%) + `///` (우상향 사선, `edgecolor='white'` 또는 밝은 회색)
    - `GCL-D3QN (Proposed)`: 최진한 톤 (`#B71C1C`, L≈29%) + **솔리드(무해칭) + 굵은 검정 테두리(`lw=1.6`)** (제안 기법이 가장 깔끔하고 단단한 솔리드로 즉시 시선 집중!)

---

#### Figure 4 — 5-시드 학습 수렴 곡선 (`흑백 판정: FAIL — 치명적`)

````carousel
![Figure 4 (Original Color)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig4_training_convergence.png)
<!-- slide -->
![Figure 4 (Simulated Grayscale BT.601)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig4_training_convergence_gray.png)
````

- **흑백 출력 문제점**:
  1. **곡선 판별 불능**: `GCL-D3QN Train`, `Vanilla D3QN Train`, `GCL-PPO Train` 3개 곡선이 **모두 실선(`ls="-"`) + 무마커**입니다. 흑백에서 `GCL-D3QN`(34.2%)과 `GCL-PPO`(37.0%)가 사실상 동일 톤의 실선으로 렌더링되어, **Episodes 1–60 교차 구간(a, b, c, d 전부)**에서 어느 선이 PPO이고 어느 선이 D3QN인지 추적할 수 없습니다.
  2. **신뢰구간(95% CI) 음영 혼합**: `alpha=0.17` 반투명 띠가 흑백에서 무차별적인 연회색 구름으로 합쳐집니다.
  3. **색상 의존 캡션**: [build_manuscript_en_v3.py](file:///home/winrain/projects/mynetsim/paper_scripts/build_manuscript_en_v3.py#L1065) Figure 4 캡션에 `"(dotted crimson)"`이라는 색상 의존 문구가 남아 있어 흑백 출력본 독자와 불일치합니다.
- **개선 처방**:
  - 3개 학습 곡선에 **서로 다른 선 스타일 + 주기적 마커(`markevery=30`)** 부여:
    - `GCL-D3QN Train`: 굵은 실선 (`ls="-", lw=2.2, marker="o", markevery=30, ms=4.2`)
    - `Vanilla D3QN Train`: 일점쇄선 (`ls="-.", lw=1.6, marker="^", markevery=30, ms=4.2`)
    - `GCL-PPO Train`: 긴 파선/이점쇄선 (`ls=(0,(5,2,1,2)), lw=1.6, marker="s", markevery=30, ms=3.8`)
  - `CNC-Only Eval Mean`은 `ls="--"` 유지, `GCL-D3QN Final Eval`은 `ls=":"` 유지하고, 캡션을 `"(horizontal dotted line)"`으로 중립화할 것.

---

#### Figure 5 — 5-시드 Ablation 및 민감도 분석 (`흑백 판정: Panel (a,c) FAIL / Panel (b) GOOD`)

````carousel
![Figure 5 (Original Color)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig5_ablation_and_sensitivity.png)
<!-- slide -->
![Figure 5 (Simulated Grayscale BT.601)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig5_ablation_and_sensitivity_gray.png)
````

- **Panel (a) 문제점**:
  - `DQN` vs `DDQN` (40.6% vs 40.9%), `GCL-PPO` vs `Full D3QN` (37.0% vs 34.2%), `w/o Mask` vs `w/o Coop` (58.5% vs 57.2%)가 흑백에서 동일 회색으로 겹치며, `CNC-Only`가 가장 짙은 검정으로 돌출됨.
  - `CNC-Only`만 흰색 내부 텍스트(`20.6%`)이고 나머지는 막대 위 검정 텍스트이며, 보상 수치(`-10.47`, `-12.51`, `-8.47`, `-11.59`)가 막대 본체 및 오차막대 위에 겹쳐 어수선함. 인쇄 유효 폰트가 **3.2 pt**로 극도로 작음.
- **Panel (b) 평가 (우수, 소폭 보완)**:
  - **실선+원(`●`)** vs **파선+삼각(`▲`)** 분리로 흑백에서도 두 곡선이 명확히 구분됨! 단, 좌/우 y축 라벨이 컬러 의존이므로 `Type 2 Miss Rate (%, solid ●)` / `Inference Time (ms, dashed ▲)` 형태로 표기하고, `"2.47 ms"`와 `"12.0%"` 라벨 위치를 곡선·화살표에서 소폭 이격할 것.
- **Panel (c) 치명적 문제점**:
  - 안전 구간(`#E8F5E9`, 94.0%)과 안전 위반 구간(`#FFEBEE`, 94.6%) 배경의 **휘도 차가 0.6%p**여서 흑백에서 영역 경계가 완전히 사라집니다. 심지어 위반 경계(`θ_ctrl = 1.00`)에 수직 구분선조차 없습니다.
- **개선 처방**: Panel (c)에서 안전 구간은 순수 흰색(`#FFFFFF`), 위반 구간(`θ_ctrl ≥ 1.00`)은 명료한 연회색 음영(`#E0E0E0`) + 옅은 사선 해칭(`hatch="///"`) + 수직 파선(`axvline(1.00, ls="--", color="#333333")`)을 추가할 것.

---

#### Figure 6 — 소규모 MINLP 오라클 비교 (`흑백 판정: Panel (a) GOOD / Panel (b) Marginal`)

````carousel
![Figure 6 (Original Color)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig6_s4_minlp_oracle.png)
<!-- slide -->
![Figure 6 (Simulated Grayscale BT.601)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig6_s4_minlp_oracle_gray.png)
````

- **장점**: Panel (a)의 검은 파선+마름모(MEC Queue)와 해칭된 `Rolling MINLP*` 막대, Panel (b)의 인라인 텍스트 라벨 및 도형 차별화(`★`, `◆`, `●`) 덕분에 7개 그림 중 흑백 가독성이 비교적 양호함.
- **흑백 출력 문제점**:
  1. **Panel (a) 범례 불일치**: `Type 2 Miss Rate (%, left)` 범례 스와치가 해칭(`///`)으로 표시되지만 실제로는 `Rolling MINLP*` 막대 1개만 해칭되어 있음.
  2. **Panel (b) 영역 음영 소멸**: `Real-Time Feasible (≤ 10 ms)` (`#E8F5E9`, 94.0%)와 `Non-Real-Time (> 10 ms)` (`#FFEBEE`, 94.6%) 배경이 흑백에서 완전히 동일한 연회색으로 합쳐짐. 또한 `"243× Faster"` 박스가 상단 파선 화살표와 떨어져 있어 흑백에서 오렌지색 시각 연결성이 약화됨.
- **개선 처방**: Panel (b)의 비실시간 구간(`> 10 ms`)에만 `#E6E6E6` 회색 음영(또는 성긴 해칭)을 적용하고 좌측 실시간 구간은 흰색으로 두며, `"243× Faster"` 콜아웃을 파선 화살표 바로 아래로 이동시킬 것.

---

#### Figure 7 — 5-시드 CRN 배포 강건성 평가 (`흑백 판정: Marginal-to-Good`)

````carousel
![Figure 7 (Original Color)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig7_s6_robustness.png)
<!-- slide -->
![Figure 7 (Simulated Grayscale BT.601)](/home/winrain/.gemini/antigravity/brain/2b5144b2-f5cc-48b1-bc9f-97cdef393022/gray_audit/fig7_s6_robustness_gray.png)
````

- **장점**: 4종 고유 마커(`●`, `■`, `▲`, `★`)와 6.80 in 전폭 배치 덕분에 흑백에서도 추세 판독이 비교적 가능함.
- **흑백 출력 문제점**:
  1. 3개 곡선 모두 **동일 실선(`ls="-"`)**이고 회색 명도가 매우 비슷(23.5% / 34.2% / 37.0%)하여, **Panel (c)의 `K = 20–50 ms` 교차 구간**에서 `CNC-Only (■)`와 `GCL-PPO (▲)` 선이 엉켜 보임.
  2. **Panel (a) `x = 20%`**: 녹색 `★` 마커(`12.82%`)가 `GCL-D3QN` 상단 오차캡과 `GCL-PPO` 하단 오차캡 사이에 겹쳐 흑백에서 잘 돋보이지 않음.
  3. **Panel (b)**: 수평 점선(`CNC-Only 0 μs` 기준선)이 범례에 누락되어 있음.
- **개선 처방**: `GCL-D3QN`은 실선(`-`), `CNC-Only`는 파선(`--`), `GCL-PPO`는 일점쇄선(`-.`)으로 선 스타일을 분리하고, `★` 마커를 **흰색 채움 + 굵은 검정 테두리(`mfc="white", mec="black", mew=1.3, s=110`)**로 바꾸면 오차막대 위에서도 흑백 시인성이 극적으로 개선됩니다.

---

### 3.4. 표(Tables 1–10) 흑백 출력 가독성 평가 (영문 v3 & 국문 v3)

- **영문판 ([TSN_GCL_D3QN_Sensors_Draft_en_v3.docx](file:///home/winrain/projects/mynetsim/TSN_GCL_D3QN_Sensors_Draft_en_v3.docx))**:
  1. **제안 기법 강조 음영 소멸**: `highlight_rows`의 배경 `#FDF2F2` (휘도 **96.2%**)가 일반 흰색 행(100%) 및 줄무늬 `#FAFAFA` (98.0%)와 흑백 레이저 출력에서 사실상 구분되지 않습니다. 또한 헤더 `#F2F4F8` (95.6%)도 너무 옅습니다.
  2. **Crimson 강조 텍스트 역전**: 강조 행 1열에 적용된 `CRIMSON` (`#B71C1C`, 휘도 **29.2%**)은 흑백 출력 시 일반 검정 글씨(0%)보다 **더 흐린 짙은 회색**으로 인쇄됩니다.
  3. **표 폰트 크기 과소**: Tables 1–10이 `6.9–7.2 pt`로 설정되어 있으며, 특히 12열 포트레이트 표(Tables 5–6)와 15행 통계 표(Table 7, `6.9 pt`)는 흑백 인쇄 시 매우 빽빽합니다.
  - **개선 처방**:
    - 헤더 음영을 **`#E5E7EB`** (휘도 ~90%, 선명한 연회색) + 하단 중간 굵기 선(`sz="8"`)으로 강화하고, 제안 기법 강조 행은 **`#ECECEC`–`#E6E6E6` 중립 연회색 음영 + 순수 검정 `#000000` Bold 텍스트 + 상·하단 얇은 검정 테두리**로 강조하십시오(줄무늬 `#FAFAFA`는 제거하여 대비를 명확화).
    - Tables 5–6에서 덜 핵심적인 보조 열(예: `T1M%`는 전 활성 정책 0.00%이므로 각주 처리 가능, `Inf.`는 별도 속도 요약으로 분리하거나 열 간격 최적화)을 조정하여 표 폰트를 **최소 7.8–8.0 pt** 이상으로 확보할 것을 권장합니다.
- **국문판 ([TSN_GCL_D3QN_Sensors_Draft_kr_v3.docx](file:///home/winrain/projects/mynetsim/TSN_GCL_D3QN_Sensors_Draft_kr_v3.docx)) 참고**:
  - 헤더 음영 `#1B365D` (휘도 19.8% 진한 회색) + 흰색 Bold 텍스트는 흑백 대비 자체는 매우 선명하나, 레이저 프린터 출력 시 토너 소모가 많고 저품질 복사 시 흰 글씨가 뭉개질 수 있으므로, 인쇄용 배포본은 영문판과 동일한 **연회색 배경(`#E5E7EB`) + 검정 Bold 텍스트**가 가장 안전합니다.

---

## 4. Minor Comments (세부 수정 체크리스트)

1. **Abbreviations 표 정비 ([build_manuscript_en_v3.py](file:///home/winrain/projects/mynetsim/paper_scripts/build_manuscript_en_v3.py#L1386-L1404))**:
   - 본문에 한 번도 사용되지 않은 **`MAC`**을 삭제하십시오.
   - 마지막 행에 묶인 복합 항목(`ILP / IPDV`, `TSN / WSN`)을 개별 행으로 분리하고 알파벳순으로 정렬하십시오.
   - 본문에 등장하는 미등록 약어 중 핵심 기술 약어(`AI`, `CI`, `CMOS`, `CPU`, `DAG`, `GA`, `GAE`, `GNN`, `KL`, `O-RAN`, `PLC`, `ReLU`, `RT`, `SDN`, `SLA`, `SoC`, `URLLC`)를 추가하거나 본문 최초 등장 시 풀네임을 확인하십시오.
2. **Table 5 vs. Table 6 소수점 및 분산 표기 통일**:
   - `T1M%`가 Table 5에서는 소수 둘째 자리(`0.00`, `44.61`), Table 6에서는 소수 첫째 자리(`0.0`, `43.5`)로 표기되어 있습니다. 둘째 자리로 통일하십시오.
   - Table 6에 `± Std`가 생략된 점을 캡션에 명시하고, 분산은 Figure 3에 제시됨을 연결하십시오.
3. **소표본($n=5$) 통계 검정의 한계 한 문장 명시 (Sec. 5.1)**:
   - $n=5$에서 양측 Wilcoxon 부호순위 검정의 최소 가능 $p$-value는 $2/2^5 = 0.0625$이므로, 시드 단위 1차 검정으로 paired $t$-test ($df=4$)와 95% CI, 5/5 시드 전승 비율을 병행 제시하고 에피소드 단위 Holm-보정 검정을 보조로 제시한 설계 근거를 한 문장으로 보강하면 통계 심사위원의 신뢰를 높일 수 있습니다.
4. **Type 1 분석적 마진 조건의 미세 보완 (Sec. 5.6)**:
   - $\theta_{\text{ctrl}} \le 1 - \delta_{\max}$는 초기 잔여 백로그 $Q_m = 0$일 때 정확히 성립하며(실제 Type 1은 드랍 0%이므로 귀납적으로 $Q_m = 0$ 유지), 만약 $0 < Q_m \le 1.0\text{ KB}$인 과도 상태가 존재한다면 로컬 스톨 $0.02\text{ ms}$ ($1\%$ of $w_1$)를 고려해 엄밀히는 $\theta_{\text{ctrl}} \le (1 - 0.01)(1 - \delta_{\max})$가 됨을 각주/괄호로 한 줄 보충하면 수학적 엄밀성이 완벽해집니다.
5. **Figure 4 캡션 색상 표현 제거**: `"(dotted crimson)"` → `"(horizontal dotted line)"`.
6. **최종 투고 전 필수 플레이스홀더 완성**:
   - 저자명(`Firstname1 Lastname1`, `Firstname2 Lastname2`), 소속(`[Department Name], [University Name], [City Postal Code]`), 이메일(`author1@email.ac.kr`, `corresponding@email.ac.kr`), `Author Contributions` 이니셜(`F.L.1`, `F.L.2`), `Funding` (`[Update grant details prior to final submission.]`)을 최종 투고 전 반드시 실정보로 교체하십시오.

---

## 5. Priority Action Plan (수정 우선순위 요약)

| 우선순위 | 수정 항목 | 기대 효과 |
| :---: | :--- | :--- |
| **P0 (필수)** | **Figures 2b, 3, 4, 5c, 6b, 7 흑백 대응 재설계** (기법별 5종 해칭·선 스타일·마커 통일, 배경 음영 대비 확보, `full_width=True` + 폰트 확대) | 흑백 출력 가독성 **Fail → Pass** 전환 및 인쇄 폰트 3 pt → 6.5+ pt 확보 |
| **P0 (필수)** | **본문 수치 오기 정정 및 Table 8 `w/o Shielded Mask` 복원** (Sec. 1 `70.0–90.3%`, Sec. 5.4 `p_seed = 0.287 / 0.794`, 10-dim vs 19-dim 논리 정비) | 데이터 무결성 및 심사위원의 선택적 보고 의혹 완전 차단 |
| **P1 (중요)** | **MDPI 조판 정합화** (54개 ACS 참고문헌 이탤릭/볼드 적용, 표 강조 음영 `#E6E6E6` + 순수 검정 텍스트, 표 폰트 ≥7.8 pt, Abbreviations 정비) | MDPI 편집부 사전 기술 심사(pre-check) 및 인쇄 품질 기준 즉시 통과 |
| **P1 (중요)** | **Eq. (10) ↔ 보고 보상 $R_{\text{ep}}$ 연결식, Eq. (13) `u_m=0` 조건, `Decoupled (BE)` 상세 설정, 전 시나리오 클린 추론 시간(Mean + P99/Max) 보강** | 방법론·실험 재현성 및 실시간성(≤10 ms) 주장의 학술적 완결성 달성 |
