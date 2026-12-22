import ast
import os
import pathlib
import sys
import tempfile
import types
import numpy as np
import torch

sys.path.insert(0, "/home/winrain/projects/MonoDistVision")


def check_syntax():
    root = pathlib.Path("/home/winrain/projects/MonoDistVision")
    files = (
        sorted((root / "MDV").rglob("*.py"))
        + [
            root / "execute_all.py",
            root / "export_chart_datasets.py",
            root / "depth_algo/metric3d/mono/model/decode_heads/HourGlassDecoder.py",
        ]
        + sorted((root / "scripts").glob("*.py"))
    )
    for p in files:
        ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
    print(f"[PASS] Syntax check passed for {len(files)} files.")


def check_tof_z_cam_and_ndarray():
    from MDV.sensors import get_sensor_handler
    from MDV.io import load_scenario_meta, load_image_and_meta, extract_all_sensors_from_meta

    sc_path = "test_dataset/01_1DToF_sample"
    sc_meta = load_scenario_meta(sc_path)
    rgb, img_meta, img_id, k = load_image_and_meta(
        os.path.join(sc_path, "001. Image_20260828160535698"), sc_meta
    )
    h, w = rgb.shape[:2]
    b = extract_all_sensors_from_meta(img_meta, sc_meta)[0]
    handler = get_sensor_handler(b["sensor_type"])

    # Also test np.ndarray inputs for target_status & valid_mask
    meas_np = dict(b["sensor_data"])
    meas_np["target_status"] = np.asarray(meas_np["target_status"], dtype=np.int32)
    meas_np["valid_mask"] = np.asarray(meas_np["valid_mask"], dtype=bool)
    proj = handler.project_to_image(k, b["intrinsics"], b["extrinsics"], meas_np, (w, h))
    obs = handler.extract_calibration_observations(proj, meas_np, (w, h), sensor_id=b["sensor_id"])

    raw_d = float(b["sensor_data"]["distance_mm"][0][0]) / 1000.0
    dz_m = float(b["extrinsics"]["dz_mm"]) / 1000.0
    expected_z_cam = raw_d + dz_m
    assert abs(float(obs.depths_m[0]) - expected_z_cam) < 1e-3, (
        f"Expected z_cam={expected_z_cam:.4f}, got {obs.depths_m[0]:.4f}"
    )
    print(f"[PASS] ToF z_cam_m & ndarray guard: raw={raw_d:.4f}m, dz={dz_m:.4f}m -> obs.depths_m={obs.depths_m[0]:.4f}m")


