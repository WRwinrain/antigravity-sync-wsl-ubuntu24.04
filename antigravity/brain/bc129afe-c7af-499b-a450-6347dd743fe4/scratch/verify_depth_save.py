"""Comprehensive verification for relative depth inference and selective .npy saving."""
from __future__ import annotations

import contextlib
import json
import os
import sys
import tempfile
import types
from pathlib import Path

import numpy as np
from PIL import Image

PROJECT_ROOT = Path("/home/winrain/projects/MonoDistVision")
sys.path.insert(0, str(PROJECT_ROOT))

# Lightweight stubs only if torch / cv2 / matplotlib are unavailable in sandbox
if "torch" not in sys.modules:
    try:
        import torch  # noqa: F401
    except ImportError:
        torch_mod = types.ModuleType("torch")

        class _Device:
            def __init__(self, spec="cpu"):
                self.type = str(spec).split(":")[0]

            def __str__(self):
                return self.type

        class _Cuda:
            class OutOfMemoryError(RuntimeError):
                pass

            @staticmethod
            def is_available():
                return False

            @staticmethod
            def synchronize():
                pass

            @staticmethod
            def empty_cache():
                pass

            @staticmethod
            def ipc_collect():
                pass

        class _Amp:
            @staticmethod
            @contextlib.contextmanager
            def autocast(*args, **kwargs):
                yield

        @contextlib.contextmanager
        def _inference_mode():
            yield

        torch_mod.device = _Device
        torch_mod.cuda = _Cuda
        torch_mod.amp = _Amp
        torch_mod.inference_mode = _inference_mode
        torch_mod.float16 = "float16"
        torch_mod.nn = types.ModuleType("torch.nn")
        torch_mod.nn.functional = types.ModuleType("torch.nn.functional")
        sys.modules["torch"] = torch_mod
        sys.modules["torch.nn"] = torch_mod.nn
        sys.modules["torch.nn.functional"] = torch_mod.nn.functional

try:
    import cv2  # noqa: F401
except ImportError:
    cv2_mod = types.ModuleType("cv2")
    cv2_mod.COLOR_RGB2BGR = 4
    cv2_mod.LINE_AA = 16
    cv2_mod.FONT_HERSHEY_SIMPLEX = 0
    cv2_mod.cvtColor = lambda img, code: img.copy()
    cv2_mod.line = lambda *a, **kw: None
    cv2_mod.circle = lambda *a, **kw: None
    cv2_mod.putText = lambda *a, **kw: None
    cv2_mod.rectangle = lambda *a, **kw: None
    cv2_mod.addWeighted = lambda src1, a, src2, b, g, dst: dst
    cv2_mod.getTextSize = lambda *a, **kw: ((50, 12), 4)
    cv2_mod.imwrite = lambda path, img: (Path(path).write_bytes(b"PNG"), True)[1]
    sys.modules["cv2"] = cv2_mod

try:
    import matplotlib  # noqa: F401
except ImportError:
    mpl_mod = types.ModuleType("matplotlib")
    mpl_mod.use = lambda *a, **kw: None
    plt_mod = types.ModuleType("matplotlib.pyplot")
    plt_mod.imsave = lambda path, arr, cmap=None: Path(path).write_bytes(b"PNG")
    mpl_mod.pyplot = plt_mod
    sys.modules["matplotlib"] = mpl_mod
    sys.modules["matplotlib.pyplot"] = plt_mod

import execute_all
from MDV.analysis import (
    evaluate_single_image,
    get_model_config_tag,
    run_benchmark,
    validate_model_config,
)
from MDV.base import (
    AlgorithmOutput,
    BaseEstimator,
    DEPTH_TYPE_CANONICAL,
    DEPTH_TYPE_METRIC,
    DEPTH_TYPE_RELATIVE,
    DEPTH_TYPE_RELATIVE_INVERSE,
    RelativeDepthOutput,
    get_depth_npy_filename,
    infer_depth_type_from_filename,
)
from MDV.depth_anything import DepthAnythingV2Estimator, DepthAnythingV3Estimator
from MDV.io import load_depth_npy, save_depth_npy
from MDV.metadepth import MetaDepthEstimator
from MDV.metric3d import Metric3DEstimator


