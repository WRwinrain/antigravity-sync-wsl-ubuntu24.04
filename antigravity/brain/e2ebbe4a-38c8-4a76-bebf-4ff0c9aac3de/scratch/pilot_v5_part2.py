"""
Option A Verification Pilot (isolated in scratch dir, zero workspace edits).

Verifies remaining ablation & scenario questions for the winning candidate 13d_5act_a15:
  1. 10d_5act_a15        (w/o Class-Aware Context under 5-action, alpha=0.15):
                         default, heavy_vision, congested_edge, large_scale, strict_deadline (seeds 42, 100) + milp_m10 (seed 42)
  2. 13d_5act_a15_nomask (w/o Shielded Mask under 13-dim 5-action, alpha=0.15):
                         default, congested_edge (seeds 42, 100)
  3. 13d_5act_a15        on strict_deadline (seeds 42, 100)
  4. 13d_5act_ppo        (identical 13-dim 5-action GCL-PPO) on default & congested_edge (seed 42)
"""

from __future__ import annotations

import json
import multiprocessing as mp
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
from agents.networks import DuelingQNetwork
from agents.replay_buffer import ReplayBuffer
from config import SystemConfig, build_config
from envs.tsn_edge_env import TSNEdgeOffloadingEnv
from utils.runner import evaluate_all_methods

# Reuse ClassAwareDuelingQNet from pilot_v5
SCRATCH = Path("/home/winrain/.gemini/antigravity/brain/e2ebbe4a-38c8-4a76-bebf-4ff0c9aac3de/scratch")
sys.path.insert(0, str(SCRATCH))
from pilot_v5 import ClassAwareDuelingQNet, PilotD3QNAgent, PilotPolicy


class Flexible5ActD3QNAgent(PilotD3QNAgent):
    """Extends PilotD3QNAgent to support encoder_mode in {'13d', '10d'} and use_shield_mask toggle."""

    def __init__(
        self,
        config: SystemConfig,
        encoder_mode: str = "13d",
        coop_reward_alpha: float = 0.15,
        use_shield_mask: bool = True,
    ):
        self.cfg = config
        self.M = config.num_devices
        self.num_actions = 5
        self.encoder_mode = encoder_mode
        self.coop_reward_alpha = float(coop_reward_alpha)
        self.use_shield_mask = use_shield_mask
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        self.coordinator = CNCSafetyCoordinator(config)
        self.explore_rng = np.random.default_rng(config.seed + 777)

        def _make_net() -> nn.Module:
            if encoder_mode == "13d":
                return ClassAwareDuelingQNet(self.M, num_actions=5)
            return DuelingQNetwork(
                self.M, state_dim_per_device=9, hidden_dim=256, dueling=True, num_actions=5, use_global_context=False
            )

        self.est_net = _make_net().to(self.device)
        self.target_net = _make_net().to(self.device)
        self.target_net.load_state_dict(self.est_net.state_dict())
        self.target_net.eval()

        self.cpu_infer_net = _make_net().to("cpu")
        self.cpu_infer_net.eval()
        self._cpu_synced = False

        self.optimizer = optim.Adam(self.est_net.parameters(), lr=config.lr)
        self.loss_fn = nn.SmoothL1Loss()
        self.memory = ReplayBuffer(config.buffer_capacity, seed=config.seed, num_actions=5)
        self.epsilon = config.eps_start


