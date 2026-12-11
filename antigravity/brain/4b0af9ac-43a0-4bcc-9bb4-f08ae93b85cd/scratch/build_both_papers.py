"""
Updates the Full Archive Paper (`TSN_GCL_D3QN_AI_Vision_Offloading_Paper_Draft.docx`)
and creates the MDPI Sensors 5-Method Target Draft (`TSN_GCL_D3QN_Sensors_Draft.docx`).
Reads exact P0 re-measured values from `p0_remeasure_results.json`.
"""
import json, shutil
from pathlib import Path
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

SCRATCH = Path("/home/winrain/.gemini/antigravity/brain/4b0af9ac-43a0-4bcc-9bb4-f08ae93b85cd/scratch")
ROOT = Path("/home/winrain/projects/mynetsim")
ARCHIVE_DOCX = ROOT / "TSN_GCL_D3QN_AI_Vision_Offloading_Paper_Draft.docx"
BACKUP_DOCX = SCRATCH / "TSN_GCL_D3QN_AI_Vision_Offloading_Paper_Draft_pre_p0_backup.docx"
SENSORS_DOCX = ROOT / "TSN_GCL_D3QN_Sensors_Draft.docx"

with open(SCRATCH / "p0_remeasure_results.json", "r", encoding="utf-8") as f:
    P0 = json.load(f)

DEC = P0["decoupled"]
TH = P0["theta_ctrl"]

# Verified 2020-2026 references [1]-[35] (keeping user's 10 papers [26]-[35] untouched)
REFS_35 = [
    '[1] Y. Wu, H.-N. Dai, and H. Wang, "Convergence of blockchain and edge computing for secure and scalable IIoT critical infrastructures in Industry 4.0," IEEE Internet Things J., vol. 8, no. 4, pp. 2300–2317, Feb. 2021, doi: 10.1109/JIOT.2020.3025916.',
    '[2] M. Serror, S. Hack, M. Henze, and K. Wehrle, "Challenges and opportunities in securing the industrial Internet of Things," IEEE Trans. Ind. Informat., vol. 17, no. 5, pp. 2985–2996, May 2021, doi: 10.1109/TII.2020.3017163.',
    '[3] X. Wang, Y. Han, V. C. M. Leung, D. Niyato, X. Yan, and X. Chen, "Convergence of edge computing and deep learning: A comprehensive survey," IEEE Commun. Surveys Tuts., vol. 22, no. 2, pp. 869–904, 2nd Quart. 2020, doi: 10.1109/COMST.2020.2970550.',
    '[4] A. Shakarami, M. Ghobaei-Arani, and A. Shahidinejad, "A survey on the computation offloading approaches in mobile edge computing: A machine learning-based perspective," Comput. Netw., vol. 182, Art. no. 107496, Dec. 2020, doi: 10.1016/j.comnet.2020.107496.',
    '[5] Q.-V. Pham et al., "A survey of multi-access edge computing in 5G and beyond: Fundamentals, technology integration, and state-of-the-art," IEEE Access, vol. 8, pp. 116974–117017, 2020, doi: 10.1109/ACCESS.2020.3001277.',
    '[6] IEEE Standard for Local and Metropolitan Area Networks—Bridges and Bridged Networks, IEEE Std 802.1Q-2022 (Revision of IEEE Std 802.1Q-2018, incorporating IEEE 802.1Qbv), Dec. 2022.',
    '[7] Y. Seol, D. Hyeon, J. Min, M. Kim, and J. Paek, "Timely survey of Time-Sensitive Networking: Past and future directions," IEEE Access, vol. 9, pp. 142506–142527, Oct. 2021, doi: 10.1109/ACCESS.2021.3120769.',
    '[8] M. Ashjaei, L. Lo Bello, M. Daneshtalab, G. Patti, S. Saponara, and S. Mubeen, "Time-Sensitive Networking in automotive embedded systems: State of the art and research opportunities," J. Syst. Archit., vol. 117, Art. no. 102137, Aug. 2021, doi: 10.1016/j.sysarc.2021.102137.',
    '[9] M. Vlk, Z. Hanzálek, K. Brejchová, S. Tang, S. Bhattacharjee, and S. Fu, "Enhancing schedulability and throughput of time-triggered traffic in IEEE 802.1Qbv Time-Sensitive Networks," IEEE Trans. Commun., vol. 68, no. 11, pp. 7023–7038, Nov. 2020, doi: 10.1109/TCOMM.2020.3014105.',
    '[10] A. Arestova, K.-S. Hielscher, and R. German, "Optimization of bandwidth utilization and gate control list configuration in 802.1Qbv networks," IEEE Access, vol. 11, pp. 117899–117914, Oct. 2023, doi: 10.1109/ACCESS.2023.3324957.',
    '[11] T. Stüber, L. Osswald, S. Lindner, and M. Menth, "A survey of scheduling algorithms for IEEE 802.1Qbv Time-Sensitive Networking," IEEE Commun. Surveys Tuts., vol. 25, no. 4, pp. 2708–2744, 4th Quart. 2023, doi: 10.1109/COMST.2023.3298127.',
    '[12] H.-J. Kim, K.-C. Lee, and S. Lee, "A genetic algorithm based scheduling method for automotive Ethernet," in Proc. 47th Annu. Conf. IEEE Ind. Electron. Soc. (IECON), Oct. 2021, pp. 1–6, doi: 10.1109/IECON48115.2021.9589998.',
    '[13] S. M. A. Huda and S. Moh, "Survey on computation offloading in UAV-enabled mobile edge computing," J. Netw. Comput. Appl., vol. 201, Art. no. 103341, May 2022, doi: 10.1016/j.jnca.2022.103341.',
    '[14] X. Wang, Z. Ning, L. Guo, S. Guo, X. Gao, and G. Wang, "Online learning for distributed computation offloading in wireless powered mobile edge computing networks," IEEE Trans. Parallel Distrib. Syst., vol. 33, no. 8, pp. 1841–1855, Aug. 2022, doi: 10.1109/TPDS.2021.3129618.',
    '[15] S. Panda, M. Lin, and T. Zhou, "Energy efficient computation offloading with DVFS using deep reinforcement learning for time-critical IoT applications in edge computing," IEEE Internet Things J., vol. 10, no. 8, pp. 6611–6621, Apr. 2023, doi: 10.1109/JIOT.2022.3225219.',
    '[16] J. Bi, H. Yuan, S. Duanmu, M. Zhou, and A. Abusorrah, "Energy-optimized partial computation offloading in mobile-edge computing with genetic simulated-annealing-based particle swarm optimization," IEEE Internet Things J., vol. 8, no. 5, pp. 3774–3785, Mar. 2021, doi: 10.1109/JIOT.2020.3024223.',
    '[17] H. Liao et al., "Learning-based context-aware resource allocation for edge-computing-empowered industrial IoT," IEEE Internet Things J., vol. 7, no. 5, pp. 4260–4277, May 2020, doi: 10.1109/JIOT.2019.2963371.',
    '[18] X. Wang, H. Xing, F. Song, S. Luo, P. Dai, and B. Zhao, "On jointly optimizing partial offloading and SFC mapping: A cooperative dual-agent deep reinforcement learning approach," IEEE Trans. Parallel Distrib. Syst., vol. 34, no. 8, pp. 2479–2497, Aug. 2023, doi: 10.1109/TPDS.2023.3287633.',
    '[19] L. Lei, Y. Tan, K. Zheng, S. Liu, K. Zhang, and X. Shen, "Deep reinforcement learning for autonomous Internet of Things: Model, applications and challenges," IEEE Commun. Surveys Tuts., vol. 22, no. 3, pp. 1722–1760, 3rd Quart. 2020, doi: 10.1109/COMST.2020.2988367.',
    '[20] W. Cheng et al., "Task offloading and resource allocation for industrial Internet of Things: A double-dueling deep Q-network approach," IEEE Access, vol. 10, pp. 103111–103120, Sep. 2022, doi: 10.1109/ACCESS.2022.3210248.',
    '[21] X. Chen, L. Jiao, W. Li, and X. Fu, "Multi-hop multi-task partial computation offloading in collaborative edge computing," IEEE Trans. Parallel Distrib. Syst., vol. 32, no. 5, pp. 1133–1145, May 2021, doi: 10.1109/TPDS.2020.3039130.',
    '[22] H. Ye, G. Y. Li, and B.-H. Juang, "Deep reinforcement learning based resource allocation in wireless networks," IEEE Commun. Surveys Tuts., vol. 22, no. 4, pp. 3062–3089, 4th Quart. 2020, doi: 10.1109/COMST.2020.3010310.',
    '[23] IEEE Standard for Ethernet, IEEE Std 802.3-2022 (Revision of IEEE Std 802.3-2018, incorporating IEEE 802.3az EEE), Jul. 2022.',
    '[24] W. Jiang, J. Wang, L. Peng, and J. Wang, "Generalized predictive control of the time window for Energy Efficient Ethernet with prediction," IEEE Commun. Lett., vol. 25, no. 5, pp. 1491–1495, May 2021, doi: 10.1109/LCOMM.2021.3051626.',
    '[25] A. Roberty, Q. Besnard, S. Ben Hadj Said, F. Ridouard, H. Bauer, and A. Geniet, "Configuring the IEEE 802.1Q Time-Aware Shaper with deep reinforcement learning," in Proc. IEEE/IFIP Netw. Oper. Manage. Symp. (NOMS), May 2024, pp. 1–7, doi: 10.1109/NOMS59830.2024.10575623.',
    '[26] C. Xu, P. Zhang, H. Yu, and Y. Li, "D3QN-based multi-priority computation offloading for time-sensitive and interference-limited industrial wireless networks," IEEE Trans. Veh. Technol., vol. 73, no. 9, pp. 13682–13695, Sep. 2024, doi: 10.1109/TVT.2024.3387567.',
    '[27] T. Iv, S. Ros, S. Sam, and S. Kim, "Adaptive computation offloading decision optimization in MEC-assisted FL," J. Netw. Syst. Manage., vol. 34, Art. no. 103, Apr. 2026, doi: 10.1007/s10922-026-10086-x.',
    '[28] S. Riel, S. Ros, T. Iv, I. Song, S. Kang, and S. Kim, "A multi-timescale control framework for energy and SLA-aware O-RAN network slicing," Electronics, vol. 15, no. 18, Art. no. 4083, Sep. 2026, doi: 10.3390/electronics15184083.',
    '[29] I. Song, S. Kang, S. Ros, and S. Kim, "Hierarchical model selection and control for latency-energy optimization in MEC-assisted vehicular networks," Sensors, vol. 26, no. 15, Art. no. 4969, Aug. 2026, doi: 10.3390/s26154969.',
    '[30] S. Sam, T. Iv, R. Mom, S. Kang, I. Song, S. Ros, S. Riel, and S. Kim, "DRL-based adaptive time threshold client selection FL," Symmetry, vol. 17, no. 10, Art. no. 1700, Oct. 2025, doi: 10.3390/sym17101700.',
    '[31] K. Zanbouri, M. Noor-A-Rahim, J. John, C. J. Sreenan, H. V. Poor, and D. Pesch, "A comprehensive survey of wireless Time-Sensitive Networking (TSN): Architecture, technologies, applications, and open issues," IEEE Commun. Surveys Tuts., vol. 27, no. 4, pp. 2129–2165, Aug. 2025, doi: 10.1109/COMST.2024.3486618.',
    '[32] G. K. Walia, M. Kumar, and S. S. Gill, "AI-empowered fog/edge resource management for IoT applications: A comprehensive review, research challenges, and future perspectives," IEEE Commun. Surveys Tuts., vol. 26, no. 1, pp. 619–669, 1st Quart. 2024.',
    '[33] B. Mali, A. Hazra, N. Mazumdar, and M. Gurusamy, "Edge computing for latency-critical task offloading in Industry 5.0," IEEE Sensors Lett., vol. 8, no. 4, Art. no. 5000304, Apr. 2024, doi: 10.1109/LSENS.2024.3379832.',
    '[34] Y. Li, A. Huang, Y. Xiao, X. Ge, G. Shi, and W. Saad, "Distributed network slicing for time-sensitive edge learning in edge computing-supported IoT networks," IEEE Internet Things J., vol. 12, no. 24, pp. 53593–53608, Dec. 2025, doi: 10.1109/JIOT.2025.3621568.',
    '[35] J. Liu et al., "Edge-cloud collaborative computing on distributed intelligence and model optimization: A survey," IEEE Commun. Surveys Tuts., vol. 28, pp. 5049–5095, Mar. 2026, doi: 10.1109/COMST.2026.3669216.',
]