def test_folder_tags():
    assert get_model_config_tag({
        "name": "DepthAnythingV3",
        "model_name": "da3-large",
        "depth_mode": "relative",
        "est_K": True,
        "est_pts": False,
    }) == "DepthAnythingV3_da3-large_rel_K"

    assert get_model_config_tag({
        "name": "DepthAnythingV2",
        "model_name": "dav2-large",
        "depth_mode": "relative",
        "est_K": False,
        "est_pts": False,
    }) == "DepthAnythingV2_dav2-large_rel"

    assert get_model_config_tag({
        "name": "UniDepthV2",
        "model_name": "unidepth-v2-vitl14",
        "est_K": True,
        "est_pts": True,
    }) == "UniDepthV2_unidepth-v2-vitl14_K_pts"

    tag, desc = execute_all.format_model_spec_label({
        "name": "DepthAnythingV3",
        "model_name": "da3-large",
        "depth_mode": "relative",
        "est_K": True,
        "est_pts": False,
    })
    assert tag == "DepthAnythingV3_da3-large_rel_K"
    assert "상대깊이" in desc
    print("[PASS] test_folder_tags")


def test_validation():
    class MetricOnly(BaseEstimator):
        SUPPORTS_EST_K = False
        REQUIRES_GT_K = True
        SUPPORTS_EST_PTS = False
        def load_model(self): pass
        def predict(self, rgb_img, intrinsics=None): raise NotImplementedError

    # Metric-only blocked on relative mode
    assert validate_model_config(MetricOnly, "t1", est_K=False, est_pts=False, depth_mode="metric") is True
    assert validate_model_config(MetricOnly, "t2", est_K=False, est_pts=False, depth_mode="relative") is False
    assert validate_model_config(MetricOnly, "t3", est_K=True, est_pts=False, depth_mode="metric") is False

    # DepthAnything V2/V3 per-model validation
    assert validate_model_config(DepthAnythingV2Estimator, "v2_rel", est_K=False, est_pts=False, model_name="dav2-large", depth_mode="relative") is True
    assert validate_model_config(DepthAnythingV2Estimator, "v2_rel_bad", est_K=False, est_pts=False, model_name="dav2-large", depth_mode="metric") is False
    assert validate_model_config(DepthAnythingV2Estimator, "v2_met_bad", est_K=False, est_pts=False, model_name="dav2-metric-indoor-small", depth_mode="relative") is False
    assert validate_model_config(DepthAnythingV3Estimator, "v3_rel_k", est_K=True, est_pts=False, model_name="da3-large", depth_mode="relative") is True
    assert validate_model_config(DepthAnythingV3Estimator, "v3_mono_k_bad", est_K=True, est_pts=False, model_name="da3mono-large", depth_mode="relative") is False
    assert validate_model_config(DepthAnythingV3Estimator, "v3_rel_pts_bad", est_K=True, est_pts=True, model_name="da3-large", depth_mode="relative") is False

    # Metric3D validation (supports both metric & relative, est_K=False only)
    assert validate_model_config(Metric3DEstimator, "m3d_met", est_K=False, est_pts=False, model_name="metric3d_vit_small", depth_mode="metric") is True
    assert validate_model_config(Metric3DEstimator, "m3d_rel", est_K=False, est_pts=False, model_name="metric3d_vit_small", depth_mode="relative") is True
    assert validate_model_config(Metric3DEstimator, "m3d_rel_k_bad", est_K=True, est_pts=False, model_name="metric3d_vit_small", depth_mode="relative") is False
    k_canon = Metric3DEstimator._build_canonical_k(640, 480)
    assert k_canon.shape == (3, 3) and k_canon[0, 0] == 1000.0 and k_canon[0, 2] == 320.0 and k_canon[1, 2] == 240.0

    # MetaDepth validation (mogev2 metric+K+pts vs da2 relative-only)
    assert validate_model_config(MetaDepthEstimator, "md_met_ok", est_K=True, est_pts=True, model_name="hyden_mogev2_metric_point", depth_mode="metric") is True
    assert validate_model_config(MetaDepthEstimator, "md_met_k_bad", est_K=False, est_pts=True, model_name="hyden_mogev2_metric_point", depth_mode="metric") is False
    assert validate_model_config(MetaDepthEstimator, "md_met_rel_bad", est_K=True, est_pts=False, model_name="hyden_mogev2_metric_point", depth_mode="relative") is False
    assert validate_model_config(MetaDepthEstimator, "md_rel_ok", est_K=False, est_pts=False, model_name="hyden_da2_reldepth", depth_mode="relative") is True
    assert validate_model_config(MetaDepthEstimator, "md_rel_met_bad", est_K=False, est_pts=False, model_name="hyden_da2_reldepth", depth_mode="metric") is False
    assert validate_model_config(MetaDepthEstimator, "md_rel_k_bad", est_K=True, est_pts=False, model_name="hyden_da2_reldepth", depth_mode="relative") is False
    assert validate_model_config(MetaDepthEstimator, "md_rel_pts_bad", est_K=False, est_pts=True, model_name="hyden_da2_reldepth", depth_mode="relative") is False
    print("[PASS] test_validation")