def check_calibrators():
    from MDV.calibrators import get_calibrator, list_calibrators
    from MDV.sensors.base import SensorObservation
    from MDV.estimators.base import DEPTH_TYPE_RELATIVE, DEPTH_TYPE_RELATIVE_INVERSE

    cals = list_calibrators()
    assert "ransac_local_inv_affine" in cals, f"Missing ransac_local_inv_affine: {cals}"
    assert get_calibrator("ransac_local_scale").min_observations == 2

    # 1) Test 0.0 ROI does not blow up to 3e9
    h, w = 100, 100
    rel_map = np.zeros((h, w), dtype=np.float32)
    rel_map[:, 50:] = 0.5
    obs = SensorObservation(
        sensor_id="test_8x8",
        sensor_type="tof_zone",
        rois_xyxy=np.array([[10, 10, 30, 30], [60, 10, 80, 30], [60, 50, 80, 70]], dtype=np.int32),
        centers_uv=np.array([[20.0, 20.0], [70.0, 20.0], [70.0, 60.0]], dtype=np.float64),
        depths_m=np.array([1.0, 2.0, 2.0], dtype=np.float64),
        confidences=np.ones(3, dtype=np.float64),
        total_elements=3,
        valid_elements=3,
    )
    res_scale = get_calibrator("scale").calibrate(rel_map, DEPTH_TYPE_RELATIVE, obs, image_size=(w, h))
    assert res_scale.scale_s < 10.0, f"Scale exploded: {res_scale.scale_s}"

    # All-zero map should raise ValueError cleanly rather than 3e9
    all_zero = np.zeros((h, w), dtype=np.float32)
    raised = False
    try:
        get_calibrator("scale").calibrate(all_zero, DEPTH_TYPE_RELATIVE, obs, image_size=(w, h))
    except ValueError:
        raised = True
    assert raised, "All-zero relative depth should raise ValueError"

    # 2) Test negative calibrated linear depth -> masked to 0.0 (not 0.01)
    from MDV.calibrators.linear import _apply_linear
    cal_neg = _apply_linear(np.array([[0.0, 0.5, 1.0]], dtype=np.float32), s=2.0, t=-0.5, depth_type=DEPTH_TYPE_RELATIVE)
    assert cal_neg[0, 0] == 0.0 and abs(cal_neg[0, 1] - 0.5) < 1e-5, f"Unexpected _apply_linear: {cal_neg}"

    # 3) Test inv_affine & ransac_local_inv_affine with strong outlier
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    z_true = 1.0 + 2.0 * (xx / w)  # 1m ~ 3m
    # True disparity: d_inv = (1/Z - 0.1) / 2.0  => 1/Z = 2.0 * d_inv + 0.1
    d_inv = ((1.0 / z_true) - 0.1) / 2.0
    rois, centers, depths = [], [], []
    for gx in range(5):
        for gy in range(4):
            x0, y0 = gx * 20 + 2, gy * 25 + 2
            rois.append([x0, y0, x0 + 14, y0 + 18])
            cx, cy = x0 + 7.0, y0 + 9.0
            centers.append([cx, cy])
            z_val = float(np.median(z_true[y0:y0 + 18, x0:x0 + 14]))
            # Inject 3 severe outliers
            if (gx, gy) in ((0, 0), (4, 3), (2, 2)):
                z_val += 3.5
            depths.append(z_val)
    obs_inv = SensorObservation(
        sensor_id="test_8x8",
        sensor_type="tof_zone",
        rois_xyxy=np.asarray(rois, dtype=np.int32),
        centers_uv=np.asarray(centers, dtype=np.float64),
        depths_m=np.asarray(depths, dtype=np.float64),
        confidences=np.ones(len(depths), dtype=np.float64),
        total_elements=len(depths),
        valid_elements=len(depths),
    )
    res_inv = get_calibrator("inv_affine").calibrate(d_inv, DEPTH_TYPE_RELATIVE_INVERSE, obs_inv, image_size=(w, h))
    res_rinv = get_calibrator("ransac_local_inv_affine").calibrate(
        d_inv, DEPTH_TYPE_RELATIVE_INVERSE, obs_inv, image_size=(w, h),
        target_segments=[((30.0, 40.0), (70.0, 40.0))],
    )
    err_rinv = float(np.mean(np.abs(res_rinv.depth_m - z_true)))
    assert err_rinv < 0.02, f"ransac_local_inv_affine MAE too high: {err_rinv}"
    print(
        f"[PASS] Calibrators: scale(0-safe)={res_scale.scale_s:.2f}, "
        f"inv_affine=(a={res_inv.scale_s:.3f}, b={res_inv.shift_t:.3f}), "
        f"ransac_local_inv_affine=(a={res_rinv.scale_s:.3f}, b={res_rinv.shift_t:.3f}, inliers={res_rinv.n_inliers}/{res_rinv.n_matched}, MAE={err_rinv:.4f}m)"
    )