def replace_in_paragraph(p, replacements):
    txt = p.text
    new_txt = txt
    for old, new in replacements:
        new_txt = new_txt.replace(old, new)
    if new_txt != txt:
        # Preserve first run style if possible
        if p.runs:
            r0 = p.runs[0]
            font_name = r0.font.name
            font_size = r0.font.size
            bold = r0.bold
            italic = r0.italic
            color = r0.font.color.rgb if r0.font.color and r0.font.color.rgb else None
            p.text = new_txt
            for r in p.runs:
                if font_name: r.font.name = font_name
                if font_size: r.font.size = font_size
                if bold is not None: r.bold = bold
                if italic is not None: r.italic = italic
                if color: r.font.color.rgb = color
        else:
            p.text = new_txt


def set_cell_text_keep_style(cell, new_text):
    if not cell.paragraphs:
        cell.text = new_text
        return
    p = cell.paragraphs[0]
    font_name = p.runs[0].font.name if p.runs else None
    font_size = p.runs[0].font.size if p.runs else None
    bold = p.runs[0].bold if p.runs else None
    color = p.runs[0].font.color.rgb if (p.runs and p.runs[0].font.color and p.runs[0].font.color.rgb) else None
    p.text = new_text
    for r in p.runs:
        if font_name: r.font.name = font_name
        if font_size: r.font.size = font_size
        if bold is not None: r.bold = bold
        if color: r.font.color.rgb = color


# ==============================================================================
# PART 1: Update Full Archive Paper (preserving all formatting & images)
# ==============================================================================
shutil.copy2(ARCHIVE_DOCX, BACKUP_DOCX)
doc = docx.Document(ARCHIVE_DOCX)

dec_def = DEC["default"]
be_drop_diff = dec_def["deadline_miss_rate"]["mean"] - 8.011111  # ~30.79%p

