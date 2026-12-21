"""Clean parallel wave launcher for experiments/run_v5_full_pipeline.py."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Tuple

ROOT = Path("/home/winrain/projects/mynetsim")
PY = str(ROOT / ".venv/bin/python")
SCRIPT = str(ROOT / "experiments/run_v5_full_pipeline.py")
OUT_DIR = ROOT / "result_scenarios/20261221_v5_13dim_5act_10seed"
LOG_DIR = OUT_DIR / "logs"
SHARD_DIR = OUT_DIR / "shards"
SEEDS = [42, 100, 2024, 7, 123, 2025, 314, 999, 512, 77]
SCENARIOS = ["default", "heavy_vision", "strict_deadline", "congested_edge", "large_scale"]


def run_one(name: str, args: List[str], expected_shard: Path) -> Tuple[str, int, float]:
    if expected_shard.exists():
        print(f"[SKIP] {name} already exists: {expected_shard.name}", flush=True)
        return name, 0, 0.0
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"{name}.log"
    env = os.environ.copy()
    env["MPLCONFIGDIR"] = "/tmp/mpl_v5_cache"
    env["PYTHONUNBUFFERED"] = "1"
    t0 = time.perf_counter()
    print(f"[START] {name}", flush=True)
    with log_path.open("w", encoding="utf-8") as lf:
        proc = subprocess.run([PY, SCRIPT] + args, cwd=str(ROOT), env=env, stdout=lf, stderr=subprocess.STDOUT)
    dt = time.perf_counter() - t0
    status = "OK" if proc.returncode == 0 else f"FAIL({proc.returncode})"
    print(f"[{status}] {name} ({dt:.1f}s) -> log={log_path.name}", flush=True)
    return name, proc.returncode, dt


def main() -> None:
    wave = sys.argv[1]
    max_workers = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    tasks: List[Tuple[str, List[str], Path]] = []

    if wave == "wave1":
        tasks.append(("milp", ["--mode", "milp"], SHARD_DIR / "milp.json"))
        for sc in SCENARIOS:
            for h in (0, 1):
                tasks.append(
                    (
                        f"scen_{sc}_h{h}",
                        ["--mode", "scenario_half", "--scenario", sc, "--half", str(h), "--threads", "2"],
                        SHARD_DIR / f"scenario_{sc}_h{h}.json",
                    )
                )
    elif wave == "wave2":
        for sc in ("default", "congested_edge"):
            tasks.append(
                (
                    f"wc_mec_{sc}",
                    ["--mode", "wc_mec", "--scenario", sc, "--threads", "2"],
                    SHARD_DIR / f"wc_mec_{sc}.json",
                )
            )
            tasks.append(
                (
                    f"ppo_ext_{sc}",
                    ["--mode", "ppo_ext", "--scenario", sc, "--threads", "2"],
                    SHARD_DIR / f"ppo_ext_{sc}.json",
                )
            )
        for s_idx, seed in enumerate(SEEDS):
            tasks.append(
                (
                    f"abl_seed_{seed}",
                    ["--mode", "abl_seed", "--seed-idx", str(s_idx), "--threads", "2"],
                    SHARD_DIR / f"abl_seed_{seed}.json",
                )
            )
    elif wave == "wave3":
        name, rc, dt = run_one("finalize", ["--mode", "finalize"], OUT_DIR / "v5_master_report.json")
        if rc != 0:
            sys.exit(rc)
        return
    else:
        raise ValueError(f"Unknown wave: {wave}")

    t_all = time.perf_counter()
    print(f"=== Launching {wave}: {len(tasks)} jobs, max_workers={max_workers} ===", flush=True)
    failed = []
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = [ex.submit(run_one, n, a, p) for n, a, p in tasks]
        for fut in as_completed(futs):
            name, rc, _ = fut.result()
            if rc != 0:
                failed.append((name, rc))
    print(f"=== {wave} finished in {time.perf_counter()-t_all:.1f}s | failed={failed} ===", flush=True)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
