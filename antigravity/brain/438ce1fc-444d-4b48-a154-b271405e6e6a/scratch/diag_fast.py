import os
import glob
import time
import cv2
import numpy as np

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"
OUT_DIR = "/home/winrain/.gemini/antigravity/brain/438ce1fc-444d-4b48-a154-b271405e6e6a/scratch/diag_out"
os.makedirs(OUT_DIR, exist_ok=True)


def get_orig_rois(w, h):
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


def get_3x3_rois(w, h):
    rois = []
    xs = [(0.0, 0.40), (0.30, 0.70), (0.60, 1.0)]
    ys = [(0.0, 0.40), (0.30, 0.70), (0.60, 1.0)]
    for yi, (yf1, yf2) in enumerate(ys):
        for xi, (xf1, xf2) in enumerate(xs):
            rois.append((f"G_{yi}_{xi}", (int(w * xf1), int(h * yf1), int(w * xf2), int(h * yf2))))
    rois.append(("FULL", (0, 0, w, h)))
    return rois


def mask_board(work_gray, corners, fill_val, expand=1.12):
    pts = corners.reshape(-1, 2).astype(np.float32)
    hull = cv2.convexHull(pts)
    hull_pts = hull.reshape(-1, 2)
    center = np.mean(hull_pts, axis=0)
    expanded = (center + (hull_pts - center) * expand).astype(np.int32)
    cv2.fillConvexPoly(work_gray, expanded, int(fill_val))


def run_pipeline(img_path, pat_w, pat_h, flags, use_sb=False, mask_expand=1.12, fill_mode="mean", downscale=1.0, roi_mode="orig", trace=False):
    img = cv2.imread(img_path)
    orig_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    work_gray = orig_gray.copy()
    h, w = orig_gray.shape
    fill_val = int(np.mean(orig_gray)) if fill_mode == "mean" else int(np.percentile(orig_gray, 90))

    rois = get_3x3_rois(w, h) if roi_mode == "3x3" else get_orig_rois(w, h)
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
                trace_lines.append(f"  {rname}#{iter_idx}: OK c=({center[0]:.0f},{center[1]:.0f}) span={span:.0f} dup={is_dup}")
            if not is_dup:
                detected_centers.append((center, dup_thresh))
                detected_boards.append(global_corners)

    return detected_boards, trace_lines, (w, h)


def eval_mode(sc, pat_w, pat_h, label, **kwargs):
    t0 = time.time()
    cdir = os.path.join(BASE, sc, "calibration")
    bmps = sorted(glob.glob(os.path.join(cdir, "*.bmp")))
    counts = []
    all_obj, all_img, all_fn = [], [], []
    objp = np.zeros((pat_w * pat_h, 3), dtype=np.float32)
    objp[:, :2] = np.mgrid[0:max(pat_w, pat_h), 0:min(pat_w, pat_h)].T.reshape(-1, 2) * 8.0
    img_size = None
    for bmp in bmps:
        boards, _, sz = run_pipeline(bmp, pat_w, pat_h, **kwargs)
        img_size = sz
        counts.append(len(boards))
        for b in boards:
            all_obj.append(objp)
            all_img.append(b)
            all_fn.append(os.path.basename(bmp)[:3])
    rms_str = "N/A"
    if len(all_img) >= 4:
        ret, mtx, dist, rvecs, tvecs = cv2.calibrateCamera(all_obj, all_img, img_size, None, None)
        errs = []
        for i in range(len(all_obj)):
            proj, _ = cv2.projectPoints(all_obj[i], rvecs[i], tvecs[i], mtx, dist)
            err = float(np.sqrt(np.mean(np.sum((all_img[i].reshape(-1, 2) - proj.reshape(-1, 2)) ** 2, axis=1))))
            errs.append((err, all_fn[i]))
        med_e = float(np.median([e[0] for e in errs]))
        max_e = max(errs)
        rms_str = f"rms={ret:.4f} (med={med_e:.3f}, max={max_e[0]:.2f}@{max_e[1]}) fx={mtx[0,0]:.1f} fy={mtx[1,1]:.1f} cx={mtx[0,2]:.1f} cy={mtx[1,2]:.1f} k3={dist.ravel()[4]:.2f}"
    print(f"[{sc}] {label:38s} ({time.time()-t0:4.1f}s) | n={sum(counts):3d} {counts} | {rms_str}", flush=True)
    return all_img, all_fn