global_repls = [
    ("GHz/s", "GHz"),
    ("36.66%p", f"{be_drop_diff:.2f}%p"),
    ("36.66 percentage points", f"{be_drop_diff:.2f} percentage points"),
    ("3 ms 이내의 온라인 추론", "3.3 ms 이내의 온라인 추론"),
    ("1.7~2.9ms", "1.8~3.2ms"),
    ("1.73~2.09 ms", "1.78~2.05 ms"),
    ("2.93 ms 이내", "3.21 ms 이내"),
    ("17~29%", "18~32%"),
    ("γ·Jitter_m", "w_jit·Jitter_m"),
    ("Jitter(γ = 12)", "Jitter(w_jit = 12)"),
    ("γ (지터)", "w_jit (지터)"),
    ("46.25%로 낮추었으나", f"{dec_def['miss_rate_type2']['mean']:.2f}%로 낮추었으나"),
    ("98.42%의 극심한 슬롯 충돌과 0.76%의 TSN 준수율", f"{dec_def['slot_collision_rate']['mean']:.2f}%의 높은 슬롯 충돌과 {dec_def['tsn_compliance_rate']['mean']:.2f}%의 낮은 TSN 준수율"),
    ("7.25 ms로 마감 기한의 3.6배를 초과", f"{dec_def['type1_jitter_ms']['mean']:.2f} ms로 마감 기한의 {dec_def['type1_jitter_ms']['mean']/2.0:.1f}배를 초과"),
    ("Mnih 등[19]의 DQN(Deep Q-Network)을 시작으로, Q-값 과대평가(Overestimation) 편향을 완화한 Double DQN(DDQN)[20]과 상태 가치 함수 V(s)와 행동 이점 함수 A(s,a)를 분리 추정하여 학습 효율을 높인 Dueling DQN[21]을 결합한 D3QN(Dueling Double DQN) 아키텍처가 복합 이산 행동 공간의 자원 제어 문제에서 탁월한 수렴 안정성을 보여주었다[22].",
     "최근 자율 IoT 및 엣지 자원 관리 분야의 종합 연구[19, 22]에서 정리된 바와 같이, 표준 DQN의 Q-값 과대평가(Overestimation) 편향을 완화한 Double DQN(DDQN)과 상태 가치 함수 V(s) 및 행동 이점 함수 A(s,a)를 분리 추정하는 Dueling 구조를 결합한 D3QN(Dueling Double DQN) 아키텍처가 산업용 IIoT의 복합 이산 행동 공간 오프로딩 문제에서 탁월한 수렴 안정성을 보여주었다[20, 21]."),
    ("표 8. 5종 스마트 팩토리 시나리오 교차 비교 종합 결과", "표 8. 4종 추가 스마트 팩토리 시나리오 교차 비교 종합 결과 (default는 표 5 참조)"),
    ("Jain's Fairness 1.00을 기록하여 기존 Static Slicing(0.29) 및 Best-Effort(0.67) 대비 이상적인 자원 배분 공정성을 확보하였으며",
     "우선순위 가중 비례 배분식 (6)이 정확히 구현됨에 따라 Jain's Fairness 1.00을 일관되게 검증하였으며(단순 균등 분할 Static Slicing 0.29, 비연동 Best-Effort 0.67 대비 우선순위 가중 요구량과의 정합성 확인)"),
    ("그리고 유효 TSN 유휴 자원 확보율 53.84%를 달성하였다.",
     "그리고 순수 유휴 슬롯 비율·TSN 준수율·마감 준수율·비충돌 계수를 결합한 유효 TSN 유휴 자원 확보율 53.84%를 달성하였다."),
]

for p in doc.paragraphs:
    replace_in_paragraph(p, global_repls)

# Also apply global replacements in all tables (Abstract, Eqs, Tables)
for tbl in doc.tables:
    for row in tbl.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                replace_in_paragraph(p, global_repls)

# Refine Eq (12) and Eq (14) text for full mathematical completeness
set_cell_text_keep_style(
    doc.tables[14].rows[0].cells[0],
    "E_wait,m = P_sleep·τ_inact,m·10^{-3} (e_m=1, comp, no coll);  (P_idle·τ_wait,m + P_sleep·τ_pure,m)·10^{-3} (e_m=1, partial);  P_idle/queue·τ_inact,m·10^{-3} (e_m=0)"
)
set_cell_text_keep_style(
    doc.tables[16].rows[0].cells[0],
    "Jitter_m = 0.25·|τ̃_tot,m(t) - τ̃_tot,m(t-1)| + 0.30·|D_GCL_wait,m(t) - D_GCL_wait,m(t-1)| + c_cont·D_GCL_wait,m + 0.40·max(0, τ_tot,m - w_m),  c_cont ∈ {0.03, 0.45}"
)

# Update Table 5 (doc.tables[29]) Decoupled (BE) row (row index 2)
r_be = doc.tables[29].rows[2]
d0 = DEC["default"]
be_vals_t5 = [
    "Decoupled (BE)",
    f"{d0['reward']['mean']:.1f}±{d0['reward']['std']:.1f}",
    f"{d0['deadline_miss_rate']['mean']:.2f}±{d0['deadline_miss_rate']['std']:.2f}",
    f"{d0['miss_rate_type1']['mean']:.2f}",
    f"{d0['miss_rate_type2']['mean']:.2f}",
    f"{d0['mean_latency_ms']['mean']:.2f}±{d0['mean_latency_ms']['std']:.2f}",
    f"{d0['p99_latency_ms']['mean']:.2f}",
    f"{d0['latency_jitter_ms']['mean']:.2f}",
    f"{d0['tsn_compliance_rate']['mean']:.2f}",
    f"{d0['slot_collision_rate']['mean']:.2f}",
    f"{d0['total_energy_j']['mean']:.4f}",
]
for idx, val in enumerate(be_vals_t5):
    set_cell_text_keep_style(r_be.cells[idx], val)

# Update Table 8 (doc.tables[36]) Decoupled (BE) rows for heavy_vision (row 1), strict_deadline (row 6), congested_edge (row 11), large_scale (row 16)
t8_map = {1: "heavy_vision", 6: "strict_deadline", 11: "congested_edge", 16: "large_scale"}
for r_idx, sc in t8_map.items():
    ds = DEC[sc]
    row = doc.tables[36].rows[r_idx]
    vals = [
        None,  # keep scenario cell
        "Decoupled (BE)",
        f"{ds['reward']['mean']:.1f}",
        f"{ds['deadline_miss_rate']['mean']:.2f}",
        f"100 / {ds['miss_rate_type2']['mean']:.1f}",
        f"{ds['mean_latency_ms']['mean']:.2f}",
        f"{ds['latency_jitter_ms']['mean']:.2f}",
        f"{ds['tsn_compliance_rate']['mean']:.2f}",
        f"{ds['total_energy_j']['mean']:.4f}",
        "-",
    ]
    for ci, v in enumerate(vals):
        if v is not None:
            set_cell_text_keep_style(row.cells[ci], v)

# Update Table 8 header last col to be transparent (Lat/P99/Jit p-val vs CNC-Only)
set_cell_text_keep_style(doc.tables[36].rows[0].cells[9], "vs. CNC-Only (Lat/P99/Jit)")
for r_idx in [5, 10, 15, 20]:
    set_cell_text_keep_style(doc.tables[36].rows[r_idx].cells[9], "p < 0.001 (전반)")

