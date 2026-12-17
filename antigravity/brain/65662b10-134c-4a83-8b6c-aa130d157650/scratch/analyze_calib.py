import json
import os
import math
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from PIL import Image

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"

def project_points(objp, rvec, tvec, K, dist):
    # objp: (N, 3)
    R = Rotation.from_rotvec(rvec).as_matrix()
    Xc = (R @ objp.T).T + tvec  # (N, 3)
    x = Xc[:, 0] / Xc[:, 2]
    y = Xc[:, 1] / Xc[:, 2]
    r2 = x * x + y * y
    k1, k2, p1, p2, k3 = dist
    radial = 1.0 + k1 * r2 + k2 * (r2 ** 2) + k3 * (r2 ** 3)
    xd = x * radial + 2.0 * p1 * x * y + p2 * (r2 + 2.0 * x * x)
    yd = y * radial + p1 * (r2 + 2.0 * y * y) + 2.0 * p2 * x * y
    u = K[0, 0] * xd + K[0, 2]
    v = K[1, 1] * yd + K[1, 2]
    return np.column_stack([u, v])

def solve_pnp_lsq(objp, imgp, K, dist):
    # Initial guess via homography DLT
    # Normalize image points roughly
    u_n = (imgp[:, 0] - K[0, 2]) / K[0, 0]
    v_n = (imgp[:, 1] - K[1, 2]) / K[1, 1]
    X = objp[:, 0]
    Y = objp[:, 1]
    A = []
    for i in range(len(X)):
        A.append([-X[i], -Y[i], -1, 0, 0, 0, u_n[i]*X[i], u_n[i]*Y[i], u_n[i]])
        A.append([0, 0, 0, -X[i], -Y[i], -1, v_n[i]*X[i], v_n[i]*Y[i], v_n[i]])
    _, _, Vt = np.linalg.svd(np.array(A))
    H = Vt[-1].reshape(3, 3)
    if H[2, 2] < 0:
        H = -H
    h1, h2, h3 = H[:, 0], H[:, 1], H[:, 2]
    lam = 1.0 / (0.5 * (np.linalg.norm(h1) + np.linalg.norm(h2)))
    r1 = lam * h1
    r2 = lam * h2
    t0 = lam * h3
    if t0[2] < 0:
        r1, r2, t0 = -r1, -r2, -t0
    r3 = np.cross(r1, r2)
    R0 = np.column_stack([r1, r2, r3])
    U, _, Vt = np.linalg.svd(R0)
    R0 = U @ Vt
    if np.linalg.det(R0) < 0:
        R0[:, 2] *= -1
    rvec0 = Rotation.from_matrix(R0).as_rotvec()

    def res(p):
        proj = project_points(objp, p[:3], p[3:6], K, dist)
        return (proj - imgp).ravel()

    sol = least_squares(res, np.concatenate([rvec0, t0]), method="lm")
    return sol.x[:3], sol.x[3:6], sol.fun.reshape(-1, 2)

def euler_from_R_calib_service(R):
    # Exact match to calibration_service.py lines 703-715
    sy = math.sqrt(R[0, 0] * R[0, 0] + R[1, 0] * R[1, 0])
    if sy >= 1e-6:
        pitch = math.atan2(R[2, 1], R[2, 2]) * 180.0 / math.pi
        yaw = math.atan2(-R[2, 0], sy) * 180.0 / math.pi
        roll = math.atan2(R[1, 0], R[0, 0]) * 180.0 / math.pi
    else:
        pitch = math.atan2(-R[1, 2], R[1, 1]) * 180.0 / math.pi
        yaw = math.atan2(-R[2, 0], sy) * 180.0 / math.pi
        roll = 0.0
    return pitch, yaw, roll

def load_dataset(name):
    cdir = os.path.join(BASE, name, "calibration")
    with open(os.path.join(cdir, "calib_result.json")) as f:
        res = json.load(f)
    with open(os.path.join(cdir, "calib_config.json")) as f:
        cfg = json.load(f)
    with open(os.path.join(cdir, "calib_corners_cache.json")) as f:
        cache = json.load(f)
    pat_w = max(cfg["pattern_w"], cfg["pattern_h"])
    pat_h = min(cfg["pattern_w"], cfg["pattern_h"])
    sq = float(cfg["square_size_mm"])
    objp = np.zeros((pat_w * pat_h, 3), dtype=np.float64)
    objp[:, :2] = np.mgrid[0:pat_w, 0:pat_h].T.reshape(-1, 2) * sq

    boards_data = []
    for fn in sorted(cache["entries"].keys()):
        for bi, b in enumerate(cache["entries"][fn]["boards"]):
            boards_data.append({
                "filename": fn,
                "board_idx": bi,
                "imgp": np.array(b, dtype=np.float64),
                "objp": objp,
            })
    K = np.array(res["camera_intrinsics"]["K_matrix"], dtype=np.float64)
    dist = np.array(res["distortion"], dtype=np.float64)
    return res, cfg, boards_data, K, dist, pat_w, pat_h, sq