flags_orig = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FAST_CHECK
flags_nofast = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
flags_sb = cv2.CALIB_CB_NORMALIZE_IMAGE

print("=== A. T2_D0.5_CA_S2 (12x8) ABLATION ===", flush=True)
eval_mode("T2_D0.5_CA_S2", 12, 8, "orig (AT+NORM+FAST, exp=1.12)", flags=flags_orig)
eval_mode("T2_D0.5_CA_S2", 12, 8, "no FAST_CHECK", flags=flags_nofast)
eval_mode("T2_D0.5_CA_S2", 12, 8, "orig + exp=1.35 + white", flags=flags_orig, mask_expand=1.35, fill_mode="white")
eval_mode("T2_D0.5_CA_S2", 12, 8, "orig + downscale=0.5", flags=flags_orig, downscale=0.5)
eval_mode("T2_D0.5_CA_S2", 12, 8, "orig + downscale=0.5 + exp=1.35", flags=flags_orig, downscale=0.5, mask_expand=1.35, fill_mode="white")
eval_mode("T2_D0.5_CA_S2", 12, 8, "orig + 3x3 ROIs", flags=flags_orig, roi_mode="3x3")
eval_mode("T2_D0.5_CA_S2", 12, 8, "orig + 3x3 + exp=1.35 + white", flags=flags_orig, roi_mode="3x3", mask_expand=1.35, fill_mode="white")
eval_mode("T2_D0.5_CA_S2", 12, 8, "SB(0.5x) + orig ROIs + exp=1.35", flags=flags_sb, use_sb=True, downscale=0.5, mask_expand=1.35, fill_mode="white")
eval_mode("T2_D0.5_CA_S2", 12, 8, "SB(0.5x) + 3x3 ROIs + exp=1.35", flags=flags_sb, use_sb=True, downscale=0.5, roi_mode="3x3", mask_expand=1.35, fill_mode="white")

print("\n=== B. T2_D0.3_CA_S2 (5x5) ABLATION (FAST) ===", flush=True)
eval_mode("T2_D0.3_CA_S2", 5, 5, "SB(0.5x) + 3x3 + exp=1.55 + white", flags=flags_sb, use_sb=True, downscale=0.5, roi_mode="3x3", mask_expand=1.55, fill_mode="white")
eval_mode("T2_D0.3_CA_S2", 5, 5, "SB(0.25x) + 3x3 + exp=1.55 + white", flags=flags_sb, use_sb=True, downscale=0.25, roi_mode="3x3", mask_expand=1.55, fill_mode="white")
eval_mode("T2_D0.3_CA_S2", 5, 5, "orig(0.5x) + 3x3 + exp=1.55 + white", flags=flags_orig, downscale=0.5, roi_mode="3x3", mask_expand=1.55, fill_mode="white")
eval_mode("T2_D0.3_CA_S2", 5, 5, "orig(0.25x) + 3x3 + exp=1.55 + white", flags=flags_orig, downscale=0.25, roi_mode="3x3", mask_expand=1.55, fill_mode="white")

