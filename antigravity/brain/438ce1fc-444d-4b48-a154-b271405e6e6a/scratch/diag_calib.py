import os
import sys
import json
import glob
import cv2
import numpy as np

print("OpenCV version:", cv2.__version__)
print("NumPy version:", np.__version__)

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"
OUT_DIR = "/home/winrain/.gemini/antigravity/brain/438ce1fc-444d-4b48-a154-b271405e6e6a/scratch/diag_out"
os.makedirs(OUT_DIR, exist_ok=True)


def get_rois(w, h):
    return [
        ("R0_center", (int(w * 0.20), int(h * 0.20), int(w * 0.80), int(h * 0.80))),
        ("R1_TL",     (0, 0, int(w * 0.58), int(h * 0.58))),
        ("R2_TR",     (int(w * 0.42), 0, w, int(h * 0.58))),
        ("R3_BL",     (0, int(h * 0.42), int(w * 0.58), h)),
        ("R4_BR",     (int(w * 0.42), int(h * 0.42), w, h)),
        ("R5_TC",     (int(w * 0.20), 0, int(w * 0.80), int(h * 0.58))),
        ("R6_BC",     (int(w * 0.20), int(h * 0.42), int(w * 0.80), h)),
        ("R7_ML",     (0, int(h * 0.20), int(w * 0.58), int(h * 0.80))),
        ("R8_MR",     (int(w * 0.42), int(h * 0.20), w, int(h * 0.80))),
        ("R9_FULL",   (0, 0, w, h)),
    ]


def mask_board(work_gray, corners, fill_val, expand=1.12):
    pts = corners.reshape(-1, 2).astype(np.float32)
    hull = cv2.convexHull(pts)
    hull_pts = hull.reshape(-1, 2)
    center = np.mean(hull_pts, axis=0)
    expanded = (center + (hull_pts - center) * expand).astype(np.int32)
    cv2.fillConvexPoly(work_gray, expanded, int(fill_val))


def run_pipeline(img_path, pat_w, pat_h, flags, use_sb=False, mask_expand=1.12, fill_mode="mean", downscale=1.0, trace=False, use_3x3_rois=False):
    img = cv2.imread(img_path)
    orig_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    work_gray = orig_gray.copy()
    h, w = orig_gray.shape
    mean_gray = int(np.mean(orig_gray))
    fill_val = mean_gray if fill_mode == "mean" else int(np.percentile(orig_gray, 85))

    if use_3x3_rois:
        # Tighter 3x3 overlapping grid ROIs
        rois = []
        xs = [(0, 0.40), (0.30, 0.70), (0.60, 1.0)]
        ys = [(0, 0.40), (0.30, 0.70), (0.60, 1.0)]
        for yi, (yf1, yf2) in enumerate(ys):
            for xi, (xf1, xf2) in enumerate(xs):
                rois.append((f"G_{yi}_{xi}", (int(w*xf1), int(h*yf1), int(w*xf2), int(h*yf2))))
        rois.append(("FULL", (0, 0, w, h)))
    else:
        rois = get_rois(w, h)

    pattern_h = (max(pat_w, pat_h), min(pat_w, pat_h))
    pattern_v = (min(pat_w, pat_h), max(pat_w, pat_h))
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.001)

    detected_boards = []
    detected_centers = []
    trace_lines = []

    for rname, (x1, y1, x2, y2) in rois:
        iter_idx = 0
        while len(detected_boards) < 50:
            iter_idx += 1
            work_crop = work_gray[y1:y2, x1:x2]
            orig_crop = orig_gray[y1:y2, x1:x2]
            if downscale != 1.0:
                sw = max(10, int(work_crop.shape[1] * downscale))
                sh = max(10, int(work_crop.shape[0] * downscale))
                search_crop = cv2.resize(work_crop, (sw, sh), interpolation=cv2.INTER_AREA)
            else:
                search_crop = work_crop

            ret = False
            corners = None
            if use_sb:
                ret, corners = cv2.findChessboardCornersSB(search_crop, pattern_h, flags)
                if not ret and pattern_v != pattern_h:
                    ret, corners = cv2.findChessboardCornersSB(search_crop, pattern_v, flags)
                    if ret:
                        h_pat, w_pat = pattern_v
                        corners = np.transpose(corners.reshape(h_pat, w_pat, 1, 2), (1, 0, 2, 3)).reshape(-1, 1, 2)
                if ret and downscale != 1.0:
                    corners = corners / downscale
                    corners = cv2.cornerSubPix(orig_crop, corners.astype(np.float32), (11, 11), (-1, -1), criteria)
            else:
                ret, corners = cv2.findChessboardCorners(search_crop, pattern_h, flags)
                if ret:
                    if downscale != 1.0:
                        corners = corners / downscale
                    corners = cv2.cornerSubPix(orig_crop, corners.astype(np.float32), (11, 11), (-1, -1), criteria)
                elif pattern_v != pattern_h:
                    ret, corners = cv2.findChessboardCorners(search_crop, pattern_v, flags)
                    if ret:
                        if downscale != 1.0:
                            corners = corners / downscale
                        corners = cv2.cornerSubPix(orig_crop, corners.astype(np.float32), (11, 11), (-1, -1), criteria)
                        h_pat, w_pat = pattern_v
                        corners = np.transpose(corners.reshape(h_pat, w_pat, 1, 2), (1, 0, 2, 3)).reshape(-1, 1, 2)

            if not ret or corners is None:
                if trace and iter_idx == 1:
                    trace_lines.append(f"  {rname}: FAIL")
                break

            global_corners = corners.reshape(-1, 1, 2).astype(np.float32).copy()
            global_corners[:, 0, 0] += x1
            global_corners[:, 0, 1] += y1

            mask_board(work_gray, global_corners, fill_val, expand=mask_expand)

            pts = global_corners[:, 0, :]
            center = np.mean(pts, axis=0)
            span = float(np.linalg.norm(np.max(pts, axis=0) - np.min(pts, axis=0)))
            dup_thresh = max(25.0, min(span * 0.45, 160.0))

            is_dup = any(
                np.linalg.norm(center - prev_c) < min(dup_thresh, prev_thresh)
                for prev_c, prev_thresh in detected_centers
            )
            if trace:
                trace_lines.append(f"  {rname}#{iter_idx}: OK center=({center[0]:.0f},{center[1]:.0f}) span={span:.0f} dup={is_dup}")
            if not is_dup:
                detected_centers.append((center, dup_thresh))
                detected_boards.append(global_corners)

    return detected_boards, trace_lines, (w, h)


