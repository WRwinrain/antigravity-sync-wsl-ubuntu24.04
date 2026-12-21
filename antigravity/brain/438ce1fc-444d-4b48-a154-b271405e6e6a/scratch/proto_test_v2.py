import os
import json
import glob
import time
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"


def test_sb_rotation_invariance():
    """Verify whether cv2.findChessboardCornersSB(crop, (12, 8)) finds a 90-deg rotated (8x12) board."""
    img = cv2.imread(os.path.join(BASE, "T2_D0.7_CA_S2/calibration/001. Image_20260828193611805.bmp"), cv2.IMREAD_GRAYSCALE)
    crop = img[650:1350, 800:1650]
    crop_rot = cv2.rotate(crop, cv2.ROTATE_90_CLOCKWISE)
    r_h, c_h = cv2.findChessboardCornersSB(crop_rot, (12, 8), cv2.CALIB_CB_NORMALIZE_IMAGE)
    r_v, c_v = cv2.findChessboardCornersSB(crop_rot, (8, 12), cv2.CALIB_CB_NORMALIZE_IMAGE)
    print(f"SB rotation invariance check on 90-deg rotated 12x8: (12,8)={r_h} shape={None if c_h is None else c_h.shape}, (8,12)={r_v} shape={None if c_v is None else c_v.shape}", flush=True)


