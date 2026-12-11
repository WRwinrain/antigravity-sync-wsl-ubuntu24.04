"""Generate publication-grade Figure 1 (System Architecture + GCL Cycle) and Figure 2 (GCL-D3QN Framework)."""
import os
os.environ["MPLCONFIGDIR"] = "/tmp/mpl_paper"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT_DIR = "/home/winrain/.gemini/antigravity/brain/c0c7de4c-fdfc-46f8-a689-975da6a88efe/scratch"
os.makedirs(OUT_DIR, exist_ok=True)


def draw_box(ax, x, y, w, h, text, fc="#ffffff", ec="#263238", lw=1.4, fontsize=8.5,
             bold=False, text_color="#111111", radius=0.02, alpha=1.0):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.008,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw, alpha=alpha, zorder=3
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center",
        fontsize=fontsize,
        fontweight="bold" if bold else "normal",
        color=text_color, zorder=4, linespacing=1.25
    )


def draw_arrow(ax, x1, y1, x2, y2, color="#37474f", lw=1.4, style="-|>", rad=0.0, ls="-"):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle=style,
        mutation_scale=12,
        color=color, linewidth=lw, linestyle=ls,
        connectionstyle=f"arc3,rad={rad}", zorder=5
    )
    ax.add_patch(arr)