def check_estimators():
    # 1) MetaDepth depth_type check
    from MDV.estimators.metadepth import MetaDepthEstimator
    from MDV.estimators.base import DEPTH_TYPE_RELATIVE_INVERSE
    da2_cfg = next(c for c in MetaDepthEstimator.MODEL_CONFIGS if c["name"] == "hyden_da2_reldepth")
    assert da2_cfg["depth_type"] == DEPTH_TYPE_RELATIVE_INVERSE, f"Wrong depth_type: {da2_cfg['depth_type']}"
    print("[PASS] MetaDepth hyden_da2_reldepth depth_type == relative_inverse_depth")

    # 2) Metric3D preprocessing, normalization, de-canonicalization check (mock model)
    from MDV.estimators.metric3d import Metric3DEstimator
    est = object.__new__(Metric3DEstimator)
    est.model_name = "metric3d_vit_small"
    est.device = torch.device("cpu")
    est.input_size = (616, 1064)
    captured = {}

    class DummyMetric3D(torch.nn.Module):
        def inference(self, data):
            x = data["input"]
            captured["shape"] = tuple(x.shape)
            captured["min"] = float(x.min())
            captured["max"] = float(x.max())
            # Return constant canonical depth = 2.0
            pred = torch.full((1, 1, x.shape[2], x.shape[3]), 2.0, dtype=torch.float32)
            return pred, None, {"prediction": pred}

    est.model = DummyMetric3D()
    rgb = np.full((2048, 2448, 3), 200, dtype=np.uint8)
    k = np.array([[3534.0, 0.0, 1224.0], [0.0, 3534.0, 1024.0], [0.0, 0.0, 1.0]], dtype=np.float32)
    out_metric = est.predict(rgb, intrinsics=k)
    out_rel = est.predict_relative(rgb, intrinsics=k)

    assert captured["shape"] == (1, 3, 616, 1064), f"Wrong ViT shape: {captured['shape']}"
    assert -3.0 < captured["min"] < 3.0 and -3.0 < captured["max"] < 3.0, f"Not ImageNet normalized: {captured}"
    assert out_metric.depth.shape == (2048, 2448)
    # scale = min(616/2048, 1064/2448) = 616/2048 = 0.30078125; f_scaled = 3534 * 0.30078125 = 1062.96
    expected_metric = 2.0 * (3534.0 * (616.0 / 2048.0) / 1000.0)
    assert abs(float(out_metric.depth.mean()) - expected_metric) < 0.02, (
        f"Expected metric={expected_metric:.4f}, got {out_metric.depth.mean():.4f}"
    )
    assert abs(float(out_rel.depth.mean()) - 2.0) < 1e-4, f"Expected canonical=2.0, got {out_rel.depth.mean():.4f}"
    print(
        f"[PASS] Metric3D: shape={captured['shape']}, norm_range=[{captured['min']:.2f},{captured['max']:.2f}], "
        f"canonical={out_rel.depth.mean():.3f}, metric={out_metric.depth.mean():.3f} (expected {expected_metric:.3f})"
    )

    # 3) NDDepth dual-variant import check in same process
    from MDV.estimators.nddepth import _import_newcrf_depth
    cls1 = _import_newcrf_depth("nddepth")
    cls2 = _import_newcrf_depth("nddepth_kittiofficial")
    assert cls1 is not cls2
    print("[PASS] NDDepth dual-variant sequential import succeeded in same process.")

    # 4) Marigold CPU fallback FP16->FP32 check
    from MDV.estimators.marigold import MarigoldEstimator
    m_est = object.__new__(MarigoldEstimator)
    m_est.model_name = "marigold-depth-v1-1"
    m_est.device = torch.device("cuda")
    m_est.half_precision = True

    class DummyPipe:
        def __init__(self):
            self.moved = []
        def to(self, *args, **kwargs):
            self.moved.append((args, kwargs))
            return self

    m_est.model = DummyPipe()
    m_est._move_model_to_device(torch.device("cpu"), cpu_fallback=False)
    assert m_est.half_precision is False and m_est.device.type == "cpu"
    assert m_est.model.moved[-1][1].get("dtype") == torch.float32
    print("[PASS] Marigold CPU fallback converts pipeline to float32.")