def check_board_quality(boards, pat_w, pat_h):
    """Check if detected boards have regular grid spacing (detect jumping across boards or border snapping)."""
    bad = 0
    details = []
    for bi, b in enumerate(boards):
        pts = b.reshape(pat_h, pat_w, 2)
        # horizontal steps
        dx = np.linalg.norm(pts[:, 1:, :] - pts[:, :-1, :], axis=2)
        dy = np.linalg.norm(pts[1:, :, :] - pts[:-1, :, :], axis=2)
        med_d = np.median(np.concatenate([dx.ravel(), dy.ravel()]))
        max_ratio = max(dx.max() / med_d, dy.max() / med_d, med_d / max(dx.min(), 1e-6), med_d / max(dy.min(), 1e-6))
        # also check collinearity / angle regularity
        is_bad = max_ratio > 1.35
        if is_bad:
            bad += 1
        details.append((bi, med_d, max_ratio, is_bad))
    return bad, details


def eval_mode(sc, pat_w, pat_h, label, **kwargs):
    cdir = os.path.join(BASE, sc, "calibration")
    bmps = sorted(glob.glob(os.path.join(cdir, "*.bmp")))
    counts = []
    bad_total = 0
    all_obj = []
    all_img = []
    objp = np.zeros((pat_w * pat_h, 3), dtype=np.float32)
    objp[:, :2] = np.mgrid[0:pat_w, 0:pat_h].T.reshape(-1, 2) * 8.0
    img_size = None
    for bmp in bmps:
        boards, _, sz = run_pipeline(bmp, pat_w, pat_h, **kwargs)
        img_size = sz
        counts.append(len(boards))
        bad, _ = check_board_quality(boards, max(pat_w, pat_h), min(pat_w, pat_h))
        bad_total += bad
        for b in boards:
            all_obj.append(objp)
            all_img.append(b)
    rms_str = "N/A"
    if len(all_img) >= 4:
        ret, mtx, dist, _, _ = cv2.calibrateCamera(all_obj, all_img, img_size, None, None)
        rms_str = f"rms={ret:.4f}, fx={mtx[0,0]:.1f}, fy={mtx[1,1]:.1f}, cx={mtx[0,2]:.1f}, cy={mtx[1,2]:.1f}, k3={dist.ravel()[4]:.3f}"
    print(f"[{sc}] {label:42s} | boards={counts} sum={sum(counts):3d} bad={bad_total:2d} | {rms_str}")


flags_orig = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FAST_CHECK
flags_nofast = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
flags_plain = cv2.CALIB_CB_ADAPTIVE_THRESH
flags_filter = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FILTER_QUADS
flags_sb = cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_EXHAUSTIVE + cv2.CALIB_CB_ACCURACY
flags_sb_fast = cv2.CALIB_CB_NORMALIZE_IMAGE