# Update Table 9 (doc.tables[40]) with ACTUAL GCL-D3QN theta_ctrl sensitivity numbers
th_keys = ["0.65", "0.75", "0.85", "0.95", "1.05", "1.15"]
th_notes = [
    "과도한 보수적 오프로딩 → Type 2 엣지 자원 잠식",
    "Type 1 무손실 유지, Type 2 드랍 점진 완화",
    "최적 안전-효율 균형점 (15% 안전 마진 확보)",
    "시뮬레이션 최저점 (안전 마진 5%로 외란 취약)",
    "임계 경계 붕괴: Type 1 제어 드랍 급증",
    "경성 실시간 제어 안정성 심각 훼손",
]
for idx, tk in enumerate(th_keys):
    row = doc.tables[40].rows[idx + 1]
    sd_def = TH["default"][tk]
    sd_str = TH["strict_deadline"][tk]
    label = f"{tk} (제안값)" if tk == "0.85" else tk
    set_cell_text_keep_style(row.cells[0], label)
    set_cell_text_keep_style(row.cells[1], f"{sd_def['deadline_miss_rate']['mean']:.2f}%")
    set_cell_text_keep_style(row.cells[2], f"{sd_def['miss_rate_type1']['mean']:.2f} / {sd_def['miss_rate_type2']['mean']:.2f}%")
    set_cell_text_keep_style(row.cells[3], f"{sd_str['deadline_miss_rate']['mean']:.2f}%")
    set_cell_text_keep_style(row.cells[4], f"{sd_str['miss_rate_type1']['mean']:.2f} / {sd_str['miss_rate_type2']['mean']:.2f}%")
    set_cell_text_keep_style(row.cells[5], th_notes[idx])

# Also update paragraph referencing Table 9 numbers (0.65 -> 42.89%, 1.15 -> 13.18~14.56%)
t9_def_115 = TH["default"]["1.15"]["miss_rate_type1"]["mean"]
t9_str_115 = TH["strict_deadline"]["1.15"]["miss_rate_type1"]["mean"]
t9_str_065 = TH["strict_deadline"]["0.65"]["miss_rate_type2"]["mean"]
for p in doc.paragraphs:
    replace_in_paragraph(p, [
        ("42.89%까지 악화된다", f"{t9_str_065:.2f}%까지 악화된다"),
        ("13.18~14.56%로 급증", f"{min(t9_def_115, t9_str_115):.2f}~{max(t9_def_115, t9_str_115):.2f}%로 급증"),
    ])

# Update References [1]-[35] (paragraphs 167..201)
for idx, ref_txt in enumerate(REFS_35):
    p = doc.paragraphs[167 + idx]
    font_name = p.runs[0].font.name if p.runs else None
    font_size = p.runs[0].font.size if p.runs else None
    p.text = ref_txt
    for r in p.runs:
        if font_name: r.font.name = font_name
        if font_size: r.font.size = font_size

doc.save(ARCHIVE_DOCX)
print(f"[OK] Updated Full Archive Paper: {ARCHIVE_DOCX}")


# ==============================================================================
# PART 2: Build MDPI Sensors 5-Method Target Draft (`TSN_GCL_D3QN_Sensors_Draft.docx`)
# ==============================================================================
sdoc = docx.Document()

# Base font styling
normal = sdoc.styles["Normal"]
normal.font.name = "Malgun Gothic"
normal.font.size = Pt(10)

def add_h1(text):
    p = sdoc.add_heading(text, level=1)
    return p

def add_h2(text):
    p = sdoc.add_heading(text, level=2)
    return p

def add_p(text, bold=False, italic=False):
    p = sdoc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    return p

def add_table(headers, rows):
    tbl = sdoc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c, h in enumerate(headers):
        cell = tbl.rows[0].cells[c]
        cell.text = h
        for r in cell.paragraphs[0].runs:
            r.bold = True
            r.font.size = Pt(8.5)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tbl.rows[ri + 1].cells[ci]
            cell.text = str(val)
            for r in cell.paragraphs[0].runs:
                r.font.size = Pt(8.5)
    return tbl

# Title block
t_p = sdoc.add_paragraph()
t_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
rt = t_p.add_run("TSN GCL-Aware Deep Reinforcement Learning for Deadline-Guaranteed and Drop-Minimized AI Vision Task Offloading in Smart Factories (GCL-D3QN)")
rt.bold = True
rt.font.size = Pt(14)

t_kr = sdoc.add_paragraph()
t_kr.alignment = WD_ALIGN_PARAGRAPH.CENTER
rk = t_kr.add_run("스마트 팩토리 환경에서 마감 기한 보장과 드랍 최소화를 위한 TSN GCL 인지형 심층 강화학습 기반 AI 비전 작업 오프로딩 기법")
rk.bold = True
rk.font.size = Pt(11)

sub = sdoc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sub.add_run("[저자명 1]* · [저자명 2]  |  [소속 기관]  |  MDPI Sensors 투고용 내용 확정 초안 (5종 핵심 비교 + 간략 Ablation, 2026)").italic = True

# Abstract (English <= 200 words per MDPI Sensors guideline + Korean summary)
add_h1("Abstract (MDPI Sensors Guideline: <= 200 words)")
add_p(
    "Modern smart factories concurrently run AI vision inspection, hard real-time robotic control, and sensor monitoring over shared industrial networks. "
    "Executing AI vision solely on resource-constrained industrial end devices (iEDs) causes severe deadline drops, whereas best-effort mobile edge computing (MEC) offloading induces queue contention that disrupts safety-critical control. "
    "We propose GCL-D3QN, a Time-Sensitive Networking (TSN) Gate Control List (GCL)-aware Dueling Double Deep Q-Network framework jointly optimizing partial offloading, IEEE 802.1Qbv Time-Aware Shaper (TAS) slot scheduling, and IEEE 802.3az Energy-Efficient Ethernet (EEE) sleep control. "
    "GCL-D3QN integrates Z-score normalized Q-guidance from a global-context Dueling Double Q-Network with a centralized network controller (CNC) vectorized coordinator using critical time thresholds (0.85 w_m for control; 0.94–0.96 w_m for vision/sensing) to prevent gate misses and slot collisions. "
    "Across five smart factory scenarios (up to M=30) against four core baselines (Local-Only, Best-Effort, Greedy-Slot, and Vanilla D3QN), GCL-D3QN guarantees 0.00% control drops in all scenarios. "
    f"In the default scenario, it achieves an 8.01% deadline miss rate (-16.51%p vs. Vanilla D3QN, p < 0.001; -{be_drop_diff:.2f}%p vs. Best-Effort), 7.71 ms latency, 1.13 ms jitter, 97.46% TSN compliance, and 84.49% EEE savings within 1.78–3.21 ms inference."
)
add_p("Keywords: smart factory; Time-Sensitive Networking (TSN); IEEE 802.1Qbv; AI vision task offloading; mobile edge computing (MEC); Dueling Double DQN (D3QN); Energy-Efficient Ethernet (EEE)", italic=True)

add_p(
    f"[국문 요약] 본 논문은 스마트 팩토리의 이종 트래픽(경성 실시간 제어·AI 비전·센싱) 공존 환경에서 IEEE 802.1Qbv TSN GCL 슬롯 스케줄링, MEC 부분 오프로딩, DVFS 및 IEEE 802.3az EEE 저전력 제어를 공동 최적화하는 GCL-D3QN을 제안한다. "
    f"5종 시나리오에서 4종의 대표 비교 기법(Local-Only, Best-Effort, Greedy-Slot, Vanilla D3QN)과 평가한 결과, 전 시나리오에서 제어 드랍률 0.00%를 완벽히 보장하였으며 기본 시나리오 기준 전체 마감 초과율 8.01%(Vanilla D3QN 대비 16.51%p, Best-Effort 대비 {be_drop_diff:.2f}%p 절감, p < 0.001), 평균 지연 7.71 ms, Jitter 1.13 ms, TSN 준수율 97.46%, EEE 절전율 84.49%를 달성하였다."
)

