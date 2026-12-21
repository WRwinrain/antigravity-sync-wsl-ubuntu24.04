import os
import glob
import time
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"


def validate_chessboard_corners(
    orig_gray: np.ndarray,
    corners: np.ndarray,
    pat_w: int,
    pat_h: int,
) -> tuple[bool, str]:
    """Verify detected corners are a geometrically valid, true inner-corner checkerboard grid.
    Rejects cross-board bridging, outer-border snapping, and truncated-board false rows.
    """
    pts = corners.reshape(pat_h, pat_w, 2).astype(np.float64)
    h, w = orig_gray.shape[:2]

    # 1. Basic bounds & minimum size check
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

    # 2. Adjacent step continuity check (perspective changes smoothly; bridging/border jumps abruptly)
    max_adj_ratio = 1.0
    if dx.shape[1] >= 2:
        r_x = np.maximum(dx[:, 1:], dx[:, :-1]) / np.maximum(np.minimum(dx[:, 1:], dx[:, :-1]), 1e-6)
        max_adj_ratio = max(max_adj_ratio, float(r_x.max()))
    if dy.shape[0] >= 2:
        r_y = np.maximum(dy[1:, :], dy[:-1, :]) / np.maximum(np.minimum(dy[1:, :], dy[:-1, :]), 1e-6)
        max_adj_ratio = max(max_adj_ratio, float(r_y.max()))
    if max_adj_ratio > 1.30:
        return False, f"step_jump={max_adj_ratio:.2f}"

    # 3. Planar Homography consistency check
    ideal = np.mgrid[0:pat_w, 0:pat_h].T.reshape(-1, 2).astype(np.float64)
    H, _ = cv2.findHomography(ideal, flat, 0)
    if H is None:
        return False, "homography_none"
    proj = cv2.perspectiveTransform(ideal.reshape(-1, 1, 2), H).reshape(-1, 2)
    h_errs = np.linalg.norm(flat - proj, axis=1)
    max_h_err_norm = float(h_errs.max()) / med_step
    if max_h_err_norm > 0.18:
        return False, f"homog_err={max_h_err_norm:.3f}"

    # 4. True checkerboard square polarity check across ALL (pat_w + 1) x (pat_h + 1) squares!
    # Project the center of every square (c - 0.5, r - 0.5) for c in 0..pat_w, r in 0..pat_h
    sq_cols = pat_w + 1
    sq_rows = pat_h + 1
    sq_grid = np.mgrid[0:sq_cols, 0:sq_rows].T.reshape(-1, 2).astype(np.float64) - 0.5
    sq_centers = cv2.perspectiveTransform(sq_grid.reshape(-1, 1, 2), H).reshape(sq_rows, sq_cols, 2)

    # Check every square center is inside image (with small margin)
    sc_flat = sq_centers.reshape(-1, 2)
    if (
        sc_flat[:, 0].min() < 0
        or sc_flat[:, 0].max() >= w - 1
        or sc_flat[:, 1].min() < 0
        or sc_flat[:, 1].max() >= h - 1
    ):
        return False, "outer_square_oob"

    # Sample median/mean intensity in a small patch (radius ~ 15% of square size, clamped to [1, 7])
    rad = max(1, min(7, int(round(med_step * 0.15))))
    sq_vals = np.zeros((sq_rows, sq_cols), dtype=np.float64)
    for r in range(sq_rows):
        for c in range(sq_cols):
            cx, cy = int(round(sq_centers[r, c, 0])), int(round(sq_centers[r, c, 1]))
            x0, x1 = max(0, cx - rad), min(w, cx + rad + 1)
            y0, y1 = max(0, cy - rad), min(h, cy + rad + 1)
            sq_vals[r, c] = float(np.mean(orig_gray[y0:y1, x0:x1]))

    # For a real checkerboard, parity-0 squares and parity-1 squares form two cleanly separated classes
    # AND EVERY 2x2 neighborhood around EVERY inner corner (r, c) has consistent saddle sign!
    rr, cc = np.indices((sq_rows, sq_cols))
    parity0 = sq_vals[(rr + cc) % 2 == 0]
    parity1 = sq_vals[(rr + cc) % 2 == 1]

    # Determine which parity is bright vs dark
    if np.median(parity0) > np.median(parity1):
        white_sq, black_sq = parity0, parity1
        white_is_even = True
    else:
        white_sq, black_sq = parity1, parity0
        white_is_even = False

    med_white = float(np.median(white_sq))
    med_black = float(np.median(black_sq))
    contrast = med_white - med_black
    if contrast < 18.0:
        return False, f"low_contrast={contrast:.1f}"

    # Check EVERY individual inner corner (r, c): both diagonal white squares must be brighter than
    # both diagonal black squares (catches border-line snapping & gap bridging with 100% precision!)
    bad_corners = 0
    min_local_diff = 1e9
    for r in range(pat_h):
        for c in range(pat_w):
            # 4 surrounding squares: (r, c), (r, c+1), (r+1, c), (r+1, c+1)
            v00 = sq_vals[r, c]
            v01 = sq_vals[r, c + 1]
            v10 = sq_vals[r + 1, c]
            v11 = sq_vals[r + 1, c + 1]
            is_even = ((r + c) % 2 == 0)
            if is_even == white_is_even:
                # (r,c) and (r+1,c+1) should be white; (r,c+1) and (r+1,c) should be black
                w_min = min(v00, v11)
                b_max = max(v01, v10)
            else:
                w_min = min(v01, v10)
                b_max = max(v00, v11)
            diff = w_min - b_max
            if diff < min_local_diff:
                min_local_diff = diff
            if diff < max(8.0, contrast * 0.15):
                bad_corners += 1

    if bad_corners > 0:
        return False, f"polarity_fail={bad_corners},min_diff={min_local_diff:.1f},contrast={contrast:.1f}"

    return True, "ok"


