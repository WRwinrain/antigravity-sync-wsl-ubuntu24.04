import json
import random
import sys
import time
from dataclasses import replace
from pathlib import Path
from typing import Dict, Any

import numpy as np
import torch

sys.path.insert(0, "/home/winrain/projects/mynetsim")

from agents.baselines import GCLPPOPolicy
from agents.cnc_coordinator import CNCSafetyCoordinator
from config import build_config
from utils.runner import evaluate_all_methods, train_d3qn_pipeline

SEEDS = [42, 100, 2024, 7, 123]
SHARD_DIR = Path("/home/winrain/projects/mynetsim/result_scenarios/20261214_final_5seed_factored/p1_shards")
KEY_METRICS = [
    "reward", "deadline_miss_rate", "miss_rate_type1", "miss_rate_type2", "miss_rate_type3",
    "t1_mean_lat_ms", "t2_mean_lat_ms", "t2_p99_lat_ms", "t2_pdv_ms", "t2_ipdv_ms",
    "t3_mean_lat_ms", "mean_edge_queue_ms", "total_energy_j", "eee_power_saving_pct",
    "tsn_compliance_rate", "mean_inference_time_ms",
]
ROB_KEYS = ["reward", "miss_rate_type1", "miss_rate_type2", "t2_p99_lat_ms", "tsn_compliance_rate"]

TARGETS = {
    42: -12.725334,
    100: -10.771551,
    2024: -10.557039,
    7: -10.190139,
    123: -13.728460,
}


def set_global_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.set_num_threads(4)


def pack(d: Dict[str, Any], keys) -> Dict[str, float]:
    return {k: round(float(d[k]), 6) for k in keys if k in d}


def run_one(seed_idx: int) -> None:
    seed = SEEDS[seed_idx]
    eval_base = 10000 + seed_idx * 100
    t0 = time.perf_counter()
    cfg = build_config(
        scenario="default",
        num_episodes=250,
        num_eval_episodes=30,
        seed=seed,
        q_guidance_weight=1.0,
    )
    set_global_seed(seed)
    agent, _ = train_d3qn_pipeline(
        cfg,
        storage=None,
        train_drl_baselines=True,
        train_ppo=True,
        include_dqn_ddqn=(seed_idx == 0),
        verbose=False,
    )
    ppo = agent.drl_baselines["GCL-PPO"]
    torch.save(ppo.net.state_dict() if hasattr(ppo, "net") else {
        "actor": ppo.actor.state_dict(),
        "critic": ppo.critic.state_dict(),
    }, SHARD_DIR / f"gcl_ppo_aligned_seed{seed}.pt")

    base_res = evaluate_all_methods(cfg, [GCLPPOPolicy(ppo)], storage=None, eval_seed_base=eval_base)[
        "GCL-PPO (SOTA PG)"
    ]
    diff = abs(base_res["reward"] - TARGETS[seed])
    print(
        f"[Seed {seed}] reproduced R={base_res['reward']:.6f} (target {TARGETS[seed]:.6f}, diff={diff:.6f}) "
        f"T2M={base_res['miss_rate_type2']:.4f}% | train {time.perf_counter()-t0:.1f}s",
        flush=True,
    )

    # Evaluate robustness sweeps ONLY for GCL-PPO with identical CRN eval_base
    rob_pols = [GCLPPOPolicy(ppo)]
    ppo_rob = {
        "payload_noise": {},
        "payload_noise_20pct_theta080": None,
        "clock_sync": {},
        "gcl_reconfig": {},
    }
    for npct in (0.0, 0.05, 0.10, 0.15, 0.20):
        cfg_r = replace(cfg, payload_obs_noise_pct=npct)
        rr = evaluate_all_methods(cfg_r, rob_pols, storage=None, eval_seed_base=eval_base)["GCL-PPO (SOTA PG)"]
        ppo_rob["payload_noise"][int(round(npct * 100))] = pack(rr, ROB_KEYS)

    cfg_th80 = replace(cfg, payload_obs_noise_pct=0.20, ctrl_threshold_ratio=0.80)
    ppo.coordinator = CNCSafetyCoordinator(cfg_th80)
    rr80 = evaluate_all_methods(cfg_th80, [GCLPPOPolicy(ppo)], storage=None, eval_seed_base=eval_base)[
        "GCL-PPO (SOTA PG)"
    ]
    ppo_rob["payload_noise_20pct_theta080"] = pack(rr80, ROB_KEYS)
    ppo.coordinator = CNCSafetyCoordinator(cfg)

    for sync_us in (0, 5, 20, 50, 100):
        cfg_r = replace(cfg, clock_sync_error_ms=sync_us * 1e-3)
        rr = evaluate_all_methods(cfg_r, rob_pols, storage=None, eval_seed_base=eval_base)["GCL-PPO (SOTA PG)"]
        ppo_rob["clock_sync"][sync_us] = pack(rr, ROB_KEYS)

    for k_cyc in (1, 2, 5, 10):
        cfg_r = replace(cfg, gcl_reconfig_interval=k_cyc)
        rr = evaluate_all_methods(cfg_r, rob_pols, storage=None, eval_seed_base=eval_base)["GCL-PPO (SOTA PG)"]
        ppo_rob["gcl_reconfig"][k_cyc * 10] = pack(rr, ROB_KEYS)

    # Patch seed_{seed}.json cleanly
    shard_path = SHARD_DIR / f"seed_{seed}.json"
    shard = json.loads(shard_path.read_text(encoding="utf-8"))
    shard["ablation"]["GCL-PPO (250 ep)"] = pack(base_res, KEY_METRICS)
    for sw in ("payload_noise", "clock_sync", "gcl_reconfig"):
        for entry in shard["robustness"][sw]:
            if entry["method"] == "GCL-PPO (SOTA PG)":
                val = entry["value"]
                entry.update(ppo_rob[sw][val])
    shard["robustness"]["payload_noise_20pct_theta080"]["GCL-PPO (SOTA PG)"] = ppo_rob["payload_noise_20pct_theta080"]
    shard_path.write_text(json.dumps(shard, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Seed {seed}] shard patched cleanly in {time.perf_counter()-t0:.1f}s!", flush=True)


if __name__ == "__main__":
    sidx = int(sys.argv[1])
    run_one(sidx)
