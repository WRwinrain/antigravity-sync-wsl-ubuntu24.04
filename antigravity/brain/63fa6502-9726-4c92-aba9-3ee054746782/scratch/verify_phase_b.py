import ast
import csv
import json
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile

import cv2
import numpy as np

PROJECT_ROOT = Path("/home/winrain/projects/MonoDistVision")
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "dataset_manager"))

print("=" * 72)
print("1. Python AST Syntax Check across all modified & project Python files")
print("=" * 72)
py_files = [
    PROJECT_ROOT / "MDV" / "__init__.py",
    PROJECT_ROOT / "MDV" / "io.py",
    PROJECT_ROOT / "MDV" / "depth_eval.py",
    PROJECT_ROOT / "MDV" / "analysis.py",
    PROJECT_ROOT / "MDV" / "sensors" / "__init__.py",
    PROJECT_ROOT / "MDV" / "sensors" / "registry.py",
    PROJECT_ROOT / "MDV" / "sensors" / "sw_anchor.py",
    PROJECT_ROOT / "execute_all.py",
    PROJECT_ROOT / "export_chart_datasets.py",
    PROJECT_ROOT / "dataset_manager" / "services" / "image_service.py",
    PROJECT_ROOT / "dataset_manager" / "routers" / "images.py",
    PROJECT_ROOT / "dataset_manager" / "routers" / "scenarios.py",
] + sorted((PROJECT_ROOT / "scripts").glob("*.py"))

for pf in py_files:
    src = pf.read_text(encoding="utf-8")
    ast.parse(src, filename=str(pf))
print(f"  [PASS] {len(py_files)} Python files parsed cleanly.")

print("\n" + "=" * 72)
print("2. MDV/depth_eval.py Unit Tests (box + point + metrics + Spearman + SiLog)")
print("=" * 72)
from MDV.depth_eval import (
    analyze_depth_eval_results,
    calc_depth_accuracy_metrics,
    evaluate_image_depth_gt,
    extract_roi_depth_stats,
    save_depth_eval_report,
)
from MDV.estimators.base import (
    AlgorithmOutput,
    DEPTH_TYPE_CANONICAL,
    DEPTH_TYPE_METRIC,
    DEPTH_TYPE_RELATIVE,
    DEPTH_TYPE_RELATIVE_INVERSE,
    RelativeDepthOutput,
)

# Synthetic depth map: 100x100 with 3 regions
dmap = np.full((100, 100), 2.0, dtype=np.float32)
dmap[10:30, 10:30] = 1.05   # GT 1.0m -> +5%
dmap[40:60, 40:60] = 2.20   # GT 2.0m -> +10%
dmap[70:90, 70:90] = 3.15   # GT 3.0m -> +5%
dmap[15, 15] = np.nan       # Test NaN robustness inside box

img_meta_eval = {
    "depth_gt": [
        {"point_id": "wall_1m", "shape": "box", "box": [10, 10, 30, 30], "depth_gt_m": 1.0, "use_for_eval": True, "use_for_calib": True},
        {"point_id": "wall_2m", "shape": "box", "box": [40, 40, 60, 60], "depth_gt_m": 2.0, "use_for_eval": True, "use_for_calib": True},
        {"point_id": "pt_3m",   "shape": "point", "point": [80, 80], "depth_gt_m": 3.0, "use_for_eval": True, "use_for_calib": True},
        {"point_id": "calib_only", "shape": "box", "box": [10, 10, 20, 20], "depth_gt_m": 9.9, "use_for_eval": False, "use_for_calib": True},
    ]
}
out_metric = AlgorithmOutput(depth=dmap, intrinsics=None, points=None, depth_type=DEPTH_TYPE_METRIC)
recs, skips = evaluate_image_depth_gt(out_metric, img_meta_eval, "img01", est_pts=False, kernel_size=5, sc_name="SC1")
assert len(recs) == 3, f"Expected 3 eval records (excluding use_for_eval=False), got {len(recs)}"
assert len(skips) == 0, f"Unexpected skips: {skips}"

metrics = calc_depth_accuracy_metrics(recs)
assert abs(metrics["abs_rel_pct"] - (5.0 + 10.0 + 5.0) / 3.0) < 0.05, metrics
assert metrics["silog"] is not None and metrics["silog"] >= 0.0, metrics
assert metrics["spearman_rho"] is not None and abs(metrics["spearman_rho"] - 1.0) < 1e-6, metrics
assert metrics["delta1_pct"] == 100.0, metrics
assert metrics["mean_roi_std_cm"] is not None, metrics
assert metrics["mean_roi_iqr_cm"] is not None, metrics