print("\n=== C. ISOLATED SINGLE-BOARD TESTS ON D0.3/001 & D0.5/008 & D0.5/014 ===", flush=True)
# Test each of the 9 grid cells (roughly 3x3) individually!
def test_isolated(sc, fname, pw, ph, boxes):
    img = cv2.imread(os.path.join(BASE, sc, "calibration", fname))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    print(f"\n--- Isolated boards in {sc}/{fname} ({pw}x{ph}) ---", flush=True)
    for name, (x1, y1, x2, y2) in boxes:
        crop = gray[y1:y2, x1:x2]
        r_orig, _ = cv2.findChessboardCorners(crop, (pw, ph), flags_orig)
        r_nofast, _ = cv2.findChessboardCorners(crop, (pw, ph), flags_nofast)
        r_noat, _ = cv2.findChessboardCorners(crop, (pw, ph), cv2.CALIB_CB_NORMALIZE_IMAGE)
        crop05 = cv2.resize(crop, (crop.shape[1]//2, crop.shape[0]//2), interpolation=cv2.INTER_AREA)
        r_05, _ = cv2.findChessboardCorners(crop05, (pw, ph), flags_orig)
        crop025 = cv2.resize(crop, (crop.shape[1]//4, crop.shape[0]//4), interpolation=cv2.INTER_AREA)
        r_025, _ = cv2.findChessboardCorners(crop025, (pw, ph), flags_orig)
        r_sb05, c_sb05 = cv2.findChessboardCornersSB(crop05, (pw, ph), flags_sb)
        # Also test with white border padding around crop (in case crop edge was too close)
        padded = cv2.copyMakeBorder(crop, 60, 60, 60, 60, cv2.BORDER_CONSTANT, value=int(np.percentile(crop, 90)))
        r_pad, _ = cv2.findChessboardCorners(padded, (pw, ph), flags_orig)
        print(f"  {name:10s} [{x1:4d}:{x2:4d},{y1:4d}:{y2:4d}]: orig={int(r_orig)} nofast={int(r_nofast)} noAT={int(r_noat)} pad={int(r_pad)} 0.5x={int(r_05)} 0.25x={int(r_025)} SB0.5x={int(r_sb05)}", flush=True)

# D0.3/001 3x3 board locations (2448x2048)
test_isolated("T2_D0.3_CA_S2", "001. Image_20260828221301819.bmp", 5, 5, [
    ("TL", (0, 0, 760, 660)),
    ("TC", (770, 0, 1640, 670)),
    ("TR", (1660, 0, 2448, 660)),
    ("ML", (0, 670, 770, 1380)),
    ("MC", (780, 660, 1650, 1390)),
    ("MR", (1670, 650, 2448, 1380)),
    ("BL", (0, 1370, 780, 2048)),
    ("BC", (790, 1380, 1660, 2048)),
    ("BR", (1680, 1360, 2448, 2048)),
])

# D0.5/008 3x3 board locations (2448x2048)
test_isolated("T2_D0.5_CA_S2", "008. Image_20260828205835017.bmp", 12, 8, [
    ("TL", (0, 0, 825, 620)),
    ("TC", (825, 0, 1640, 620)),
    ("TR", (1635, 0, 2448, 620)),
    ("ML", (0, 680, 825, 1350)),
    ("MC", (825, 680, 1660, 1350)),
    ("MR", (1660, 680, 2448, 1350)),
    ("BL", (0, 1420, 810, 2048)),
    ("BC", (805, 1440, 1630, 2048)),
    ("BR", (1630, 1450, 2448, 2048)),
])

# D0.5/014 3x3 board locations (2448x2048)
test_isolated("T2_D0.5_CA_S2", "014. Image_20260828210607346.bmp", 12, 8, [
    ("TL", (0, 100, 810, 770)),
    ("TC", (800, 100, 1635, 760)),
    ("TR", (1625, 50, 2448, 720)),
    ("ML", (0, 830, 820, 1420)),
    ("MC", (820, 830, 1640, 1410)),
    ("MR", (1640, 770, 2448, 1380)),
    ("BL", (0, 1490, 835, 2048)),
    ("BC", (830, 1480, 1600, 2048)),
    ("BR", (1590, 1460, 2448, 2048)),
])

print("\n=== D. ROI TRACE FOR D0.5/008 & D0.5/014 & D0.3/001 ===", flush=True)
for sc, fname, pw, ph in [
    ("T2_D0.5_CA_S2", "008. Image_20260828205835017.bmp", 12, 8),
    ("T2_D0.5_CA_S2", "014. Image_20260828210607346.bmp", 12, 8),
    ("T2_D0.3_CA_S2", "001. Image_20260828221301819.bmp", 5, 5),
    ("T2_D0.3_CA_S2", "002. Image_20260828221506384.bmp", 5, 5),
]:
    p = os.path.join(BASE, sc, "calibration", fname)
    print(f"\n--- Trace {sc}/{fname} (orig) ---", flush=True)
    _, lines, _ = run_pipeline(p, pw, ph, flags=flags_orig, trace=True)
    for ln in lines:
        print(ln, flush=True)
