import os
import sys
import tempfile
import traceback
from pathlib import Path
import numpy as np
import torch

sys.path.insert(0, "/home/winrain/projects/MonoDistVision")

from MDV.io import (
    get_scenario_dirs,
    get_image_folders,
    load_scenario_meta,
    load_image_and_meta,
    extract_all_sensors_from_meta,
)
from MDV.sensors import get_sensor_handler
from MDV.calibrators import get_calibrator, list_calibrators
from MDV.estimators.base import (
    BaseEstimator,
    AlgorithmOutput,
    RelativeDepthOutput,
    DEPTH_TYPE_METRIC,
    DEPTH_TYPE_RELATIVE,
    DEPTH_TYPE_RELATIVE_INVERSE,
    DEPTH_TYPE_CANONICAL,
)
from MDV.analysis import run_benchmark, _resolve_calibrator_ids


def test_datasets_and_sensors():
    print("=" * 70)
    print("[TEST 1] Dataset loading & Sensor projection (1D + 8x8 ToF)")
    print("=" * 70)
    sc_dirs = get_scenario_dirs("test_dataset")
    for sc in sc_dirs:
        sc_path = os.path.join("test_dataset", sc)
        sc_meta = load_scenario_meta(sc_path)
        imgs = get_image_folders(sc_path)
        if not imgs:
            print(f"  {sc}: NO IMAGES")
            continue
        rgb, img_meta, img_id, k = load_image_and_meta(os.path.join(sc_path, imgs[0]), sc_meta)
        bundles = extract_all_sensors_from_meta(img_meta, sc_meta)
        h, w = rgb.shape[:2]
        meas_cnt = len(img_meta.get("measurements", []))
        print(f"  {sc} ({len(imgs)} imgs) | sample={img_id} | rgb={rgb.shape} | K={'OK' if k is not None else 'NONE'} | meas={meas_cnt} | sensors={[b['sensor_id'] for b in bundles]}")
        for b in bundles:
            try:
                handler = get_sensor_handler(b["sensor_type"])
                proj = handler.project_to_image(k, b["intrinsics"], b["extrinsics"], b["sensor_data"], (w, h))
                obs = handler.extract_calibration_observations(proj, b["sensor_data"], (w, h), sensor_id=b["sensor_id"])
                print(f"     sensor={b['sensor_id']} ({b['sensor_type']}): total={obs.total_elements}, valid={obs.valid_elements}, in_bounds={obs.depths_m.size}")
            except Exception as e:
                print(f"     ERROR {b['sensor_id']}: {type(e).__name__}: {e}")


