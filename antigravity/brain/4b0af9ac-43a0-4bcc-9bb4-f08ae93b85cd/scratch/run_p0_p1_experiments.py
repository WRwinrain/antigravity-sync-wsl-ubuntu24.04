"""
P0 & P1 Controlled Comparison Experiment Script
- P0: Decoupled (Best-Effort) after fixing channel_free_time_ms = 0.0 across all 5 scenarios
- P1-1: Feasible-First Shielding (barrier penalty on deadline_over > 0 / infeasible) vs Current GCL-D3QN vs CNC-Only
- P1-2: Model Mismatch / Edge Uncertainty Robustness (CNC-Only vs GCL-D3QN under nominal model mismatch)
- P1-3: Normalized Deadline Margin Reward (v_m * (w_m - tau) / w_m * 10) vs Current Reward
"""
import os, sys, time, random
sys.path.insert(0, "/home/winrain/projects/mynetsim")

import numpy as np
import torch

from config import build_config, SCENARIO_PRESETS
from envs.tsn_edge_env import TSNEdgeOffloadingEnv
from agents.d3qn_agent import D3QNAgent
from agents.baselines import DecoupledBestEffortPolicy, CNCOnlyPolicy, GCLD3QNPolicy


def set_seed(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(1)


def evaluate_policy(cfg, policy, env_cls=TSNEdgeOffloadingEnv, env_kwargs=None, num_eval=30):
    env_kwargs = env_kwargs or {}
    env = env_cls(cfg, **env_kwargs)
    rewards, miss, t1_miss, t2_miss, lat, p99, jit, energy, tsn_c, coll, infers = (
        [], [], [], [], [], [], [], [], [], [], []
    )
    for ep in range(1, num_eval + 1):
        state, _ = env.reset(seed=10000 + ep)
        ep_r = 0.0
        for _ in range(cfg.max_steps_per_episode):
            t0 = time.perf_counter()
            act, kw = policy.get_action(state, env)
            infers.append((time.perf_counter() - t0) * 1000.0)
            state, r, term, trunc, info = env.step(act, **kw)
            ep_r += r
            miss.append(info["deadline_miss_rate"])
            t1_miss.append(info["miss_rate_type1"])
            t2_miss.append(info["miss_rate_type2"])
            lat.append(info["mean_latency_ms"])
            p99.append(info["p99_latency_ms"])
            jit.append(info["latency_jitter_ms"])
            energy.append(info["total_energy_j"])
            tsn_c.append(info["tsn_compliance_rate"])
            coll.append(info["slot_collision_rate"])
            if term or trunc:
                break
        rewards.append(ep_r)
    return {
        "reward": float(np.mean(rewards)),
        "miss": float(np.mean(miss)),
        "t1_miss": float(np.mean(t1_miss)),
        "t2_miss": float(np.mean(t2_miss)),
        "lat": float(np.mean(lat)),
        "p99": float(np.mean(p99)),
        "jit": float(np.mean(jit)),
        "energy": float(np.mean(energy)),
        "tsn_comp": float(np.mean(tsn_c)),
        "coll": float(np.mean(coll)),
        "infer_ms": float(np.mean(infers)),
    }


def fmt(res):
    return (
        f"Rew={res['reward']:8.2f} | Miss={res['miss']:5.2f}% (T1={res['t1_miss']:5.2f}%, T2={res['t2_miss']:5.2f}%) | "
        f"Lat={res['lat']:5.2f}ms | P99={res['p99']:5.2f}ms | Jit={res['jit']:4.2f}ms | "
        f"E={res['energy']:.4f}J | TSN={res['tsn_comp']:5.2f}% | Coll={res['coll']:5.2f}% | Inf={res['infer_ms']:.2f}ms"
    )


# ==============================================================================
# P0: Check Decoupled (Best-Effort) after bug fix across all 5 scenarios
# ==============================================================================
print("\n" + "=" * 110)
print("[P0] Decoupled (Best-Effort) After Bug Fix (channel_free_time_ms = 0.0)")
print("=" * 110)
for sc in ["default", "heavy_vision", "strict_deadline", "congested_edge", "large_scale"]:
    cfg = build_config(sc)
    res = evaluate_policy(cfg, DecoupledBestEffortPolicy())
    print(f"  {sc:<16}: {fmt(res)}")


# ==============================================================================
# P1-1: Feasible-First Shielding Agent Subclass
# ==============================================================================
class FeasibleFirstD3QNAgent(D3QNAgent):
    """P1-1: Hard barrier on deadline_over > 0 so Q-guidance never sacrifices deadline feasibility."""
    def _coordinate_joint_actions(self, state: np.ndarray, q_values_np: np.ndarray) -> np.ndarray:
        q_raw = q_values_np.reshape(self.M, 5, 7, 2)
        q_mean = q_raw.mean(axis=(1, 2, 3), keepdims=True)
        q_std = q_raw.std(axis=(1, 2, 3), keepdims=True)
        q_grid = np.where(
            q_std > 1e-6,
            1.5 * np.clip((q_raw - q_mean) / np.maximum(q_std, 1e-6), -2.5, 2.5),
            0.0,
        ).astype(np.float32)
        joint_indices = np.zeros(self.M, dtype=np.int64)

        payloads = state[:, 0]
        cycles = state[:, 1]
        deadlines = state[:, 2]
        priorities = state[:, 3]
        backlogs = state[:, 4]
        rem_open = state[:, 5]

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

        p_col = payloads[:, None, None]
        b_col = backlogs[:, None, None]
        a_col = arrivals_ms[:, None, None]
        mc_col = total_mcycles_all[:, None, None]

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
            35.0 + 6.0 * (tau_full_local_all[over_local_mask] - deadlines[over_local_mask] * 0.94)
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
                if tau_full_local_all[m] > deadline_ms * 0.85 or backlogs[m] > 1.0:
                    best_u = 2
                else:
                    best_u = 0
                best_s = int(np.argmax(q_m[best_u, :, 1]))
                best_e = 1
                chosen_w = (0.25 * best_u) * float(total_mcycles_all[m]) * float(prio_factors[m])
                running_edge_weight_sum = other_weight_sum + chosen_w
                joint_indices[m] = int(best_u * 14 + best_s * 2 + best_e)
                continue

            urgency = max(1.0, 22.0 - deadline_ms) / 10.0
            pkt_tx_m = pkt_tx_ms_all[m]
            missed_m = missed_gate_all[m]
            open_arr_m = open_or_arr_all[m]
            w_m_vec = w_m_all[m]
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

            # Feasible-First step barrier (+10.0) when deadline threshold is exceeded
            deadline_barrier = np.where(deadline_over_mat > 1e-4, 10.0, 0.0)

            compact_bonus = np.where(
                (~infeasible) & (tau_tot_mat <= deadline_ms * 0.96),
                2.8 * (1.0 - 0.35 * u_1d[:, None]) + 1.5 * np.maximum(0.0, 1.0 - pkt_tx_m),
                0.0,
            )

            penalty = (
                0.22 * urgency * tau_tot_mat
                + deadline_barrier
                + 18.0 * urgency * deadline_over_mat
                + np.where(infeasible, 12.0 + 6.0 * overflow_ms, 0.0)
                + (5.5 * slot_counts)[None, :]
                - compact_bonus
            )

            q_m[1:5, :, :] -= penalty[:, :, None]
            q_m[1:5, :, 1] += np.where(tau_tot_mat + 0.03 <= deadline_ms, 2.5, -3.0)

            flat_best = int(np.argmax(q_m))
            best_u = flat_best // 14
            rem = flat_best % 14
            best_s = rem // 2

            chosen_u_val = 0.25 * float(best_u)
            running_edge_weight_sum = (
                other_weight_sum + chosen_u_val * float(total_mcycles_all[m]) * float(prio_factors[m])
            )

            if best_u > 0:
                tx_ms = float(pkt_tx_m[best_u - 1, 0])
                e_start = float(eff_start[best_u - 1, best_s])
                slot_cursor_ms[best_s] = e_start + tx_ms
                slot_counts[best_s] += 1

            joint_indices[m] = flat_best

        return joint_indices


def train_agent(cfg, agent_cls=D3QNAgent, env_cls=TSNEdgeOffloadingEnv, env_kwargs=None, episodes=500):
    set_seed(cfg.seed)
    env_kwargs = env_kwargs or {}
    env = env_cls(cfg, **env_kwargs)
    agent = agent_cls(cfg, use_double=True, use_dueling=True, use_gcl_coord=True)
    for ep in range(1, episodes + 1):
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


print("\n" + "=" * 110)
print("[P1-1] Feasible-First Shielding Comparison (default, heavy_vision, strict_deadline, congested_edge, large_scale)")
print("=" * 110)
for sc in ["default", "heavy_vision", "strict_deadline", "congested_edge", "large_scale"]:
    cfg = build_config(sc)
    ag_orig = train_agent(cfg, D3QNAgent, episodes=350)
    ag_p11 = train_agent(cfg, FeasibleFirstD3QNAgent, episodes=350)
    r_cnc = evaluate_policy(cfg, CNCOnlyPolicy(ag_orig))
    r_orig = evaluate_policy(cfg, GCLD3QNPolicy(ag_orig))
    r_cnc_p11 = evaluate_policy(cfg, CNCOnlyPolicy(ag_p11))
    r_p11 = evaluate_policy(cfg, GCLD3QNPolicy(ag_p11))
    print(f"\n--- Scenario: {sc} ---")
    print(f"  CNC-Only (Orig) : {fmt(r_cnc)}")
    print(f"  GCL-D3QN (Orig) : {fmt(r_orig)}")
    print(f"  CNC-Only (P1-1) : {fmt(r_cnc_p11)}")
    print(f"  GCL-D3QN (P1-1) : {fmt(r_p11)}")


# ==============================================================================
# P1-2: Model Mismatch / Edge Uncertainty Environment
# ==============================================================================
class UncertainEdgeEnv(TSNEdgeOffloadingEnv):
    """
    Simulates realistic model mismatch where actual edge effective capacity fluctuates
    dynamically (background co-located workloads: 0.65x ~ 1.00x of nominal F_edge,
    temporally correlated via AR(1)/Markov regime) unbeknownst to the static CNC formula.
    """
    def __init__(self, config, edge_scale_low=0.65, edge_scale_high=1.00):
        super().__init__(config)
        self.nominal_f_edge = config.f_edge_ghz
        self.edge_scale_low = edge_scale_low
        self.edge_scale_high = edge_scale_high
        self._load_state = 0.85

    def reset(self, *, seed=None, options=None):
        obs, info = super().reset(seed=seed, options=options)
        self._load_state = 0.85
        return obs, info

    def step(self, action, decoupled_fifo=False, fixed_equal_edge=False):
        # Correlated fluctuation of effective edge capacity (unseen by static CNC nominal F_edge)
        # e.g., background inference load steals 0~35% of edge CPU
        shock = float(self.rng.normal(0.0, 0.08))
        self._load_state = float(np.clip(0.7 * self._load_state + 0.3 * 0.80 + shock, self.edge_scale_low, self.edge_scale_high))
        self.cfg.f_edge_ghz = self.nominal_f_edge * self._load_state
        try:
            return super().step(action, decoupled_fifo=decoupled_fifo, fixed_equal_edge=fixed_equal_edge)
        finally:
            self.cfg.f_edge_ghz = self.nominal_f_edge


print("\n" + "=" * 110)
print("[P1-2] Model Mismatch / Dynamic Edge Uncertainty Robustness (default, F_edge_actual in [0.65x, 1.0x])")
print("=" * 110)
cfg_unc = build_config("default")
ag_unc = train_agent(cfg_unc, D3QNAgent, env_cls=UncertainEdgeEnv, episodes=350)
ag_unc_p11 = train_agent(cfg_unc, FeasibleFirstD3QNAgent, env_cls=UncertainEdgeEnv, episodes=350)
print(f"  CNC-Only (Orig) : {fmt(evaluate_policy(cfg_unc, CNCOnlyPolicy(ag_unc), env_cls=UncertainEdgeEnv))}")
print(f"  GCL-D3QN (Orig) : {fmt(evaluate_policy(cfg_unc, GCLD3QNPolicy(ag_unc), env_cls=UncertainEdgeEnv))}")
print(f"  CNC-Only (P1-1) : {fmt(evaluate_policy(cfg_unc, CNCOnlyPolicy(ag_unc_p11), env_cls=UncertainEdgeEnv))}")
print(f"  GCL-D3QN (P1-1) : {fmt(evaluate_policy(cfg_unc, GCLD3QNPolicy(ag_unc_p11), env_cls=UncertainEdgeEnv))}")


# ==============================================================================
# P1-3: Normalized Deadline Margin Reward
# ==============================================================================
class NormalizedRewardEnv(TSNEdgeOffloadingEnv):
    """P1-3: Normalize deadline margin by w_m so Type 1 > Type 2 > Type 3 strictly holds."""
    def step(self, action, decoupled_fifo=False, fixed_equal_edge=False):
        obs, _, term, trunc, info = super().step(action, decoupled_fifo=decoupled_fifo, fixed_equal_edge=fixed_equal_edge)
        # Recompute per-device rewards with w_m-normalized margin
        new_rewards = np.zeros(self.M, dtype=np.float32)
        for m, rec in enumerate(info["device_step_records"]):
            tau_tot = rec["tau_total_ms"]
            w_m = rec["deadline_ms"]
            v_m = rec["priority_weight"]
            e_total = rec["e_total_j"]
            jitter_m = rec["jitter_ms"]
            u_m = rec["offload_ratio_u"]
            is_comp = rec["tsn_slot_compliant"]
            missed = rec["deadline_missed"]
            # Recover approximate shaping from original reward by recomputing penalty diff
            old_pen = -v_m * (w_m - tau_tot) if tau_tot <= w_m else v_m * (tau_tot - w_m) * 10.0
            new_pen = -v_m * ((w_m - tau_tot) / w_m) * 10.0 if tau_tot <= w_m else v_m * ((tau_tot - w_m) / w_m) * 100.0
            old_raw = rec["scaled_reward"] / self.cfg.reward_scale
            new_raw = old_raw + old_pen - new_pen
            new_rewards[m] = new_raw * self.cfg.reward_scale
        info["per_device_rewards"] = new_rewards
        return obs, float(np.mean(new_rewards)), term, trunc, info


print("\n" + "=" * 110)
print("[P1-3] Normalized Deadline Margin Reward (default & strict_deadline)")
print("=" * 110)
for sc in ["default", "strict_deadline"]:
    cfg = build_config(sc)
    ag_p13 = train_agent(cfg, FeasibleFirstD3QNAgent, env_cls=NormalizedRewardEnv, episodes=350)
    r_cnc_13 = evaluate_policy(cfg, CNCOnlyPolicy(ag_p13), env_cls=NormalizedRewardEnv)
    r_d3qn_13 = evaluate_policy(cfg, GCLD3QNPolicy(ag_p13), env_cls=NormalizedRewardEnv)
    print(f"\n--- Scenario: {sc} (P1-3 Normalized Reward + P1-1) ---")
    print(f"  CNC-Only : {fmt(r_cnc_13)}")
    print(f"  GCL-D3QN : {fmt(r_d3qn_13)}")