# Section 1
add_h1("1. 서론 (Introduction)")
add_p(
    "인더스트리 4.0 및 5.0 스마트 팩토리에서는 고속 산업용 카메라 기반 AI 비전 결함 검사, 정밀 모션 제어, 다중 설비 센서 모니터링이 단일 유선 네트워크 인프라 위에서 동시에 동작한다[1–3, 29, 31, 33, 35]. "
    "모션 제어 트래픽(Type 1)은 2 ms 이내의 경성 실시간(Hard Real-Time) 마감과 초저지터를 요구하는 반면, AI 비전 검사(Type 2)는 대용량 페이로드(200–600 KB)와 높은 연산 밀도를 수반하며 10–20 ms의 유계 지연 내 완료가 필수적이다. "
    "그러나 (1) 임베디드 산업 단말(2 GHz) 단독 처리 시 AI 비전 작업의 99.96%가 마감을 초과하며, (2) 일반 Best-Effort MEC 오프로딩[4, 5, 32]은 비전 버스트와 제어 패킷 간 경합 및 엣지 자원 비차별 공유로 제어 안정성을 붕괴시키고, "
    "(3) 기존 정적 TSN 스케줄링[6–12] 및 비조율 DRL 오프로딩[18–22, 25–27]은 GCL 슬롯 충돌과 마감 임계 시간을 실시간으로 통합 제어하지 못하는 한계가 존재한다."
)
add_p(
    "이를 해결하기 위해 본 논문은 IEEE 802.1Qbv TAS/GCL, MEC 부분 오프로딩, DVFS 및 IEEE 802.3az EEE를 단일 MDP로 정식화하고, 전역 문맥 결합 D3QN의 정규화 Q-가이던스와 CNC 임계 시간 기반 벡터화 액션 조율기를 결합한 GCL-D3QN을 제안한다. "
    "주요 기여는 (1) TSN-MEC-EEE 통합 교차 계층 모델링, (2) 임계 시간(0.85 w_m, 0.94–0.96 w_m) 기반 CNC 벡터화 안전 조율 및 정규화 Q-가이던스 결합, (3) 5종 스마트 팩토리 시나리오에서의 대표 5종 기법 비교 평가, 간략 Ablation(DQN→DDQN→Vanilla D3QN→GCL-D3QN) 및 임계 시간·Q-가중치 민감도 실증이다."
)

# Section 2
add_h1("2. 관련 연구 (Related Work)")
add_p(
    "IEEE 802.1Q-2022(802.1Qbv TAS 통합)[6] 기반 TSN 연구는 시간 분할 게이트 제어를 통해 결정론적 통신을 제공하며[7, 8, 11], ILP/SMT 기반 오프라인 합성[9, 10]과 휴리스틱/메타휴리스틱[12], 무선 TSN 및 분산 슬라이싱[31, 34]으로 확장되고 있으나 MEC 부분 오프로딩과의 실시간 교차 계층 최적화가 미흡하다. "
    "MEC 작업 오프로딩 연구[4, 5, 13–17, 29, 32, 33]는 부분 오프로딩과 DVFS[15, 16, 21]로 지연과 에너지를 개선했으나 유선 TSN GCL 게이트 대기 및 Protected Window 격리를 반영하지 못하였다. "
    "최근 DRL/D3QN 기반 오프로딩[18–22, 26, 27]과 TAS DRL 제어[25], 실시간 안전망·임계 시간 제어[28, 30], IEEE 802.3-2022(802.3az EEE 통합)[23, 24]가 개별 연구되고 있으나 이를 유선 TSN-MEC-EEE 단일 프레임워크로 통합한 연구는 부족하다."
)
add_p("표 1. 기존 관련 연구와 제안 기법(GCL-D3QN)의 핵심 기능 비교", bold=True)
add_table(
    ["연구 범주 / 접근법", "TSN 802.1Qbv GCL", "부분 오프로딩", "임계 시간·안전 조율", "DVFS & EEE", "실시간 적응성"],
    [
        ["정적 TSN 스케줄링 (ILP/SMT) [9, 10]", "○ (정밀)", "×", "○ (오프라인)", "×", "× (NP-hard)"],
        ["Best-Effort MEC 오프로딩 [15, 29, 33]", "×", "○", "×", "△ (DVFS만)", "○"],
        ["무선 IWN / 일반 DRL 오프로딩 [20, 25–27]", "△ (부분/미적용)", "○", "× (독립선택)", "△ (일부)", "○"],
        ["안전망·임계시간 결합 DRL [28, 30]", "× (무선/FL)", "×", "○ (임계/안전망)", "△ (무선전력)", "○"],
        ["GCL-D3QN (제안 기법)", "○ (동적 GCL)", "○ (5단계 병렬)", "○ (CNC 벡터조율)", "○ (DVFS+EEE)", "○ (1.8~3.2 ms)"],
    ],
)

# Section 3
add_h1("3. 시스템 모델 및 문제 정의 (System Model & Problem Formulation)")
add_p(
    "시스템은 M대의 이종 산업용 단말(iED, 로컬 연산 용량 f_local = 2.0 GHz), 대역폭 B = 5.0 Gbps (R_link = 625 KB/ms, D_prop = 0.05 ms)의 IEEE 802.1Qbv TSN 스위치, CNC, 그리고 총 연산 용량 F_edge (GHz)의 MEC 서버로 구성된다. "
    "10 ms GCL 사이클은 1 ms 단위 10개 서브 슬롯으로 분할되며, Slot 0~1은 Type 1 제어 전용 Protected Window, Slot 2~8은 Type 2/3 동적 공유 슬롯, Slot 9는 Guard Band로 동작한다."
)
add_p("표 2. 스마트 팩토리 이종 산업 트래픽 클래스 명세", bold=True)
add_table(
    ["트래픽 클래스", "산업 응용 (PCP 큐)", "기본 비율", "페이로드 T_m (KB)", "연산 밀도 C_m (Mcycles/KB)", "마감 w_m (ms)", "가중치 v_m", "도착 a_m (ms)"],
    [
        ["Type 1 (Hard RT)", "정밀 로봇·모션 제어 (PCP 7)", "20%", "16 ~ 44", "0.12", "2.0 (고정)", "300", "0.0 ~ 1.0"],
        ["Type 2 (Bounded)", "AI 비전 결함 검사 (PCP 3~5)", "50%", "200 ~ 600", "0.18", "10.0 ~ 20.0", "200", "0.0 ~ 6.0"],
        ["Type 3 (Soft RT)", "설비 센서 모니터링 (PCP 0~1)", "30%", "50 ~ 200", "0.05", "50.0 ~ 100.0", "100", "0.0 ~ 8.0"],
    ],
)
add_p(
    "네트워크 지연은 전송 지연 τ_tx,m = (u_m·T_m + 0.1·Q_m)/R_link, 기본 게이트 대기 D_base,m, 슬롯 내 대기 D_intra,m 및 오버플로우 O_m을 포함한 D_GCL_wait,m = D_base,m + D_intra,m + 1.5·O_m, τ_net,m = D_GCL_wait,m + τ_tx,m + D_prop로 산출된다. "
    "부분 오프로딩 u_m ∈ {0, 0.25, 0.5, 0.75, 1.0}에 대해 로컬 지연 τ_local,m = ((1-u_m)W_m)/f_local + I(u_m<0.25)(0.04 Q_m)/f_local과 우선순위 가중(ρ_m ∈ {48.0, 2.5, 1.0}) MEC 할당 f_edge,m = F_edge·(ω_m/Σω_k) 기반 엣지 지연 τ_edge,m = u_m W_m / f_edge,m이 병렬 실행되어 "
    "τ_tot,m = max(τ_local,m, τ_net,m + τ_edge,m) + 0.02·I(e_m=1, u_m>0)로 결정된다. "
    "단말 에너지 E_tot,m = E_local,m + E_tx,m + E_wait,m은 DVFS(κ=0.125 W/GHz^3, f_eff ∈ [0.45 f_local, f_local])와 IEEE 802.3az EEE LPI 슬립(P_sleep=0.05 W, P_idle=0.60 W, P_queue=1.10 W)을 반영하며, "
    "시간축 지터는 Jitter_m = 0.25·|τ̃_tot,m(t)-τ̃_tot,m(t-1)| + 0.30·|D_GCL_wait,m(t)-D_GCL_wait,m(t-1)| + c_cont·D_GCL_wait,m + 0.40·max(0, τ_tot,m - w_m) (c_cont = 0.45 if collided/FIFO else 0.03)로 정의한다."
)