def mask_detected_board_homography(
    work_gray: np.ndarray,
    orig_gray: np.ndarray,
    corners: np.ndarray,
    pat_w: int,
    pat_h: int,
    pad_squares: float = 1.12,
) -> None:
    """Mask the exact physical checkerboard (+ outer border line) using its homography,
    filling with the local white-square intensity so no dark artifacts remain.
    """
    pts = corners.reshape(-1, 2).astype(np.float64)
    ideal = np.mgrid[0:pat_w, 0:pat_h].T.reshape(-1, 2).astype(np.float64)
    H, _ = cv2.findHomography(ideal, pts, 0)
    h, w = orig_gray.shape[:2]

    # Local white intensity from the board's own bounding region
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
    use_sb: bool = True,
    max_dim: int = 900,
) -> tuple[bool, np.ndarray | None]:
    ch, cw = work_crop.shape[:2]
    scale = 1.0
    if max(ch, cw) > max_dim:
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

    def _try_detect(img_in, sb_mode):
        if sb_mode:
            sb_flags = cv2.CALIB_CB_NORMALIZE_IMAGE
            ret, corners = cv2.findChessboardCornersSB(img_in, pattern_h, sb_flags)
            if ret and corners is not None:
                return True, corners.reshape(-1, 1, 2).astype(np.float32)
            if pattern_v != pattern_h:
                ret, corners = cv2.findChessboardCornersSB(img_in, pattern_v, sb_flags)
                if ret and corners is not None:
                    hp, wp = pattern_v
                    c = corners.reshape(hp, wp, 1, 2).astype(np.float32)
                    return True, np.transpose(c, (1, 0, 2, 3)).reshape(-1, 1, 2)
            return False, None
        else:
            cb_flags = (
                cv2.CALIB_CB_ADAPTIVE_THRESH
                + cv2.CALIB_CB_NORMALIZE_IMAGE
                + cv2.CALIB_CB_FAST_CHECK
            )
            ret, corners = cv2.findChessboardCorners(img_in, pattern_h, cb_flags)
            if ret and corners is not None:
                return True, corners.reshape(-1, 1, 2).astype(np.float32)
            if pattern_v != pattern_h:
                ret, corners = cv2.findChessboardCorners(img_in, pattern_v, cb_flags)
                if ret and corners is not None:
                    hp, wp = pattern_v
                    c = corners.reshape(hp, wp, 1, 2).astype(np.float32)
                    return True, np.transpose(c, (1, 0, 2, 3)).reshape(-1, 1, 2)
            return False, None

    ret, corners = _try_detect(search_crop, use_sb)
    if not ret:
        return False, None

    if scale != 1.0:
        corners = corners / scale
    # Adaptive subpix window based on estimated square size
    pts2 = corners.reshape(pat_h, pat_w, 2)
    step = float(np.median(np.linalg.norm(pts2[:, 1:, :] - pts2[:, :-1, :], axis=2)))
    win = max(5, min(11, int(round(step * 0.22))))
    refined = cv2.cornerSubPix(orig_crop, corners.astype(np.float32), (win, win), (-1, -1), criteria)
    return True, refined