def validate_chessboard_corners(
    orig_gray: np.ndarray,
    corners: np.ndarray,
    pat_w: int,
    pat_h: int,
) -> tuple[bool, str]:
    pts = corners.reshape(pat_h, pat_w, 2).astype(np.float64)
    h, w = orig_gray.shape[:2]

    flat = pts.reshape(-1, 2)
    if (
        flat[:, 0].min() < 1
        or flat[:, 0].max() >= w - 1
        or flat[:, 1].min() < 1
        or flat[:, 1].max() >= h - 1
    ):
        return False, "out_of_bounds"

    dx = np.linalg.norm(pts[:, 1:, :] - pts[:, :-1, :], axis=2)
    dy = np.linalg.norm(pts[1:, :, :] - pts[:-1, :, :], axis=2)
    all_steps = np.concatenate([dx.ravel(), dy.ravel()])
    med_step = float(np.median(all_steps))
    if med_step < 4.0:
        return False, "too_small"

    # 1. Adjacent step smoothness check (allows perspective foreshortening, blocks gap jumps)
    max_adj_ratio = 1.0
    if dx.shape[1] >= 2:
        r_x = np.maximum(dx[:, 1:], dx[:, :-1]) / np.maximum(np.minimum(dx[:, 1:], dx[:, :-1]), 1e-6)
        max_adj_ratio = max(max_adj_ratio, float(r_x.max()))
    if dy.shape[0] >= 2:
        r_y = np.maximum(dy[1:, :], dy[:-1, :]) / np.maximum(np.minimum(dy[1:, :], dy[:-1, :]), 1e-6)
        max_adj_ratio = max(max_adj_ratio, float(r_y.max()))
    if max_adj_ratio > 1.32:
        return False, f"step_jump={max_adj_ratio:.2f}"

    # 2. Planar Homography consistency check
    ideal = np.mgrid[0:pat_w, 0:pat_h].T.reshape(-1, 2).astype(np.float64)
    H, _ = cv2.findHomography(ideal, flat, 0)
    if H is None:
        return False, "homography_none"
    proj = cv2.perspectiveTransform(ideal.reshape(-1, 1, 2), H).reshape(-1, 2)
    h_errs = np.linalg.norm(flat - proj, axis=1)
    max_h_err_norm = float(h_errs.max()) / med_step
    if max_h_err_norm > 0.20:
        return False, f"homog_err={max_h_err_norm:.3f}"

    # 3. True checkerboard polarity check around every inner corner at ±0.38 squares
    # Using ±0.38 keeps sample points strictly inside true outer squares even when outer edge grazes image border,
    # while immediately catching outer-border snapping (where outside side is pure white) and gap bridging!
    rad = max(1, min(6, int(round(med_step * 0.14))))
    offsets = np.array([[-0.38, -0.38], [0.38, -0.38], [-0.38, 0.38], [0.38, 0.38]], dtype=np.float64)
    # Build all (pat_h * pat_w * 4, 2) ideal sample coordinates in one vectorized call
    sample_ideal = (ideal[:, None, :] + offsets[None, :, :]).reshape(-1, 1, 2)
    sample_px = cv2.perspectiveTransform(sample_ideal, H).reshape(pat_h, pat_w, 4, 2)

    # Sample patch means for each of the 4 quadrants around every inner corner
    vals = np.full((pat_h, pat_w, 4), np.nan, dtype=np.float64)
    for r in range(pat_h):
        for c in range(pat_w):
            for q in range(4):
                sx, sy = sample_px[r, c, q, 0], sample_px[r, c, q, 1]
                if 0 <= sx < w and 0 <= sy < h:
                    ix, iy = int(round(sx)), int(round(sy))
                    x0, x1 = max(0, ix - rad), min(w, ix + rad + 1)
                    y0, y1 = max(0, iy - rad), min(h, iy + rad + 1)
                    vals[r, c, q] = float(np.mean(orig_gray[y0:y1, x0:x1]))

    # For each corner: diagA = (0:TL, 3:BR), diagB = (1:TR, 2:BL)
    # Sign of (diagA - diagB) must alternate strictly by (-1)^(r+c)!
    rr, cc = np.indices((pat_h, pat_w))
    parity_sign = np.where((rr + cc) % 2 == 0, 1.0, -1.0)
    valid_mask = ~np.any(np.isnan(vals), axis=2)
    if int(np.sum(valid_mask)) < int(0.85 * pat_w * pat_h):
        return False, "too_many_oob_quadrants"

    # Compute overall polarity direction from interior / all valid corners
    # s = (vTL + vBR)/2 - (vTR + vBL)/2
    s_raw = 0.5 * (vals[:, :, 0] + vals[:, :, 3]) - 0.5 * (vals[:, :, 1] + vals[:, :, 2])
    s_aligned = s_raw * parity_sign
    med_s = float(np.nanmedian(s_aligned[valid_mask]))
    if abs(med_s) < 16.0:
        return False, f"low_contrast={abs(med_s):.1f}"

    global_dir = 1.0 if med_s > 0 else -1.0
    contrast = abs(med_s)

    # Now check EVERY valid corner: min(white diag) - max(black diag) must be positive!
    # If global_dir * parity_sign > 0 => diagA (0,3) is WHITE, diagB (1,2) is BLACK
    # Else => diagB (1,2) is WHITE, diagA (0,3) is BLACK
    a_is_white = (global_dir * parity_sign) > 0
    w_min = np.where(a_is_white, np.minimum(vals[:, :, 0], vals[:, :, 3]), np.minimum(vals[:, :, 1], vals[:, :, 2]))
    b_max = np.where(a_is_white, np.maximum(vals[:, :, 1], vals[:, :, 2]), np.maximum(vals[:, :, 0], vals[:, :, 3]))
    local_diff = w_min - b_max

    thresh = max(6.0, contrast * 0.12)
    bad_corners = int(np.sum(valid_mask & (local_diff < thresh)))
    if bad_corners > 0:
        min_d = float(np.nanmin(local_diff[valid_mask]))
        return False, f"polarity_fail={bad_corners},min_diff={min_d:.1f},ct={contrast:.1f}"

    return True, "ok"