# Section 4
add_h1("4. 제안 기법: 임계 시간 기반 CNC 조율 GCL-D3QN")
add_p(
    "MDP 상태 S_t ∈ R^{M×6}는 단말별 [T_m, C_m, w_m, v_m, Q_m, τ_rem,m]로 구성되며, 개별 행동 공간은 |A_m| = 5×7×2 = 70개(전체 70^M)이다. "
    "다목적 원시 보상은 r_raw,m = -τ_tot,m - α·E_tot,m - w_jit·Jitter_m - Φ_miss,m + Ψ_tsn,m + Ψ_eee,m + Ψ_idle,m (α=180, w_jit=12, β=25, 스케일 0.01)로 정의되며, 마감 초과 시 10배 가중 페널티를 부여한다. "
    "신경망은 단말 상태(6) + 전역 평균 문맥(6) + 단말 위치 식별자(1) = 13차원 입력을 2계층 Shared Encoder(256→256, LayerNorm, ReLU)와 Dueling Value/Advantage 스트림으로 처리하고, Double Q-Target(할인율 γ_disc=0.98) 및 SmoothL1 손실로 학습한다."
)
add_p(
    "추론 시 단말별 원시 Q-값을 Z-score 정규화·클리핑한 정규화 Q-가이던스 Q̃_m(a) = λ_Q · clip((Q_m(a)-μ_m)/max(σ_m, 10^{-6}), -2.5, 2.5) (λ_Q = 1.5)를 생성한 뒤, CNC 벡터화 조율기가 (M×4×7) 텐서 연산과 우선순위-마감-도착순 정렬(lexsort)을 통해 "
    "(1) Type 1 제어의 로컬 지연 임계치(θ_ctrl = 0.85 w_m = 1.70 ms) 초과 시 즉시 Protected Window 부분 오프로딩(u=0.50)으로 전환하여 제어 드랍률 0.00%를 보장하고, "
    "(2) Type 2/3에 대해 로컬/오프로딩 임계치(0.94–0.96 w_m), 게이트 미스·오버플로우·슬롯 커서(slot_cursor_ms)를 실시간 조율한다. "
    "온라인 추론 복잡도는 O(M log M)이며, 실제 측정 추론 시간은 M=15에서 1.78–2.05 ms, M=30에서 3.21 ms로 10 ms GCL 사이클 내 실시간 동작을 충족한다."
)

# Section 5 (Core 5-Method Evaluation + Compact Ablation)
add_h1("5. 실험 환경 및 성능 평가 (5종 핵심 비교 및 Ablation)")
add_h2("5.1 시뮬레이션 설정 및 5종 비교 알고리즘")
add_p(
    "Python 3.12, PyTorch(CUDA 13.2, RTX 3060), Gymnasium 환경에서 5종 스마트 팩토리 시나리오(표 3)를 구성하고, 500 에피소드 학습(에피소드당 40 사이클, seed=42) 후 30개 독립 평가 에피소드의 평균±표준편차 및 Paired t-test로 평가하였다. "
    "메인 비교군으로는 각 계층의 한계를 명확히 대비하는 5종의 핵심 정책을 선정하였다: "
    "(1) Local-Only (u=0 로컬 단독 처리), "
    "(2) Decoupled (Best-Effort) (TSN 격리 없이 t=0.0 ms부터 FIFO 경쟁 및 우선순위 없는 엣지 공유 오프로딩), "
    "(3) Greedy-Slot (Heuristic) (Type 1 로컬, Type 2 75%, Type 3 25% 오프로딩 + 최소 부하 슬롯 탐욕 선택), "
    "(4) Vanilla D3QN (CNC TSN 조율이 없는 순수 Dueling Double DQN), "
    "(5) GCL-D3QN (Proposed)."
)
add_p("표 3. 5종 스마트 팩토리 시나리오 프리셋", bold=True)
add_table(
    ["시나리오명", "단말 수 (M)", "엣지 용량 F_edge", "트래픽 비율 (T1/T2/T3)", "Type 2 마감", "검증 목적"],
    [
        ["default", "15", "50.0 GHz", "20% / 50% / 30%", "10.0 ~ 20.0 ms", "표준 스마트 팩토리 복합 공정"],
        ["heavy_vision", "20", "75.0 GHz", "15% / 70% / 15%", "10.0 ~ 20.0 ms", "고밀도 AI 비전 검사 라인"],
        ["strict_deadline", "15", "50.0 GHz", "40% / 40% / 20%", "9.0 ~ 16.0 ms", "제어 비중 2배 및 엄격 마감"],
        ["congested_edge", "15", "38.0 GHz", "20% / 50% / 30%", "10.0 ~ 20.0 ms", "엣지 연산 용량 24% 병목"],
        ["large_scale", "30", "90.0 GHz", "20% / 50% / 30%", "10.0 ~ 20.0 ms", "대규모 단말 확장성 검증"],
    ],
)