def analyze_poses(name):
    res, cfg, boards_data, K, dist, pat_w, pat_h, sq = load_dataset(name)
    print(f"\n==================== {name} ====================")
    print(f"Saved RMS: {res['rms']}, fx={K[0,0]:.2f}, fy={K[1,1]:.2f}, cx={K[0,2]:.2f}, cy={K[1,2]:.2f}")
    print(f"Saved dist: {dist.tolist()}")
    print(f"Saved pose_distribution: {res['pose_distribution']}")

    pose_counts = {"front": 0, "yaw_tilt": 0, "pitch_tilt": 0, "roll_dist": 0}
    by_img = {}
    all_sq_errs = []
    for item in boards_data:
        rvec, tvec, err = solve_pnp_lsq(item["objp"], item["imgp"], K, dist)
        R = Rotation.from_rotvec(rvec).as_matrix()
        pitch, yaw, roll = euler_from_R_calib_service(R)

        # Check calibration_service classification
        if abs(roll) >= 8.0:
            cls = "roll_dist"
        elif abs(yaw) >= 8.0:
            cls = "yaw_tilt"
        elif abs(pitch) >= 8.0:
            cls = "pitch_tilt"
        else:
            cls = "front"
        pose_counts[cls] += 1

        # Normalize 180-deg flip: if roll is near +-180 (i.e. |roll| > 90), rotate board by 180 around its Z axis
        flipped = abs(roll) > 90.0
        if flipped:
            Rz180 = np.diag([-1.0, -1.0, 1.0])
            R_norm = R @ Rz180
        else:
            R_norm = R
        p_n, y_n, r_n = euler_from_R_calib_service(R_norm)

        # Board center in camera coordinates
        center_obj = np.array([(pat_w - 1) * sq / 2.0, (pat_h - 1) * sq / 2.0, 0.0])
        center_cam = R @ center_obj + tvec
        normal_cam = R[:, 2]  # points away or toward camera
        if normal_cam[2] < 0:
            normal_cam = -normal_cam

        rms_b = float(np.sqrt(np.mean(np.sum(err ** 2, axis=1))))
        all_sq_errs.append(np.sum(err ** 2, axis=1))

        # Pixel size of a single 20mm square
        pts = item["imgp"]
        dx_px = np.linalg.norm(pts[pat_w - 1] - pts[0]) / (pat_w - 1)
        dy_px = np.linalg.norm(pts[(pat_h - 1) * pat_w] - pts[0]) / (pat_h - 1)

        by_img.setdefault(item["filename"], []).append({
            "bi": item["board_idx"],
            "raw_pyr": (pitch, yaw, roll),
            "norm_pyr": (p_n, y_n, r_n),
            "flipped": flipped,
            "cls": cls,
            "center_cam": center_cam,
            "normal_cam": normal_cam,
            "rms": rms_b,
            "sq_px": (dx_px, dy_px),
            "rvec": rvec,
            "tvec": tvec,
            "err": err,
        })

    total_rms = math.sqrt(float(np.mean(np.concatenate(all_sq_errs))))
    print(f"Recomputed RMS: {total_rms:.4f} (matches saved {res['rms']})")
    print(f"Recomputed pose_counts: {pose_counts}")

    print("\nPer-image summary (using 180-deg-unflipped board angles):")
    print(f"{'Image':<8} {'#B':>2} {'Flip':>4} | {'Pitch(deg)':>10} {'Yaw(deg)':>10} {'Roll(deg)':>10} | {'Z_mean(m)':>9} {'Z_range(m)':>13} | {'SqPx(x,y)':>13} | {'RMS':>6} | {'NormalStd(deg)':>14} | {'PlaneRMS(mm)':>12}")
    for fn, blist in sorted(by_img.items()):
        n_flip = sum(1 for b in blist if b["flipped"])
        ps = [b["norm_pyr"][0] for b in blist]
        ys = [b["norm_pyr"][1] for b in blist]
        rs = [b["norm_pyr"][2] for b in blist]
        zs = [b["center_cam"][2] / 1000.0 for b in blist]
        sxs = [b["sq_px"][0] for b in blist]
        sys_ = [b["sq_px"][1] for b in blist]
        rmss = [b["rms"] for b in blist]

        # Planarity check across board centers in this image
        centers = np.array([b["center_cam"] for b in blist])
        normals = np.array([b["normal_cam"] for b in blist])
        mean_n = normals.mean(axis=0)
        mean_n /= np.linalg.norm(mean_n)
        ang_diffs = [math.degrees(math.acos(np.clip(np.dot(n, mean_n), -1, 1))) for n in normals]
        # Fit plane to centers
        c_centered = centers - centers.mean(axis=0)
        _, _, vt = np.linalg.svd(c_centered)
        plane_n = vt[-1]
        plane_dists = c_centered @ plane_n
        plane_rms = float(np.sqrt(np.mean(plane_dists ** 2)))

        print(f"{fn[:4]:<8} {len(blist):>2} {n_flip:>4} | {np.mean(ps):>10.2f} {np.mean(ys):>10.2f} {np.mean(rs):>10.2f} | {np.mean(zs):>9.3f} {min(zs):.2f}-{max(zs):.2f} | {np.mean(sxs):>5.1f},{np.mean(sys_):>5.1f} | {np.mean(rmss):.4f} | {np.std(ang_diffs):>14.2f} | {plane_rms:>12.2f}")

    return res, boards_data, K, dist, by_img

analyze_poses("T2_D2.5_CA_S2")
analyze_poses("T2_D3.0_CA_S2")