def mask_detected_board_homography(
    work_gray: np.ndarray,
    orig_gray: np.ndarray,
    corners: np.ndarray,
    pat_w: int,
    pat_h: int,
    pad_squares: float = 1.12,
) -> None:
    pts = corners.reshape(-1, 2).astype(np.float64)
    ideal = np.mgrid[0:pat_w, 0:pat_h].T.reshape(-1, 2).astype(np.float64)
    H, _ = cv2.findHomography(ideal, pts, 0)
    h, w = orig_gray.shape[:2]

    bx1 = max(0, int(np.floor(pts[:, 0].min())))
    by1 = max(0, int(np.floor(pts[:, 1].min())))
    bx2 = min(w, int(np.ceil(pts[:, 0].max())))
    by2 = min(h, int(np.ceil(pts[:, 1].max())))
    patch = orig_gray[by1:by2, bx1:bx2]
    fill_val = int(np.percentile(patch, 90)) if patch.size > 0 else int(np.percentile(orig_gray, 90))

    if H is not None:
        outer = np.array([
            [-pad_squares, -pad_squares],
            [pat_w - 1 + pad_squares, -pad_squares],
            [pat_w - 1 + pad_squares, pat_h - 1 + pad_squares],
            [-pad_squares, pat_h - 1 + pad_squares],
        ], dtype=np.float64).reshape(-1, 1, 2)
        poly = cv2.perspectiveTransform(outer, H).reshape(-1, 2)
        poly[:, 0] = np.clip(poly[:, 0], 0, w - 1)
        poly[:, 1] = np.clip(poly[:, 1], 0, h - 1)
        cv2.fillConvexPoly(work_gray, np.round(poly).astype(np.int32), fill_val)
    else:
        hull = cv2.convexHull(pts.astype(np.float32)).reshape(-1, 2)
        center = np.mean(hull, axis=0)
        exp = max((pat_w + 1.3) / max(1, pat_w - 1), (pat_h + 1.3) / max(1, pat_h - 1))
        expanded = (center + (hull - center) * exp).astype(np.int32)
        cv2.fillConvexPoly(work_gray, expanded, fill_val)


def _find_one_in_crop(
    work_crop: np.ndarray,
    orig_crop: np.ndarray,
    pattern_h: tuple[int, int],
    pattern_v: tuple[int, int],
    use_sb: bool,
    max_dim: int,
) -> tuple[bool, np.ndarray | None]:
    ch, cw = work_crop.shape[:2]
    scale = 1.0
    if max_dim > 0 and max(ch, cw) > max_dim:
        scale = float(max_dim) / float(max(ch, cw))
        search_crop = cv2.resize(
            work_crop,
            (max(16, int(round(cw * scale))), max(16, int(round(ch * scale)))),
            interpolation=cv2.INTER_AREA,
        )
    else:
        search_crop = work_crop

    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.001)
    pat_w, pat_h = pattern_h

    if use_sb:
        # findChessboardCornersSB is rotation-invariant -> single call with pattern_h!
        ret, corners = cv2.findChessboardCornersSB(search_crop, pattern_h, cv2.CALIB_CB_NORMALIZE_IMAGE)
        if not ret or corners is None:
            return False, None
        corners = corners.reshape(-1, 1, 2).astype(np.float32)
    else:
        cb_flags = (
            cv2.CALIB_CB_ADAPTIVE_THRESH
            + cv2.CALIB_CB_NORMALIZE_IMAGE
            + cv2.CALIB_CB_FAST_CHECK
        )
        ret, corners = cv2.findChessboardCorners(search_crop, pattern_h, cb_flags)
        if ret and corners is not None:
            corners = corners.reshape(-1, 1, 2).astype(np.float32)
        elif pattern_v != pattern_h:
            ret, corners = cv2.findChessboardCorners(search_crop, pattern_v, cb_flags)
            if ret and corners is not None:
                hp, wp = pattern_v
                c = corners.reshape(hp, wp, 1, 2).astype(np.float32)
                corners = np.transpose(c, (1, 0, 2, 3)).reshape(-1, 1, 2)
            else:
                return False, None
        else:
            return False, None

    if scale != 1.0:
        corners = corners / scale

    pts2 = corners.reshape(pat_h, pat_w, 2)
    step = float(np.median(np.linalg.norm(pts2[:, 1:, :] - pts2[:, :-1, :], axis=2)))
    win = max(5, min(11, int(round(step * 0.22))))
    refined = cv2.cornerSubPix(orig_crop, corners.astype(np.float32), (win, win), (-1, -1), criteria)
    return True, refined