# Relative depth output must be skipped for depth_eval
out_rel = RelativeDepthOutput(depth=dmap, intrinsics=None, depth_type=DEPTH_TYPE_RELATIVE)
rel_recs, rel_skips = evaluate_image_depth_gt(out_rel, img_meta_eval, "img01")
assert rel_recs == [] and rel_skips == [], "Relative depth must be skipped in depth_eval"
print(f"  [PASS] depth_eval metrics: AbsRel={metrics['abs_rel_pct']:.2f}%, SiLog={metrics['silog']:.2f}, Spearman={metrics['spearman_rho']:.3f}")

print("\n" + "=" * 72)
print("3. SWAnchorHandler + MDV/io.py + MDV/analysis.py Multi-Mode E2E Tests")
print("=" * 72)
from MDV.analysis import run_benchmark
from MDV.estimators.base import BaseEstimator
from MDV.io import extract_all_sensors_from_meta, extract_depth_gt_from_meta
from MDV.sensors import get_sensor_handler

handler = get_sensor_handler("sw_anchor")
assert handler.supported_depth_types == ("metric", "canonical_depth")
calib_entries = extract_depth_gt_from_meta(img_meta_eval, role="calib")
assert len(calib_entries) == 4
eval_entries = extract_depth_gt_from_meta(img_meta_eval, role="eval")
assert len(eval_entries) == 3


