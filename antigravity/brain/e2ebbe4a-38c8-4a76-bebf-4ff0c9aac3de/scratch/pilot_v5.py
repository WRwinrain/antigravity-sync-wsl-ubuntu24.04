"""
Fast Pilot Experiment for v5 Architecture Candidates (isolated in scratch dir, zero workspace edits).

Tests 4 candidate designs against existing v3 (19-dim) and v4 (10-dim) results on identical seeds:
  1. 13d_10act_a40 : 13-dim Class-Aware Context, 10-action (u x e), alpha_coop=0.40 (pure Direction #1)
  2. 13d_10act_a00 : 13-dim Class-Aware Context, 10-action (u x e), alpha_coop=0.00 (check Coop ablation)
  3. 13d_5act_a15  : 13-dim Class-Aware Context, 5-action (u only, Det. EEE e=1), alpha_coop=0.15
  4. 13d_5act_a00  : 13-dim Class-Aware Context, 5-action (u only, Det. EEE e=1), alpha_coop=0.00

Scenarios:
  - default, heavy_vision, congested_edge, large_scale (2 seeds: 42, 100; 30 eval episodes each)
  - M=10 MINLP closed-loop (seed 42; 80 1-step snapshots & 5 40-step episodes)
"""

from __future__ import annotations

import json
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim

ROOT = Path("/home/winrain/projects/mynetsim")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.baselines import BenchmarkPolicy
from agents.cnc_coordinator import CNCSafetyCoordinator
from agents.d3qn_agent import D3QNAgent
from agents.replay_buffer import ReplayBuffer
from config import SystemConfig, build_config
from envs.tsn_edge_env import TSNEdgeOffloadingEnv
from utils.runner import evaluate_all_methods


class ClassAwareDuelingQNet(nn.Module):
    """
    13-dim Class-Aware Context Encoder:
      9-dim own state s_{t,m}
      + 3-dim same-cycle class-aware summary:
          c1: mean Type 2 normalized payload (instantaneous vision demand)
          c2: mean Type 2 normalized deadline * 5.0 (peer deadline pressure)
          c3: mean Type 1 normalized payload * 18.0 (same-cycle T1 shield / rho1=48 load)
      + 1-dim normalized position m/(M-1)
      = 13-dim input (zero constants, zero duplicates, zero cross-class deadline mixing)
    """

    def __init__(
        self,
        num_devices: int,
        state_dim_per_device: int = 9,
        hidden_dim: int = 256,
        num_actions: int = 10,
    ):
        super().__init__()
        self.num_devices = num_devices
        self.num_actions = num_actions
        input_dim = state_dim_per_device + 3 + 1  # 13

        denom = max(1, num_devices - 1)
        dev_pos = (
            torch.arange(num_devices, dtype=torch.float32)
            .div(float(denom))
            .view(1, num_devices, 1)
        )
        self.register_buffer("_dev_pos", dev_pos, persistent=False)

        self.feature_layer = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.ReLU(),
        )
        self.value_stream = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, 1),
        )
        self.advantage_stream = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, self.num_actions),
        )

    def forward(self, state: torch.Tensor) -> torch.Tensor:
        # state: (B, M, 9) normalized by STATE_NORM
        # state[..., 3] = v_m / 300: Type 1 = 1.0, Type 2 = 0.667, Type 3 = 0.333
        batch_size = state.size(0)
        dev_pos = self._dev_pos.expand(batch_size, -1, -1)

        v_norm = state[..., 3]
        mask_t1 = (v_norm > 0.85).float()
        mask_t2 = ((v_norm > 0.50) & (v_norm <= 0.85)).float()
        cnt_t1 = mask_t1.sum(dim=1, keepdim=True).clamp(min=1.0)
        cnt_t2 = mask_t2.sum(dim=1, keepdim=True).clamp(min=1.0)

        c1 = (state[..., 0] * mask_t2).sum(dim=1, keepdim=True) / cnt_t2
        c2 = ((state[..., 2] * mask_t2).sum(dim=1, keepdim=True) / cnt_t2) * 5.0
        c3 = ((state[..., 0] * mask_t1).sum(dim=1, keepdim=True) / cnt_t1) * 18.0
        ctx = torch.stack([c1, c2, c3], dim=-1).expand(-1, self.num_devices, -1)

        x = torch.cat([state, ctx, dev_pos], dim=-1)
        features = self.feature_layer(x)
        values = self.value_stream(features)
        advantages = self.advantage_stream(features)
        return values + (advantages - advantages.mean(dim=-1, keepdim=True))


