import os
import sys
import json
import glob
import time
import shutil
import cv2
import numpy as np

# Import actual production calibration_service from dataset_manager
sys.path.insert(0, "/home/winrain/projects/MonoDistVision/dataset_manager")
from services.calibration_service import (
    CORNERS_CACHE_VERSION,
    solve_camera_calibration_parallel,
    render_calib_corners_image,
)

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"
SCRATCH_ROOT = "/home/winrain/.gemini/antigravity/brain/438ce1fc-444d-4b48-a154-b271405e6e6a/scratch/verify_run"
VIS_OUT = "/home/winrain/.gemini/antigravity/brain/438ce1fc-444d-4b48-a154-b271405e6e6a/scratch/verify_vis"
if os.path.exists(SCRATCH_ROOT):
    shutil.rmtree(SCRATCH_ROOT)
if os.path.exists(VIS_OUT):
    shutil.rmtree(VIS_OUT)
os.makedirs(SCRATCH_ROOT, exist_ok=True)
os.makedirs(VIS_OUT, exist_ok=True)

scenarios = sorted(
    d for d in os.listdir(BASE)
    if os.path.isdir(os.path.join(BASE, d, "calibration"))
)

print(f"=== FULL VERIFICATION OF {len(scenarios)} DATASETS (CORNERS_CACHE_VERSION={CORNERS_CACHE_VERSION}) ===\n", flush=True)

summary_rows = []
for sc in scenarios:
    src_cdir = os.path.join(BASE, sc, "calibration")
    dst_cdir = os.path.join(SCRATCH_ROOT, sc, "calibration")
    os.makedirs(dst_cdir, exist_ok=True)

    # Copy config & old v1 cache (to verify automatic v1 cache invalidation!) and symlink images
    for fn in os.listdir(src_cdir):
        src_p = os.path.join(src_cdir, fn)
        dst_p = os.path.join(dst_cdir, fn)
        if fn.lower().endswith((".bmp", ".png", ".jpg", ".jpeg")):
            os.symlink(src_p, dst_p)
        elif fn in ("calib_config.json", "calib_corners_cache.json"):
            shutil.copy2(src_p, dst_p)

    old_res_p = os.path.join(src_cdir, "calib_result.json")
    old_res = json.load(open(old_res_p)) if os.path.exists(old_res_p) else {}
    old_bcounts = [f.get("board_count", 0) for f in old_res.get("files", [])]

    # 1st run: must automatically invalidate old v1 cache and compute fresh v2 results
    t0 = time.time()
    res = solve_camera_calibration_parallel(dst_cdir)
    dt1 = time.time() - t0

    # 2nd run: must hit v2 cache instantaneously and match exactly
    t1 = time.time()
    res2 = solve_camera_calibration_parallel(dst_cdir)
    dt2 = time.time() - t1
    assert res["status"] == "success", f"{sc} failed: {res}"
    assert res["rms"] == res2["rms"], f"{sc} cache mismatch!"

    # Verify cache file has detector_version == 2
    saved_cache = json.load(open(os.path.join(dst_cdir, "calib_corners_cache.json")))
    assert saved_cache.get("detector_version") == CORNERS_CACHE_VERSION

    files = res["files"]
    new_bcounts = [f["board_count"] for f in files]
    errs = [f["error_px"] for f in files if f["error_px"] is not None]
    outliers = [f["display_name"][:3] for f in files if f["is_outlier"]]
    k = res["camera_intrinsics"]
    d = res["distortion"]
    sc_chk = res["sanity_check"]

    print(
        f"[{sc:16s}] {dt1:4.1f}s (cache:{dt2:.2f}s) | "
        f"boards: {sum(old_bcounts):2d}->{sum(new_bcounts):2d} {new_bcounts} | "
        f"rms: {old_res.get('rms')}->{res['rms']:.4f} (max_file={max(errs):.4f}, outliers={outliers}) | "
        f"fx={k['fx']:.1f} fy={k['fy']:.1f} cx={k['cx']:.1f} cy={k['cy']:.1f} k3={d[4]:+.3f} | "
        f"aspect={sc_chk['aspect_ratio']['status']} pp={sc_chk['principal_point_shift']['status']} k3={sc_chk['distortion_k3']['status']} | "
        f"pose={res['pose_distribution']}",
        flush=True,
    )

    # Render corner overlays using actual render_calib_corners_image for T2_D0.3_CA_S2 and T2_D0.5_CA_S2
    if sc in ("T2_D0.3_CA_S2", "T2_D0.5_CA_S2"):
        cfg = json.load(open(os.path.join(dst_cdir, "calib_config.json")))
        pw, ph = int(cfg["pattern_w"]), int(cfg["pattern_h"])
        sc_vis = os.path.join(VIS_OUT, sc)
        os.makedirs(sc_vis, exist_ok=True)
        for fmeta in files:
            fn = fmeta["filename"]
            # Render all 8 of D0.3 and 008..014 of D0.5
            if sc == "T2_D0.3_CA_S2" or int(fn[:3]) >= 8:
                vis = render_calib_corners_image(os.path.join(dst_cdir, fn), pw, ph)
                vis = cv2.resize(vis, (vis.shape[1] // 2, vis.shape[0] // 2), interpolation=cv2.INTER_AREA)
                cv2.imwrite(os.path.join(sc_vis, fn.replace(".bmp", ".jpg")), vis, [cv2.IMWRITE_JPEG_QUALITY, 85])

    summary_rows.append((sc, old_res, res, dt1))

print("\n=== CHECKING checkerboard/app.py ===", flush=True)
import py_compile
py_compile.compile("/home/winrain/projects/MonoDistVision/checkerboard/app.py", doraise=True)
py_compile.compile("/home/winrain/projects/MonoDistVision/dataset_manager/services/calibration_service.py", doraise=True)
print("py_compile PASSED for calibration_service.py and checkerboard/app.py!", flush=True)

# Try reportlab PDF test if installed in this env
try:
    sys.path.insert(0, "/home/winrain/projects/MonoDistVision/checkerboard")
    import app as cb_app
    b_noborder = cb_app.create_checkerboard_pdf_bytes(mode="corners", corner_cols=6, corner_rows=5, square_size_mm=8.0, show_board_border=False).getvalue()
    b_border = cb_app.create_checkerboard_pdf_bytes(mode="corners", corner_cols=6, corner_rows=5, square_size_mm=8.0, show_board_border=True).getvalue()
    assert b_noborder.startswith(b"%PDF") and b_border.startswith(b"%PDF")
    assert b_noborder != b_border
    print(f"checkerboard PDF generation PASSED! (no_border={len(b_noborder)}B, with_border={len(b_border)}B)", flush=True)
except ImportError as e:
    print(f"reportlab not installed in venvs/base ({e}), syntax check passed.", flush=True)