def check_benchmark_and_chart_export():
    from MDV.estimators.base import (
        BaseEstimator, AlgorithmOutput, RelativeDepthOutput,
        DEPTH_TYPE_METRIC, DEPTH_TYPE_RELATIVE, DEPTH_TYPE_RELATIVE_INVERSE,
    )
    from MDV.analysis import run_benchmark
    import export_chart_datasets as ecd

    class MockMarigold(BaseEstimator):
        SUPPORTS_EST_K = False
        REQUIRES_GT_K = True
        SUPPORTS_EST_PTS = False
        SUPPORTS_METRIC_DEPTH = False
        SUPPORTS_RELATIVE_DEPTH = True
        RELATIVE_DEPTH_TYPE = DEPTH_TYPE_RELATIVE

        def __init__(self, model_name="marigold-depth-v1-1", device=torch.device("cpu")):
            super().__init__(model_name, device)
            self.model = torch.nn.Identity()

        def load_model(self):
            pass

        def predict(self, rgb_img, intrinsics=None):
            raise NotImplementedError()

        def predict_relative(self, rgb_img, intrinsics=None):
            h, w = rgb_img.shape[:2]
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            # Linear relative depth in [0, 1] correlated with Z~3.0m
            depth = (0.1 + 0.8 * (xx / w)).astype(np.float32)
            return RelativeDepthOutput(depth=depth, intrinsics=intrinsics, depth_type=DEPTH_TYPE_RELATIVE)

    class MockInvRel(BaseEstimator):
        SUPPORTS_EST_K = True
        REQUIRES_GT_K = False
        SUPPORTS_EST_PTS = False
        SUPPORTS_METRIC_DEPTH = False
        SUPPORTS_RELATIVE_DEPTH = True
        RELATIVE_DEPTH_TYPE = DEPTH_TYPE_RELATIVE_INVERSE

        def __init__(self, model_name="dav2-large", device=torch.device("cpu")):
            super().__init__(model_name, device)
            self.model = torch.nn.Identity()

        def load_model(self):
            pass

        def predict(self, rgb_img, intrinsics=None):
            raise NotImplementedError()

        def predict_relative(self, rgb_img, intrinsics=None):
            h, w = rgb_img.shape[:2]
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            depth = (1.0 / (2.8 + 0.4 * (xx / w))).astype(np.float32)
            # Intentionally return a slightly perturbed estimated K to verify sensor_proj_k uses GT K
            est_k = np.array([[2800.0, 0.0, w / 2.0], [0.0, 2800.0, h / 2.0], [0.0, 0.0, 1.0]], dtype=np.float32)
            return RelativeDepthOutput(depth=depth, intrinsics=est_k, depth_type=DEPTH_TYPE_RELATIVE_INVERSE)

    with tempfile.TemporaryDirectory() as tmpdir:
        out_dir = os.path.join(tmpdir, "test_result")
        chart_dir = os.path.join(tmpdir, "report_chart_data")
        run_benchmark(
            test_models=[
                {
                    "name": "Marigold",
                    "cls": MockMarigold,
                    "model_name": "marigold-depth-v1-1",
                    "depth_mode": "relative",
                    "est_K": False,
                    "est_pts": False,
                    "calibrators": "auto",
                },
                {
                    "name": "DepthAnythingV2",
                    "cls": MockInvRel,
                    "model_name": "dav2-large",
                    "depth_mode": "relative",
                    "est_K": True,
                    "est_pts": False,
                    "calibrators": "auto",
                },
            ],
            dataset_dir="test_dataset",
            base_output_dir=out_dir,
            run_single_scenario=True,
            target_scenario_name="02_8x8ToF_sample",
            save_depth_vis=True,
            save_dist_vis=True,
            save_est_k=True,
            save_depth_npy=True,
            save_calib_vis=True,
            depth_extract_modes="median,foreground",
        )

        # Verify shared raw files are files (NOT nested dirs!)
        raw_dir = pathlib.Path(out_dir) / "02_8x8ToF_sample" / "Marigold_marigold-depth-v1-1_rel" / "_shared_raw"
        first_img_raw = sorted(raw_dir.iterdir())[0]
        assert (first_img_raw / "depth_raw.png").is_file(), "depth_raw.png missing!"
        assert (first_img_raw / "depth_rel_linear.npy").is_file(), "depth_rel_linear.npy should be a FILE, not dir!"

        raw_dir_inv = pathlib.Path(out_dir) / "02_8x8ToF_sample" / "DepthAnythingV2_dav2-large_rel_K" / "_shared_raw"
        first_inv_raw = sorted(raw_dir_inv.iterdir())[0]
        assert (first_inv_raw / "depth_rel_inv.npy").is_file(), "depth_rel_inv.npy missing!"
        assert (first_inv_raw / "intrinsics_estimated.txt").is_file(), "intrinsics_estimated.txt should be a FILE!"

        # Verify both inv_affine and ransac_local_inv_affine ran
        inv_conds = sorted(p.name for p in (pathlib.Path(out_dir) / "02_8x8ToF_sample" / "DepthAnythingV2_dav2-large_rel_K" / "conditions").iterdir())
        assert any("ransac_local_inv_affine" in c for c in inv_conds), f"Missing ransac_local_inv_affine: {inv_conds}"

        # Verify export_chart_datasets.py loads multi-condition CSVs & builds chart10!
        df = ecd.load_and_preprocess_data(result_dir=out_dir, dataset_dir="test_dataset")
        assert not df.empty, "export_chart_datasets loaded empty df!"
        assert "Marigold" in set(df["algorithm_7"]), f"Marigold missing from df: {set(df['algorithm_7'])}"
        assert "ransac_local_inv_affine" in set(df["calibrator_id"]), f"calibrators: {set(df['calibrator_id'])}"
        c10 = ecd.build_chart10_sensor_calibration_comparison(df)
        assert not c10.empty, "chart10 is empty!"

        # Test T2_D3.0_CA_S2 scenario name parsing
        sc_parsed = ecd.parse_scenario_name("T2_D3.0_CA_S2")
        assert sc_parsed["distance_m"] == 3.0 and sc_parsed["camera"] == "CA", f"Bad T2 parse: {sc_parsed}"

        print(
            f"[PASS] Full run_benchmark + export_chart_datasets: loaded {len(df)} rows, "
            f"algs={sorted(set(df['algorithm_7']))}, c10_rows={len(c10)}"
        )


if __name__ == "__main__":
    check_syntax()
    check_tof_z_cam_and_ndarray()
    check_calibrators()
    check_estimators()
    check_benchmark_and_chart_export()
    print("\nALL VERIFICATION CHECKS PASSED!")