def make_fig1():
    fig, ax = plt.subplots(figsize=(11.5, 6.2), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Title banner
    ax.text(0.5, 0.965, "Smart Factory TSN-MEC Co-Optimization Architecture & IEEE 802.1Qbv GCL Structure",
            ha="center", va="center", fontsize=12, fontweight="bold", color="#0d253f")

    # Left container: Industrial End Devices (iEDs)
    draw_box(ax, 0.02, 0.36, 0.25, 0.54, "", fc="#f5f8fa", ec="#90a4ae", lw=1.2, radius=0.015)
    ax.text(0.145, 0.875, "Industrial End Devices (M iEDs)\nLocal CPU: 2 GHz + DVFS & EEE",
            ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1a237e")

    draw_box(ax, 0.04, 0.69, 0.21, 0.13,
             "Type 1: Hard RT Control\nPCP 7 | 16-44 KB | w = 2.0 ms\nPriority Weight v = 300",
             fc="#ffebee", ec="#c62828", lw=1.3, fontsize=7.6, bold=True, text_color="#b71c1c")
    draw_box(ax, 0.04, 0.535, 0.21, 0.13,
             "Type 2: AI Vision Inspection\nPCP 3-5 | 200-600 KB | w = 10-20 ms\nPriority Weight v = 200",
             fc="#e3f2fd", ec="#1565c0", lw=1.3, fontsize=7.6, bold=True, text_color="#0d47a1")
    draw_box(ax, 0.04, 0.38, 0.21, 0.13,
             "Type 3: Soft RT Sensing\nPCP 0-1 | 50-200 KB | w = 50-100 ms\nPriority Weight v = 100",
             fc="#e8f5e9", ec="#2e7d32", lw=1.3, fontsize=7.6, bold=True, text_color="#1b5e20")

    # Middle container: TSN Switch (IEEE 802.1Qbv TAS / GCL)
    draw_box(ax, 0.34, 0.36, 0.30, 0.54, "", fc="#fffdf7", ec="#f9a825", lw=1.5, radius=0.015)
    ax.text(0.49, 0.875, "Industrial TSN Switch\nIEEE 802.1Qbv TAS / GCL (5 Gbps)",
            ha="center", va="center", fontsize=8.5, fontweight="bold", color="#e65100")

    draw_box(ax, 0.36, 0.72, 0.12, 0.10, "PCP 7\nControl Q", fc="#ffcdd2", ec="#c62828", fontsize=7.6, bold=True)
    draw_box(ax, 0.36, 0.585, 0.12, 0.10, "PCP 3-5\nVision Q", fc="#bbdefb", ec="#1565c0", fontsize=7.6, bold=True)
    draw_box(ax, 0.36, 0.45, 0.12, 0.10, "PCP 0-1\nSensing Q", fc="#c8e6c9", ec="#2e7d32", fontsize=7.6, bold=True)

    draw_box(ax, 0.515, 0.45, 0.105, 0.37,
             "Time-Aware\nShaper\n(TAS)\n\nGCL\nTimed\nGates\n(10 ms)",
             fc="#ffe082", ec="#ef6c00", lw=1.4, fontsize=8.0, bold=True, text_color="#4e342e")

    draw_arrow(ax, 0.48, 0.77, 0.515, 0.74, color="#c62828")
    draw_arrow(ax, 0.48, 0.635, 0.515, 0.635, color="#1565c0")
    draw_arrow(ax, 0.48, 0.50, 0.515, 0.53, color="#2e7d32")

    # Right container: MEC Edge Server + CNC
    draw_box(ax, 0.71, 0.60, 0.27, 0.30, "", fc="#f3e5f5", ec="#6a1b9a", lw=1.4, radius=0.015)
    ax.text(0.845, 0.87, "MEC Edge Server", ha="center", va="center", fontsize=8.8, fontweight="bold", color="#4a148c")
    draw_box(ax, 0.73, 0.625, 0.23, 0.21,
             "Priority-Weighted Compute Pool\nF_edge = 38 ~ 90 GHz/s\nType 1 (48x) | Type 2 (2.5x) | Type 3 (1x)\nParallel Execution:\ntau_tot = max(tau_local, tau_net + tau_edge)",
             fc="#ffffff", ec="#8e24aa", lw=1.1, fontsize=7.4)

    draw_box(ax, 0.71, 0.36, 0.27, 0.20, "", fc="#e0f2f1", ec="#00695c", lw=1.5, radius=0.015)
    ax.text(0.845, 0.535, "Centralized Network Controller (CNC)", ha="center", va="center", fontsize=8.2, fontweight="bold", color="#004d40")
    draw_box(ax, 0.73, 0.38, 0.23, 0.13,
             "GCL-D3QN Agent + Threshold\nVectorized Action Coordinator\nOutputs: (u_m, TSN Slot, EEE Flag)",
             fc="#ffffff", ec="#00897b", lw=1.1, fontsize=7.5, bold=True, text_color="#004d40")

    # Inter-block arrows
    draw_arrow(ax, 0.25, 0.755, 0.36, 0.77, color="#c62828", lw=1.6)
    draw_arrow(ax, 0.25, 0.60, 0.36, 0.635, color="#1565c0", lw=1.6)
    draw_arrow(ax, 0.25, 0.445, 0.36, 0.50, color="#2e7d32", lw=1.6)

    draw_arrow(ax, 0.62, 0.71, 0.73, 0.73, color="#4a148c", lw=1.8)
    ax.text(0.675, 0.755, "Offloaded\nTasks", ha="center", va="center", fontsize=7.3, color="#4a148c", fontweight="bold")

    # CNC control plane arrows (dashed)
    draw_arrow(ax, 0.71, 0.45, 0.62, 0.49, color="#00695c", lw=1.4, ls="--")
    ax.text(0.67, 0.435, "GCL Slot\nSchedule", ha="center", va="center", fontsize=7.2, color="#00695c", fontweight="bold")

    draw_arrow(ax, 0.71, 0.39, 0.25, 0.37, color="#00695c", lw=1.3, ls="--", rad=-0.08)
    ax.text(0.49, 0.325, "Control Plane: Offload Ratio (u_m), Assigned Slot (2-8), IEEE 802.3az EEE Sleep Flag",
            ha="center", va="center", fontsize=7.6, color="#004d40", fontweight="bold")

    # Bottom panel: IEEE 802.1Qbv GCL 10 ms Cycle Structure
    draw_box(ax, 0.02, 0.04, 0.96, 0.24, "", fc="#fafafa", ec="#607d8b", lw=1.2, radius=0.015)
    ax.text(0.50, 0.252, "IEEE 802.1Qbv Gate Control List (GCL) Cycle Structure (T_cycle = 10 ms, 10 Sub-slots x 1 ms)",
            ha="center", va="center", fontsize=9.0, fontweight="bold", color="#263238")

    slot_w = 0.090
    start_x = 0.05
    slot_y = 0.115
    slot_h = 0.095
    for s in range(10):
        sx = start_x + s * slot_w
        if s in (0, 1):
            fc, ec, tc = "#ffcdd2", "#c62828", "#b71c1c"
            lbl = f"Slot {s}\nProtected\n({s}-{s+1} ms)"
        elif s == 9:
            fc, ec, tc = "#cfd8dc", "#455a64", "#263238"
            lbl = f"Slot {s}\nGuard Band\n(9-10 ms)"
        else:
            fc, ec, tc = "#bbdefb", "#1565c0", "#0d47a1"
            lbl = f"Slot {s}\nShared\n({s}-{s+1} ms)"
        draw_box(ax, sx + 0.003, slot_y, slot_w - 0.006, slot_h, lbl,
                 fc=fc, ec=ec, lw=1.2, fontsize=7.2, bold=True, text_color=tc, radius=0.008)

    # Braces / labels below slots
    ax.annotate("", xy=(start_x, 0.09), xytext=(start_x + 2 * slot_w, 0.09),
                arrowprops=dict(arrowstyle="<->", color="#c62828", lw=1.4))
    ax.text(start_x + slot_w, 0.065, "Protected Window (2 ms)\nType 1 Hard RT Control Only",
            ha="center", va="center", fontsize=7.5, fontweight="bold", color="#b71c1c")

    ax.annotate("", xy=(start_x + 2 * slot_w, 0.09), xytext=(start_x + 9 * slot_w, 0.09),
                arrowprops=dict(arrowstyle="<->", color="#1565c0", lw=1.4))
    ax.text(start_x + 5.5 * slot_w, 0.065, "Dynamic Shared Offloading Window (7 ms)\nType 2 AI Vision & Type 3 Sensing (CNC Coordinated)",
            ha="center", va="center", fontsize=7.5, fontweight="bold", color="#0d47a1")

    ax.annotate("", xy=(start_x + 9 * slot_w, 0.09), xytext=(start_x + 10 * slot_w, 0.09),
                arrowprops=dict(arrowstyle="<->", color="#455a64", lw=1.4))
    ax.text(start_x + 9.5 * slot_w, 0.065, "Guard\n(1 ms)",
            ha="center", va="center", fontsize=7.3, fontweight="bold", color="#37474f")

    plt.tight_layout(pad=0.2)
    path = os.path.join(OUT_DIR, "fig1_system_architecture.png")
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()
    print("Saved", path)


def make_fig2():
    fig, ax = plt.subplots(figsize=(11.5, 5.4), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.955, "Proposed GCL-D3QN Architecture & Threshold-Aware CNC Vectorized Coordination",
            ha="center", va="center", fontsize=11.8, fontweight="bold", color="#0d253f")

    # Stage 1: State & Global Context
    draw_box(ax, 0.02, 0.42, 0.18, 0.46, "", fc="#eef6fc", ec="#1565c0", lw=1.3, radius=0.015)
    ax.text(0.11, 0.85, "1. State Encoding", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#0d47a1")
    draw_box(ax, 0.035, 0.66, 0.15, 0.15,
             "Per-Device State s_m (6)\n[T_m, C_m, w_m, v_m,\nBacklog, GCL Rem.]",
             fc="#ffffff", ec="#1976d2", fontsize=7.3)
    draw_box(ax, 0.035, 0.54, 0.15, 0.095,
             "Global Mean Context (6)\nMean over all M iEDs",
             fc="#ffffff", ec="#1976d2", fontsize=7.3)
    draw_box(ax, 0.035, 0.44, 0.15, 0.075,
             "Device Pos. ID (1)\nNormalized m/(M-1)",
             fc="#ffffff", ec="#1976d2", fontsize=7.3)

    # Stage 2: Dueling Double Q-Network
    draw_box(ax, 0.24, 0.42, 0.30, 0.46, "", fc="#f3e5f5", ec="#6a1b9a", lw=1.4, radius=0.015)
    ax.text(0.39, 0.85, "2. Dueling Double Q-Network (D3QN)", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#4a148c")

    draw_box(ax, 0.255, 0.55, 0.105, 0.23,
             "Shared\nEncoder\n(13 -> 256\n-> 256)\nLayerNorm\n+ ReLU",
             fc="#ffffff", ec="#8e24aa", fontsize=7.4, bold=True)

    draw_box(ax, 0.39, 0.70, 0.135, 0.105,
             "Value Stream V(s)\n256 -> 128 -> 1",
             fc="#e1bee7", ec="#6a1b9a", fontsize=7.4, bold=True)
    draw_box(ax, 0.39, 0.555, 0.135, 0.115,
             "Advantage A(s, a)\n256 -> 128 -> 70\n(5 u x 7 slot x 2 EEE)",
             fc="#e1bee7", ec="#6a1b9a", fontsize=7.3, bold=True)
    draw_box(ax, 0.255, 0.44, 0.27, 0.085,
             "Q(s, a) = V(s) + [A(s, a) - mean(A)]\nDouble Q-Target + SmoothL1 + Replay Buffer",
             fc="#ffffff", ec="#6a1b9a", fontsize=7.2, bold=True, text_color="#4a148c")

    draw_arrow(ax, 0.20, 0.66, 0.255, 0.665, color="#1565c0", lw=1.6)
    draw_arrow(ax, 0.36, 0.70, 0.39, 0.75, color="#6a1b9a", lw=1.3)
    draw_arrow(ax, 0.36, 0.63, 0.39, 0.61, color="#6a1b9a", lw=1.3)

    # Stage 3: Threshold-Aware CNC Vectorized Coordinator
    draw_box(ax, 0.58, 0.34, 0.40, 0.54, "", fc="#e8f5e9", ec="#2e7d32", lw=1.5, radius=0.015)
    ax.text(0.78, 0.85, "3. Threshold-Aware CNC Vectorized Action Coordinator",
            ha="center", va="center", fontsize=8.4, fontweight="bold", color="#1b5e20")

    draw_box(ax, 0.60, 0.725, 0.36, 0.095,
             "(a) Tensor Pre-Computation (M x 4 x 7)\nCompute pkt_tx, base_wait, missed_gate, tau_local",
             fc="#ffffff", ec="#388e3c", fontsize=7.4)

    draw_box(ax, 0.60, 0.60, 0.36, 0.105,
             "(b) Priority-Deadline Ordering (lexsort)\nType 1 Threshold: tau_local > 0.85*w_m -> u=0.5 (Slot 0-1)\nElse Local u=0 with EEE Sleep (0.00% Type 1 Drop)",
             fc="#ffebee", ec="#c62828", fontsize=7.2, text_color="#b71c1c")

    draw_box(ax, 0.60, 0.47, 0.36, 0.11,
             "(c) Type 2/3 Critical Threshold & Slot Cursor\nPenalize: tau_tot > 0.95*w_m, gate miss, overflow, slot_counts\nReward: compact_bonus (<=0.96*w_m) & EEE sleep bonus",
             fc="#fffde7", ec="#f57f17", fontsize=7.2, text_color="#4e342e")

    draw_box(ax, 0.60, 0.36, 0.36, 0.09,
             "(d) Coordinated Joint Action & Cursor Update\nargmax Q_shaped -> (u_m*, s_m*, e_m*); update slot_cursor_ms",
             fc="#c8e6c9", ec="#1b5e20", fontsize=7.3, bold=True, text_color="#1b5e20")

    draw_arrow(ax, 0.54, 0.66, 0.60, 0.76, color="#2e7d32", lw=1.7)
    ax.text(0.562, 0.74, "Q-Grid\n(M,5,7,2)", ha="center", va="center", fontsize=6.8, fontweight="bold", color="#1b5e20")
    draw_arrow(ax, 0.78, 0.725, 0.78, 0.705, color="#2e7d32", lw=1.2)
    draw_arrow(ax, 0.78, 0.60, 0.78, 0.58, color="#2e7d32", lw=1.2)
    draw_arrow(ax, 0.78, 0.47, 0.78, 0.45, color="#2e7d32", lw=1.2)

    # Bottom feedback loop: Environment & Multi-Objective Reward
    draw_box(ax, 0.02, 0.06, 0.96, 0.21, "", fc="#fff8e1", ec="#ef6c00", lw=1.3, radius=0.015)
    ax.text(0.50, 0.24, "4. TSN-MEC Environment Step & Multi-Objective Cross-Layer Reward Feedback",
            ha="center", va="center", fontsize=8.6, fontweight="bold", color="#e65100")

    draw_box(ax, 0.04, 0.085, 0.28, 0.12,
             "Deadline Compliance & 10x Penalty\n-v_m*(tau - w_m)*10 if missed\n+v_m*(w_m - tau) if met",
             fc="#ffffff", ec="#f57c00", fontsize=7.3)
    draw_box(ax, 0.35, 0.085, 0.29, 0.12,
             "Latency, Jitter & TSN Shaping\n-tau_tot - gamma*Jitter\n+TSN compliance / -collision",
             fc="#ffffff", ec="#f57c00", fontsize=7.3)
    draw_box(ax, 0.67, 0.085, 0.29, 0.12,
             "Energy (DVFS+EEE) & Idle Bandwidth\n-alpha*E_tot + EEE_shaping\n+beta*Idle_GCL_Slot_Ratio",
             fc="#ffffff", ec="#f57c00", fontsize=7.3)

    draw_arrow(ax, 0.78, 0.34, 0.78, 0.27, color="#ef6c00", lw=1.6)
    draw_arrow(ax, 0.11, 0.27, 0.11, 0.42, color="#1565c0", lw=1.6)
    ax.text(0.06, 0.345, "Next State\nS_{t+1}", ha="center", va="center", fontsize=7.3, fontweight="bold", color="#0d47a1")

    plt.tight_layout(pad=0.2)
    path = os.path.join(OUT_DIR, "fig2_gcl_d3qn_framework.png")
    plt.savefig(path, dpi=300, bbox_inches="tight")
    plt.close()
    print("Saved", path)


if __name__ == "__main__":
    make_fig1()
    make_fig2()