class PilotD3QNAgent:
    """Supports both 10-action (u x e) and 5-action (u only, deterministic EEE e=1)."""

    STATE_NORM = D3QNAgent.STATE_NORM

    def __init__(
        self,
        config: SystemConfig,
        num_actions: int = 10,
        coop_reward_alpha: float = 0.40,
        use_shield_mask: bool = True,
    ):
        self.cfg = config
        self.M = config.num_devices
        self.num_actions = num_actions
        self.coop_reward_alpha = float(coop_reward_alpha)
        self.use_shield_mask = use_shield_mask
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        self.coordinator = CNCSafetyCoordinator(config)
        self.explore_rng = np.random.default_rng(config.seed + 777)

        self.est_net = ClassAwareDuelingQNet(self.M, num_actions=num_actions).to(self.device)
        self.target_net = ClassAwareDuelingQNet(self.M, num_actions=num_actions).to(self.device)
        self.target_net.load_state_dict(self.est_net.state_dict())
        self.target_net.eval()

        self.cpu_infer_net = ClassAwareDuelingQNet(self.M, num_actions=num_actions).to("cpu")
        self.cpu_infer_net.eval()
        self._cpu_synced = False

        self.optimizer = optim.Adam(self.est_net.parameters(), lr=config.lr)
        self.loss_fn = nn.SmoothL1Loss()
        self.memory = ReplayBuffer(config.buffer_capacity, seed=config.seed, num_actions=num_actions)
        self.epsilon = config.eps_start

    def normalize_state(self, state: np.ndarray) -> np.ndarray:
        return state / self.STATE_NORM

    def shape_cooperative_rewards(self, per_device_rewards: np.ndarray) -> np.ndarray:
        if self.coop_reward_alpha > 0.0:
            team_mean = float(np.mean(per_device_rewards))
            a = self.coop_reward_alpha
            return ((1.0 - a) * per_device_rewards + a * team_mean).astype(np.float32)
        return per_device_rewards.astype(np.float32)

    def compute_safety_masks(self, state: np.ndarray) -> np.ndarray:
        m10 = self.coordinator.compute_ctrl10_safety_masks(state)
        if self.num_actions == 10:
            return m10
        # 5-action: u_idx in {0..4}, e=1 always
        m5 = np.ones((self.M, 5), dtype=bool)
        for m in range(self.M):
            if not m10[m].all():
                m5[m] = False
                c10 = int(np.argmax(m10[m]))
                m5[m, c10 // 2] = True
        return m5

    def _coordinate_5act(
        self,
        state: np.ndarray,
        q5_np: Optional[np.ndarray],
        random_explore: bool = False,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """5-action (u_m only) + deterministic EEE (e_m = 1) + identical CNC shield & slot mapper."""
        pre = self.coordinator._precompute_cycle(state)
        env_act = np.zeros((self.M, 3), dtype=np.int32)
        act5 = np.zeros(self.M, dtype=np.int64)
        slot_cursor_ms = self.coordinator._slot_open_1d.copy()
        slot_counts = np.zeros(len(self.cfg.shared_slots), dtype=np.int32)

        for m in pre["order"]:
            deadline_ms = float(pre["deadlines"][m])
            if pre["is_type1"][m]:
                best_u = (
                    2
                    if (
                        pre["tau_full_local_all"][m] > deadline_ms * self.cfg.ctrl_threshold_ratio
                        or pre["backlogs"][m] > 1.0
                    )
                    else 0
                )
                act5[m] = best_u
                env_act[m] = [best_u, 0, 1]
                continue

            if random_explore:
                best_u = int(self.explore_rng.integers(0, 5))
            else:
                best_u = int(np.argmax(q5_np[m]))

            best_e = 1  # Deterministic IEEE 802.3az EEE enabled
            if best_u > 0:
                best_slots, _, best_eff_start, _, _, pkt_tx = (
                    self.coordinator._select_best_tsn_slots_for_u(
                        m, pre, slot_cursor_ms, slot_counts
                    )
                )
                best_s = int(best_slots[best_u - 1])
                slot_cursor_ms[best_s] = float(best_eff_start[best_u - 1]) + float(pkt_tx[best_u - 1])
                slot_counts[best_s] += 1
            else:
                best_s = 0

            act5[m] = best_u
            env_act[m] = [best_u, best_s, best_e]

        return env_act.reshape(-1), act5

    def select_action(self, state: np.ndarray, evaluate: bool = False) -> Tuple[np.ndarray, np.ndarray]:
        if (not evaluate) and (float(self.explore_rng.random()) < self.epsilon):
            if self.num_actions == 10:
                return self.coordinator.coordinate_factored_actions(
                    state, q_ctrl10_np=None, lambda_q=0.0, random_explore=True, rng=self.explore_rng
                )
            return self._coordinate_5act(state, q5_np=None, random_explore=True)

        norm_s = self.normalize_state(state)
        if evaluate:
            if not self._cpu_synced:
                self.cpu_infer_net.load_state_dict(self.est_net.state_dict())
                self._cpu_synced = True
            s_tensor = torch.from_numpy(norm_s).unsqueeze(0)
            with torch.no_grad():
                q_values = self.cpu_infer_net(s_tensor).squeeze(0).numpy()
        else:
            s_tensor = torch.as_tensor(norm_s, dtype=torch.float32, device=self.device).unsqueeze(0)
            with torch.no_grad():
                q_values = self.est_net(s_tensor).squeeze(0).cpu().numpy()

        if self.num_actions == 10:
            return self.coordinator.coordinate_factored_actions(
                state, q_ctrl10_np=q_values, lambda_q=1.0, random_explore=False
            )
        return self._coordinate_5act(state, q5_np=q_values, random_explore=False)

    def train_step(self) -> float:
        if len(self.memory) < self.cfg.batch_size:
            return 0.0
        self._cpu_synced = False
        states, actions, rewards, next_states, next_masks, dones = self.memory.sample(self.cfg.batch_size)
        s_batch = torch.as_tensor(self.normalize_state(states), dtype=torch.float32, device=self.device)
        a_batch = torch.as_tensor(actions, dtype=torch.long, device=self.device).unsqueeze(-1)
        r_batch = torch.as_tensor(rewards, dtype=torch.float32, device=self.device)
        ns_batch = torch.as_tensor(self.normalize_state(next_states), dtype=torch.float32, device=self.device)
        nm_batch = torch.as_tensor(next_masks, dtype=torch.bool, device=self.device)
        done_batch = torch.as_tensor(dones, dtype=torch.float32, device=self.device).unsqueeze(-1)

        q_pred = self.est_net(s_batch).gather(-1, a_batch).squeeze(-1)
        with torch.no_grad():
            neg_inf = torch.tensor(-1e9, dtype=torch.float32, device=self.device)
            q_next_est = self.est_net(ns_batch)
            if self.use_shield_mask:
                q_next_est = torch.where(nm_batch, q_next_est, neg_inf)
            best_next_actions = torch.argmax(q_next_est, dim=-1, keepdim=True)
            q_next_target = self.target_net(ns_batch).gather(-1, best_next_actions).squeeze(-1)
            q_target = r_batch + self.cfg.gamma * (1.0 - done_batch) * q_next_target

        loss = self.loss_fn(q_pred, q_target)
        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.est_net.parameters(), max_norm=5.0)
        self.optimizer.step()
        return float(loss.item())

    def decay_epsilon(self) -> None:
        self.epsilon = max(self.cfg.eps_end, self.epsilon * self.cfg.eps_decay)

    def update_target_network(self) -> None:
        self.target_net.load_state_dict(self.est_net.state_dict())


class PilotPolicy(BenchmarkPolicy):
    name = "Pilot"
    short_label = "Pilot"
    color = "#d32f2f"

    def __init__(self, agent: PilotD3QNAgent):
        self.agent = agent

    def get_action(self, state: np.ndarray, env: TSNEdgeOffloadingEnv):
        act, _ = self.agent.select_action(state, evaluate=True)
        return act, {"decoupled_fifo": False, "fixed_equal_edge": False}


def _set_seed(seed: int, threads: int = 2) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(threads)


def _train_pilot(cfg: SystemConfig, num_actions: int, alpha: float) -> PilotD3QNAgent:
    env = TSNEdgeOffloadingEnv(cfg)
    agent = PilotD3QNAgent(cfg, num_actions=num_actions, coop_reward_alpha=alpha, use_shield_mask=True)
    for ep in range(1, cfg.num_episodes + 1):
        state, _ = env.reset(seed=cfg.seed * 1000 + ep)
        for step_idx in range(1, cfg.max_steps_per_episode + 1):
            action_vec, act_idx = agent.select_action(state, evaluate=False)
            next_state, _, term, trunc, info = env.step(action_vec)
            done = term or trunc
            shaped_r = agent.shape_cooperative_rewards(info["per_device_rewards"])
            next_mask = agent.compute_safety_masks(next_state)
            agent.memory.push(state, act_idx, shaped_r, next_state, done, next_mask=next_mask)
            if step_idx % 2 == 0 or step_idx == cfg.max_steps_per_episode:
                agent.train_step()
            state = next_state
            if done:
                break
        agent.decay_epsilon()
        if ep % cfg.target_update_freq == 0:
            agent.update_target_network()
    return agent


def run_job(job: Tuple[str, str, int, int, int, float]) -> Dict[str, Any]:
    cfg_name, scenario, s_idx, seed, num_actions, alpha = job
    t0 = time.perf_counter()
    _set_seed(seed, threads=2)

    if scenario == "milp_m10":
        cfg = build_config("default", num_devices=10, f_edge_ghz=32.0, num_episodes=250, num_eval_episodes=10, seed=seed)
        agent = _train_pilot(cfg, num_actions=num_actions, alpha=alpha)
        pol = PilotPolicy(agent)

        # 80 1-step snapshots + 5 40-step episodes (exact same seeds as run_v4_full_pipeline!)
        r1s = []
        for si in range(80):
            env = TSNEdgeOffloadingEnv(cfg)
            st, _ = env.reset(seed=50000 + si)
            act, kw = pol.get_action(st, env)
            _, r, _, _, _ = env.step(act, **kw)
            r1s.append(r)

        ep_rs, ep_t1s, ep_t2s, ep_eqs = [], [], [], []
        for ei in range(5):
            env = TSNEdgeOffloadingEnv(cfg)
            st, _ = env.reset(seed=60000 + ei)
            rsum = 0.0
            t1s, t2s, eqs = [], [], []
            for _ in range(cfg.max_steps_per_episode):
                act, kw = pol.get_action(st, env)
                st, r, term, trunc, info = env.step(act, **kw)
                rsum += r
                t1s.append(info["miss_rate_type1"])
                t2s.append(info["miss_rate_type2"])
                eqs.append(info["mean_edge_queue_ms"])
                if term or trunc:
                    break
            ep_rs.append(rsum)
            ep_t1s.append(float(np.mean(t1s)))
            ep_t2s.append(float(np.mean(t2s)))
            ep_eqs.append(float(np.mean(eqs)))

        out = {
            "cfg": cfg_name,
            "scenario": "milp_m10",
            "seed": seed,
            "sec": round(time.perf_counter() - t0, 1),
            "step1_r": round(float(np.mean(r1s)), 4),
            "reward": round(float(np.mean(ep_rs)), 4),
            "t1_miss": round(float(np.mean(ep_t1s)), 4),
            "t2_miss": round(float(np.mean(ep_t2s)), 4),
            "edge_q": round(float(np.mean(ep_eqs)), 4),
        }
        print(
            f"  [DONE {out['sec']:5.1f}s] {cfg_name:14s} | milp_m10   s={seed:4d} | "
            f"1-step={out['step1_r']:+.4f}, 40-step R={out['reward']:+.2f}, T2M={out['t2_miss']:5.2f}%, EdgeQ={out['edge_q']:.2f}",
            flush=True,
        )
        return out

    eval_base = 10000 + s_idx * 100
    cfg = build_config(scenario, num_episodes=250, num_eval_episodes=30, seed=seed)
    agent = _train_pilot(cfg, num_actions=num_actions, alpha=alpha)
    res = evaluate_all_methods(cfg, [PilotPolicy(agent)], storage=None, eval_seed_base=eval_base)["Pilot"]
    out = {
        "cfg": cfg_name,
        "scenario": scenario,
        "seed": seed,
        "sec": round(time.perf_counter() - t0, 1),
        "reward": round(float(res["reward"]), 4),
        "t1_miss": round(float(res["miss_rate_type1"]), 4),
        "t2_miss": round(float(res["miss_rate_type2"]), 4),
        "t2_p99": round(float(res["t2_p99_lat_ms"]), 4),
        "t3_lat": round(float(res["t3_mean_lat_ms"]), 4),
        "edge_q": round(float(res["mean_edge_queue_ms"]), 4),
        "energy": round(float(res["total_energy_j"]), 5),
        "eee": round(float(res["eee_power_saving_pct"]), 2),
        "tsn": round(float(res["tsn_compliance_rate"]), 2),
    }
    print(
        f"  [DONE {out['sec']:5.1f}s] {cfg_name:14s} | {scenario:14s} s={seed:4d} | "
        f"R={out['reward']:+6.2f}, T2M={out['t2_miss']:5.2f}%, P99={out['t2_p99']:5.2f}, "
        f"E={out['energy']:.4f}, EEE={out['eee']:5.1f}%, T3={out['t3_lat']:.2f}",
        flush=True,
    )
    return out


def main() -> None:
    t_start = time.perf_counter()
    configs = [
        ("13d_10act_a40", 10, 0.40),
        ("13d_10act_a00", 10, 0.00),
        ("13d_5act_a15", 5, 0.15),
        ("13d_5act_a00", 5, 0.00),
    ]
    scenarios = ["default", "heavy_vision", "congested_edge", "large_scale"]
    pilot_seeds = [(0, 42), (1, 100)]

    jobs: List[Tuple[str, str, int, int, int, float]] = []
    for cfg_name, n_act, alpha in configs:
        jobs.append((cfg_name, "milp_m10", 0, 42, n_act, alpha))
        for sc in scenarios:
            for s_idx, seed in pilot_seeds:
                jobs.append((cfg_name, sc, s_idx, seed, n_act, alpha))

    import multiprocessing as mp
    print(f"Launching {len(jobs)} pilot jobs across 6 parallel workers (spawn)...", flush=True)
    results: List[Dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=6, mp_context=mp.get_context("spawn")) as ex:
        futs = [ex.submit(run_job, j) for j in jobs]
        for fut in as_completed(futs):
            results.append(fut.result())

    out_path = Path("/home/winrain/.gemini/antigravity/brain/e2ebbe4a-38c8-4a76-bebf-4ff0c9aac3de/scratch/pilot_v5_results.json")
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nALL {len(results)} pilot jobs finished in {time.perf_counter() - t_start:.1f}s -> {out_path}", flush=True)


if __name__ == "__main__":
    main()