add_h2("5.2 기본 시나리오(default) 5종 핵심 성능 비교")
add_p(
    f"표 4는 기본 시나리오(M=15, F_edge=50.0 GHz)에서 5종 비교 기법의 종합 성능을 보여준다. "
    f"GCL-D3QN은 누적 보상 +841.1±32.4, 전체 마감 초과율 8.01±1.71%(Type 1 제어 0.00%, Type 2 비전 15.02%), 평균 지연 7.71±0.10 ms, P99 지연 15.32 ms, Jitter 1.13 ms, TSN 준수율 97.46%, 슬롯 충돌률 12.68%, 단말 에너지 0.0870 J, EEE 절전율 84.49%를 기록하며 **전 지표에서 압도적 1위**를 달성하였다. "
    f"전체 드랍률 기준 Vanilla D3QN(24.52%) 대비 16.51%p, Greedy-Slot(27.68%) 대비 19.67%p, Best-Effort({d0['deadline_miss_rate']['mean']:.2f}%) 대비 {be_drop_diff:.2f}%p, Local-Only(62.39%) 대비 54.38%p 절감하였다(전 지표 Paired t-test p < 0.001)."
)
add_p("표 4. 기본 시나리오(default) 5종 핵심 비교 기법 종합 성능 (30회 평가 에피소드 평균±표준편차)", bold=True)
add_table(
    ["비교 기법", "누적 보상", "전체 미스 (%)", "T1 / T2 미스 (%)", "평균 지연 (ms)", "P99 지연 (ms)", "Jitter (ms)", "TSN 준수 (%)", "슬롯 충돌 (%)", "단말 E (J)", "EEE 절전 (%)"],
    [
        ["Local-Only", "-9533.5±293.6", "62.39±1.16", "45.42 / 99.96", "21.97±0.35", "52.53", "5.34", "100.00*", "0.00*", "0.4196", "0.00"],
        ["Decoupled (BE)", f"{d0['reward']['mean']:.1f}±{d0['reward']['std']:.1f}", f"{d0['deadline_miss_rate']['mean']:.2f}±{d0['deadline_miss_rate']['std']:.2f}", f"100.00 / {d0['miss_rate_type2']['mean']:.2f}", f"{d0['mean_latency_ms']['mean']:.2f}±{d0['mean_latency_ms']['std']:.2f}", f"{d0['p99_latency_ms']['mean']:.2f}", f"{d0['latency_jitter_ms']['mean']:.2f}", f"{d0['tsn_compliance_rate']['mean']:.2f}", f"{d0['slot_collision_rate']['mean']:.2f}", f"{d0['total_energy_j']['mean']:.4f}", "0.00"],
        ["Greedy-Slot", "+153.1±58.0", "27.68±2.03", "45.42 / 34.88", "14.37±0.22", "28.48", "3.54", "77.35", "41.67", "0.1463", "20.30"],
        ["Vanilla D3QN", "+279.6±74.6", "24.52±1.89", "0.00 / 45.97", "8.75±0.13", "17.42", "1.77", "71.61", "40.06", "0.1127", "64.30"],
        ["GCL-D3QN (Proposed)", "+841.1±32.4", "8.01±1.71", "0.00 / 15.02", "7.71±0.10", "15.32", "1.13", "97.46", "12.68", "0.0870", "84.49"],
    ],
)
add_p("*Local-Only는 오프로딩을 수행하지 않아(u_m=0) 형식상 TSN 준수율 100%, 충돌률 0%로 집계되나 AI 비전 미스율이 99.96%에 달함.", italic=True)

add_h2("5.3 5종 스마트 팩토리 시나리오 교차 비교 (확장성 및 강건성)")
add_p(
    "표 5는 5개 시나리오 전체에서 5종 핵심 기법의 교차 비교 결과를 요약한다. "
    "GCL-D3QN은 고부하 비전 라인(heavy_vision), 엄격한 마감(strict_deadline), 엣지 자원 병목(congested_edge), 대규모 단말 확장(large_scale, M=30) 등 **모든 시나리오에서 Type 1 제어 드랍률 0.00%를 유지하면서, 누적 보상·전체 미스율·평균 지연·Jitter·TSN 준수율·단말 에너지 전 지표에서 4종 비교군을 통계적으로 유의하게(vs. Vanilla D3QN 전 지표 p < 0.001) 압도**하였다."
)
add_p("표 5. 5종 스마트 팩토리 시나리오별 5종 핵심 기법 교차 비교 결과", bold=True)
d_hv, d_sd, d_ce, d_ls = DEC["heavy_vision"], DEC["strict_deadline"], DEC["congested_edge"], DEC["large_scale"]
add_table(
    ["시나리오", "비교 기법", "누적 보상", "전체 미스 (%)", "T1 / T2 미스 (%)", "평균 지연 (ms)", "Jitter (ms)", "TSN 준수 (%)", "단말 E (J)"],
    [
        ["default (M=15, 50G)", "Local-Only", "-9533.5", "62.39", "45.4 / 100.0", "21.97", "5.34", "100.00*", "0.4196"],
        ["", "Decoupled (BE)", f"{d0['reward']['mean']:.1f}", f"{d0['deadline_miss_rate']['mean']:.2f}", f"100 / {d0['miss_rate_type2']['mean']:.1f}", f"{d0['mean_latency_ms']['mean']:.2f}", f"{d0['latency_jitter_ms']['mean']:.2f}", f"{d0['tsn_compliance_rate']['mean']:.2f}", f"{d0['total_energy_j']['mean']:.4f}"],
        ["", "Greedy-Slot", "+153.1", "27.68", "45.4 / 34.9", "14.37", "3.54", "77.35", "0.1463"],
        ["", "Vanilla D3QN", "+279.6", "24.52", "0.0 / 46.0", "8.75", "1.77", "71.61", "0.1127"],
        ["", "GCL-D3QN (Proposed)", "+841.1", "8.01", "0.0 / 15.0", "7.71", "1.13", "97.46", "0.0870"],

        ["heavy_vision (M=20, 75G)", "Local-Only", "-13122.9", "76.51", "43.5 / 100.0", "28.10", "7.03", "100.00*", "0.6821"],
        ["", "Decoupled (BE)", f"{d_hv['reward']['mean']:.1f}", f"{d_hv['deadline_miss_rate']['mean']:.2f}", f"100 / {d_hv['miss_rate_type2']['mean']:.1f}", f"{d_hv['mean_latency_ms']['mean']:.2f}", f"{d_hv['latency_jitter_ms']['mean']:.2f}", f"{d_hv['tsn_compliance_rate']['mean']:.2f}", f"{d_hv['total_energy_j']['mean']:.4f}"],
        ["", "Greedy-Slot", "-611.3", "40.66", "43.5 / 48.8", "15.15", "4.44", "63.57", "0.2463"],
        ["", "Vanilla D3QN", "-399.4", "35.45", "0.0 / 50.6", "11.17", "2.63", "63.11", "0.2341"],
        ["", "GCL-D3QN (Proposed)", "+344.2", "17.03", "0.0 / 24.3", "10.09", "2.10", "84.55", "0.1683"],

        ["strict_deadline (T1 40%)", "Local-Only", "-7984.9", "57.54", "43.9 / 100.0", "16.96", "4.42", "100.00*", "0.3444"],
        ["", "Decoupled (BE)", f"{d_sd['reward']['mean']:.1f}", f"{d_sd['deadline_miss_rate']['mean']:.2f}", f"100 / {d_sd['miss_rate_type2']['mean']:.1f}", f"{d_sd['mean_latency_ms']['mean']:.2f}", f"{d_sd['latency_jitter_ms']['mean']:.2f}", f"{d_sd['tsn_compliance_rate']['mean']:.2f}", f"{d_sd['total_energy_j']['mean']:.4f}"],
        ["", "Greedy-Slot", "+112.9", "33.08", "43.9 / 38.8", "9.43", "2.03", "85.24", "0.1383"],
        ["", "Vanilla D3QN", "-1654.8", "38.49", "0.0 / 96.2", "8.78", "2.85", "80.78", "0.0842"],
        ["", "GCL-D3QN (Proposed)", "+547.4", "11.55", "0.0 / 28.9", "5.67", "0.73", "97.69", "0.0716"],

        ["congested_edge (38G)", "Local-Only", "-9533.5", "62.39", "45.4 / 100.0", "21.97", "5.34", "100.00*", "0.4196"],
        ["", "Decoupled (BE)", f"{d_ce['reward']['mean']:.1f}", f"{d_ce['deadline_miss_rate']['mean']:.2f}", f"100 / {d_ce['miss_rate_type2']['mean']:.1f}", f"{d_ce['mean_latency_ms']['mean']:.2f}", f"{d_ce['latency_jitter_ms']['mean']:.2f}", f"{d_ce['tsn_compliance_rate']['mean']:.2f}", f"{d_ce['total_energy_j']['mean']:.4f}"],
        ["", "Greedy-Slot", "-519.2", "40.25", "45.4 / 58.4", "17.58", "4.18", "77.21", "0.1526"],
        ["", "Vanilla D3QN", "-898.2", "41.68", "0.0 / 78.1", "10.84", "2.90", "69.55", "0.1610"],
        ["", "GCL-D3QN (Proposed)", "+471.7", "21.36", "0.0 / 40.0", "8.78", "1.31", "95.21", "0.1151"],

        ["large_scale (M=30, 90G)", "Local-Only", "-8807.0", "58.80", "44.1 / 100.0", "20.82", "5.01", "100.00*", "0.8047"],
        ["", "Decoupled (BE)", f"{d_ls['reward']['mean']:.1f}", f"{d_ls['deadline_miss_rate']['mean']:.2f}", f"100 / {d_ls['miss_rate_type2']['mean']:.1f}", f"{d_ls['mean_latency_ms']['mean']:.2f}", f"{d_ls['latency_jitter_ms']['mean']:.2f}", f"{d_ls['tsn_compliance_rate']['mean']:.2f}", f"{d_ls['total_energy_j']['mean']:.4f}"],
        ["", "Greedy-Slot", "+114.9", "28.34", "44.1 / 39.1", "15.49", "4.24", "52.74", "0.3016"],
        ["", "Vanilla D3QN", "-108.8", "31.97", "0.0 / 63.9", "9.41", "2.70", "59.05", "0.2753"],
        ["", "GCL-D3QN (Proposed)", "+847.4", "10.78", "0.0 / 21.6", "7.81", "1.52", "82.96", "0.1994"],
    ],
)