def test_calibrators_edge_cases():
    print("\n" + "=" * 70)
    print("[TEST 2] Calibrators x Depth Types x Edge Cases (0.0 in relative_depth, 1D vs 8x8)")
    print("=" * 70)
    # Grab 1D and 8x8 obs from T2_D3.0_CA_S2
    sc_path = os.path.join("test_dataset", "T2_D3.0_CA_S2")
    sc_meta = load_scenario_meta(sc_path)
    imgs = get_image_folders(sc_path)
    rgb, img_meta, img_id, k = load_image_and_meta(os.path.join(sc_path, imgs[0]), sc_meta)
    h, w = rgb.shape[:2]
    bundles = extract_all_sensors_from_meta(img_meta, sc_meta)
    obs_map = {}
    for b in bundles:
        handler = get_sensor_handler(b["sensor_type"])
        proj = handler.project_to_image(k, b["intrinsics"], b["extrinsics"], b["sensor_data"], (w, h))
        obs_map[b["sensor_id"]] = handler.extract_calibration_observations(proj, b["sensor_data"], (w, h), sensor_id=b["sensor_id"])

    # Synthetic depth maps
    # True depth ~ 3.0m with small gradient
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    z_true = 2.8 + 0.4 * (xx / w)
    maps = {
        DEPTH_TYPE_METRIC: z_true * 0.85,  # 15% scale bias
        DEPTH_TYPE_RELATIVE: np.clip((z_true - 2.5) / 1.0, 0.0, 1.0),  # [0, 1] linear relative
        DEPTH_TYPE_RELATIVE_INVERSE: 1.0 / z_true * 2.0 + 0.1,  # inverse depth
        DEPTH_TYPE_CANONICAL: z_true * (1000.0 / 3534.0),  # canonical depth
    }
    # Edge case: relative_depth where some ROI is 0.0
    rel_with_zero = np.zeros((h, w), dtype=np.float32)
    rel_with_zero[:, w // 2:] = 0.5

    for dt, dmap in maps.items():
        cal_ids = _resolve_calibrator_ids("auto", dt)
        print(f"\n  depth_type={dt} -> auto calibrators={cal_ids}")
        for sid, obs in obs_map.items():
            for cid in cal_ids:
                cal = get_calibrator(cid)
                sup = cal.supports(dt, int(obs.depths_m.size))
                if not sup:
                    print(f"    [{sid} | {cid}] skipped (supports=False, n_obs={obs.depths_m.size})")
                    continue
                try:
                    res = cal.calibrate(dmap, dt, obs, image_size=(w, h))
                    print(f"    [{sid} | {cid}] OK: s={res.scale_s:.4f}, t={res.shift_t:.4f}, inliers={res.n_inliers}/{res.n_matched}, rmse={res.tof_rmse_m:.4f}m, note={res.note!r}")
                except Exception as e:
                    print(f"    [{sid} | {cid}] ERROR: {type(e).__name__}: {e}")

    # Test 0.0 ROI median edge case
    print("\n  Edge case: relative_depth with 0.0 ROI median:")
    for sid, obs in obs_map.items():
        for cid in ("scale", "affine", "ransac_local_scale", "ransac_local_affine"):
            cal = get_calibrator(cid)
            if not cal.supports(DEPTH_TYPE_RELATIVE, int(obs.depths_m.size)):
                continue
            try:
                res = cal.calibrate(rel_with_zero, DEPTH_TYPE_RELATIVE, obs, image_size=(w, h))
                print(f"    [{sid} | {cid}] s={res.scale_s:.3e}, t={res.shift_t:.3e}, max_depth={res.depth_m.max():.3e}, note={res.note!r}")
            except Exception as e:
                print(f"    [{sid} | {cid}] ERROR: {type(e).__name__}: {e}")


class MockEstimator(BaseEstimator):
    SUPPORTS_EST_K = False
    REQUIRES_GT_K = True
    SUPPORTS_EST_PTS = False
    SUPPORTS_METRIC_DEPTH = True
    SUPPORTS_RELATIVE_DEPTH = True
    RELATIVE_DEPTH_TYPE = DEPTH_TYPE_RELATIVE

    def __init__(self, model_name="mock", device=torch.device("cpu"), rel_type=DEPTH_TYPE_RELATIVE):
        super().__init__(model_name, device)
        self.rel_type = rel_type
        self.model = torch.nn.Identity()

    def load_model(self):
        pass

    def predict(self, rgb_img, intrinsics=None):
        h, w = rgb_img.shape[:2]
        depth = np.full((h, w), 1.5, dtype=np.float32)
        return AlgorithmOutput(depth=depth, intrinsics=intrinsics, points=None, depth_type=DEPTH_TYPE_METRIC)

    def predict_relative(self, rgb_img, intrinsics=None):
        h, w = rgb_img.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        if self.rel_type == DEPTH_TYPE_RELATIVE_INVERSE:
            depth = (1.0 / (1.3 + 0.4 * (xx / w))).astype(np.float32)
        else:
            depth = (0.2 + 0.6 * (xx / w)).astype(np.float32)
        return RelativeDepthOutput(depth=depth, intrinsics=intrinsics, depth_type=self.rel_type, points=None)


def test_run_benchmark_modes():
    print("\n" + "=" * 70)
    print("[TEST 3] run_benchmark() End-to-End (multi-condition + save flags)")
    print("=" * 70)
    with tempfile.TemporaryDirectory() as tmpdir:
        # 3A: multi-condition with save_depth_vis=True (THIS SHOULD TRIGGER _save_shared_raw_artifacts BUGS!)
        print("\n--- 3A: Multi-condition relative + save_depth_vis=True, save_depth_npy=True, save_calib_vis=True ---")
        try:
            run_benchmark(
                test_models=[{
                    "name": "MockRel",
                    "cls": MockEstimator,
                    "model_name": "mock_rel",
                    "depth_mode": "relative",
                    "est_K": False,
                    "est_pts": False,
                    "calibrators": "auto",
                }],
                dataset_dir="test_dataset",
                base_output_dir=os.path.join(tmpdir, "out_3a"),
                run_single_scenario=True,
                target_scenario_name="02_8x8ToF_sample",
                save_depth_vis=True,
                save_dist_vis=True,
                save_est_k=False,
                save_depth_npy=True,
                save_calib_vis=True,
            )
        except Exception as e:
            print(f"  CRASHED in 3A: {type(e).__name__}: {e}")
            traceback.print_exc()

        # 3B: multi-condition with save_depth_vis=False, save_depth_npy=True
        print("\n--- 3B: Multi-condition relative + save_depth_vis=False, save_depth_npy=True ---")
        try:
            out_3b = os.path.join(tmpdir, "out_3b")
            run_benchmark(
                test_models=[{
                    "name": "MockRel",
                    "cls": MockEstimator,
                    "model_name": "mock_rel",
                    "depth_mode": "relative",
                    "est_K": False,
                    "est_pts": False,
                    "calibrators": "auto",
                }],
                dataset_dir="test_dataset",
                base_output_dir=out_3b,
                run_single_scenario=True,
                target_scenario_name="02_8x8ToF_sample",
                save_depth_vis=False,
                save_dist_vis=False,
                save_est_k=False,
                save_depth_npy=True,
                save_calib_vis=False,
            )
            print("  Files generated in 3B:")
            for p in sorted(Path(out_3b).rglob("*")):
                rel = p.relative_to(out_3b)
                kind = "DIR " if p.is_dir() else "FILE"
                print(f"    [{kind}] {rel}")
        except Exception as e:
            print(f"  CRASHED in 3B: {type(e).__name__}: {e}")
            traceback.print_exc()


if __name__ == "__main__":
    test_datasets_and_sensors()
    test_calibrators_edge_cases()
    test_run_benchmark_modes()
