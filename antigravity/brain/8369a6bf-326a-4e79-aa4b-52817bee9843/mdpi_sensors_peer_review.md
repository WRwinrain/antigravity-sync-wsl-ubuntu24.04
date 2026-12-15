# MDPI *Sensors* Peer Review Report (Simulated Expert Review)

- **Target Journal / Section**: *Sensors* (MDPI) — Section: *Sensor Networks*
- **Reviewed Manuscript**: [TSN_GCL_D3QN_Sensors_Draft_v2.docx](file:///home/winrain/projects/mynetsim/TSN_GCL_D3QN_Sensors_Draft_v2.docx)
- **Cross-Audited Assets**: Figures 1–7 ([paper_figures/out/](file:///home/winrain/projects/mynetsim/paper_figures/out)), Simulation Code ([config.py](file:///home/winrain/projects/mynetsim/config.py), [tsn_edge_env.py](file:///home/winrain/projects/mynetsim/envs/tsn_edge_env.py), [tsn_switch.py](file:///home/winrain/projects/mynetsim/envs/tsn_switch.py), [cnc_coordinator.py](file:///home/winrain/projects/mynetsim/agents/cnc_coordinator.py), [d3qn_agent.py](file:///home/winrain/projects/mynetsim/agents/d3qn_agent.py), [ppo_agent.py](file:///home/winrain/projects/mynetsim/agents/ppo_agent.py), [milp_oracle.py](file:///home/winrain/projects/mynetsim/experiments/milp_oracle.py), [run_full_evaluation.py](file:///home/winrain/projects/mynetsim/run_full_evaluation.py)), Raw Results ([merged_full_report.json](file:///home/winrain/projects/mynetsim/result_scenarios/20261214_final_5seed_factored/merged_full_report.json))

---

## 1. Overall Recommendation & MDPI *Sensors* Evaluation Form

> [!IMPORTANT]
> **Recommendation: Major Revision (Reconsider after Major Revision)**
>
> 본 원고는 유선 결정론적 IIoT 센서 네트워크(IEEE 802.1Qbv TSN + MEC + DVFS + IEEE 802.3az EEE)에서 계층적 10-행동 분해(5×2 협력 D3QN + 결정론적 CNC 안전 쉴드·슬롯 매퍼)를 결합한 시의적절하고 공학적 완성도가 높은 연구를 다루고 있다. 다중 시드 실험, 다양한 비교군, 소규모 MINLP 대조, 배포 비이상성 강건성 분석 등 평가 체계가 매우 체계적이다.
>
> 그러나 현 상태로 MDPI *Sensors*에 투고·게재되기 위해서는 **(1) 통계 검정의 의사반복(pseudoreplication) 및 표 간 P99 불일치**, **(2) 핵심 수식(식 5–6, 식 13, 큐 전이, 슬롯 비용)의 물리적·수학적 정합성 및 재현성 결여**, **(3) 불리한 실험 결과(센서 에너지 증가, ±20% 오차 시 Type 1 드랍 0.36% 발생, $K \ge 20\text{ ms}$ 보상 역전)의 선택적 누락**, **(4) GCL-PPO 학습 공정성·MINLP Oracle 정의·Ablation 교란 변수**, **(5) 그림 1–7의 시각적 겹침/표기 결함 및 MDPI *Sensors* 투고 양식(영문 전환·참고문헌 순서)** 등 다수의 중대한(Major) 쟁점을 반드시 수정해야 한다.

### MDPI *Sensors* Review Form Scorecard

| Evaluation Criterion | Rating | Reviewer Remarks |
|---|---|---|
| **Originality / Novelty** | Good (4/5) | 계층적 10-행동 분해 + CNC 안전 쉴드·소프트 패킹 슬롯 매퍼 + 병렬 슬랙 DVFS/EEE 결합은 실용적 기여가 명확함. |
| **Significance of Content** | Good (4/5) | 실시간 선행 합성(1.70–2.60 ms)과 Type 2 마감 미스율 절감(21–41%)은 산업용 TSN-MEC 제어에 유의미함. |
| **Scope Fit (*Sensors*)** | Borderline → Good (3/5) | 센서 네이밍은 맞춰져 있으나, 센서 물리 파라미터(특히 Type 1 16–44 KB)와 실제 산업 센서 사양 간 근거 보강 필요. |
| **Scientific Soundness** | Fair (2.5/5) | 식 (5)–(6) 분자/분모 소거 현상, 통계적 의사반복($n=150$), 불완전한 MDP/보상 수식, Ablation 교란 등 보완 필수. |
| **Presentation & Figures** | Fair (2.5/5) | 그림 전반의 텍스트 겹침·밑줄(`λ_Q`, `θ_ctrl`)·축 불일치, 원고 내 내부 코드(`S4`, `S6`) 잔존, 영문 공식 템플릿 미적용. |
| **References & Ethics** | Needs Fix (2/5) | 인용 순서 전면 위반(MDPI 필수 요건), Ref [35] 저자 누락(`et al.`), DQN/DDQN/Dueling 원논문 및 802.1Qcc/Qbu 인용 누락. |

---

## 2. Major Comments (필수 수정 사항)

### [Major 1] 통계 검정의 의사반복(Pseudoreplication) 및 Table 6–7 간 P99 정의 불일치

- **위치**: 5.1절, 5.2절, 5.3절, 표 5–7, [run_full_evaluation.py](file:///home/winrain/projects/mynetsim/run_full_evaluation.py#L350-L404)
- **문제점**:
  1. **군집 데이터 의사반복(Pseudoreplication)**: 5개 독립 시드에서 학습된 각 모델의 30개 평가 에피소드를 단순 합산($5 \times 30 = 150$)하여 자유도 $df = 149$의 Paired $t$-test 및 Wilcoxon 검정을 수행하고, $p < 10^{-76}$, $p = 9.5 \times 10^{-137}$, $p < 10^{-100}$ 같은 극단적 $p$-값을 강조하고 있다. 동일 시드에서 학습된 단일 정책 $\theta^{(s)}$의 30개 에피소드는 정책 학습 분산 측면에서 상호 독립(i.i.d.)이 아니므로, 이를 $n=150$ 독립 표본으로 취급하면 제1종 오류 검정력이 과도하게 부풀려진다.
  2. **Table 6 vs. Table 7 간 Type 2 P99 수치 모순**:
     - `congested_edge`: 표 6에서는 GCL-D3QN `23.48 ms` vs. CNC-Only `23.24 ms`(**+0.24 ms 열세**)인데, 표 7에서는 **`-0.16 ms` 우세**($p_{w,\text{Holm}} = 0.004$)로 표기되어 있다. 게다가 실제 데이터([merged_full_report.json](file:///home/winrain/projects/mynetsim/result_scenarios/20261214_final_5seed_factored/merged_full_report.json))를 확인하면 해당 지표의 모수적 검정은 **$p_{t,\text{Holm}} = 0.118$로 통계적으로 유의하지 않다**.
     - `default`(-0.85 vs. -0.88 ms), `heavy_vision`(-1.21 vs. -1.10 ms), `strict_deadline`(-0.18 vs. -0.22 ms), `large_scale`(-0.60 vs. -0.58 ms) 등 **5개 시나리오 모두** 표 6의 차이값과 표 7의 $\Delta$ 값이 불일치한다(표 6은 시드별 통합 분포 P99 평균, 표 7은 에피소드별 P99 평균).
- **수정 권고**:
  - **시드 단위($n=5$) 쌍체 통계**(시드별 평균, 95% 신뢰구간, 시드 수준 Paired $t$-test 또는 계층적 블록 부트스트랩/IQM)를 1차 통계 근거로 병기하고, $n=150$ 결과는 *"학습된 정책 조건부 에피소드 수준 쌍체 검정(episode-level paired test conditioned on trained seeds)"*으로 명확히 구분하라. 또한 $p$-값은 $p < 0.001$(또는 $p < 10^{-4}$)로 표준 보고할 것을 권장한다.
  - 표 6(시드 통합 분포 P99)과 표 7(에피소드별 P99)의 산출 정의 차이를 캡션에 명시하고, `congested_edge`의 $p_{t,\text{Holm}} = 0.118$도 투명하게 보고하라.

---

### [Major 2] 불리한 실험 결과의 선택적 보고 누락 (센서 에너지 증가, ±20% 오차 시 Type 1 안전 경계 붕괴, $K \ge 20\text{ ms}$ 보상 역전)

> [!WARNING]
> MDPI *Sensors* 심사에서 가장 치명적으로 감점되는 요소는 **본인의 표·데이터에 이미 존재하는 불리한 수치를 본문과 그래프에서 누락하는 선택적 보고(Selective Reporting)**이다.

1. **센서 노드 에너지 소비($E$) 및 EEE 절전율의 CNC-Only 대비 열세 누락**:
   - 표 5–6 및 원시 통계 데이터에 따르면, **5개 시나리오 중 4개**에서 GCL-D3QN은 CNC-Only보다 센서 노드 에너지를 **7.8~13.3% 더 많이 소비**한다(`default`: 0.0818 vs. 0.0722 J, +13.3%, $p_{t,\text{Holm}} = 1.4 \times 10^{-26}$; `heavy_vision`: +9.8%; `strict_deadline`: +12.7%; `congested_edge`: +7.8%). `default`의 EEE 절전율도 84.5%로 CNC-Only(89.0%)보다 낮다.
   - 그럼에도 표 7에서는 에너지 $\Delta$ 열을 통째로 제외했고, 본문 5.2–5.3절은 Vanilla D3QN 대비 -11.7%와 `large_scale` 동등성($p=0.78$)만 언급한다.
   - **해결 방향**: 숨길 필요가 전혀 없다. GCL-D3QN이 MEC 혼잡을 막기 위해 비전 센서 오프로딩을 선제 절제($u_m$ 감소)함에 따라 로컬 연산 에너지가 소폭(+0.007–0.013 J/cycle) 증가하는 대신 비전 마감 미스율을 21–41% 감축하는 **명확한 에너지–실시간성 파레토 트레이드오프**로 6장 토의에 정직하게 서술하고, 표 7에 에너지 열을 추가하라.
2. **±20% 페이로드 예측 오차에서 Type 1 제어 센서 0.36% 드랍 발생 누락 (표 12)**:
   - 표 12의 `페이로드 예측 오차 ±20%` 행에 **`GCL T1M% = 0.36%`**로 제약 (C1)인 Type 1 제어 무손실(0.00%)이 깨졌음이 명시되어 있다. 그러나 Highlights, Abstract, 5.6절 본문, 그림 7(a) 어디에도 이 0.36% 붕괴가 언급되지 않았다.
   - **수학적 원인 및 보완 기회**: Type 1 안전 쉴드가 예측 페이로드 $\hat{T}_m$으로 $\tau_{\text{loc}}(\hat{T}_m) > \theta_{\text{ctrl}} w_m$ ($\theta_{\text{ctrl}} = 0.85$, 15% 마진)을 판정하기 때문에, 페이로드가 $-20\%$ 과소추정($\hat{T}_m = 0.80 T_m$)되면 실제 작업량 기준 유효 임계값이 $0.85 / 0.80 = 1.0625 > 1.0$이 되어 구조적으로 마감 초과가 발생한다. 따라서 **예측 오차 상한 $\delta_{\max}$ 하에서 0.00% 무손실을 보장하기 위한 해석적 설계 조건 $\theta_{\text{ctrl}} \le 1 - \delta_{\max}$ (예: $\delta_{\max}=0.20$일 때 $\theta_{\text{ctrl}} \le 0.80$)**을 도출·제시하면, 숨겨진 결함이 오히려 탁월한 공학적 설계 지침으로 승화된다.
3. **준정적 GCL 재구성 주기($K \ge 20\text{ ms}$)에서의 보상 및 TSN 준수율 역전 누락 (표 12 & 그림 7(c))**:
   - 표 12에서 $K = 20, 50, 100\text{ ms}$일 때 **CNC-Only가 GCL-D3QN보다 누적 보상과 TSN 준수율 모두 더 높다**($K=50$: `-15.41` vs. `-16.82`, TSN `82.0%` vs. `80.7%`; $K=100$: `-16.35` vs. `-17.94`, TSN `79.2%` vs. `78.1%`).
   - 그러나 5.6절 본문은 Type 2 미스율만 언급하고 보상 역전을 누락했으며, 그림 7은 (a) Miss%, (b) Reward, (c) Miss%로 y축을 혼용하여 역전 현상을 가린 인상을 준다.
   - **해결 방향**: Zero-Shot 평가에서 GCL-D3QN의 상태 공간에 고정 슬롯 정보(`forced_slots`)가 미포함되어 동결 슬롯에 적응하지 못한 반면, CNC-Only는 동결 슬롯의 대기·위반 비용을 명시적으로 재계산하기 때문임을 정직하게 분석하고, 준정적 운영 시 슬롯 상태 관측 또는 재학습이 필요함을 논의하라.

---

### [Major 3] 시스템 모델 수식의 물리적 특이점, 미정의 항 및 마르코프 정합성 문제

- **위치**: 3.3–3.5절, 4.1절, 4.3절, [tsn_edge_env.py](file:///home/winrain/projects/mynetsim/envs/tsn_edge_env.py), [tsn_switch.py](file:///home/winrain/projects/mynetsim/envs/tsn_switch.py), [cnc_coordinator.py](file:///home/winrain/projects/mynetsim/agents/cnc_coordinator.py)
- **문제점**:
  1. **식 (5)–(6)의 연산량 소거(Cancellation) 현상 — 치명적 수학적 특이점**:
     식 (5) $\omega_m = u_m W_m \rho_m$, $f_{\text{edge},m} = F_{\text{edge}} (\omega_m / \sum_k \omega_k)$를 식 (6)에 대입하면 분자·분모의 $u_m W_m$이 **완전히 소거**된다:
     $$\tau_{\text{edge},m} = \mathbb{I}(m \notin T1)\frac{B_{\text{edge}}(t)}{F_{\text{edge}}} + \frac{\sum_{k} u_k W_k \rho_k}{F_{\text{edge}} \cdot \rho_m}$$
     이로 인해 (a) **노드 자신의 오프로딩 비율 $u_m$을 0.25에서 1.00으로 4배 늘려도 자신의 엣지 실행 시간은 $\sum_k \omega_k$의 증가분 외에는 변하지 않으며**, (b) **Type 3 초경량 센서($u_3 W_3 \approx 0.6\text{ Mcycles}$)가 아주 조금만 오프로딩해도 $\rho_3 = 1.0$으로 나뉘어 25–36 ms의 비현실적 지연을 겪는다**(로컬 2 GHz에서는 0.3–3.1 ms!). 사실상 **본 논문이 6장에서 강조한 GCL-PPO의 Type 3 25–36 ms 지역 최적 함정 자체가 이 특수한 가중 비례 공유식(식 5)과 자의적 가중치 $\rho_m \in \{48.0, 2.5, 1.0\}$의 직접적 산물**이다. 이 성질을 명확히 유도·해석하고, $\rho_m$ 선정 근거 및 선점형 프로세서 공유(weighted processor sharing / GPS) 모델과의 물리적 타당성을 설득력 있게 해명해야 한다.
  2. **목적함수(P1) 및 보상함수·상태 전이 수식의 심각한 누락(재현 불가)**:
     - 식 (13)에 등장하는 $\Psi_{\text{tsn},m}$, $\Psi_{\text{eee},m}$, $\Psi_{\text{idle},m}$의 **수식 정의가 본문 어디에도 없다**. (`tsn_edge_env.py` L322–340의 `slot_free_ratio * (1 - 0.35 * u_m)` 및 마감 초과 시 0 처리 조건이 완전히 빠져 있음.)
     - 식 (1)과 (8)의 노드 백로그 $Q_m(t)$ **상태 전이 방정식**(`miss` 시 $0.5 Q_m + 0.2 T_m$, `hit` 시 $0.2 Q_m$)과 계수 `0.10`, `0.04`(Mcycles/KB)의 정의가 본문에 없다.
     - 식 (11)의 $T_{\text{idle},m}$, $T_{\text{cont},m}$ 정의가 누락되어 있으며, 실제 코드([tsn_edge_env.py](file:///home/winrain/projects/mynetsim/envs/tsn_edge_env.py#L256-L282))의 `e_m=1` 비준수/충돌 분기와 식 (11)이 정확히 일치하지 않는다.
     - 식 (10)에는 `e_local_stall`($P_{\text{local}} \cdot \frac{0.04 Q_m}{f_{\text{local}}} \cdot 10^{-3}$) 항이 빠져 있다.
     - Algorithm 1 Line 11의 **`SlotCost(s; slot_cursor, slot_counts)` 수식 및 가중치(`20.0`, `4.0`, `3.0`, `1.8`)**가 본문에 전혀 공개되지 않았다([cnc_coordinator.py](file:///home/winrain/projects/mynetsim/agents/cnc_coordinator.py#L154-L159)).
     - 9차원 상태 벡터의 $\tau_{\text{rem},m}$ 정의가 본문에 없다.
  3. **“완전 마르코프 MDP(Fully Markovian)” 주장의 엄밀성 결여**:
     - [tsn_switch.py](file:///home/winrain/projects/mynetsim/envs/tsn_switch.py#L166)에서 동일 슬롯 충돌 시 `pcp_queue`(Type 2: PCP 3–5, Type 3: PCP 0–1)로 정렬하지만, `pcp_queue`는 9차원 상태 벡터에 포함되지 않는다. 또한 Type 2 평균 지연(11.2–14.9 ms)이 하이퍼사이클(10 ms)을 초과함에도 **로컬 CPU의 사이클 간 이월 큐**는 모델링되지 않았고, MEC 이월 큐(식 4)에서는 Type 1 연산량이 서비스 용량에서 차감되지 않는다. *"완전 마르코프(fully Markovian)"*라는 단정적 표현을 완화하고 모델링 가정을 명시하라.
  4. **IEEE 802.1Qbv 슬롯 오버플로우(`1.5 · O_m`) 및 부분 오프로딩의 물리적 현실성 설명 부족**:
     - 실제 802.1Qbv TAS에서는 Guard Band에 걸린 프레임이 `1.5 · O_m`만큼 선형 지연되는 것이 아니라 다음 하이퍼사이클($+10\text{ ms}$)까지 차단된다(또는 802.1Qbu 프레임 선점·MTU 1500 B 분할 전송). `1.5 · O_m`이 다중 프레임 분할 버스트의 차기 슬롯 스필오버를 근사하는 해석적 대리 모델임을 명시하고 한계로 논의해야 한다.
     - 결과 반환(다운링크) 지연 생략 이유(소용량 판정/제어 패킷) 및 AI 비전 작업의 25%/50%/75% **병렬 부분 분할(tiled ROI / split inference)** 가정을 3.3절에 명시하라.

---

### [Major 4] 비교 공정성 및 실험 설계 결함 (GCL-PPO, Exact MINLP Oracle, CNC-Only, Ablation)

1. **GCL-PPO(SOTA PG)의 과소 학습 가능성 및 튜닝 공정성**:
   - 동일 250 에피소드(10,000 스텝) 조건에서 GCL-D3QN은 **5,000회 경사 갱신**(배치 64)을 수행하는 반면, On-Policy GCL-PPO는 4 에피소드마다 1회씩 **총 63회 업데이트**만 수행한다([runner.py](file:///home/winrain/projects/mynetsim/utils/runner.py#L169-L170), [ppo_agent.py](file:///home/winrain/projects/mynetsim/agents/ppo_agent.py#L197-L231)). 또한 `entropy_coef = 0.02` 고정, LR 어닐링 미적용, 보상/리턴 정규화 미적용 상태이며, `congested_edge`에서는 5개 시드 중 3개가 91–99% 미스율로 사실상 발산했다.
   - **심사자 예상 질문**: *"강화학습 학습은 오프라인으로 수행되므로, On-Policy PPO에 더 긴 학습 예산(예: 1,000–2,000 에피소드)과 엔트로피 감쇠/보상 정규화를 부여했을 때도 여전히 Type 3 IPDV 지역 최적에 고착되는가?"* 이를 추가 실험으로 검증하지 않으면 *"On-Policy PPO의 구조적 한계 규명"* 주장이 과장(overclaim)으로 지적받을 수 있다.
   - 또한 표 4에 GCL-PPO 핵심 하이퍼파라미터(`clip_eps`, `gae_lambda`, `ppo_epochs`, `entropy_coef`, `target_kl`, `update_every_episodes`, `minibatch`)가 누락되어 있다.
2. **Exact MINLP Oracle의 정의 정확성 및 핵심 서사(Narrative)와의 충돌 (5.5절, 표 11)**:
   - **정확 전역 최적해 명칭의 부정확성**: [milp_oracle.py](file:///home/winrain/projects/mynetsim/experiments/milp_oracle.py#L101-L119)를 보면 (i) Type 1은 쉴드 규칙으로 고정, (ii) Type 3는 $u=0, e=1$ 고정, (iii) Type 2는 $u=0$(로컬)을 제외하고 $\{0.25, 0.5, 0.75, 1.0\}$만 탐색하며, (iv) 무충돌 Hungarian 매칭으로 슬롯 공유를 금지한다. 즉 (P1)의 무조건 전역 최적해가 아니라 **제약된 단일 사이클 정확 분해해(Restricted Single-Cycle Exact Solver)**이며, 40-스텝 평가 역시 다중 사이클 동적계획법이 아닌 **근시안적 Rolling 1-Step Oracle**이다.
   - **논문 핵심 가설과의 충돌**: 1장·6장은 *"CNC-Only가 근시안적(1-step)이어서 실패하고, GCL-D3QN은 장기 계획($\gamma=0.98$)으로 승리한다"*고 주장한다. 그런데 **똑같이 1-스텝 근시안적인 Rolling 1-Step Exact MINLP**가 40-스텝 폐루프에서 GCL-D3QN을 압도한다(**보상 `+1.95` vs. `-2.15`, T2 Miss `5.3%` vs. `9.9%`, EdgeQ `0.14` vs. `0.16 ms`**)!
   - 이는 CNC-Only 열세의 상당 부분이 단순 근시안성뿐 아니라 **단일 순차 패스(고정 초기값 `default_u=0.65`, [cnc_coordinator.py](file:///home/winrain/projects/mynetsim/agents/cnc_coordinator.py#L67))에 따른 비협력적 근사 오차** 때문임을 시사한다. 동시에 GCL-D3QN 역시 분산형 독립 argmax 구조로 인해 공동 최적화 대비 여전히 **상당한 최적성 격차(40-step 보상 4.10, T2 Miss 4.6%p, 1-step 비용 격차 13.53%)**가 존재함을 투명하게 인정·분석해야 한다.
   - **속도 비교(`243×`)의 공정성**: 순수 Python 이중 루프로 구현된 Oracle([milp_oracle.py](file:///home/winrain/projects/mynetsim/experiments/milp_oracle.py#L163-L252))과 벡터화 NumPy/PyTorch 커널의 wall-clock 시간을 직접 비교해 `243×`를 강조하면 심사자가 *"C++/Gurobi로 구현하면 수십 배 빨라질 수 있다"*고 반박할 것이다. 따라서 **점근적 계산 복잡도 차이($O(4^{N_2} N_2^3)$ 지수 폭발 vs. $O(M \log M + M d_h^2)$ 선형 확장성)**를 주 논거로 내세우고, `243×`는 동일 Python 환경 기준 실측치임을 명시하라.
3. **Ablation Study(표 8)의 교란 변수(Confounding) 및 단일 시드 한계**:
   - [d3qn_agent.py](file:///home/winrain/projects/mynetsim/agents/d3qn_agent.py#L110)에서 협력 보상 혼합($\alpha_{\text{coop}} = 0.40$)은 `use_gcl_coord=True`일 때만 켜진다. 따라서 현재 표 8은 **협력 보상($\alpha_{\text{coop}} = 0.40$ vs. $0.0$)**, **Shielded Bellman 마스킹**, **전역 문맥 결합(19-dim vs. 9-dim)**, **소프트 패킹 vs. 하드 차단** 각각의 독립 기여도를 전혀 분리(ablate)하지 못했다.
   - 또한 표 8–12(Ablation, $\lambda_Q$, $\theta_{\text{ctrl}}$, MINLP, S6 강건성)가 모두 **단일 시드(`seed=42`)**에서만 수행되었다(특히 `seed=42`의 GCL-D3QN은 T2 Miss 13.85%로 5-시드 평균 12.10%와 차이가 크고, 표 8에서 Vanilla D3QN(25.85%)이 DDQN(25.09%)보다 T2 Miss가 나빠 "단조적 기여" 서술과 어긋난다). 최소한 핵심 Ablation(협력 보상·전역 문맥·쉴드 마스킹)과 강건성 평가는 5-시드 평균 ± 표준편차로 확장할 것을 강력히 권고한다.
4. **표 9(`λ_Q` 스윕) 추론 시간 측정 버그 및 비단조 보상 누락**:
   - 표 9에서 `λ_Q = 0.00 (CNC-Only)`의 추론 시간이 **4.05 ms**로 표 5의 CNC-Only(**3.04 ms**)보다 33%나 느리게 측정되었다. 원인은 [run_full_evaluation.py](file:///home/winrain/projects/mynetsim/run_full_evaluation.py#L412-L416)가 `GCLD3QNPolicy`를 통해 `lambda_q = 0.0`을 호출하면서 **사용하지도 않을 신경망 순전파를 매 스텝 불필요하게 실행**([d3qn_agent.py](file:///home/winrain/projects/mynetsim/agents/d3qn_agent.py#L138-L158))했기 때문이다. 반드시 수정하라.
   - 또한 표 9에서 누적 보상은 $\lambda_Q = 0.20$(`-4.16`)에서 최고이며 $\lambda_Q = 1.00$(`-4.25`)에서 소폭 하락하고, IPDV는 `1.82 → 2.14 ms`로 단조 악화됨에도 본문 5.4절은 *"모두 개선되며"*라고 부정확하게 기술하였다.

---

### [Major 5] MDPI *Sensors* 저널 적합성: 산업용 센서 물리 파라미터 근거 보강

- **위치**: 1장, 3.1–3.2절, 표 2
- **문제점**:
  1. **Type 1 폐루프 모션·로봇 제어 센서의 페이로드(16–44 KB)**: IEC/IEEE 60802[36] 및 3GPP TS 22.104[37]에서 표준 모션 제어 엔코더·토크 센서 패킷은 통상 **수십~수백 바이트(≤ 1.5 KB, 단일 이더넷 프레임)**이다. 16–44 KB는 표준 제어 패킷 대비 10~100배 이상 크며, 2.0 GHz 로컬 연산 지연이 2.0 ms 마감에 걸리도록 인위적으로 설정한 인상을 줄 수 있다. 이를 **다축 서보·힘-토크 어레이 또는 게이트웨이 집선 제어 블록 / 고속 비전-서보 피드백 프레임** 등 구체적 산업 센싱 응용으로 타당화해야 한다.
  2. **Type 2 비전 센서(180–600 KB, 0.18 Mcycles/KB) 및 PoE·EEE 파라미터 근거**: 해당 페이로드와 연산량(32–108 Mcycles)이 어떤 실제 산업용 카메라 해상도/압축(예: GigE Vision ROI JPEG)과 경량 결함 탐지 모델(예: 양자화 MobileNet/YOLO-Nano)에 대응하는지, 그리고 5GBASE-T(IEEE 802.3bz) 및 IEEE 802.3az LPI 웨이크업 시간($T_w \approx 16.5\text{–}20\,\mu\text{s} \approx 0.02\text{ ms}$)의 표준 출처를 명시하면 *Sensors* 저널 적합성이 크게 향상된다.

---

### [Major 6] MDPI *Sensors* 투고 필수 양식, 영문 전환 및 참고문헌 규정 위반

1. **영문 원고 및 공식 템플릿 미적용**: MDPI *Sensors*는 영문 국제 학술지이므로 본문·표·알고리즘·캡션 전체를 학술 영어로 번역하고, 제공된 공식 템플릿([sensors-template.docx](file:///home/winrain/projects/mynetsim/sensors-template.docx), Palatino Linotype, 줄 번호, 정식 OMML 수식, 저자·소속·ORCID·이메일·Funding 기입)으로 재조판해야 한다.
2. **참고문헌 인용 순서 전면 위반 (Desk-Check 거절 사유)**:
   - MDPI는 본문 첫 등장 순서대로 `[1]`, `[2]`, `[3]`, ... 순차 번호 부여를 엄격히 요구한다. 현재 원고는 1장 첫 문장부터 `[1–3, 33, 35]`, 이어서 `[23, 24, 32]`, `[4, 5, 13]` 순으로 번호가 뒤섞여 있다. **41개 전체를 첫 등장 순서로 재정렬해야 한다.**
3. **참고문헌 서지 오류 및 필수 인용 누락**:
   - **Ref [35]** (`Liu, J.; et al.`): 실제 논문([Edge-Cloud_Collaborative_Computing_...pdf](file:///home/winrain/projects/mynetsim/참고%20문헌/Edge-Cloud_Collaborative_Computing_on_Distributed_Intelligence_and_Model_Optimization_A_Survey.pdf))의 저자는 11명이다. MDPI ACS 양식은 **최소 첫 10명의 저자를 모두 표기**한 뒤 `et al.`을 붙여야 한다(`Liu, J.; Du, Y.; Yang, K.; Wu, J.; Wang, Y.; Hu, X.; Wang, Z.; Liu, Y.; Sun, P.; Boukerche, A.; et al.`).
   - **핵심 기초 문헌 누락**: 본 논문의 기반 알고리즘인 **DQN** (Mnih et al., *Nature* 2015), **Double DQN** (van Hasselt et al., *AAAI* 2016), **Dueling DQN** (Wang et al., *ICML* 2016)과 본문에 직접 언급된 **IEEE 802.1Qcc** (5.6절), **IEEE 802.1Qbu** (6장)의 참고문헌이 누락되었다.
   - **동일 연구그룹 집중 인용 검토**: Ref [27–30] 4편이 모두 동일 교신저자(`Kim, S.`) 그룹 논문이며(전체 대비 9.8%), 그중 [28](O-RAN 슬라이싱)과 [30](연합학습 클라이언트 선택)은 유선 TSN과 주제 거리가 다소 있다. MDPI 편집부는 자기인용/특정 그룹 집중 인용을 자동 검사하므로, 유선 TSN-MEC·DRL 관련 최신 독립 연구를 보강하고 [27–30]의 인용 맥락을 정확히 한정하라.
   - **Data Availability Statement**: 재현성을 강조하는 논문인 만큼 `"upon reasonable request"` 대신 GitHub/Zenodo 공개 저장소(DOI 부여) 제공을 강력히 권장한다.

---

## 3. Minor Comments (세부 기술·표현·시각화 수정 사항)

### 3.1. 그림(Figures 1–7) 전수 시각 검토 결과

| Figure | 발견된 구체적 결함 | 수정 권고 |
|---|---|---|
| **Fig. 1** ([png](file:///home/winrain/projects/mynetsim/paper_figures/out/fig1_system_architecture_gcl.png)) | ① `(u_m*, e_m*) / 10 actions` 텍스트가 좌우 박스 테두리와 겹침.<br>② `"Lower Layer: CNC Safety Shield & Slot Mapper"` 제목이 파란 박스 우측 경계에 닿음.<br>③ `B_edge(t)` 녹색 점선 화살표와 `GCL Table` 파란 실선 화살표가 X자로 교차.<br>④ `u_m*`, `T_cycle`, `Δ_infer`, `θ_ctrl`, `α_coop` 등 모든 기호가 원시 밑줄(`_`) 텍스트로 렌더링됨. | 박스 간 여백 확대, 화살표 경로 우회(직교/곡선 분리), Matplotlib Mathtext(`$u_m^*$`, `$T_{\mathrm{cycle}}$` 등)로 모든 수식 기호 정식 아래첨자화. |
| **Fig. 2** ([png](file:///home/winrain/projects/mynetsim/paper_figures/out/fig2_default_multimetric.png)) | ① **(b)** `3.12` 숫자가 인접한 짙은 파랑 빗금 막대(Type 2 P99)와 겹침.<br>② **(c)** 녹색 TSN 준수율 선이 CNC-Only 막대 위 `0.38` 글자를 정면으로 관통함.<br>③ **(d)** 녹색 점선이 Greedy-Slot 막대 위 `0.133` 글자를 관통함.<br>④ **(c),(d)** 좌/우 y축(막대 vs. 선) 구분 범례 누락; (b),(c)에서 Local-Only·Decoupled 제외 사유 캡션 미기재. | 텍스트 위치 오프셋/흰색 배경 박스(`bbox`) 적용, (c)·(d) 통합 범례 추가, (b)·(c) 제외 사유(축 가독성 확보; 수치는 표 5 참조)를 캡션에 명시. |
| **Fig. 3** ([png](file:///home/winrain/projects/mynetsim/paper_figures/out/fig3_cross_scenario_performance.png)) | ① **(b)** `Strict DDL`의 빨간 `-21%` 라벨이 CNC-Only 오차 막대와 겹침.<br>② **(b)** `Congested`의 GCL-PPO 상단 오차 막대가 100% 천장에 도달/절단됨(0–100% 유계 비율에 대칭 $\pm$SD 표시의 한계).<br>③ **(d)** 상단 범례에 `Greedy-Slot`(보라색)이 있으나 실제 플롯엔 4개 기법만 그려짐.<br>④ **(d)** `T_cycle` 원시 밑줄 표기. | `-21%` 라벨 상향 배치, 유계 비율 오차표시(CI 또는 `[0, 100]` 클리핑 주석), (d)에 Greedy-Slot(<0.1 ms) 미표시 사유 명기 또는 별도 범례, `$T_{\mathrm{cycle}}$` 표기 수정. |
| **Fig. 4** ([png](file:///home/winrain/projects/mynetsim/paper_figures/out/fig4_training_convergence.png)) | ① **(a) Default, (d) Large Scale**에서 GCL-D3QN 학습 곡선이 `CNC-Only Eval Mean` 점선에 겨우 맞닿아 있어, 표 5–6의 큰 평가 격차(`-3.94 vs -5.89`, `-8.58 vs -10.67`)와 시각적 모순처럼 보임(학습 중 $\epsilon=0.02$ 탐색 페널티 때문).<br>② 본문은 "140–170 에피소드에서 돌파"라 했으나 (a),(d)에서는 180–200 에피소드 이후에야 겨우 닿음.<br>③ 5개 중 `strict_deadline` 제외 및 이동평균 윈도우(`w=11`) 미기재. | 학습 곡선에 $\epsilon$ 탐색 페널티가 포함됨을 캡션·본문에 명시하거나 주기적 탐욕 평가($\epsilon=0$) 마커를 함께 표시. 돌파 시점 서술 수정 및 `w=11` 명시. |
| **Fig. 5** ([png](file:///home/winrain/projects/mynetsim/paper_figures/out/fig5_ablation_and_sensitivity.png)) | ① **(a)** 표 8에 있는 `GCL-PPO` 누락, 단일 시드로 오차 막대 없음, `-4.2`가 표 8의 `-4.25`와 반올림 불일치(Python banker's rounding).<br>② **(b)** `λ_Q` 원시 밑줄; 보상이 `λ_Q=0.2`에서 최고(-4.16)인 점이 가려짐.<br>③ **(c)** 수직 녹색 점선이 `Selected θ_ctrl = 0.85`의 `θ_ctrl` 글자를 관통, 원시 밑줄 표기. | (a) 소수 둘째 자리(`-4.25`) 통일 및 5-시드 오차막대 권장, (b)·(c) `$\lambda_Q$`, `$\theta_{\mathrm{ctrl}}$` 정식 수식 표기 및 (c) 텍스트 좌/우 이동. |
| **Fig. 6** ([png](file:///home/winrain/projects/mynetsim/paper_figures/out/fig6_s4_minlp_oracle.png)) | ① **(a)** 막대(좌축) vs. 검정 점선 마름모(우축) 범례 누락; `-41.1% T2 Miss` 빨간 화살표가 EdgeQ 마름모(`0.16`)를 가리키며 `0.16` 글자와 교차.<br>② **(b)** `CNC-Only` 및 `GCL-PPO` 텍스트가 빨간 `10 ms` 수직 기준선을 가로질러 겹침. | (a) 범례 추가 및 빨간 화살표를 `9.9%` 빨간 막대로 재지정, (b) 텍스트를 `10 ms` 좌측 영역으로 배치 조정. |
| **Fig. 7** ([png](file:///home/winrain/projects/mynetsim/paper_figures/out/fig7_s6_robustness.png)) | ① **(b)** `σ_sync` 원시 밑줄.<br>② (a) Miss%, (b) Reward, (c) Miss%로 y축 기준이 달라 (c)의 보상 역전과 (a)의 Type 1 0.36% 드랍이 가려짐.<br>③ 표 12는 3개 강도만, 그림 7은 5개 강도를 표시(캡션에 미설명). | `$\sigma_{\mathrm{sync}}$` 표기 수정, (a)에 `T1M=0.36% at ±20%` 주석 및 (c)에 보상 역전 설명 추가, 표 12 캡션에 대표 강도 요약임을 명시. |

### 3.2. 본문·표·알고리즘의 세부 개선 사항

1. **내부 작업 태그(`S4`, `S6`, `v4`) 전면 제거**:
   - 5.5절 제목 `(S4)`, 5.6절 제목 `(S6, CRN Zero-Shot)`, 표 12 제목 `S6`, 그림 6–7 캡션 `S4`, `S6`, 상단 헤더 `[P001] ... (v4: ...)`, `[P012] (MDPI Sensors Guideline: ≤ 200 words)`, `[P147] (MDPI Format, Verified)` 등 내부 초안 흔적을 모두 삭제하라.
2. **Algorithm 1 (Table 3) 정밀화**:
   - Line 13의 `s_m* ← 0`은 Type 1 전용 Protected Slot 0과 혼동되므로 `s_m* ← ∅ (no transmission)`으로 수정하라.
   - Line 6의 `s_m* ← Protected Window`에서 Slot 0/1 분배 규칙([tsn_switch.py](file:///home/winrain/projects/mynetsim/envs/tsn_switch.py#L136-L150)의 도착 슬롯 우선 및 75% 임계 부하 분산)을 명확히 기술하라.
   - Line 9의 $z(\cdot)$ 정규화(z-score) 정의와 Line 11의 `SlotCost` 수식을 본문 4.3절에 명시하라.
   - 전체 계산 복잡도를 $O(M \log M)$만이 아니라 신경망 순전파와 슬롯 매핑을 포함한 **$O(M \log M + M(|S_{\text{shared}}| + d_h^2))$**로 정확히 서술하라.
3. **Related Work(2장) 및 Table 1 보강**:
   - 2장 분량이 MDPI *Sensors* 연구 논문 기준 다소 짧다(약 3개 문단). 특히 가장 가까운 선행 연구인 [25](Roberty et al., 2024, DRL-based 802.1Q TAS)와 [26](Xu et al., 2024, D3QN industrial multi-priority offloading)과의 기술적 차별점을 구체적으로 비교하라.
   - 표 1에서 본 논문의 실험 비교군(`GCL-PPO`, `CNC-Only`)을 제외하고 **선행 문헌별 비교표**로 재구성하여 문헌 공백(research gap)을 선명하게 드러내라.
4. **신경망 구조 및 아키텍처 세부 누락 보완 (4.2절 & 표 4)**:
   - Dueling 헤드 중간 은닉층(`256 → 128 → 1 / 10`, [networks.py](file:///home/winrain/projects/mynetsim/agents/networks.py#L55-L64)), 옵티마이저(`Adam`), 기울기 클리핑(`max_norm = 5.0`), SmoothL1(Huber) 손실, `dev_pos` 정규화 위치 인코딩($m/(M-1)$)의 **노드 순서 의존성 및 제로샷 규모 전이($M$ 변경 시 재학습 필요성)** 한계를 4.2절/6장에 명시하라.
5. **표 자족성(Self-containment) 및 약어 정리**:
   - 표 5, 6, 12의 축약 열 제목(`T1M%`, `T2M%`, `T2Lat`, `T2P99`, `EdgeQ`)을 각 표 각주에 풀어써라.
   - 본문 3.3절과 Abbreviations 표에 정의된 **`PDV (P99 − P50)`**는 정작 어느 표·그림에도 수치가 보고되지 않는다. 표 5에 추가하거나 미사용 지표라면 삭제하라.
   - Abbreviations 표에 누락된 본문 약어(`3GPP`, `AI`, `DDQN`, `DQN`, `gPTP`, `IEC`, `IEEE`, `IETF`, `ILP`, `PCP`, `PG`, `RFC`, `RT`, `SMT`, `SOTA`)를 보완하라.
6. **Highlights·Abstract 정확도 미세 조정**:
   - Highlights 첫 불릿의 `Holm-Bonferroni p < 10^-22`는 모든 지표가 아니라 *CNC-Only 대비 보상 및 Type 2 미스율*에 해당하는 수치이므로 적용 범위를 명확히 한정하라(또한 Major 1의 시드 단위 통계 보완 시 그에 맞춰 갱신).
   - `strict_deadline` 시나리오에서 `Decoupled (BE)`의 Type 2 미스율(8.80%)이 GCL-D3QN(22.88%)보다 낮은 이유(Protected Window 대기 없이 Slot 0–1을 무단 점유해 Type 1 제어 루프를 100% 붕괴시킨 대가)를 본문 5.3절에 1문장으로 명확히 설명하라.
   - `243× faster than MINLP`는 40-스텝 폐루프 기준($439.87 / 1.81\text{ ms}$)임을 명시하라.

---

## 4. Prioritized Revision Roadmap (수정 우선순위 로드맵)

| Priority | 작업 항목 | 코드/재실험 필요 여부 | 기대 효과 |
|---|---|---|---|
| **P0 (최우선)** | ① 시드 단위($n=5$) 통계 추가 및 표 6–7 P99 정의 통일<br>② 표 9(`λ_Q=0`) 추론 시간 버그 수정(불필요한 NN forward 제거)<br>③ 불리한 결과 3건(에너지 +8–13%, ±20% 시 T1M 0.36% 및 $\theta_{\text{ctrl}} \le 1-\delta_{\max}$ 공식, $K \ge 20\text{ ms}$ 보상 역전) 투명 서술 | 소규모 재계산 (수 분) | 심사자 핵심 공격 포인트 원천 차단 및 과학적 신뢰도 대폭 상승 |
| **P1 (중대)** | ④ 식 (5)–(6) 소거 성질 분석, $\Psi_{\text{tsn}}/\Psi_{\text{eee}}/\Psi_{\text{idle}}$·$Q_m$ 전이·`SlotCost`·$\tau_{\text{rem},m}$ 수식 완비<br>⑤ 핵심 모듈 Ablation 추가($\alpha_{\text{coop}}=0$, 전역 문맥 제거, 쉴드 마스킹 제거) 및 GCL-PPO 장기 학습(예: 1,000 ep) 검증<br>⑥ MINLP Oracle 명칭·복잡도 논거 정교화 및 Type 1 16–44 KB 물리적 근거 보강 | 중규모 추가 실험 (1–2시간) | 방법론·실험 공정성에 대한 Major Revision 요구 선제 해소 |
| **P2 (필수 편집)** | ⑦ 그림 1–7 텍스트 겹침·밑줄 기호·범례·축 일관성 전면 수정<br>⑧ 내부 태그(`S4`, `S6`, `v4`) 제거, 참고문헌 첫 등장 순번 재정렬 및 누락 문헌(DQN/DDQN/Dueling/802.1Qcc/Qbu, Ref [35] 10인 저자) 보완<br>⑨ 영문 번역 및 공식 [sensors-template.docx](file:///home/winrain/projects/mynetsim/sensors-template.docx) 적용 | 스크립트 수정 및 조판 | MDPI *Sensors* 데스크 체크 통과 및 Minor/Accept 수준 완성도 확보 |