print("\n=== 1. ABLATION ON T2_D0.3_CA_S2 (5x5) ===")
eval_mode("T2_D0.3_CA_S2", 5, 5, "orig (AT+NORM+FAST, exp=1.12)", flags=flags_orig)
eval_mode("T2_D0.3_CA_S2", 5, 5, "no FAST_CHECK (AT+NORM)", flags=flags_nofast)
eval_mode("T2_D0.3_CA_S2", 5, 5, "AT only (no NORM, no FAST)", flags=flags_plain)
eval_mode("T2_D0.3_CA_S2", 5, 5, "AT+NORM+FILTER_QUADS", flags=flags_filter)
eval_mode("T2_D0.3_CA_S2", 5, 5, "orig + downscale=0.5", flags=flags_orig, downscale=0.5)
eval_mode("T2_D0.3_CA_S2", 5, 5, "orig + downscale=0.25", flags=flags_orig, downscale=0.25)
eval_mode("T2_D0.3_CA_S2", 5, 5, "orig + exp=1.55 + white_fill", flags=flags_orig, mask_expand=1.55, fill_mode="white")
eval_mode("T2_D0.3_CA_S2", 5, 5, "orig + 3x3 ROIs", flags=flags_orig, use_3x3_rois=True)
eval_mode("T2_D0.3_CA_S2", 5, 5, "SB (NORM) + exp=1.55", flags=flags_sb_fast, use_sb=True, mask_expand=1.55, fill_mode="white")
eval_mode("T2_D0.3_CA_S2", 5, 5, "SB (NORM+EXH+ACC) + exp=1.55", flags=flags_sb, use_sb=True, mask_expand=1.55, fill_mode="white")
eval_mode("T2_D0.3_CA_S2", 5, 5, "SB (NORM) + 3x3 ROIs + exp=1.55", flags=flags_sb_fast, use_sb=True, mask_expand=1.55, fill_mode="white", use_3x3_rois=True)

print("\n=== 2. ABLATION ON T2_D0.5_CA_S2 (12x8) ===")
eval_mode("T2_D0.5_CA_S2", 12, 8, "orig (AT+NORM+FAST, exp=1.12)", flags=flags_orig)
eval_mode("T2_D0.5_CA_S2", 12, 8, "no FAST_CHECK (AT+NORM)", flags=flags_nofast)
eval_mode("T2_D0.5_CA_S2", 12, 8, "AT only (no NORM, no FAST)", flags=flags_plain)
eval_mode("T2_D0.5_CA_S2", 12, 8, "AT+NORM+FILTER_QUADS", flags=flags_filter)
eval_mode("T2_D0.5_CA_S2", 12, 8, "orig + downscale=0.5", flags=flags_orig, downscale=0.5)
eval_mode("T2_D0.5_CA_S2", 12, 8, "orig + exp=1.30 + white_fill", flags=flags_orig, mask_expand=1.30, fill_mode="white")
eval_mode("T2_D0.5_CA_S2", 12, 8, "orig + 3x3 ROIs", flags=flags_orig, use_3x3_rois=True)
eval_mode("T2_D0.5_CA_S2", 12, 8, "SB (NORM) + exp=1.30", flags=flags_sb_fast, use_sb=True, mask_expand=1.30, fill_mode="white")
eval_mode("T2_D0.5_CA_S2", 12, 8, "SB (NORM) + 3x3 ROIs + exp=1.30", flags=flags_sb_fast, use_sb=True, mask_expand=1.30, fill_mode="white", use_3x3_rois=True)

print("\n=== 3. DETAILED TRACE ON REPRESENTATIVE IMAGES ===")
for sc, fname, pw, ph in [
    ("T2_D0.3_CA_S2", "001. Image_20260828221301819.bmp", 5, 5),
    ("T2_D0.3_CA_S2", "002. Image_20260828221506384.bmp", 5, 5),
    ("T2_D0.3_CA_S2", "005. Image_20260828222047787.bmp", 5, 5),
    ("T2_D0.5_CA_S2", "008. Image_20260828205835017.bmp", 12, 8),
    ("T2_D0.5_CA_S2", "013. Image_20260828210436411.bmp", 12, 8),
    ("T2_D0.5_CA_S2", "014. Image_20260828210607346.bmp", 12, 8),
]:
    p = os.path.join(BASE, sc, "calibration", fname)
    print(f"\n--- Trace {sc}/{fname} (orig) ---")
    _, lines, _ = run_pipeline(p, pw, ph, flags=flags_orig, trace=True)
    for ln in lines:
        print(ln)
    print(f"--- Trace {sc}/{fname} (no FAST_CHECK) ---")
    _, lines, _ = run_pipeline(p, pw, ph, flags=flags_nofast, trace=True)
    for ln in lines:
        print(ln)