def detect_boards_v2(args):
    img_path, pat_w, pat_h = args
    img = cv2.imread(img_path)
    if img is None:
        return img_path, None, [], []
    orig_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    work_gray = orig_gray.copy()
    h, w = orig_gray.shape
    pattern_h = (max(pat_w, pat_h), min(pat_w, pat_h))
    pattern_v = (min(pat_w, pat_h), max(pat_w, pat_h))
    pw, ph = pattern_h

    # Global dark-square intensity threshold for fast empty-ROI skipping after masking
    p5, p90 = np.percentile(orig_gray, [5, 90])
    dark_thresh = float(p5 + (p90 - p5) * 0.35)
    min_contrast = float(p90 - p5)

    tight_rois = []
    xs = [(0.0, 0.42), (0.29, 0.71), (0.58, 1.0)]
    ys = [(0.0, 0.42), (0.29, 0.71), (0.58, 1.0)]
    for yf1, yf2 in ys:
        for xf1, xf2 in xs:
            tight_rois.append((int(w * xf1), int(h * yf1), int(w * xf2), int(h * yf2)))

    wide_rois = [
        (int(w * 0.20), int(h * 0.20), int(w * 0.80), int(h * 0.80)),
        (0, 0, int(w * 0.58), int(h * 0.58)),
        (int(w * 0.42), 0, w, int(h * 0.58)),
        (0, int(h * 0.42), int(w * 0.58), h),
        (int(w * 0.42), int(h * 0.42), w, h),
        (int(w * 0.20), 0, int(w * 0.80), int(h * 0.58)),
        (int(w * 0.20), int(h * 0.42), int(w * 0.80), h),
        (0, int(h * 0.20), int(w * 0.58), int(h * 0.80)),
        (int(w * 0.42), int(h * 0.20), w, int(h * 0.80)),
        (0, 0, w, h),
    ]

    detected_boards = []
    detected_centers = []
    rejections = []

    def _has_unmasked_dark_squares(crop):
        if min_contrast < 25.0:
            return True
        # Fast strided sample (every 4th pixel -> 16x faster!)
        sub = crop[::4, ::4]
        dark_frac = float(np.mean(sub < dark_thresh))
        return dark_frac >= 0.015

    def _run_rois(roi_list, use_sb, max_dim, check_dark=True):
        for x1, y1, x2, y2 in roi_list:
            while len(detected_boards) < 50:
                work_crop = work_gray[y1:y2, x1:x2]
                if check_dark and not _has_unmasked_dark_squares(work_crop):
                    break
                orig_crop = orig_gray[y1:y2, x1:x2]
                ret, corners = _find_one_in_crop(
                    work_crop, orig_crop, pattern_h, pattern_v, use_sb=use_sb, max_dim=max_dim
                )
                if not ret or corners is None:
                    break

                global_corners = corners.reshape(-1, 1, 2).astype(np.float32).copy()
                global_corners[:, 0, 0] += x1
                global_corners[:, 0, 1] += y1

                ok_valid, reason = validate_chessboard_corners(orig_gray, global_corners, pw, ph)
                if not ok_valid:
                    rejections.append(f"{os.path.basename(img_path)[:3]}:{'SB' if use_sb else 'CL'}@{max_dim}:{reason}")
                    break

                mask_detected_board_homography(work_gray, orig_gray, global_corners, pw, ph, pad_squares=1.12)

                pts = global_corners[:, 0, :]
                center = np.mean(pts, axis=0)
                span = float(np.linalg.norm(np.max(pts, axis=0) - np.min(pts, axis=0)))
                dup_thresh = max(25.0, min(span * 0.45, 160.0))

                if not any(
                    np.linalg.norm(center - prev_c) < min(dup_thresh, prev_thresh)
                    for prev_c, prev_thresh in detected_centers
                ):
                    detected_centers.append((center, dup_thresh))
                    detected_boards.append(global_corners)

    # Pass 1 (Fast Classic on tight 3x3 tiles): isolates densely packed 3x3 boards in ~10ms/tile
    _run_rois(tight_rois, use_sb=False, max_dim=750)
    # Pass 2 (Fast Classic on wide 58~60% + full): finds large/rolled boards with already-found neighbors masked
    _run_rois(wide_rois, use_sb=False, max_dim=1200)
    # Pass 3 (SB on remaining dark-square tight 3x3 tiles): catches tightly-spaced / soft / small-pattern boards classic missed
    _run_rois(tight_rois, use_sb=True, max_dim=550)
    # Pass 4 (SB on remaining dark-square wide ROIs): catches any remaining rolled/tilted boards
    _run_rois(wide_rois, use_sb=True, max_dim=850)

    return img_path, (w, h), detected_boards, rejections