def test_parse_save_options():
    assert execute_all.parse_save_options("") == (False, False, False, False)
    assert execute_all.parse_save_options("0") == (False, False, False, False)
    assert execute_all.parse_save_options("n") == (False, False, False, False)
    assert execute_all.parse_save_options("all") == (True, True, True, True)
    assert execute_all.parse_save_options("1-4") == (True, True, True, True)
    assert execute_all.parse_save_options("1,2") == (True, True, False, False)
    assert execute_all.parse_save_options("1,4") == (True, False, False, True)
    assert execute_all.parse_save_options("4") == (False, False, False, True)
    assert execute_all.parse_save_options("depth,npy") == (True, False, False, True)
    assert execute_all.parse_save_options("2-3") == (False, True, True, False)

    for bad in ("0,1", "5", "1-5", "abc"):
        try:
            execute_all.parse_save_options(bad)
            raise AssertionError(f"Expected ValueError for '{bad}'")
        except ValueError:
            pass
    print("[PASS] test_parse_save_options")


def test_save_and_benchmark_e2e():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # 1. save_depth_npy unit check
        arr3d = np.ones((1, 8, 10), dtype=np.float64) * 2.5
        p = save_depth_npy(str(tmp_path / "unit"), arr3d, filename="depth_metric.npy")
        loaded = np.load(p)
        assert loaded.shape == (8, 10) and loaded.dtype == np.float32
        assert np.allclose(loaded, 2.5)

        # 2. Synthetic scenario dataset
        ds_dir = tmp_path / "dataset"
        sc_dir = ds_dir / "SC_TEST"
        img_dir = sc_dir / "001_img"
        img_dir.mkdir(parents=True)
        (sc_dir / "SC_TEST.json").write_text(json.dumps({"name": "SC_TEST"}), encoding="utf-8")
        Image.fromarray(np.zeros((16, 20, 3), dtype=np.uint8)).save(img_dir / "001_img.png")
        k_mat = [[100.0, 0.0, 10.0], [0.0, 100.0, 8.0], [0.0, 0.0, 1.0]]
        img_meta = {
            "camera_intrinsics": {"K_matrix": k_mat},
            "measurements": [
                {"measurement_id": "M1", "point1": [5, 8], "point2": [15, 8], "ground_truth_m": 0.2}
            ],
        }
        (img_dir / "001_img.json").write_text(json.dumps(img_meta), encoding="utf-8")

        class DummyMetricEst(BaseEstimator):
            SUPPORTS_EST_K = False
            REQUIRES_GT_K = True
            SUPPORTS_EST_PTS = False
            SUPPORTS_METRIC_DEPTH = True
            SUPPORTS_RELATIVE_DEPTH = False

            def __init__(self, model_name, device):
                super().__init__(model_name, device)
                self.load_model()

            def load_model(self):
                self.model = object()

            def predict(self, rgb_img, intrinsics=None):
                h, w = rgb_img.shape[:2]
                return AlgorithmOutput(
                    depth=np.full((h, w), 2.0, dtype=np.float32),
                    intrinsics=intrinsics,
                    points=None,
                )

        class DummyRelativeEst(BaseEstimator):
            SUPPORTS_EST_K = True
            REQUIRES_GT_K = False
            SUPPORTS_EST_PTS = False
            SUPPORTS_METRIC_DEPTH = False
            SUPPORTS_RELATIVE_DEPTH = True
            RELATIVE_DEPTH_TYPE = "relative_depth"

            def __init__(self, model_name, device):
                super().__init__(model_name, device)
                self.load_model()

            def load_model(self):
                self.model = object()

            def predict(self, rgb_img, intrinsics=None):
                raise ValueError("relative only")

            def predict_relative(self, rgb_img, intrinsics=None):
                h, w = rgb_img.shape[:2]
                return RelativeDepthOutput(
                    depth=np.linspace(0.0, 10.0, h * w, dtype=np.float32).reshape(h, w),
                    intrinsics=np.array(k_mat, dtype=np.float32),
                    depth_type="relative_depth",
                )

        out_dir = tmp_path / "out"
        run_benchmark(
            test_models=[
                {"name": "DummyM", "cls": DummyMetricEst, "model_name": "m1", "est_K": False, "est_pts": False},
                {"name": "DummyR", "cls": DummyRelativeEst, "model_name": "r1", "depth_mode": "relative", "est_K": True, "est_pts": False},
            ],
            dataset_dir=str(ds_dir),
            base_output_dir=str(out_dir),
            save_depth_vis=True,
            save_dist_vis=True,
            save_est_k=True,
            save_depth_npy=True,
        )

        # Verify Metric outputs
        m_sc_dir = out_dir / "SC_TEST" / "DummyM_m1"
        m_img_dir = m_sc_dir / "001_img"
        assert (m_img_dir / "depth_metric.npy").is_file()
        assert not (m_img_dir / "depth_rel_linear.npy").exists()
        assert (m_img_dir / "depth_result.png").is_file()
        assert (m_img_dir / "dist_result.png").is_file()
        assert (m_sc_dir / "result_SC_TEST_DummyM_m1_result.csv").is_file()

        # Verify Relative outputs (folder tag has _rel before _K, Option B filename!)
        r_sc_dir = out_dir / "SC_TEST" / "DummyR_r1_rel_K"
        r_img_dir = r_sc_dir / "001_img"
        assert (r_img_dir / "depth_rel_linear.npy").is_file()
        assert not (r_img_dir / "depth_metric.npy").exists()
        assert (r_img_dir / "depth_result.png").is_file()
        assert (r_img_dir / "intrinsics_estimated.txt").is_file()
        assert not (r_img_dir / "dist_result.png").exists()
        assert not (r_sc_dir / "result_SC_TEST_DummyR_r1_rel_K_result.csv").exists()

        # Verify load_depth_npy auto-detects depth_type from filename
        loaded_rel, inferred_dt, resolved_p = load_depth_npy(str(r_img_dir))
        assert loaded_rel.shape == (16, 20) and inferred_dt == DEPTH_TYPE_RELATIVE
        assert resolved_p.endswith("depth_rel_linear.npy")

        # Verify all 4 depth_type filename mappings (Option B)
        assert get_depth_npy_filename(DEPTH_TYPE_METRIC) == "depth_metric.npy"
        assert get_depth_npy_filename(DEPTH_TYPE_RELATIVE) == "depth_rel_linear.npy"
        assert get_depth_npy_filename(DEPTH_TYPE_RELATIVE_INVERSE) == "depth_rel_inv.npy"
        assert get_depth_npy_filename(DEPTH_TYPE_CANONICAL) == "depth_rel_canon.npy"
        assert infer_depth_type_from_filename("depth_rel_inv.npy") == DEPTH_TYPE_RELATIVE_INVERSE
        assert infer_depth_type_from_filename("depth_rel_canon.npy") == DEPTH_TYPE_CANONICAL
        assert Metric3DEstimator.RELATIVE_DEPTH_TYPE == DEPTH_TYPE_CANONICAL

        # Verify inverse & canonical saving via evaluate_single_image
        for dt, expected_fname in (
            (DEPTH_TYPE_RELATIVE_INVERSE, "depth_rel_inv.npy"),
            (DEPTH_TYPE_CANONICAL, "depth_rel_canon.npy"),
        ):
            sub_dir = tmp_path / dt
            evaluate_single_image(
                rgb_arr=np.zeros((16, 20, 3), dtype=np.uint8),
                output=RelativeDepthOutput(
                    depth=np.ones((16, 20), dtype=np.float32),
                    intrinsics=None,
                    depth_type=dt,
                    canonical_focal=1000.0 if dt == DEPTH_TYPE_CANONICAL else None,
                ),
                img_meta=img_meta,
                img_id="001_img",
                k_matrix=None,
                est_K=False,
                est_pts=False,
                img_output_dir=str(sub_dir),
                save_depth_vis=False,
                save_dist_vis=False,
                save_est_k=False,
                save_depth_npy=True,
            )
            assert (sub_dir / expected_fname).is_file()
            _, det_dt, _ = load_depth_npy(str(sub_dir))
            assert det_dt == dt

        # Verify AlgorithmOutput with both metric + relative_depth (inverse) saves both
        dual_dir = tmp_path / "dual"
        dual_out = AlgorithmOutput(
            depth=np.ones((16, 20), dtype=np.float32) * 2.0,
            intrinsics=np.array(k_mat, dtype=np.float32),
            relative_depth=np.ones((16, 20), dtype=np.float32) * 0.5,
            relative_depth_type=DEPTH_TYPE_RELATIVE_INVERSE,
        )
        evaluate_single_image(
            rgb_arr=np.zeros((16, 20, 3), dtype=np.uint8),
            output=dual_out,
            img_meta=img_meta,
            img_id="001_img",
            k_matrix=np.array(k_mat, dtype=np.float32),
            est_K=False,
            est_pts=False,
            img_output_dir=str(dual_dir),
            save_depth_vis=False,
            save_dist_vis=False,
            save_est_k=False,
            save_depth_npy=True,
        )
        assert (dual_dir / "depth_metric.npy").is_file()
        assert (dual_dir / "depth_rel_inv.npy").is_file()

    print("[PASS] test_save_and_benchmark_e2e")


if __name__ == "__main__":
    test_folder_tags()
    test_validation()
    test_parse_save_options()
    test_save_and_benchmark_e2e()
    print("\nALL VERIFICATION TESTS PASSED!")