def detect_boards_improved(args):
    img_path, pat_w, pat_h = args
    img = cv2.imread(img_path)
    if img is None:
        return img_path, None, [], 0
    orig_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    work_gray = orig_gray.copy()
    h, w = orig_gray.shape
    pattern_h = (max(pat_w, pat_h), min(pat_w, pat_h))
    pattern_v = (min(pat_w, pat_h), max(pat_w, pat_h))
    pw, ph = pattern_h

    # Pass 1: 3x3 overlapping tight tiles (42%x42%) - cleanly isolates tightly packed 3x3 boards!
    tight_rois = []
    xs = [(0.0, 0.42), (0.29, 0.71), (0.58, 1.0)]
    ys = [(0.0, 0.42), (0.29, 0.71), (0.58, 1.0)]
    for yf1, yf2 in ys:
        for xf1, xf2 in xs:
            tight_rois.append((int(w * xf1), int(h * yf1), int(w * xf2), int(h * yf2)))

    # Pass 2: Original 58~60% ROIs + Full frame - catches large or rolled/tilted boards spanning tight tile edges!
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
    rejected_count = 0

    def _run_rois(roi_list, use_sb, max_dim):
        nonlocal rejected_count
        for x1, y1, x2, y2 in roi_list:
            # Skip ROI if almost entirely masked (very low variance)
            if float(np.std(work_gray[y1:y2, x1:x2])) < 12.0:
                continue
            bad_in_roi = 0
            while len(detected_boards) < 50 and bad_in_roi < 2:
                work_crop = work_gray[y1:y2, x1:x2]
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
                    rejected_count += 1
                    bad_in_roi += 1
                    # Do NOT mask permanently on a false detection; stop this ROI pass
                    break

                # Valid board! Mask out cleanly with homography outer quad + local white fill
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

    # Stage 1: Fast downscaled SB on tight 3x3 tiles (isolates tightly-packed near-range boards cleanly)
    # Using max_dim=650 (~0.6x on tight tiles, ~0.27x overall -> great for SB even on 5x5 with 105px squares)
    _run_rois(tight_rois, use_sb=True, max_dim=550)
    # Stage 2: Fast downscaled classic on tight 3x3 tiles (catches any board SB missed on tight tiles)
    _run_rois(tight_rois, use_sb=False, max_dim=700)
    # Stage 3: Wide 58~60% ROIs + Full frame with SB (catches rolled/large boards now that neighbors are masked!)
    _run_rois(wide_rois, use_sb=True, max_dim=900)
    # Stage 4: Wide ROIs + Full frame with classic (catches small/far/tilted boards in high-res)
    _run_rois(wide_rois, use_sb=False, max_dim=1400)

    return img_path, (w, h), detected_boards, rejected_count