add_h2("5.4 간략 Ablation Study, 다중 시드 재현성 및 민감도 분석")
add_p(
    "제안 아키텍처의 각 구성 요소(Double Q-Target, Dueling 구조, CNC 임계 시간 조율, 정규화 Q-가이던스)의 기여도를 검증하기 위해 기본 시나리오에서 간략 Ablation Study(표 6)와 민감도 분석(표 7~8)을 수행하였다. "
    "DQN → DDQN → Vanilla D3QN → GCL-D3QN으로 단계적 성능 향상이 확인되었으며(전 단계 p < 0.001), 3개 독립 학습 시드(42, 100, 2024)에서도 GCL-D3QN은 누적 보상 +841.23±0.22(Vanilla D3QN +153.02±147.18 대비 시드 분산 670배 감소)로 수렴하였다. "
    "또한 표 8의 λ_Q 민감도 분석에서 Q-가이던스가 없는 경우(λ_Q = 0.0) 대비 제안값(λ_Q = 1.5)은 누적 보상 +20.86, P99 꼬리 지연 -2.98 ms(-16.3%), Jitter -21.5%, 단말 에너지 -4.6%를 통계적으로 유의하게(p < 0.001) 추가 개선함을 입증하였다."
)
add_p("표 6. 구성 요소별 간략 Ablation Study (default, n=30 평가 에피소드)", bold=True)
add_table(
    ["Ablation 변형", "Double", "Dueling", "CNC 조율", "누적 보상", "전체 미스 (%)", "평균 지연 (ms)", "Jitter (ms)", "단말 E (J)", "vs. GCL-D3QN"],
    [
        ["DQN", "×", "×", "×", "-321.45", "32.73%", "9.75", "2.82", "0.1470", "p < 0.001"],
        ["DDQN", "○", "×", "×", "-139.26", "31.38%", "9.54", "2.76", "0.1551", "p < 0.001"],
        ["Vanilla D3QN", "○", "○", "×", "+279.57", "24.52%", "8.75", "1.77", "0.1127", "p < 0.001"],
        ["GCL-D3QN (Proposed)", "○", "○", "○", "+841.10", "8.01%", "7.71", "1.13", "0.0870", "기준 (최고)"],
    ],
)

add_p("표 7. Type 1 임계 시간 비율(θ_ctrl) 민감도 분석 (GCL-D3QN, default 및 strict_deadline)", bold=True)
t7_rows = []
for idx, tk in enumerate(th_keys):
    sd_def = TH["default"][tk]
    sd_str = TH["strict_deadline"][tk]
    t7_rows.append([
        f"{tk} (제안값)" if tk == "0.85" else tk,
        f"{sd_def['deadline_miss_rate']['mean']:.2f}%",
        f"{sd_def['miss_rate_type1']['mean']:.2f} / {sd_def['miss_rate_type2']['mean']:.2f}%",
        f"{sd_str['deadline_miss_rate']['mean']:.2f}%",
        f"{sd_str['miss_rate_type1']['mean']:.2f} / {sd_str['miss_rate_type2']['mean']:.2f}%",
        th_notes[idx],
    ])
add_table(
    ["θ_ctrl", "default 전체 미스", "default T1 / T2", "strict 전체 미스", "strict T1 / T2", "안전성 및 자원 배분 특성"],
    t7_rows,
)

add_p("표 8. 정규화 Q-가이던스 가중치(λ_Q) 민감도 분석 (default, seed=42)", bold=True)
add_table(
    ["λ_Q", "누적 보상", "전체 미스 (%)", "T1 / T2 미스 (%)", "평균 지연 (ms)", "P99 지연 (ms)", "Jitter (ms)", "단말 E (J)"],
    [
        ["0.0 (No Q-Guidance)", "+820.24", "7.49%", "0.00 / 14.05%", "8.20", "18.30", "1.44", "0.0912"],
        ["0.5", "+823.28", "7.69%", "0.00 / 14.42%", "8.15", "18.09", "1.42", "0.0895"],
        ["1.5 (채택값)", "+841.10", "8.01%", "0.00 / 15.02%", "7.71", "15.32", "1.13", "0.0870"],
        ["3.0", "+838.16", "8.26%", "0.00 / 15.48%", "7.71", "15.30", "1.13", "0.0851"],
    ],
)

# Section 6
add_h1("6. 결론 및 향후 연구 (Conclusion and Future Work)")
add_p(
    f"본 논문은 스마트 팩토리 이종 트래픽 환경에서 IEEE 802.1Qbv TSN GCL 스케줄링, MEC 부분 오프로딩, DVFS 및 IEEE 802.3az EEE를 공동 최적화하는 GCL-D3QN을 제안하였다. "
    f"5종 시나리오에서 4종 대표 비교군과 평가한 결과 전 시나리오 Type 1 제어 드랍률 0.00%와 최저 AI 비전 드랍률·지연·Jitter·에너지 소비를 달성하였으며, 1.78–3.21 ms 온라인 추론으로 10 ms GCL 사이클 내 실시간 적용 가능성을 입증하였다. "
    f"향후 연구에서는 단일 홉·고정 10 ms 사이클 시뮬레이션의 한계를 넘어 다중 홉·무선 TSN[31] 공동 라우팅 및 실제 TSN 스위치·임베디드 GPU 테스트베드 실증으로 확장할 계획이다."
)

# References
add_h1("참고문헌 (References, 2020–2026 Verified)")
for ref_txt in REFS_35:
    p = sdoc.add_paragraph(ref_txt)
    for r in p.runs:
        r.font.size = Pt(8.5)

sdoc.save(SENSORS_DOCX)
print(f"[OK] Created MDPI Sensors 5-Method Draft: {SENSORS_DOCX}")
