"""
P0 Exact Re-measurement Script:
1) Fixed Decoupled (Best-Effort) across all 5 scenarios (30 eval episodes, mean +- std)
2) Table 9 theta_ctrl sensitivity for actual GCL-D3QN (default & strict_deadline, 500 ep seed=42)
3) Full paired t-test p-values from latest 20261207 episode CSVs
"""
import sys, json, random, csv, math
from pathlib import Path
sys.path.insert(0, "/home/winrain/projects/mynetsim")

import numpy as np
import torch

from config import build_config
from envs.tsn_edge_env import TSNEdgeOffloadingEnv
from agents.d3qn_agent import D3QNAgent
from agents.baselines import DecoupledBestEffortPolicy, GCLD3QNPolicy


def set_seed(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(1)


def eval_policy_stats(cfg, policy, num_eval=30):
    env = TSNEdgeOffloadingEnv(cfg)
    ep_rows = []
    for ep in range(1, num_eval + 1):
        state, _ = env.reset(seed=10000 + ep)
        ep_r = 0.0
        acc = {k: [] for k in [
            "deadline_miss_rate", "miss_rate_type1", "miss_rate_type2", "miss_rate_type3",
            "mean_latency_ms", "p99_latency_ms", "latency_jitter_ms", "type1_jitter_ms",
            "tsn_compliance_rate", "slot_collision_rate", "total_energy_j", "eee_power_saving_pct",
            "network_idle_resource_pct"
        ]}
        for _ in range(cfg.max_steps_per_episode):
            act, kw = policy.get_action(state, env)
            state, r, term, trunc, info = env.step(act, **kw)
            ep_r += r
            for k in acc:
                acc[k].append(float(info[k]))
            if term or trunc:
                break
        row = {"reward": ep_r}
        for k in acc:
            row[k] = float(np.mean(acc[k]))
        ep_rows.append(row)

    out = {}
    for k in ep_rows[0]:
        vals = np.array([r[k] for r in ep_rows], dtype=np.float64)
        out[k] = {"mean": float(np.mean(vals)), "std": float(np.std(vals, ddof=1))}
    return out


# 1) Fixed Decoupled (Best-Effort) across all 5 scenarios
print("=== [1] Fixed Decoupled (Best-Effort) 5 Scenarios (30 eval eps, mean +- std) ===", flush=True)
decoupled_results = {}
for sc in ["default", "heavy_vision", "strict_deadline", "congested_edge", "large_scale"]:
    cfg = build_config(sc)
    st = eval_policy_stats(cfg, DecoupledBestEffortPolicy(), num_eval=30)
    decoupled_results[sc] = st
    print(
        f"{sc:<16} | Rew={st['reward']['mean']:8.2f}+-{st['reward']['std']:5.1f} | "
        f"Miss={st['deadline_miss_rate']['mean']:5.2f}+-{st['deadline_miss_rate']['std']:4.2f}% "
        f"(T1={st['miss_rate_type1']['mean']:5.1f}, T2={st['miss_rate_type2']['mean']:5.2f}) | "
        f"Lat={st['mean_latency_ms']['mean']:5.2f}+-{st['mean_latency_ms']['std']:4.2f} | "
        f"P99={st['p99_latency_ms']['mean']:5.2f} | Jit={st['latency_jitter_ms']['mean']:4.2f} | "
        f"T1Jit={st['type1_jitter_ms']['mean']:4.2f} | TSN={st['tsn_compliance_rate']['mean']:5.2f}% | "
        f"Coll={st['slot_collision_rate']['mean']:5.2f}% | E={st['total_energy_j']['mean']:.4f}J",
        flush=True,
    )


# 2) Table 9: theta_ctrl sensitivity on actual trained GCL-D3QN (500 ep, seed=42)
class ThetaCtrlD3QNAgent(D3QNAgent):
    def __init__(self, *args, theta_ctrl=0.85, **kwargs):
        super().__init__(*args, **kwargs)
        self.theta_ctrl = theta_ctrl

    def _coordinate_joint_actions(self, state: np.ndarray, q_values_np: np.ndarray) -> np.ndarray:
        # Identical to D3QNAgent._coordinate_joint_actions except 0.85 -> self.theta_ctrl
        q_raw = q_values_np.reshape(self.M, 5, 7, 2)
        q_mean = q_raw.mean(axis=(1, 2, 3), keepdims=True)
        q_std = q_raw.std(axis=(1, 2, 3), keepdims=True)
        q_grid = np.where(
            q_std > 1e-6,
            1.5 * np.clip((q_raw - q_mean) / np.maximum(q_std, 1e-6), -2.5, 2.5),
            0.0,
        ).astype(np.float32)
        joint_indices = np.zeros(self.M, dtype=np.int64)

        payloads, cycles, deadlines, priorities, backlogs, rem_open = (
            state[:, 0], state[:, 1], state[:, 2], state[:, 3], state[:, 4], state[:, 5]
        )
        is_type1 = priorities >= 250.0
        arrivals_ms = np.where(
            is_type1,
            np.maximum(0.0, self._shared_start_ms - rem_open),
            np.maximum(0.0, self._shared_end_ms - rem_open),
        )
        total_mcycles_all = payloads * cycles
        tau_full_local_all = total_mcycles_all / self.cfg.f_local_ghz
        prio_factors = np.where(is_type1, 48.0, np.where(priorities >= 150.0, 2.5, 1.0)).astype(np.float32)

        default_u = np.where(is_type1, 0.35, np.where(priorities >= 150.0, 0.65, 0.25))
        default_weights = default_u * total_mcycles_all * prio_factors
        running_edge_weight_sum = float(np.sum(default_weights)) + 1e-5

        p_col, b_col, a_col, mc_col = (
            payloads[:, None, None], backlogs[:, None, None], arrivals_ms[:, None, None], total_mcycles_all[:, None, None]
        )
        offloaded_kb_all = self._u_vals * p_col + 0.1 * b_col
        pkt_tx_ms_all = offloaded_kb_all / self._link_rate_kb_per_ms
        tau_local_all = ((1.0 - self._u_vals) * mc_col) / self.cfg.f_local_ghz
        w_m_all = (self._u_vals * mc_col) * prio_factors[:, None, None]

        missed_gate_all = (a_col > self._slot_open_ms) & ((a_col + pkt_tx_ms_all) > (self._slot_close_ms + 1e-4))
        open_or_arr_all = np.maximum(self._slot_open_ms, a_col)
        base_wait_all = np.where(
            a_col <= self._slot_open_ms,
            self._slot_open_ms - a_col,
            np.where(~missed_gate_all, 0.0, (self.cfg.t_cycle_ms - a_col) + self._slot_open_ms),
        )

        over_local_mask = tau_full_local_all > (deadlines * 0.94)
        q_grid[over_local_mask, 0, :, :] -= (
            25.0 + 6.0 * (tau_full_local_all[over_local_mask] - deadlines[over_local_mask] * 0.94)
        )[:, None, None]
        q_grid[~over_local_mask, 0, :, 1] += 3.0

        order = np.lexsort((arrivals_ms, deadlines, -priorities))
        slot_cursor_ms = self._slot_open_ms[0, 0].copy()
        slot_counts = np.zeros(len(self.cfg.shared_slots), dtype=np.int32)
        slot_close_1d = self._slot_close_ms[0, 0]
        u_1d = self._u_vals[0, :, 0]

        for m in order:
            q_m = q_grid[m]
            deadline_ms = float(deadlines[m])
            other_weight_sum = max(1e-4, running_edge_weight_sum - float(default_weights[m]))

            if is_type1[m]:
                if tau_full_local_all[m] > deadline_ms * self.theta_ctrl or backlogs[m] > 1.0:
                    best_u = 2
                else:
                    best_u = 0
                best_s = int(np.argmax(q_m[best_u, :, 1]))
                chosen_w = (0.25 * best_u) * float(total_mcycles_all[m]) * float(prio_factors[m])
                running_edge_weight_sum = other_weight_sum + chosen_w
                joint_indices[m] = int(best_u * 14 + best_s * 2 + 1)
                continue

            urgency = max(1.0, 22.0 - deadline_ms) / 10.0
            pkt_tx_m, missed_m, open_arr_m, w_m_vec = (
                pkt_tx_ms_all[m], missed_gate_all[m], open_or_arr_all[m], w_m_all[m]
            )
            tau_edge_vec = (u_1d[:, None] * float(total_mcycles_all[m])) / np.maximum(
                1e-4, self.cfg.f_edge_ghz * (w_m_vec / (other_weight_sum + w_m_vec))
            )
            eff_start = np.where(missed_m, slot_cursor_ms, np.maximum(slot_cursor_ms, open_arr_m))
            overflow_ms = np.maximum(0.0, (eff_start + pkt_tx_m) - slot_close_1d)
            intra_wait = np.maximum(0.0, slot_cursor_ms - open_arr_m)
            tot_wait = base_wait_all[m] + intra_wait + overflow_ms * 1.5
            tau_tot_mat = np.maximum(
                tau_local_all[m], tot_wait + pkt_tx_m + self.cfg.prop_delay_ms + tau_edge_vec
            )
            deadline_over_mat = np.maximum(0.0, tau_tot_mat - deadline_ms * 0.95)
            infeasible = missed_m | (overflow_ms > 1e-4)
            compact_bonus = np.where(
                (~infeasible) & (tau_tot_mat <= deadline_ms * 0.96),
                2.8 * (1.0 - 0.35 * u_1d[:, None]) + 1.5 * np.maximum(0.0, 1.0 - pkt_tx_m),
                0.0,
            )
            penalty = (
                0.22 * urgency * tau_tot_mat
                + 18.0 * urgency * deadline_over_mat
                + np.where(infeasible, 8.0 + 6.0 * overflow_ms, 0.0)
                + (4.5 * slot_counts)[None, :]
                - compact_bonus
            )
            q_m[1:5, :, :] -= penalty[:, :, None]
            q_m[1:5, :, 1] += np.where(tau_tot_mat + 0.03 <= deadline_ms, 2.5, -3.0)

            flat_best = int(np.argmax(q_m))
            best_u = flat_best // 14
            best_s = (flat_best % 14) // 2
            chosen_u_val = 0.25 * float(best_u)
            running_edge_weight_sum = (
                other_weight_sum + chosen_u_val * float(total_mcycles_all[m]) * float(prio_factors[m])
            )
            if best_u > 0:
                slot_cursor_ms[best_s] = float(eff_start[best_u - 1, best_s]) + float(pkt_tx_m[best_u - 1, 0])
                slot_counts[best_s] += 1
            joint_indices[m] = flat_best
        return joint_indices


def train_full(cfg):
    set_seed(cfg.seed)
    env = TSNEdgeOffloadingEnv(cfg)
    agent = ThetaCtrlD3QNAgent(cfg, use_double=True, use_dueling=True, use_gcl_coord=True, theta_ctrl=0.85)
    for ep in range(1, cfg.num_episodes + 1):
        state, _ = env.reset(seed=cfg.seed + ep)
        for step_idx in range(1, cfg.max_steps_per_episode + 1):
            act, jidx = agent.select_action(state, evaluate=False)
            ns, r, term, trunc, info = env.step(act)
            agent.memory.push(state, jidx, info["per_device_rewards"], ns, term or trunc)
            if step_idx % 4 == 0 or step_idx == cfg.max_steps_per_episode:
                agent.train_step()
            state = ns
            if term or trunc:
                break
        agent.decay_epsilon()
        if ep % cfg.target_update_freq == 0:
            agent.update_target_network()
    return agent


print("\n=== [2] Table 9 theta_ctrl Sensitivity on Actual GCL-D3QN (500 ep, seed=42) ===", flush=True)
theta_results = {}
for sc in ["default", "strict_deadline"]:
    cfg = build_config(sc)
    ag = train_full(cfg)
    theta_results[sc] = {}
    print(f"--- {sc} ---", flush=True)
    for th in [0.65, 0.75, 0.85, 0.95, 1.05, 1.15]:
        ag.theta_ctrl = th
        st = eval_policy_stats(cfg, GCLD3QNPolicy(ag), num_eval=30)
        theta_results[sc][str(th)] = st
        print(
            f"  theta={th:.2f} | All={st['deadline_miss_rate']['mean']:5.2f}% | "
            f"T1={st['miss_rate_type1']['mean']:5.2f}% | T2={st['miss_rate_type2']['mean']:5.2f}% | "
            f"Rew={st['reward']['mean']:7.2f} | Lat={st['mean_latency_ms']['mean']:5.2f}ms | Jit={st['latency_jitter_ms']['mean']:4.2f}ms",
            flush=True,
        )

# 3) Save JSON summary
out_json = "/home/winrain/.gemini/antigravity/brain/4b0af9ac-43a0-4bcc-9bb4-f08ae93b85cd/scratch/p0_remeasure_results.json"
with open(out_json, "w") as f:
    json.dump({"decoupled": decoupled_results, "theta_ctrl": theta_results}, f, indent=2)
print(f"\nSaved to {out_json}", flush=True)