def normalize_euler(R, is_square=False):
    R_norm = np.asarray(R, dtype=np.float64).copy()
    if R_norm[2, 2] < 0.0:
        R_norm = R_norm @ np.diag([1.0, -1.0, -1.0])
    raw_roll = float(np.arctan2(R_norm[1, 0], R_norm[0, 0]) * 180.0 / np.pi)
    if is_square:
        # Normalize roll into [-45, +45] via 90-deg steps around board Z
        k = int(round(raw_roll / 90.0))
        if k != 0:
            ang = -k * np.pi / 2.0
            ca, sa = np.cos(ang), np.sin(ang)
            Rz = np.array([[ca, -sa, 0.0], [sa, ca, 0.0], [0.0, 0.0, 1.0]])
            R_norm = R_norm @ Rz
    else:
        if abs(raw_roll) > 90.0:
            R_norm = R_norm @ np.diag([-1.0, -1.0, 1.0])
    sy = float(np.sqrt(R_norm[0, 0] ** 2 + R_norm[1, 0] ** 2))
    if sy >= 1e-6:
        pitch = float(np.arctan2(R_norm[2, 1], R_norm[2, 2]) * 180.0 / np.pi)
        yaw = float(np.arctan2(-R_norm[2, 0], sy) * 180.0 / np.pi)
        roll = float(np.arctan2(R_norm[1, 0], R_norm[0, 0]) * 180.0 / np.pi)
    else:
        pitch = float(np.arctan2(-R_norm[1, 2], R_norm[1, 1]) * 180.0 / np.pi)
        yaw = float(np.arctan2(-R_norm[2, 0], sy) * 180.0 / np.pi)
        roll = 0.0
    return pitch, yaw, roll


if __name__ == "__main__":
    import json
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
            results = list(pool.map(detect_boards_improved, [(b, pw, ph) for b in bmps]))
            dt = time.time() - t0
            objp = np.zeros((pw * ph, 3), dtype=np.float32)
            objp[:, :2] = np.mgrid[0:max(pw, ph), 0:min(pw, ph)].T.reshape(-1, 2) * sq
            all_obj, all_img, all_fn = [], [], []
            counts = []
            rej_total = 0
            img_size = None
            for p, sz, boards, rej in results:
                img_size = sz
                counts.append(len(boards))
                rej_total += rej
                for b in boards:
                    all_obj.append(objp)
                    all_img.append(b)
                    all_fn.append(os.path.basename(p)[:3])
            ret, mtx, dist, rvecs, tvecs = cv2.calibrateCamera(all_obj, all_img, img_size, None, None)
            errs = []
            poses = {"front": 0, "yaw_tilt": 0, "pitch_tilt": 0, "roll_dist": 0}
            for i in range(len(all_obj)):
                proj, _ = cv2.projectPoints(all_obj[i], rvecs[i], tvecs[i], mtx, dist)
                e = float(np.sqrt(np.mean(np.sum((all_img[i].reshape(-1, 2) - proj.reshape(-1, 2)) ** 2, axis=1))))
                errs.append((e, all_fn[i]))
                R, _ = cv2.Rodrigues(rvecs[i])
                pi, ya, ro = normalize_euler(R, is_square=(pw == ph))
                aa = {"roll_dist": abs(ro), "yaw_tilt": abs(ya), "pitch_tilt": abs(pi)}
                dk = max(aa, key=aa.get)
                poses[dk if aa[dk] >= 8.0 else "front"] += 1
            max_e = max(errs)
            print(
                f"{sc:16s} ({pw}x{ph}) | {dt:4.1f}s | sum={sum(counts):2d} {counts} (rej={rej_total}) | "
                f"rms={ret:.4f} max={max_e[0]:.2f}@{max_e[1]} | "
                f"fx={mtx[0,0]:.1f} fy={mtx[1,1]:.1f} cx={mtx[0,2]:.1f} cy={mtx[1,2]:.1f} k3={dist.ravel()[4]:+.2f} | "
                f"pose={poses}",
                flush=True,
            )