class ClassAware5ActActorCritic(nn.Module):
    """13-dim Class-Aware Context Actor-Critic (5 actions) for fair GCL-PPO comparison."""

    def __init__(self, num_devices: int, hidden_dim: int = 256, num_actions: int = 5):
        super().__init__()
        self.num_devices = num_devices
        self.num_actions = num_actions
        input_dim = 13

        denom = max(1, num_devices - 1)
        dev_pos = torch.arange(num_devices, dtype=torch.float32).div(float(denom)).view(1, num_devices, 1)
        self.register_buffer("_dev_pos", dev_pos, persistent=False)

        self.actor_encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim), nn.LayerNorm(hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim), nn.LayerNorm(hidden_dim), nn.ReLU(),
        )
        self.actor_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2), nn.ReLU(), nn.Linear(hidden_dim // 2, num_actions)
        )
        self.critic_encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim), nn.LayerNorm(hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim), nn.LayerNorm(hidden_dim), nn.ReLU(),
        )
        self.critic_head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2), nn.ReLU(), nn.Linear(hidden_dim // 2, 1)
        )

    def _build_x(self, state: torch.Tensor) -> torch.Tensor:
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
        return torch.cat([state, ctx, dev_pos], dim=-1)

    def forward(self, state: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        x = self._build_x(state)
        return self.actor_head(self.actor_encoder(x)), self.critic_head(self.critic_encoder(x)).squeeze(-1)


class Pilot5ActPPOAgent:
    """Identical 13-dim 5-action Action-Masked GCL-PPO with alpha_coop=0.15."""

    def __init__(self, config: SystemConfig, coop_reward_alpha: float = 0.15):
        self.cfg = config
        self.M = config.num_devices
        self.coop_reward_alpha = coop_reward_alpha
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.coordinator = CNCSafetyCoordinator(config)
        self.rng = np.random.default_rng(config.seed + 999)

        self.net = ClassAware5ActActorCritic(self.M, num_actions=5).to(self.device)
        with torch.no_grad():
            self.net.actor_head[-1].weight.mul_(0.1)
            self.net.actor_head[-1].bias.zero_()
        self.cpu_net = ClassAware5ActActorCritic(self.M, num_actions=5).to("cpu")
        self.cpu_net.eval()
        self._cpu_synced = False

        self.actor_params = list(self.net.actor_encoder.parameters()) + list(self.net.actor_head.parameters())
        self.critic_params = list(self.net.critic_encoder.parameters()) + list(self.net.critic_head.parameters())
        self.actor_opt = optim.Adam(self.actor_params, lr=3e-4)
        self.critic_opt = optim.Adam(self.critic_params, lr=5e-4)
        self._buf: List[Tuple[Any, ...]] = []

    def select_action(self, state: np.ndarray, evaluate: bool = False):
        norm_s = state / D3QNAgent.STATE_NORM
        if evaluate:
            if not self._cpu_synced:
                self.cpu_net.load_state_dict(self.net.state_dict())
                self._cpu_synced = True
            with torch.no_grad():
                lt, vt = self.cpu_net(torch.from_numpy(norm_s).unsqueeze(0))
                logits_np, vals_np = lt.squeeze(0).numpy(), vt.squeeze(0).numpy()
        else:
            with torch.no_grad():
                lt, vt = self.net(torch.as_tensor(norm_s, dtype=torch.float32, device=self.device).unsqueeze(0))
                logits_np, vals_np = lt.squeeze(0).cpu().numpy(), vt.squeeze(0).cpu().numpy()

        pre = self.coordinator._precompute_cycle(state)
        env_act = np.zeros((self.M, 3), dtype=np.int32)
        act5 = np.zeros(self.M, dtype=np.int64)
        masks5 = np.ones((self.M, 5), dtype=bool)
        slot_cursor_ms = self.coordinator._slot_open_1d.copy()
        slot_counts = np.zeros(len(self.cfg.shared_slots), dtype=np.int32)

        for m in pre["order"]:
            if pre["is_type1"][m]:
                bu = 2 if (pre["tau_full_local_all"][m] > float(pre["deadlines"][m]) * self.cfg.ctrl_threshold_ratio or pre["backlogs"][m] > 1.0) else 0
                masks5[m] = False
                masks5[m, bu] = True
                act5[m] = bu
                env_act[m] = [bu, 0, 1]
                continue
            lm = logits_np[m]
            if evaluate:
                bu = int(np.argmax(lm))
            else:
                sh = lm - np.max(lm)
                pr = np.exp(sh)
                pr /= np.sum(pr) + 1e-12
                bu = int(self.rng.choice(5, p=pr))
            if bu > 0:
                bs, _, bes, _, _, ptx = self.coordinator._select_best_tsn_slots_for_u(m, pre, slot_cursor_ms, slot_counts)
                s_idx = int(bs[bu - 1])
                slot_cursor_ms[s_idx] = float(bes[bu - 1]) + float(ptx[bu - 1])
                slot_counts[s_idx] += 1
            else:
                s_idx = 0
            act5[m] = bu
            env_act[m] = [bu, s_idx, 1]

        ml = np.where(masks5, logits_np, -1e9)
        lmax = np.max(ml, axis=-1, keepdims=True)
        lse = lmax + np.log(np.sum(np.exp(ml - lmax), axis=-1, keepdims=True) + 1e-12)
        lp = (ml - lse)[np.arange(self.M), act5].astype(np.float32)
        return env_act.reshape(-1), act5, masks5, lp, vals_np.astype(np.float32)

    def store(self, s, a, m, lp, v, r_dev, done):
        a_c = self.coop_reward_alpha
        rc = ((1.0 - a_c) * r_dev + a_c * float(np.mean(r_dev))).astype(np.float32)
        self._buf.append((s.copy(), a.copy(), m.copy(), lp.copy(), v.copy(), rc, float(done)))

    def update(self):
        self._cpu_synced = False
        n = len(self._buf)
        S = np.stack([b[0] for b in self._buf])
        A = np.stack([b[1] for b in self._buf])
        M = np.stack([b[2] for b in self._buf])
        LP = np.stack([b[3] for b in self._buf])
        V = np.stack([b[4] for b in self._buf])
        R = np.stack([b[5] for b in self._buf])
        D = np.array([b[6] for b in self._buf], dtype=np.float32)

        adv = np.zeros_like(R)
        last = np.zeros(self.M, dtype=np.float32)
        for t in reversed(range(n)):
            nt = 1.0 - D[t]
            nv = V[t + 1] if (t + 1 < n) else np.zeros(self.M, dtype=np.float32)
            delta = R[t] + self.cfg.gamma * nt * nv - V[t]
            last = delta + self.cfg.gamma * 0.95 * nt * last
            adv[t] = last
        ret = adv + V
        adv = (adv - adv.mean(axis=0, keepdims=True)) / (adv.std(axis=0, keepdims=True) + 1e-6)

        st = torch.as_tensor(S / D3QNAgent.STATE_NORM, dtype=torch.float32, device=self.device)
        at = torch.as_tensor(A, dtype=torch.long, device=self.device)
        mt = torch.as_tensor(M, dtype=torch.bool, device=self.device)
        olp = torch.as_tensor(LP, dtype=torch.float32, device=self.device)
        advt = torch.as_tensor(adv, dtype=torch.float32, device=self.device)
        rett = torch.as_tensor(ret, dtype=torch.float32, device=self.device)
        neg_inf = torch.tensor(-1e9, dtype=torch.float32, device=self.device)

        for _ in range(4):
            perm = self.rng.permutation(n)
            kls = []
            for start in range(0, n, 32):
                idx = perm[start : start + 32]
                logits, vals = self.net(st[idx])
                ml = torch.where(mt[idx], logits, neg_inf)
                lpa = torch.log_softmax(ml, dim=-1)
                pa = torch.softmax(ml, dim=-1)
                nlp = lpa.gather(-1, at[idx].unsqueeze(-1)).squeeze(-1)
                ent = -(pa * lpa.clamp(min=-1e4)).sum(dim=-1)
                am = (mt[idx].sum(dim=-1) > 1).float()
                den = am.sum().clamp(min=1.0)
                lr = (nlp - olp[idx]).clamp(-10.0, 10.0)
                rat = torch.exp(lr)
                kls.append(float((((rat - 1.0) - lr) * am).sum().item() / den.item()))
                pl = -(torch.min(rat * advt[idx], torch.clamp(rat, 0.8, 1.2) * advt[idx]) * am).sum() / den
                al = pl - 0.02 * ((ent * am).sum() / den)
                vl = nn.functional.smooth_l1_loss(vals, rett[idx])
                self.actor_opt.zero_grad(); al.backward(); nn.utils.clip_grad_norm_(self.actor_params, 0.5); self.actor_opt.step()
                self.critic_opt.zero_grad(); vl.backward(); nn.utils.clip_grad_norm_(self.critic_params, 1.0); self.critic_opt.step()
            if kls and (sum(kls) / len(kls)) > 0.03:
                break
        self._buf.clear()


class PilotPPOPolicy(BenchmarkPolicy):
    name = "PilotPPO"
    short_label = "PilotPPO"
    color = "#00897b"

    def __init__(self, agent: Pilot5ActPPOAgent):
        self.agent = agent

    def get_action(self, state: np.ndarray, env: TSNEdgeOffloadingEnv):
        act, _, _, _, _ = self.agent.select_action(state, evaluate=True)
        return act, {"decoupled_fifo": False, "fixed_equal_edge": False}


def _set_seed(seed: int, threads: int = 2) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(threads)


def _train_flex(cfg: SystemConfig, encoder_mode: str, alpha: float, use_shield_mask: bool) -> Flexible5ActD3QNAgent:
    env = TSNEdgeOffloadingEnv(cfg)
    agent = Flexible5ActD3QNAgent(cfg, encoder_mode=encoder_mode, coop_reward_alpha=alpha, use_shield_mask=use_shield_mask)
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


def run_job(job: Tuple[str, str, int, int, str, float, bool]) -> List[Dict[str, Any]]:
    cfg_name, scenario, s_idx, seed, enc_mode, alpha, use_mask = job
    t0 = time.perf_counter()
    _set_seed(seed, threads=2)

    if cfg_name == "13d_5act_ppo":
        outs = []
        for sc in ("default", "congested_edge"):
            ts = time.perf_counter()
            _set_seed(seed, threads=2)
            cfg = build_config(sc, num_episodes=250, num_eval_episodes=30, seed=seed)
            env = TSNEdgeOffloadingEnv(cfg)
            ag = Pilot5ActPPOAgent(cfg, coop_reward_alpha=alpha)
            for ep in range(1, cfg.num_episodes + 1):
                st, _ = env.reset(seed=cfg.seed * 1000 + ep)
                for _ in range(cfg.max_steps_per_episode):
                    av, a5, m5, lp, v = ag.select_action(st, evaluate=False)
                    nst, _, term, trunc, info = env.step(av)
                    done = term or trunc
                    ag.store(st, a5, m5, lp, v, info["per_device_rewards"], done)
                    st = nst
                    if done:
                        break
                if ep % 4 == 0 or ep == cfg.num_episodes:
                    ag.update()
            res = evaluate_all_methods(cfg, [PilotPPOPolicy(ag)], storage=None, eval_seed_base=10000)["PilotPPO"]
            o = {
                "cfg": cfg_name, "scenario": sc, "seed": seed, "sec": round(time.perf_counter() - ts, 1),
                "reward": round(float(res["reward"]), 4), "t1_miss": round(float(res["miss_rate_type1"]), 4),
                "t2_miss": round(float(res["miss_rate_type2"]), 4), "t2_p99": round(float(res["t2_p99_lat_ms"]), 4),
                "t3_lat": round(float(res["t3_mean_lat_ms"]), 4), "edge_q": round(float(res["mean_edge_queue_ms"]), 4),
                "energy": round(float(res["total_energy_j"]), 5), "eee": round(float(res["eee_power_saving_pct"]), 2),
                "tsn": round(float(res["tsn_compliance_rate"]), 2),
            }
            print(f"  [DONE {o['sec']:5.1f}s] {cfg_name:19s} | {sc:14s} s={seed:4d} | R={o['reward']:+6.2f}, T2M={o['t2_miss']:5.2f}%, T3={o['t3_lat']:5.2f}ms, EEE={o['eee']:5.1f}%", flush=True)
            outs.append(o)
        return outs

    if scenario == "milp_m10":
        cfg = build_config("default", num_devices=10, f_edge_ghz=32.0, num_episodes=250, num_eval_episodes=10, seed=seed)
        agent = _train_flex(cfg, enc_mode, alpha, use_mask)
        pol = PilotPolicy(agent)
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
            ep_rs.append(rsum); ep_t1s.append(float(np.mean(t1s))); ep_t2s.append(float(np.mean(t2s))); ep_eqs.append(float(np.mean(eqs)))
        o = {
            "cfg": cfg_name, "scenario": "milp_m10", "seed": seed, "sec": round(time.perf_counter() - t0, 1),
            "step1_r": round(float(np.mean(r1s)), 4), "reward": round(float(np.mean(ep_rs)), 4),
            "t1_miss": round(float(np.mean(ep_t1s)), 4), "t2_miss": round(float(np.mean(ep_t2s)), 4),
            "edge_q": round(float(np.mean(ep_eqs)), 4),
        }
        print(f"  [DONE {o['sec']:5.1f}s] {cfg_name:19s} | milp_m10   s={seed:4d} | 1-step={o['step1_r']:+.4f}, 40-step R={o['reward']:+.2f}, T2M={o['t2_miss']:5.2f}%, EdgeQ={o['edge_q']:.2f}", flush=True)
        return [o]

    eval_base = 10000 + s_idx * 100
    cfg = build_config(scenario, num_episodes=250, num_eval_episodes=30, seed=seed)
    agent = _train_flex(cfg, enc_mode, alpha, use_mask)
    res = evaluate_all_methods(cfg, [PilotPolicy(agent)], storage=None, eval_seed_base=eval_base)["Pilot"]
    o = {
        "cfg": cfg_name, "scenario": scenario, "seed": seed, "sec": round(time.perf_counter() - t0, 1),
        "reward": round(float(res["reward"]), 4), "t1_miss": round(float(res["miss_rate_type1"]), 4),
        "t2_miss": round(float(res["miss_rate_type2"]), 4), "t2_p99": round(float(res["t2_p99_lat_ms"]), 4),
        "t3_lat": round(float(res["t3_mean_lat_ms"]), 4), "edge_q": round(float(res["mean_edge_queue_ms"]), 4),
        "energy": round(float(res["total_energy_j"]), 5), "eee": round(float(res["eee_power_saving_pct"]), 2),
        "tsn": round(float(res["tsn_compliance_rate"]), 2),
    }
    print(f"  [DONE {o['sec']:5.1f}s] {cfg_name:19s} | {scenario:14s} s={seed:4d} | R={o['reward']:+6.2f}, T2M={o['t2_miss']:5.2f}%, P99={o['t2_p99']:5.2f}, E={o['energy']:.4f}, EEE={o['eee']:5.1f}%", flush=True)
    return [o]


def main() -> None:
    t0 = time.perf_counter()
    jobs: List[Tuple[str, str, int, int, str, float, bool]] = []
    # 1) 10d_5act_a15 across all 5 scenarios + milp_m10 (11 jobs)
    jobs.append(("10d_5act_a15", "milp_m10", 0, 42, "10d", 0.15, True))
    for sc in ("default", "heavy_vision", "congested_edge", "large_scale", "strict_deadline"):
        for s_idx, seed in ((0, 42), (1, 100)):
            jobs.append(("10d_5act_a15", sc, s_idx, seed, "10d", 0.15, True))
    # 2) 13d_5act_a15 on strict_deadline (2 jobs)
    for s_idx, seed in ((0, 42), (1, 100)):
        jobs.append(("13d_5act_a15", "strict_deadline", s_idx, seed, "13d", 0.15, True))
    # 3) 13d_5act_a15_nomask on default & congested_edge (4 jobs)
    for sc in ("default", "congested_edge"):
        for s_idx, seed in ((0, 42), (1, 100)):
            jobs.append(("13d_5act_a15_nomask", sc, s_idx, seed, "13d", 0.15, False))
    # 4) 13d_5act_ppo on default & congested_edge (1 combined worker job)
    jobs.append(("13d_5act_ppo", "both", 0, 42, "13d", 0.15, True))

    print(f"Launching {len(jobs)} Option-A verification jobs across 6 workers (spawn)...", flush=True)
    results: List[Dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=6, mp_context=mp.get_context("spawn")) as ex:
        futs = [ex.submit(run_job, j) for j in jobs]
        for fut in as_completed(futs):
            results.extend(fut.result())

    out_path = SCRATCH / "pilot_v5_part2_results.json"
    out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nALL {len(results)} Option-A results saved in {time.perf_counter()-t0:.1f}s -> {out_path}", flush=True)


if __name__ == "__main__":
    main()