class DummyMetricEstimator(BaseEstimator):
    SUPPORTS_METRIC_DEPTH = True
    SUPPORTS_RELATIVE_DEPTH = False
    SUPPORTS_EST_K = False
    REQUIRES_GT_K = False
    SUPPORTS_EST_PTS = False

    def __init__(self, model_name="dummy_metric", device="cpu", **kwargs):
        super().__init__(model_name=model_name, device=device)

    def load_model(self):
        pass

    def predict(self, rgb_img, intrinsics=None, **kwargs):
        h, w = rgb_img.shape[:2]
        # Systematic 0.5x scale bias -> True Z = 2.0 * raw_depth
        depth = np.full((h, w), 1.0, dtype=np.float32)
        depth[:, : w // 2] = 1.0   # True Z = 2.0m
        depth[:, w // 2 :] = 1.5   # True Z = 3.0m
        return AlgorithmOutput(depth=depth, intrinsics=None, points=None, depth_type=DEPTH_TYPE_METRIC)


class DummyCanonicalEstimator(BaseEstimator):
    SUPPORTS_METRIC_DEPTH = False
    SUPPORTS_RELATIVE_DEPTH = True
    SUPPORTS_EST_K = False
    REQUIRES_GT_K = False
    SUPPORTS_EST_PTS = False
    RELATIVE_DEPTH_TYPE = DEPTH_TYPE_CANONICAL

    def __init__(self, model_name="dummy_canon", device="cpu", **kwargs):
        super().__init__(model_name=model_name, device=device)

    def load_model(self):
        pass

    def predict(self, rgb_img, intrinsics=None, **kwargs):
        raise NotImplementedError

    def predict_relative(self, rgb_img, intrinsics=None, **kwargs):
        h, w = rgb_img.shape[:2]
        depth = np.full((h, w), 1.0, dtype=np.float32)
        depth[:, : w // 2] = 1.0
        depth[:, w // 2 :] = 1.5
        return RelativeDepthOutput(depth=depth, intrinsics=None, depth_type=DEPTH_TYPE_CANONICAL)


class DummyRelInvEstimator(BaseEstimator):
    SUPPORTS_METRIC_DEPTH = False
    SUPPORTS_RELATIVE_DEPTH = True
    SUPPORTS_EST_K = False
    REQUIRES_GT_K = False
    SUPPORTS_EST_PTS = False
    RELATIVE_DEPTH_TYPE = DEPTH_TYPE_RELATIVE_INVERSE

    def __init__(self, model_name="dummy_relinv", device="cpu", **kwargs):
        super().__init__(model_name=model_name, device=device)

    def load_model(self):
        pass

    def predict(self, rgb_img, intrinsics=None, **kwargs):
        raise NotImplementedError

    def predict_relative(self, rgb_img, intrinsics=None, **kwargs):
        h, w = rgb_img.shape[:2]
        depth = np.full((h, w), 0.5, dtype=np.float32)
        return RelativeDepthOutput(depth=depth, intrinsics=None, depth_type=DEPTH_TYPE_RELATIVE_INVERSE)


with tempfile.TemporaryDirectory() as tmpdir:
    ds_dir = Path(tmpdir) / "ds"
    out_dir = Path(tmpdir) / "out"
    sc_dir = ds_dir / "CamA_D2.0_sg"
    img_dir = sc_dir / "001. test"
    img_dir.mkdir(parents=True)

    # Create dummy 200x200 image
    rgb = np.full((200, 200, 3), 120, dtype=np.uint8)
    cv2.imwrite(str(img_dir / "001. test.png"), rgb)

    # Scenario JSON
    (sc_dir / "CamA_D2.0_sg.json").write_text(json.dumps({"scenario_name": "CamA_D2.0_sg"}), encoding="utf-8")

    # Image JSON: fx=fy=200, cx=100, cy=100.
    # At Z=2.0m, dx=40px -> real width = 40 * 2.0 / 200 = 0.40m!
    # Raw depth is 1.0m (0.5x biased), so Raw dist = 0.20m (50% err), SW-calibrated dist = 0.40m (0% err)!
    meta_both = {
        "image_name": "001. test.png",
        "camera_intrinsics": {
            "fx": 200.0, "fy": 200.0, "cx": 100.0, "cy": 100.0,
            "K_matrix": [[200.0, 0.0, 100.0], [0.0, 200.0, 100.0], [0.0, 0.0, 1.0]],
        },
        "measurements": [
            {"measurement_id": "target_1", "point1": [30, 100], "point2": [70, 100], "ground_truth_m": 0.40, "ground_truth_cm": 40.0}
        ],
        "depth_gt": [
            {"point_id": "left_wall", "shape": "box", "box": [20, 20, 80, 80], "depth_gt_m": 2.0, "depth_gt_cm": 200.0, "use_for_eval": True, "use_for_calib": True},
            {"point_id": "right_wall", "shape": "point", "point": [150, 100], "depth_gt_m": 3.0, "depth_gt_cm": 300.0, "use_for_eval": True, "use_for_calib": True},
        ],
    }
    (img_dir / "001. test.json").write_text(json.dumps(meta_both), encoding="utf-8")

    # (A) Metric + SW anchor calibration + eval_scope="both" + save_calib_vis=True
    run_benchmark(
        test_models=[
            {"name": "DummyM", "cls": DummyMetricEstimator, "model_name": "m1", "est_K": False, "est_pts": False},
            {"name": "DummyC", "cls": DummyCanonicalEstimator, "model_name": "c1", "depth_mode": "relative", "est_K": False, "est_pts": False},
            {"name": "DummyR", "cls": DummyRelInvEstimator, "model_name": "r1", "depth_mode": "relative", "est_K": False, "est_pts": False},
        ],
        dataset_dir=str(ds_dir),
        base_output_dir=str(out_dir),
        save_depth_vis=False,
        save_dist_vis=False,
        save_est_k=False,
        save_depth_npy=False,
        save_calib_vis=True,
        calibrators="auto",
        calib_sources="sw_anchor",
        eval_scope="both",
    )

    # Verify Metric model:
    # 1) Raw depth_eval CSV exists (and reflects uncalibrated 50% AbsRel, NOT calibrated!)
    m_dir = out_dir / "CamA_D2.0_sg" / "DummyM_m1"
    m_depth_csv = m_dir / "depth_eval_CamA_D2.0_sg_DummyM_m1.csv"
    assert m_depth_csv.is_file(), "Missing depth_eval CSV for metric model"
    with open(m_depth_csv, encoding="utf-8") as f:
        d_rows = list(csv.DictReader(f))
    assert len(d_rows) == 2
    assert abs(float(d_rows[0]["abs_rel_pct"]) - 50.0) < 0.1, f"Expected raw 50% abs_rel, got {d_rows[0]}"

    # 2) SW anchor scale calibration fixed distance error from 50% to ~0%!
    sw_scale_csv = m_dir / "conditions" / "sw_anchor__scale__median" / "result_CamA_D2.0_sg_DummyM_m1_sw_anchor__scale__median.csv"
    assert sw_scale_csv.is_file(), "Missing SW anchor calibrated distance CSV"
    with open(sw_scale_csv, encoding="utf-8") as f:
        cal_rows = list(csv.DictReader(f))
    assert len(cal_rows) == 1
    assert float(cal_rows[0]["error_rate_pct"]) < 0.5, f"SW calibration should achieve ~0% error, got {cal_rows[0]}"

    # 3) sw_anchor_overlay.png & calib_fit.png saved
    assert (m_dir / "conditions" / "sw_anchor__scale__median" / "001. test" / "sw_anchor_overlay.png").is_file()
    assert (m_dir / "conditions" / "sw_anchor__scale__median" / "001. test" / "calib_fit.png").is_file()

    # Verify Canonical model: SW anchor calibration APPLIED, depth_eval NOT generated
    c_dir = out_dir / "CamA_D2.0_sg" / "DummyC_c1_rel"
    c_sw_csv = c_dir / "conditions" / "sw_anchor__scale__median" / "result_CamA_D2.0_sg_DummyC_c1_rel_sw_anchor__scale__median.csv"
    assert c_sw_csv.is_file(), "Canonical depth MUST be calibrated by sw_anchor"
    assert not list(c_dir.glob("depth_eval_*.csv")), "Relative/canonical model MUST NOT generate depth_eval CSV"

    # Verify Relative Inverse model: SW anchor calibration SKIPPED!
    r_dir = out_dir / "CamA_D2.0_sg" / "DummyR_r1_rel"
    assert not list((r_dir / "conditions").glob("sw_anchor*")) if (r_dir / "conditions").exists() else True, \
        "relative_inverse_depth MUST skip sw_anchor calibration"

    # (B) Depth-only scenario (measurements == [], eval_scope == "depth")
    sc_depth_only = ds_dir / "CamA_D3.0_sg"
    img_dir2 = sc_depth_only / "001. wall"
    img_dir2.mkdir(parents=True)
    cv2.imwrite(str(img_dir2 / "001. wall.png"), rgb)
    (sc_depth_only / "CamA_D3.0_sg.json").write_text(json.dumps({"scenario_name": "CamA_D3.0_sg"}), encoding="utf-8")
    meta_depth_only = {
        "image_name": "001. wall.png",
        "camera_intrinsics": {"fx": 200.0, "fy": 200.0, "cx": 100.0, "cy": 100.0, "K_matrix": [[200.0, 0.0, 100.0], [0.0, 200.0, 100.0], [0.0, 0.0, 1.0]]},
        "measurements": [],
        "depth_gt": [
            {"point_id": "wall_box", "shape": "box", "box": [10, 10, 90, 90], "depth_gt_m": 2.0, "use_for_eval": True, "use_for_calib": True},
        ],
    }
    (img_dir2 / "001. wall.json").write_text(json.dumps(meta_depth_only), encoding="utf-8")

    out_dir2 = Path(tmpdir) / "out_depth_only"
    run_benchmark(
        test_models=[{"name": "DummyM", "cls": DummyMetricEstimator, "model_name": "m1", "est_K": False, "est_pts": False}],
        dataset_dir=str(ds_dir),
        base_output_dir=str(out_dir2),
        run_single_scenario=True,
        target_scenario_name="CamA_D3.0_sg",
        save_depth_vis=False,
        save_dist_vis=False,
        save_est_k=False,
        save_depth_npy=False,
        eval_scope="depth",
    )
    d_only_dir = out_dir2 / "CamA_D3.0_sg" / "DummyM_m1"
    assert (d_only_dir / "depth_eval_CamA_D3.0_sg_DummyM_m1.csv").is_file()
    assert (d_only_dir / "depth_eval_summary_CamA_D3.0_sg_DummyM_m1.txt").is_file()
    assert not list(d_only_dir.glob("result_*_result.csv")), "eval_scope='depth' should NOT emit distance CSV"

print("  [PASS] SW anchor calibration, depth_eval, canonical/rel_inv gating, and depth-only mode all verified!")

print("\n" + "=" * 72)
print("4. execute_all.py Filtering & CLI Argument Tests")
print("=" * 72)
import execute_all as ea

t_rel_all = ea.filter_tasks_by_options(ea.TASKS, "relative", calib_sources="all")
assert {t["id"] for t in t_rel_all} == {2, 4, 7, 8}, f"Unexpected relative+all tasks: {[t['id'] for t in t_rel_all]}"

t_rel_sw = ea.filter_tasks_by_options(ea.TASKS, "relative", calib_sources="sw_anchor")
assert [t["id"] for t in t_rel_sw] == [2], f"relative + sw_anchor MUST only show Metric3D V2 (id=2), got {[t['id'] for t in t_rel_sw]}"
assert len(t_rel_sw[0]["models"]) == 4

t_all_sw = ea.filter_tasks_by_options(ea.TASKS, "all", calib_sources="sw_anchor")
assert {t["id"] for t in t_all_sw} == {1, 2, 3, 4, 5, 6, 7}, f"all + sw_anchor must exclude Marigold(8), got {[t['id'] for t in t_all_sw]}"
# In task 4 (Depth Anything), relative models must be filtered out under sw_anchor
t4_sw = next(t for t in t_all_sw if t["id"] == 4)
assert all(m.get("depth_mode", "metric") == "metric" for m in t4_sw["models"])
# In task 2 (Metric3D V2), both 4 metric + 4 canonical relative must remain (total 8)
t2_sw = next(t for t in t_all_sw if t["id"] == 2)
assert len(t2_sw["models"]) == 8

parser = ea.build_arg_parser()
parsed = parser.parse_args(["-d", "metric", "--calib-sources", "sw_anchor", "--eval-scope", "depth"])
assert parsed.calib_sources == "sw_anchor" and parsed.eval_scope == "depth"
w_args = ea.build_worker_python_args(
    task_id=2,
    self_script_path=PROJECT_ROOT / "execute_all.py",
    selected_model_indices=[1, 2],
    total_models_count=8,
    selected_scenarios=["S1"],
    all_scenarios_count=2,
    save_depth_vis=False,
    save_dist_vis=False,
    save_est_k=False,
    save_depth_npy=False,
    dataset_dir="test_dataset",
    output_dir="test_result",
    calib_sources="sw_anchor",
    eval_scope="depth",
)
assert "--calib-sources" in w_args and "sw_anchor" in w_args
assert "--eval-scope" in w_args and "depth" in w_args
print("  [PASS] execute_all filtering & CLI args verified.")

print("\n" + "=" * 72)
print("5. dataset_manager/services/image_service.py Depth GT Transform Tests")
print("=" * 72)
from services.image_service import (
    restore_raw_and_update_meta,
    scale_depth_gt_coords,
    sync_depth_gt_raw_coords,
    undistort_bgr_and_update_meta,
)

raw_bgr = np.zeros((480, 640, 3), dtype=np.uint8)
k_mat = [[500.0, 0.0, 320.0], [0.0, 500.0, 240.0], [0.0, 0.0, 1.0]]
dist = [-0.2, 0.05, 0.0, 0.0, 0.0]
dm_meta = {
    "is_undistorted": False,
    "camera_intrinsics": {"fx": 500.0, "fy": 500.0, "cx": 320.0, "cy": 240.0, "K_matrix": k_mat},
    "measurements": [],
    "depth_gt": [
        {"point_id": "d1", "shape": "box", "box": [100.0, 100.0, 200.0, 200.0], "depth_gt_m": 2.5},
        {"point_id": "d2", "shape": "point", "point": [400.0, 300.0], "depth_gt_m": 1.8},
    ],
}
sync_depth_gt_raw_coords(dm_meta)
assert dm_meta["depth_gt"][0]["raw_box"] == [100.0, 100.0, 200.0, 200.0]
assert dm_meta["depth_gt"][1]["raw_point"] == [400.0, 300.0]

_, dm_meta = undistort_bgr_and_update_meta(raw_bgr, dm_meta, k_mat, dist, transform_points=True)
assert dm_meta["is_undistorted"] is True
assert dm_meta["depth_gt"][0]["box"] != [100.0, 100.0, 200.0, 200.0]
assert dm_meta["depth_gt"][1]["point"] != [400.0, 300.0]

# Add a new depth_gt entry while undistorted (no raw_box yet) -> restore-raw must inverse-distort it
dm_meta["depth_gt"].append({"point_id": "d3", "shape": "box", "box": [250.0, 200.0, 350.0, 280.0], "depth_gt_m": 3.0})
dm_meta = restore_raw_and_update_meta(raw_bgr, dm_meta, fallback_k=k_mat, fallback_dist=dist, transform_points=True)
assert dm_meta["is_undistorted"] is False
assert dm_meta["depth_gt"][0]["box"] == [100.0, 100.0, 200.0, 200.0]
assert dm_meta["depth_gt"][1]["point"] == [400.0, 300.0]
assert dm_meta["depth_gt"][2]["box"] != [250.0, 200.0, 350.0, 280.0]

scale_depth_gt_coords(dm_meta["depth_gt"], 0.5)
assert dm_meta["depth_gt"][0]["box"] == [50.0, 50.0, 100.0, 100.0]
assert dm_meta["depth_gt"][1]["point"] == [200.0, 150.0]
print("  [PASS] dataset_manager depth_gt sync / undistort / restore-raw / scale verified.")

print("\nALL PHASE B VERIFICATION TESTS PASSED!")