if __name__ == "__main__":
    test_sb_rotation_invariance()
    datasets = [
        "01_1DToF_sample",
        "T2_D0.3_CA_S2",
        "T2_D0.5_CA_S2",
        "T2_D0.7_CA_S2",
        "T2_D1.0_CA_S2",
        "T2_D1.5_CA_S2",
    ]
    with ProcessPoolExecutor(max_workers=min(14, multiprocessing.cpu_count())) as pool:
        for sc in datasets:
            cdir = os.path.join(BASE, sc, "calibration")
            cfg = json.load(open(os.path.join(cdir, "calib_config.json")))
            pw, ph, sq = int(cfg["pattern_w"]), int(cfg["pattern_h"]), float(cfg["square_size_mm"])
            bmps = sorted(glob.glob(os.path.join(cdir, "*.bmp")))
            t0 = time.time()
            results = list(pool.map(detect_boards_v2, [(b, pw, ph) for b in bmps]))
            dt = time.time() - t0
            objp = np.zeros((pw * ph, 3), dtype=np.float32)
            objp[:, :2] = np.mgrid[0:max(pw, ph), 0:min(pw, ph)].T.reshape(-1, 2) * sq
            all_obj, all_img, all_fn, all_rej = [], [], [], []
            counts = []
            img_size = None
            for p, sz, boards, rejs in results:
                img_size = sz
                counts.append(len(boards))
                all_rej.extend(rejs)
                for b in boards:
                    all_obj.append(objp)
                    all_img.append(b)
                    all_fn.append(os.path.basename(p)[:3])
            ret, mtx, dist, rvecs, tvecs = cv2.calibrateCamera(all_obj, all_img, img_size, None, None)
            errs = []
            for i in range(len(all_obj)):
                proj, _ = cv2.projectPoints(all_obj[i], rvecs[i], tvecs[i], mtx, dist)
                e = float(np.sqrt(np.mean(np.sum((all_img[i].reshape(-1, 2) - proj.reshape(-1, 2)) ** 2, axis=1))))
                errs.append((e, all_fn[i]))
            max_e = max(errs)
            print(
                f"{sc:16s} ({pw}x{ph}) | {dt:4.1f}s | sum={sum(counts):2d} {counts} (rej={len(all_rej)}) | "
                f"rms={ret:.4f} max={max_e[0]:.2f}@{max_e[1]} | "
                f"fx={mtx[0,0]:.1f} fy={mtx[1,1]:.1f} cx={mtx[0,2]:.1f} cy={mtx[1,2]:.1f} k3={dist.ravel()[4]:+.2f}",
                flush=True,
            )
            if all_rej:
                print(f"    sample rejections: {all_rej[:6]}", flush=True)
