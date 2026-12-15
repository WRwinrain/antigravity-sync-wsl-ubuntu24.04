# MDPI *Sensors* — Round-2 Peer Review Report (Re-Evaluation)

> [!IMPORTANT]
> **Target Journal**: *Sensors* (MDPI), Section *Sensor Networks*
> **Manuscripts Audited**:
> - English Submission Draft: [TSN_GCL_D3QN_Sensors_EN_Submission.docx](file:///home/winrain/projects/mynetsim/TSN_GCL_D3QN_Sensors_EN_Submission.docx) (`sensors-template.docx` based, 172 paragraphs, 21 equation tables, 14 content/reference tables, 7 figures, 44 references)
> - Korean Master Draft: [TSN_GCL_D3QN_Sensors_Draft_v2.docx](file:///home/winrain/projects/mynetsim/TSN_GCL_D3QN_Sensors_Draft_v2.docx)
> - Figures: [fig1.png](file:///home/winrain/projects/mynetsim/paper_figures/out/fig1.png) – [fig7.png](file:///home/winrain/projects/mynetsim/paper_figures/out/fig7.png)
>
> **Round-1 Recommendation**: Major Revision ([mdpi_sensors_peer_review.md](file:///home/winrain/.gemini/antigravity/brain/8369a6bf-326a-4e79-aa4b-52817bee9843/mdpi_sensors_peer_review.md))
> **Round-2 Recommendation**: **Minor Revision (Accept after Minor Revision)**

---

## 1. Executive Summary & Round-1 → Round-2 Score Progression

The authors have carried out a thorough, disciplined revision that directly resolves **all six Major scientific and methodological concerns** raised in Round 1. In particular, the transition to independent seed-level paired testing ($n=5, df=4$) as the primary statistical inference layer, the addition of 5-seed unconfounded ablations on both `default` and `congested_edge`, the 4×-budget (1,000-episode) CleanRL-stabilized GCL-PPO verification, the bug-fixed isolated single-process $\lambda_Q$ timing sweep, the 5-seed CRN zero-shot robustness experiments with analytical shield margin verification ($\theta_{\text{ctrl}} \le 1 - \delta_{\max}$), and the complete regeneration of all seven figures have elevated the technical substance to **publication-ready MDPI *Sensors* quality**.

No fundamental scientific flaws remain that would require redesigning the core method or re-running the main multi-scenario benchmark. However, an independent Round-2 audit of the actual `.docx` submission files uncovered **six concrete minor issues** — including one **cross-table baseline mismatch for GCL-PPO in Table 12**, one **over-claimed ablation interpretation in Table 8**, and **Word/MDPI typesetting defects** (556 raw plain-text LaTeX math tokens, 6.0 pt cramped 14-column tables, oversized Highlights bullets, and Data Availability wording) — that should be resolved prior to editorial submission.

| MDPI *Sensors* Evaluation Criterion | Round 1 | Round 2 | Assessment of Revision |
| :--- | :---: | :---: | :--- |
| Scientific Rigor & Statistical Validity | 2.5 / 5 | **4.6 / 5** | Primary seed-level paired $t$-tests ($n=5, df=4$) + pooled P99 + Energy stats fully reconcile Table 6 & Table 7. |
| Baseline Fairness & Ablation Depth | 2.8 / 5 | **4.3 / 5** | 5-seed unconfounded ablation (`default` + `congested_edge`) & 1,000-ep CleanRL GCL-PPO are convincing; minor overclaim on `w/o Global Context` remains. |
| Methodological Transparency & Math Fidelity | 3.5 / 5 | **4.7 / 5** | Equations (1)–(21) strictly match code & cross-references (zero shifted numbers); $\theta_{\text{ctrl}} \le 1-\delta_{\max}$ rule is a strong contribution. |
| Visual Quality (Figures 1–7) | 3.2 / 5 | **4.8 / 5** | All 7 figures have clean mathtext, zero text overlaps, 5-seed error bars, greedy eval overlay, and clear visual hierarchy. |
| MDPI Formatting & Word Typesetting | 3.0 / 5 | **3.2 / 5** | Template styles & 1×2 equation tables are well integrated, **but** 556 raw `_`/`^`/`{}` math strings, 6.0 pt wide tables, and 1,623-char Highlights need cleanup. |
| **Overall Editorial Readiness** | **Major Revision** | **Minor Revision** | Ready for acceptance after targeted manuscript/typesetting polish (no major new experiments required). |

---

## 2. Verification of Round-1 Major Comments (All 6 Resolved)

| Round-1 Major Issue | Resolution Status | Verification Evidence in Round-2 Manuscript |
| :--- | :---: | :--- |
| **M1. Pseudoreplication ($N=150$) & P99 Table 6/7 discrepancy** | **Resolved** | Table 7 now reports independent seed-level paired $t$-tests ($n=5, df=4$) as primary (`p_seed ≤ 0.0109` for Reward, `p_seed ≤ 0.0016` for T2 Miss vs. CNC-Only across all 5 scenarios) alongside conditional episode-level Holm-corrected $p$-values, pooled P99 matching Table 6, and Energy $\Delta$. |
| **M2. Confounded 1-seed ablation & `λ_Q = 0` timing bug** | **Resolved** | Table 8 runs all variants on 5 seeds with isolated toggles (`w/o Shielded Mask`, `w/o Coop Reward`, `w/o Global Context`) across `default` and `congested_edge`; `d3qn_agent.py` skips the redundant neural pass at $\lambda_Q = 0.0$; Table 9 cleanly shows `2.47 ms` (CNC-Only) → `4.56–4.61 ms` (hybrid) → `1.51 ms` (pure GCL-D3QN, 3.0× speedup). |
| **M3. On-policy GCL-PPO fairness (250 ep / 10k steps)** | **Resolved** | Extended 4×-budget (1,000-episode = 40,000-step) CleanRL-stabilized GCL-PPO (`anneal_lr`, `entropy_end=0.005`, `normalize_returns`) evaluated across 5 seeds on `default` (`−10.63 ± 0.67`, Type 3 `24.99 ms`) and `congested_edge` (`−47.92 ± 15.27`, Type 3 `35.02 ms`), confirming 5/5-seed structural IPDV basin lock-in. |
| **M4. Training vs. eval gap (`−6` vs `−3.94`) & 1-seed robustness** | **Resolved** | Figure 4(a) overlays 5-seed greedy ($\varepsilon=0$) evaluation checkpoints (surpassing CNC-Only `−5.89` by Ep. 50 at `−4.12 ± 0.57`); Table 12 & Figure 7 upgrade all robustness sweeps to 5-seed CRN and verify $\theta_{\text{ctrl}} = 0.80 \le 1 - 0.20$ restores `T1M = 0.00%` on 5/5 seeds. |
| **M5. Citations, references & minor math/terminology consistency** | **Resolved** | 44 verified references strictly ordered `[1]–[44]` with 0 uncited/missing entries (including foundational DQN/DDQN/Dueling papers and full 10-author list for Liu et al. 2026); all 21 equations sequentially numbered and accurately cross-referenced in EN text; zero `**`, `(S4)`, or forbidden terminology. |
| **M6. Figure overlaps & visual typography** | **Resolved** | All 7 PNG/PDF figures regenerated and verified overlap-free with consistent palette, proper mathtext subscripts, and 5-seed error bars. |

---

## 3. Round-2 Minor Comments (Actionable Before Submission)

### Minor 1 — Cross-Table Number Mismatch for `GCL-PPO` Baseline Row in Table 12 vs. Tables 5, 6, 8 *(High Priority)*
- **Observation**: In **Table 5, Table 6, and Table 8**, `GCL-PPO (250 ep)` on `default` achieves **`−11.59 ± 1.55`** reward and **`15.19 ± 2.24%`** Type 2 miss rate. However, in **Table 12** (the 0% noise / 0 $\mu$s drift / 10 ms period baseline rows), `GCL-D3QN` (`−3.94 / 12.10%`) and `CNC-Only` (`−5.89 / 20.57%`) match Table 5 identically, whereas **`GCL-PPO` reports `−12.22 / 15.78%`**.
- **Root Cause**: Because PPO model checkpoints were not persisted during the original `merged_full_report` run, the supplementary CRN robustness script retrained 5-seed GCL-PPO fresh inside the shard harness (producing slightly different RNG consumption order vs. the standalone benchmark).
- **Required Fix**: Either (a) add a transparent footnote to Table 12 stating that `GCL-PPO` was freshly retrained inside the CRN robustness harness (`−12.22 / 15.78%` at nominal level vs. `−11.59 / 15.19%` in Table 5, both exhibiting identical Type 3 IPDV lock-in), or (b) evaluate the same saved `GCL-PPO` checkpoints across Tables 5, 8, and 12 so the 0-noise row matches Table 5 to two decimal places. Option (a) is instant and completely transparent; Option (b) is even cleaner if re-running 5-seed PPO takes <3 minutes.

---

### Minor 2 — Nuanced & Candid Interpretation of `w/o Global Context` and `w/o Shielded Mask` in Table 8 *(High Priority)*
- **Observation**: Independent seed-level paired $t$-tests ($n=5, df=4$) on the exact 5-seed ablation shards reveal a subtle pattern that Section 5.4 currently glosses over slightly:
  - **`default`**: `GCL-D3QN (w/o Global Context)` achieves **`−3.58 ± 0.28`** vs. `Full GCL-D3QN` **`−3.94 ± 0.28`** — outperforming `Full` on **5/5 seeds** (paired $p_{\text{seed}} = 0.0095$; T2 Miss `11.96%` vs `12.10%`, $p_{\text{seed}} = 0.644$).
  - **`congested_edge`**: `Full GCL-D3QN` (`−18.93 ± 2.40`, T2M `47.98%`) vs. `w/o Global Context` (`−19.20 ± 2.06`, T2M `47.77%`) is **statistically indistinguishable** ($p_{\text{seed}} = 0.811$ for reward, $p_{\text{seed}} = 0.929$ for T2 Miss).
  - **`congested_edge`**: `w/o Shielded Mask` (`−18.01 ± 1.41`, T2M `45.98%`) also edges out `Full` numerically, though non-significantly ($p_{\text{seed}} = 0.245$ for reward, $p_{\text{seed}} = 0.151$ for T2 Miss).
- **Reviewer Critique**: Section 5.4 currently writes *"Global mean context (19-dim vs. 10-dim) yields modest gains under congested heterogeneity (−18.93 vs. −19.20)"*. A sharp reviewer will immediately notice that `w/o Global Context` beats `Full` significantly on `default` while tying it on `congested_edge`, and ask why the 9-dim mean-state concatenation is retained at all.
- **Required Fix**: Revise 2–3 sentences in Section 5.4 and Section 6 to be completely candid:
  1. Explicitly acknowledge that removing the 9-dim global mean context yields **higher mean reward on `default` (`−3.58` vs. `−3.94`, $p_{\text{seed}} = 0.010$) and statistically indistinguishable performance on `congested_edge` ($p_{\text{seed}} = 0.81$)**, because the two dominant macro-congestion indicators ($D_{\text{edge},q}$ and $b_{\text{burst}}$) are already broadcast inside the 9-dim per-device state — so concatenating the 9-dim mean vector mainly introduces mild input redundancy in moderate regimes and can be pruned to a leaner 10-dim encoder when bandwidth/compute footprint is paramount.
  2. Explicitly note that on `congested_edge`, the difference between `Full` and `w/o Shielded Mask` is statistically non-significant ($p_{\text{seed}} = 0.245$), confirming that Bellman action masking primarily acts as a **variance-stabilization safeguard** on `default` (cutting cross-seed SD by 2.6× and preventing worst-seed degradation to `−5.42`).
  *(Such candor consistently earns praise from MDPI reviewers rather than criticism.)*

---

### Minor 3 — Word Typesetting Defect: 556 Raw Plain-Text LaTeX Tokens (`_`, `^`, `{}`) in Body, Tables, and Equations *(Production Blocker)*
- **Observation**: Automated inspection of [TSN_GCL_D3QN_Sensors_EN_Submission.docx](file:///home/winrain/projects/mynetsim/TSN_GCL_D3QN_Sensors_EN_Submission.docx) revealed:
  - **556 raw underscore tokens** (`B_edge(t)`, `f_edge,m`, `w_jit`, `λ_Q`, `θ_ctrl`, `D_GCL_wait,m`)
  - **19 raw ASCII carets** (`10^-5`, `10^-6`, `70^M`, `m^eff`, `m^coop`, `γ^(t−1)`)
  - **24 raw LaTeX curly braces** (`R^{M×9}`, `s_{t+1,m}`, `{0, 1}^{10}`, `O(4^{N_2} N_2³)`, `Σ_{m ∉ T1}`)
  - *(The Korean draft has the exact same issue: 589 underscores, 20 carets, 29 braces.)*
- **Why It Matters**: In MDPI `.docx` submissions, literal ASCII syntax like `5.0×10^-6` (Table 7) or `R^{M×9}` (Algorithm 1) and `y_{t,m} = ...` (Equations 1–21) looks unfinished to peer reviewers and triggers production rework from MDPI's copyediting office.
- **Required Fix**: Upgrade the DOCX builder's rich-text formatter (`_add_rich_runs`) to automatically parse math subscripts/superscripts (`x_{sub}`, `x_sub`, `x^{sup}`, `10^-6`) into genuine Word subscript/superscript runs (`run.font.subscript = True`, `run.font.superscript = True` — and italicized single-letter math variables per MDPI typography) across **all body paragraphs, tables, captions, and the 21 equation tables** (zero raw `{` `}` or `^` or `_` left in mathematical notation; only literal code identifiers like `heavy_vision`, `congested_edge`, `strict_deadline`, `large_scale` keep underscores).

---

### Minor 4 — Cramped Portrait Tables (Table 5: 14 Cols at `6.0 pt`, Table 6: 12 Cols at `6.0 pt`, Table 7: 8 Cols at `6.0 pt`) *(Readability Polish)*
- **Observation**: Tables 5, 6, and 7 currently use `6.0 pt` font inside a portrait MDPI page (~5.9 in usable text width). With 14 columns in Table 5 and 12 columns in Table 6, multi-character entries such as `−11.59±1.55` or `−8.47%p (5.0×10⁻⁶)` will wrap awkwardly across 2–3 lines per cell and appear visually cramped compared to MDPI *Sensors*'s standard `8–9 pt` table typography (practical minimum `7.5 pt`).
- **Required Fix**:
  - **Table 5 (14 → 12 columns, `7.0–7.5 pt`)**: `T3Lat` is identically `3.12 ms` for 6 of 7 methods (only `GCL-PPO = 25.24 ms`); moving `T3Lat` to the table footnote (or keeping it compact in Table 8 where PPO lock-in is analyzed) and merging `T1M%` / shortening column headers (`Reward`, `T2M%`, `T2Lat`, `T2P99`, `PDV`, `IPDV`, `EdgeQ`, `Energy`, `EEE%`, `TSN%`, `Inf`) allows clean single-line cells at `7.5 pt`.
  - **Table 6 (12 → 11 columns or Landscape section break, `7.5 pt`)**: Placing Table 6 (36 rows × 12 cols) on an MDPI landscape section page (supported natively by `sensors-template.docx` via `Section Break (Next Page)`) allows crisp `8.0 pt` typography with generous column breathing room.
  - **Table 7 (8 columns, `7.0–7.5 pt`)**: Format `10^-6` as true superscript `10⁻⁶` and tighten spacing so all 8 columns fit cleanly at `7.0–7.5 pt`.

---

### Minor 5 — MDPI `Highlights` Length & Minor Cross-Reference / Timing Polish
1. **Highlights Oversized (`1,623 chars` > `1,506-char` Abstract!)**: MDPI's `sensors-template.docx` states that *Highlights* should be *"a simple overview allowing the reader to quickly and simply find out what the article is about"* (up to 2 crisp bullets per question). Currently the four bullets are 436, 450, 435, and 302 characters each — longer than the Abstract itself. Trim each bullet to **1 concise sentence (~120–160 chars, ~550 chars total)**.
2. **Inference-Time Footnote in Table 5**: Table 9 cleanly explains why isolated single-process timing (`1.51 ms` vs. `2.47 ms`) is slightly lower than Table 5's multi-worker timing (`1.96 ms` vs. `3.04 ms`), **but Table 5 itself lacks a matching footnote** on its `Inf (ms)` header. Add a one-line footnote `†` to Table 5 cross-referencing Table 9's isolated single-process benchmark.
3. **Minor Style & Consistency Polish**:
   - In Algorithm 1, change `Eq. (21)` to `Equation (21)` to match the rest of the English manuscript (22/23 occurrences use `Equation (X)`).
   - In Section 6 Future Work, explicitly mention **packet-level TSN network simulators (e.g., OMNeT++/INET/NeSTiNg)** alongside hardware-in-the-loop TSN testbeds as an intermediate packet-accurate validation step.
   - In the Korean draft ([TSN_GCL_D3QN_Sensors_Draft_v2.docx](file:///home/winrain/projects/mynetsim/TSN_GCL_D3QN_Sensors_Draft_v2.docx)), add explicit inline references to `식 (10)–(20)` so all 21 numbered equations are cited in text (as already done in the English submission).
   - Self-citation check: References `[35, 40–42]` share the same research group (`Kim, S.`), totaling **4 / 44 = 9.1%** — comfortably within MDPI's acceptable norm (<15–20%), provided all four remain directly relevant to the sentences citing them.

---

### Minor 6 — Front/Back Matter Metadata & Data Availability Statement Alignment
- **Placeholder Metadata**: Replace `Firstname1 Lastname1`, `[Department Name]`, `[University Name]`, `author1@email.ac.kr`, `F.L.1 / F.L.2` in Author Contributions, and `[Update grant details prior to final submission.]` in Funding prior to submission.
- **Data Availability Statement**: Currently **both** drafts explicitly state that *"the complete simulation source code ... will be archived in a public repository (GitHub/Zenodo DOI) upon publication"*. If you decide **not** to make the repository public, this sentence **must be revised before submission** to MDPI's approved *"available on request from the corresponding author"* wording (otherwise MDPI's production team will hold publication requesting the public URL/DOI during proofreading).

---

## 4. Concise Pre-Submission Checklist (Estimated Time: ~15–20 min)

1. **[Decision Needed]** Confirm Data Availability policy (public GitHub/Zenodo vs. *"available on request"*).
2. **[Auto-Fixable]** Upgrade DOCX rich-text parser to convert all ~550 raw `_`/`^`/`{}` math expressions into real Word subscripts/superscripts (zero raw LaTeX tokens in body, tables, or Equations 1–21).
3. **[Auto-Fixable]** Improve Table 5/6/7 readability (slim Table 5 / landscape Table 6, increase font to `7.5–8.0 pt`, add Table 5 inference timing footnote `†`).
4. **[Auto-Fixable]** Trim *Highlights* bullets from ~430 chars each to concise ~140-char single-sentence takeaways.
5. **[Auto-Fixable]** Reconcile Table 12 `GCL-PPO` nominal row (`−12.22` vs `−11.59`) via transparent footnote or unified checkpoint evaluation; refine Section 5.4/6 prose on `w/o Global Context` ($p=0.010$ / $p=0.81$) and `w/o Shielded Mask` ($p=0.245$); change `Eq. (21)` → `Equation (21)` and mention OMNeT++/NeSTiNg in Future Work.
6. **[User Input]** Fill in actual author names, affiliations, ORCID/emails, Author Contributions initials, and Funding grant number.
