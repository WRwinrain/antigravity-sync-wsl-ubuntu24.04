import os
os.environ["MPLCONFIGDIR"] = "/tmp/mpl_v13"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
from matplotlib import font_manager
import numpy as np

OUT_DIR = "/home/winrain/.gemini/antigravity/brain/9e6a14aa-dadb-4df7-bf4f-8f34a296ab72/scratch"
FONT_REG = os.path.join(OUT_DIR, "malgun.ttf")
FONT_BOLD = os.path.join(OUT_DIR, "malgunbd.ttf")
font_manager.fontManager.addfont(FONT_REG)
font_manager.fontManager.addfont(FONT_BOLD)
KO_FONT = font_manager.FontProperties(fname=FONT_REG).get_name()

plt.rcParams["font.family"] = KO_FONT
plt.rcParams["axes.unicode_minus"] = False


def make_chart1_bar():
    """1-3 A1: 2-panel horizontal bar chart (7 indoor/unified models + PatchRefiner V2 separate panel)."""
    fig = plt.figure(figsize=(10.4, 6.2), dpi=300, facecolor="#FFFFFF")
    gs = fig.add_gridspec(2, 1, height_ratios=[7.4, 1.85], hspace=0.46,
                          left=0.26, right=0.95, top=0.80, bottom=0.11)

    # Title & subtitle (generous breathing room above panel 1)
    fig.text(0.03, 0.955, "1차 테스트 7종(세부 8개 대표 모델) 근거리(1.5~3.0m) 절대거리 오차율 비교",
             fontsize=13.2, fontweight="bold", color="#1B365D", ha="left", va="top")
    fig.text(0.03, 0.902, "물체 치수 기반 평균 절대 백분율 오차(MAPE, 낮을수록 우수)  |  실외 전용 모델은 별도 축 분리 표기",
             fontsize=9.0, color="#475569", ha="left", va="top")

    # Panel 1: 7 indoor / unified models
    ax1 = fig.add_subplot(gs[0])
    models = [
        "ZoeDepth\n(ZoeD_NK, 통합)",
        "NDDepth\n(NDDepth_N, 실내)",
        "UniDepthV2\n(vitl14, 실측 K+3D)",
        "Depth Anything V3\n(da3nested-giant-large)",
        "Depth Anything V2\n(indoor-small, 실내)",
        "Metric3D v2\n(vit_large, 실측 K)",
        "MetaDepth\n(HyDen-MoGe2)",
    ][::-1]
    vals = [25.88, 26.35, 29.45, 31.39, 36.45, 41.91, 45.96][::-1]
    notes = [
        "25.88%  (2.0m 단일 16.09%)",
        "26.35%  (2.0m 단일 17.14%)",
        "29.45%",
        "31.39%",
        "36.45%",
        "41.91%",
        "45.96%  (3.0m 단일 22.39%)",
    ][::-1]
    colors = ["#1B365D", "#1E4073", "#2C5282", "#3568B5", "#4E80C4", "#6489B8", "#7A94B0"][::-1]

    y = np.arange(len(models))
    bars = ax1.barh(y, vals, height=0.60, color=colors, edgecolor="none", zorder=3)

    ax1.axvline(5.0, color="#DC2626", linestyle="--", linewidth=1.6, zorder=4)
    ax1.text(6.0, 6.72, "목표 기준 5.0%", color="#DC2626",
             fontsize=8.4, fontweight="bold", va="center", ha="left",
             bbox=dict(boxstyle="round,pad=0.22", facecolor="#FEF2F2", edgecolor="#FECACA", linewidth=0.8), zorder=5)

    for bar, lbl in zip(bars, notes):
        w = bar.get_width()
        ax1.text(w + 0.9, bar.get_y() + bar.get_height() / 2, lbl,
                 va="center", ha="left", fontsize=8.6, color="#1E293B", fontweight="bold")

    ax1.set_yticks(y)
    ax1.set_yticklabels(models, fontsize=8.4, color="#1E293B")
    ax1.set_ylim(-0.65, 7.15)
    ax1.set_xlim(0, 68)
    ax1.set_xticks([0, 5, 10, 20, 30, 40, 50, 60])
    ax1.set_xticklabels(["0%", "5%", "10%", "20%", "30%", "40%", "50%", "60%"], fontsize=8.4, color="#475569")
    ax1.grid(axis="x", linestyle=":", color="#CBD5E1", linewidth=0.8, zorder=0)
    ax1.set_axisbelow(True)
    ax1.set_facecolor("#F8FAFC")
    for sp in ["top", "right"]:
        ax1.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax1.spines[sp].set_color("#94A3B8")
        ax1.spines[sp].set_linewidth(0.8)
    ax1.set_title("① 실내·통합 대표 7개 모델 (오차율 축: 0~60%)", loc="left",
                  fontsize=9.5, fontweight="bold", color="#1E4073", pad=8)

    # Panel 2: PatchRefiner V2 (outdoor model separate scale)
    ax2 = fig.add_subplot(gs[1])
    ax2.barh([0], [334.14], height=0.52, color="#C05621", edgecolor="none", zorder=3)
    ax2.axvline(5.0, color="#DC2626", linestyle="--", linewidth=1.3, zorder=4)
    ax2.text(334.14 + 8, 0, "334.14%  (실외 주행 학습 모델의 실내 적용)",
             va="center", ha="left", fontsize=8.6, color="#9A3412", fontweight="bold")
    ax2.set_yticks([0])
    ax2.set_yticklabels(["PatchRefiner V2\n(cityscapes, 실외 전용)"], fontsize=8.4, color="#1E293B")
    ax2.set_xlim(0, 630)
    ax2.set_xticks([0, 100, 200, 300, 400, 500, 600])
    ax2.set_xticklabels(["0%", "100%", "200%", "300%", "400%", "500%", "600%"], fontsize=8.4, color="#475569")
    ax2.grid(axis="x", linestyle=":", color="#CBD5E1", linewidth=0.8, zorder=0)
    ax2.set_facecolor("#FFF7ED")
    for sp in ["top", "right"]:
        ax2.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax2.spines[sp].set_color("#CBD5E1")
        ax2.spines[sp].set_linewidth(0.8)
    ax2.set_title("② 실외 전용 시험 모델 — 별도 축 분리 (오차율 축: 0~600%)", loc="left",
                  fontsize=9.5, fontweight="bold", color="#9A3412", pad=6)

    fig.text(0.03, 0.025,
             "※ 기준: 1차 테스트 1.5~3.0m 근거리 구간 물체 치수 절대거리 오차율(MAPE). 공개 논문의 깊이 오차율(AbsRel)과 평가 지표가 달라 직접 차감 비교하지 않음.",
             fontsize=7.9, color="#64748B", ha="left", va="bottom")

    out = os.path.join(OUT_DIR, "chart1_1_3_a1.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print("Saved:", out)


def make_chart2_gantt():
    """3-3 A7: Executive Gantt chart matching v13 palette & finalized schedule (12.10~01.06 gate, 01.07~01.24)."""
    fig, ax = plt.subplots(figsize=(12.4, 4.95), dpi=300, facecolor="#FFFFFF")
    ax.set_xlim(0, 12.4)
    ax.set_ylim(0, 8.2)
    ax.axis("off")

    left_w = 5.45
    right_end = 12.25
    col_w = (right_end - left_w) / 7.0
    x_cols = [left_w + i * col_w for i in range(8)]
    gate_x = x_cols[4]  # 2027.01.06

    # Top header bar
    header_y = 7.25
    header_h = 0.85
    ax.add_patch(mpatches.Rectangle((0.12, header_y), left_w - 0.12, header_h,
                                    facecolor="#152B4A", edgecolor="none", zorder=2))
    ax.add_patch(mpatches.Rectangle((left_w, header_y), right_end - left_w, header_h,
                                    facecolor="#1B365D", edgecolor="none", zorder=2))
    ax.text(0.34, header_y + header_h / 2, "작업 항목 / 수행 목적",
            color="#FFFFFF", fontsize=10.8, fontweight="bold", va="center", ha="left", zorder=3)

    week_labels = ["12.10–16", "12.17–23", "12.24–30", "12.31–01.06", "01.07–13", "01.14–20", "01.21–24"]
    for i, wl in enumerate(week_labels):
        cx = (x_cols[i] + x_cols[i + 1]) / 2
        ax.text(cx, header_y + header_h / 2, wl,
                color="#FFFFFF", fontsize=9.0, fontweight="bold", va="center", ha="center", zorder=3)

    rows = [
        {"badge": "통합", "bcolor": "#1B365D", "btext": "#FFFFFF", "bg": "#EFF6FF",
         "title": "HW 센서 보정 기반 2차 성능 검증 (통합 병행)",
         "sub": "2026.12.10 – 2027.01.06  |  ①, ②, ③ 병행 수행",
         "bar": (x_cols[0] + 0.08, gate_x - 0.04, "#1B365D", "통합 병행 수행", False)},
        {"badge": "①", "bcolor": "#FFFFFF", "btext": "#2C5282", "bg": "#FFFFFF",
         "title": "8종 AI(Marigold 포함) × 1D·8×8 ToF 정확도 검증",
         "sub": "거리별 보정 전·후 절대거리 및 깊이 오차율 개별 산출",
         "bar": (x_cols[0] + 0.08, gate_x - 0.04, "#3B7BB5", "", True)},
        {"badge": "②", "bcolor": "#FFFFFF", "btext": "#2C5282", "bg": "#F8FAFC",
         "title": "경량·대형 및 상대 깊이 모델 보정 성능 비교",
         "sub": "모델 규모·출력 유형별 오차 개선폭 및 안정성 분석",
         "bar": (x_cols[0] + 0.08, gate_x - 0.04, "#5B95C9", "", True)},
        {"badge": "③", "bcolor": "#FFFFFF", "btext": "#2C5282", "bg": "#FFFFFF",
         "title": "Jetson AGX Orin 최종 산출 처리 속도 비교",
         "sub": "전처리·AI 추론·ToF 보정·절대거리 산출 시간 → FPS 환산",
         "bar": (x_cols[0] + 0.08, gate_x - 0.04, "#74A5D1", "", True)},
        {"badge": "판정", "bcolor": "none", "btext": "#B91C1C", "bg": "#FEF2F2",
         "title": "절대거리 ≤ 5% (권장 구간) · 5 FPS 달성 판정",
         "sub": "2차 테스트 결과 종합 판정  ·  2027.01.06",
         "milestone": gate_x},
        {"badge": "달성", "bcolor": "#1E7E5C", "btext": "#FFFFFF", "bg": "#ECFDF5",
         "title": "최종 모델 선정 및 코드 최적화",
         "sub": "요구 성능 충족 조합 선정 및 추론·보정 처리 효율화",
         "bar": (gate_x + 0.06, x_cols[7] - 0.06, "#1E7E5C", "01.07 – 01.24", False)},
        {"badge": "미달", "bcolor": "#C47F35", "btext": "#FFFFFF", "bg": "#FFFBEB",
         "title": "미달 원인 분석 및 대체 보정·센서 방안 도출",
         "sub": "오차 발생 구간 분석 및 대체 보정 기법·상위 센서 검토",
         "bar": (gate_x + 0.06, x_cols[7] - 0.06, "#C47F35", "01.07 – 01.24", False)},
    ]

    row_h = 0.99
    top_y = header_y

    ax.add_patch(mpatches.Rectangle((0.12, top_y - 4 * row_h), 0.09, 4 * row_h,
                                    facecolor="#2C5282", edgecolor="none", zorder=4))

    for idx, r in enumerate(rows):
        y0 = top_y - (idx + 1) * row_h
        ym = y0 + row_h / 2

        ax.add_patch(mpatches.Rectangle((0.12, y0), right_end - 0.12, row_h,
                                        facecolor=r["bg"], edgecolor="none", zorder=1))
        ax.plot([0.12, right_end], [y0, y0], color="#E2E8F0", linewidth=0.7, zorder=2)

        if r["badge"] in ["통합", "달성", "미달"]:
            pill = FancyBboxPatch((0.28, ym - 0.25), 0.62, 0.50,
                                  boxstyle="round,pad=0.04,rounding_size=0.14",
                                  facecolor=r["bcolor"], edgecolor="none", zorder=3)
            ax.add_patch(pill)
            ax.text(0.59, ym, r["badge"], color=r["btext"], fontsize=9.0,
                    fontweight="bold", va="center", ha="center", zorder=4)
        elif r["badge"] == "판정":
            ax.text(0.59, ym, "판정", color=r["btext"], fontsize=9.4,
                    fontweight="bold", va="center", ha="center", zorder=4)
        else:
            ax.text(0.59, ym, r["badge"], color=r["btext"], fontsize=10.2,
                    fontweight="bold", va="center", ha="center", zorder=4)

        ax.text(1.04, ym + 0.16, r["title"], color="#0F172A", fontsize=9.0,
                fontweight="bold", va="center", ha="left", zorder=4)
        ax.text(1.04, ym - 0.21, r["sub"], color="#64748B", fontsize=7.6,
                va="center", ha="left", zorder=4)

        if "bar" in r:
            bx0, bx1, bcol, blbl, has_dot = r["bar"]
            bh = 0.44
            bar_patch = FancyBboxPatch((bx0, ym - bh / 2), bx1 - bx0, bh,
                                       boxstyle="round,pad=0.02,rounding_size=0.14",
                                       facecolor=bcol, edgecolor="none", zorder=3)
            ax.add_patch(bar_patch)
            if blbl:
                ax.text((bx0 + bx1) / 2, ym, blbl, color="#FFFFFF", fontsize=8.8,
                        fontweight="bold", va="center", ha="center", zorder=4)
            if has_dot:
                ax.scatter([bx1 - 0.10], [ym], s=40, facecolor="#FFFFFF",
                           edgecolor=bcol, linewidth=1.2, zorder=5)
        elif "milestone" in r:
            mx = r["milestone"]
            ax.scatter([mx], [ym], marker="D", s=160, facecolor="#B91C1C",
                       edgecolor="#FFFFFF", linewidth=1.2, zorder=6)
            ax.text(mx + 0.20, ym, "판정 기준일 (2027.01.06)", color="#991B1B",
                    fontsize=8.6, fontweight="bold", va="center", ha="left", zorder=6)

    for i in range(8):
        if i == 4:
            continue
        ax.plot([x_cols[i], x_cols[i]], [top_y - 7 * row_h, header_y],
                color="#CBD5E1", linewidth=0.7, zorder=2)

    ax.plot([gate_x, gate_x], [top_y - 7 * row_h, header_y],
            color="#B91C1C", linestyle="--", linewidth=1.4, zorder=5)

    ax.add_patch(mpatches.Rectangle((0.12, top_y - 7 * row_h), right_end - 0.12, 7 * row_h + header_h,
                                    facecolor="none", edgecolor="#CBD5E1", linewidth=0.9, zorder=7))

    out = os.path.join(OUT_DIR, "chart2_3_3_a7.png")
    fig.savefig(out, dpi=300, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    print("Saved:", out)


if __name__ == "__main__":
    make_chart1_bar()
    make_chart2_gantt()
