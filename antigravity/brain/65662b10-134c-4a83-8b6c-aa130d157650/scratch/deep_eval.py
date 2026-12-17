import json
import os
import math
import time
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from PIL import Image

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"

def rodrigues_batch(rvecs):
    # rvecs: (B, 3) -> (B, 3, 3)
    theta = np.linalg.norm(rvecs, axis=1, keepdims=True)  # (B, 1)
    small = theta[:, 0] < 1e-8
    safe_theta = np.where(theta < 1e-8, 1.0, theta)
    k = rvecs / safe_theta
    kx, ky, kz = k[:, 0], k[:, 1], k[:, 2]
    B = len(rvecs)
    K = np.zeros((B, 3, 3), dtype=np.float64)
    K[:, 0, 1] = -kz; K[:, 0, 2] = ky
    K[:, 1, 0] = kz;  K[:, 1, 2] = -kx
    K[:, 2, 0] = -ky; K[:, 2, 1] = kx
    I = np.eye(3)[None, :, :]
    sin_t = np.sin(theta)[:, :, None]
    cos_t = np.cos(theta)[:, :, None]
    R = I + sin_t * K + (1.0 - cos_t) * (K @ K)
    if np.any(small):
        # First-order approximation
        rx, ry, rz = rvecs[small, 0], rvecs[small, 1], rvecs[small, 2]
        Ks = np.zeros((np.sum(small), 3, 3))
        Ks[:, 0, 1] = -rz; Ks[:, 0, 2] = ry
        Ks[:, 1, 0] = rz;  Ks[:, 1, 2] = -rx
        Ks[:, 2, 0] = -ry; Ks[:, 2, 1] = rx
        R[small] = np.eye(3)[None, :, :] + Ks
    return R

def mat_to_rotvec(R):
    tr = np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0)
    theta = math.acos(tr)
    if theta < 1e-8:
        return np.array([R[2,1]-R[1,2], R[0,2]-R[2,0], R[1,0]-R[0,1]]) * 0.5
    if abs(math.pi - theta) < 1e-4:
        # Fallback using eig
        vals, vecs = np.linalg.eigh(R + R.T)
        axis = vecs[:, -1]
        return axis * theta
    s = 2.0 * math.sin(theta)
    return np.array([R[2,1]-R[1,2], R[0,2]-R[2,0], R[1,0]-R[0,1]]) * (theta / s)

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

    boards = []
    for fn in sorted(cache["entries"].keys()):
        for bi, b in enumerate(cache["entries"][fn]["boards"]):
            boards.append({
                "dataset": name,
                "filename": fn,
                "board_idx": bi,
                "imgp": np.array(b, dtype=np.float64),
                "objp": objp.copy(),
            })
    K = np.array(res["camera_intrinsics"]["K_matrix"], dtype=np.float64)
    dist = np.array(res["distortion"], dtype=np.float64)
    return res, boards, K, dist, pat_w, pat_h, sq

def project_batch(objp, rvecs, tvecs, fx, fy, cx, cy, dist, sq_y_ratio=1.0):
    op = objp if sq_y_ratio == 1.0 else np.column_stack([objp[:, 0], objp[:, 1] * sq_y_ratio, objp[:, 2]])
    Rs = rodrigues_batch(rvecs)  # (B, 3, 3)
    Xc = np.einsum("bij,mj->bmi", Rs, op) + tvecs[:, None, :]
    x = Xc[:, :, 0] / Xc[:, :, 2]
    y = Xc[:, :, 1] / Xc[:, :, 2]
    r2 = x * x + y * y
    k1, k2, p1, p2, k3 = dist
    radial = 1.0 + r2 * (k1 + r2 * (k2 + r2 * k3))
    xd = x * radial + 2.0 * p1 * x * y + p2 * (r2 + 2.0 * x * x)
    yd = y * radial + p1 * (r2 + 2.0 * y * y) + 2.0 * p2 * x * y
    u = fx * xd + cx
    v = fy * yd + cy
    return np.stack([u, v], axis=-1)

def init_extrinsics(boards, K, dist):
    rvecs = []
    tvecs = []
    for b in boards:
        objp = b["objp"]
        imgp = b["imgp"]
        u_n = (imgp[:, 0] - K[0, 2]) / K[0, 0]
        v_n = (imgp[:, 1] - K[1, 2]) / K[1, 1]
        X, Y = objp[:, 0], objp[:, 1]
        A = np.zeros((2 * len(X), 9))
        A[0::2, 0] = -X; A[0::2, 1] = -Y; A[0::2, 2] = -1
        A[0::2, 6] = u_n * X; A[0::2, 7] = u_n * Y; A[0::2, 8] = u_n
        A[1::2, 3] = -X; A[1::2, 4] = -Y; A[1::2, 5] = -1
        A[1::2, 6] = v_n * X; A[1::2, 7] = v_n * Y; A[1::2, 8] = v_n
        _, _, Vt = np.linalg.svd(A)
        H = Vt[-1].reshape(3, 3)
        if H[2, 2] < 0:
            H = -H
        h1, h2, h3 = H[:, 0], H[:, 1], H[:, 2]
        lam = 1.0 / (0.5 * (np.linalg.norm(h1) + np.linalg.norm(h2)))
        r1, r2, t0 = lam * h1, lam * h2, lam * h3
        if t0[2] < 0:
            r1, r2, t0 = -r1, -r2, -t0
        r3 = np.cross(r1, r2)
        U, _, Vt = np.linalg.svd(np.column_stack([r1, r2, r3]))
        R0 = U @ Vt
        if np.linalg.det(R0) < 0:
            R0[:, 2] *= -1
        rvecs.append(mat_to_rotvec(R0))
        tvecs.append(t0)
    return np.array(rvecs), np.array(tvecs)

def build_sparsity(n_intr, B, M):
    n_res = B * M * 2
    n_params = n_intr + 6 * B
    S = lil_matrix((n_res, n_params), dtype=int)
    S[:, :n_intr] = 1
    for i in range(B):
        r0 = i * M * 2
        r1 = (i + 1) * M * 2
        c0 = n_intr + i * 6
        S[r0:r1, c0:c0+6] = 1
    return S

def schur_intrinsics_cov(J_sparse, n_intr, B, M, s2):
    # J = [Ja, Jb] where Ja is (N, n_intr), Jb is block-diagonal (B blocks of (2M, 6))
    Ja = J_sparse[:, :n_intr].toarray()
    U = Ja.T @ Ja  # (n_intr, n_intr)
    S_schur = U.copy()
    for i in range(B):
        r0, r1 = i * 2 * M, (i + 1) * 2 * M
        c0, c1 = n_intr + i * 6, n_intr + (i + 1) * 6
        Jai = Ja[r0:r1, :]
        Jbi = J_sparse[r0:r1, c0:c1].toarray()
        Wi = Jai.T @ Jbi          # (n_intr, 6)
        Vi = Jbi.T @ Jbi          # (6, 6)
        S_schur -= Wi @ np.linalg.solve(Vi + 1e-12 * np.eye(6), Wi.T)
    cov = np.linalg.pinv(S_schur) * s2
    return cov

def calibrate_ba(boards, K_init, dist_init, fix_k3=False, fix_aspect=False, fit_paper_aspect=False):
    B = len(boards)
    objp = boards[0]["objp"]
    M = len(objp)
    obs = np.stack([b["imgp"] for b in boards], axis=0)
    rvecs0, tvecs0 = init_extrinsics(boards, K_init, dist_init)

    intr0 = [K_init[0, 0]]
    names = ["fx"]
    if not fix_aspect:
        intr0.append(K_init[1, 1])
        names.append("fy")
    intr0.extend([K_init[0, 2], K_init[1, 2], dist_init[0], dist_init[1], dist_init[2], dist_init[3]])
    names.extend(["cx", "cy", "k1", "k2", "p1", "p2"])
    if not fix_k3:
        intr0.append(dist_init[4])
        names.append("k3")
    if fit_paper_aspect:
        intr0.append(1.0)
        names.append("sq_y_ratio")
    n_intr = len(intr0)

    def unpack(x):
        idx = 0
        fx = x[idx]; idx += 1
        if not fix_aspect:
            fy = x[idx]; idx += 1
        else:
            fy = fx
        cx, cy = x[idx], x[idx+1]; idx += 2
        k1, k2, p1, p2 = x[idx:idx+4]; idx += 4
        if not fix_k3:
            k3 = x[idx]; idx += 1
        else:
            k3 = 0.0
        sq_y = x[idx] if fit_paper_aspect else 1.0
        ext = x[n_intr:].reshape(B, 6)
        return fx, fy, cx, cy, np.array([k1, k2, p1, p2, k3]), sq_y, ext[:, :3], ext[:, 3:6]

    def res_fn(x):
        fx, fy, cx, cy, dist, sq_y, rv, tv = unpack(x)
        pred = project_batch(objp, rv, tv, fx, fy, cx, cy, dist, sq_y_ratio=sq_y)
        return (pred - obs).ravel()

    x0 = np.concatenate([np.array(intr0), np.hstack([rvecs0, tvecs0]).ravel()])
    S = build_sparsity(n_intr, B, M)
    sol = least_squares(res_fn, x0, jac_sparsity=S, method="trf", x_scale="jac", ftol=1e-10, xtol=1e-10, gtol=1e-10, max_nfev=50)

    fx, fy, cx, cy, dist, sq_y, rv, tv = unpack(sol.x)
    errs = sol.fun.reshape(B, M, 2)
    rms = math.sqrt(float(np.mean(np.sum(errs ** 2, axis=-1))))
    dof = len(sol.fun) - len(sol.x)
    s2 = float(np.sum(sol.fun ** 2)) / dof
    cov = schur_intrinsics_cov(sol.jac, n_intr, B, M, s2)
    stds = np.sqrt(np.maximum(np.diag(cov), 0.0))
    corr = cov / np.outer(stds + 1e-15, stds + 1e-15)

    return {
        "names": names,
        "intr_vals": sol.x[:n_intr],
        "intr_stds": stds,
        "corr": corr,
        "fx": fx, "fy": fy, "cx": cx, "cy": cy,
        "dist": dist, "sq_y": sq_y,
        "rvecs": rv, "tvecs": tv,
        "rms": rms,
        "per_board_rms": np.sqrt(np.mean(np.sum(errs ** 2, axis=-1), axis=1)),
        "max_err": float(np.max(np.linalg.norm(errs, axis=-1))),
    }

def eval_transfer(boards, fx, fy, cx, cy, dist, sq_y_ratio=1.0):
    K = np.array([[fx, 0, cx], [0, fy, cy], [0, 0, 1]], dtype=np.float64)
    rvecs0, tvecs0 = init_extrinsics(boards, K, dist)
    objp = boards[0]["objp"].copy()
    objp[:, 1] *= sq_y_ratio
    all_sq = []
    zs = []
    max_e = 0.0
    per_img_rms = {}
    per_img_z = {}
    for i, b in enumerate(boards):
        imgp = b["imgp"]
        def res(p):
            pred = project_batch(objp, p[:3][None, :], p[3:6][None, :], fx, fy, cx, cy, dist)[0]
            return (pred - imgp).ravel()
        sol = least_squares(res, np.concatenate([rvecs0[i], tvecs0[i]]), method="lm", ftol=1e-8, xtol=1e-8)
        e2 = np.sum(sol.fun.reshape(-1, 2) ** 2, axis=1)
        all_sq.append(e2)
        max_e = max(max_e, float(np.sqrt(np.max(e2))))
        R = rodrigues_batch(sol.x[:3][None, :])[0]
        ctr = R @ np.array([120.0, 70.0 * sq_y_ratio, 0.0]) + sol.x[3:6]
        zs.append(ctr[2] / 1000.0)
        per_img_rms.setdefault(b["filename"][:4], []).append(math.sqrt(float(np.mean(e2))))
        per_img_z.setdefault(b["filename"][:4], []).append(ctr[2] / 1000.0)
    total_rms = math.sqrt(float(np.mean(np.concatenate(all_sq))))
    return total_rms, max_e, float(np.mean(zs)), {k: (float(np.mean(v)), float(np.mean(per_img_z[k]))) for k, v in per_img_rms.items()}

t0 = time.time()
res25, b25, K25, d25, pw, ph, sq = load_dataset("T2_D2.5_CA_S2")
res30, b30, K30, d30, _, _, _ = load_dataset("T2_D3.0_CA_S2")

print("=== 1. VERIFY 180-DEGREE FLIP INVARIANCE (T2_D2.5_CA_S2) ===", flush=True)
b25_unflip = []
for b in b25:
    pts = b["imgp"].copy()
    if pts[0, 0] > pts[pw - 1, 0]:
        pts = pts[::-1].copy()
    nb = dict(b)
    nb["imgp"] = pts
    b25_unflip.append(nb)

fit25_raw = calibrate_ba(b25, K25, d25)
fit25_unf = calibrate_ba(b25_unflip, K25, d25)
print(f"Raw     : RMS={fit25_raw['rms']:.6f}, fx={fit25_raw['fx']:.4f}, fy={fit25_raw['fy']:.4f}, cx={fit25_raw['cx']:.4f}, cy={fit25_raw['cy']:.4f}", flush=True)
print(f"Unflip  : RMS={fit25_unf['rms']:.6f}, fx={fit25_unf['fx']:.4f}, fy={fit25_unf['fy']:.4f}, cx={fit25_unf['cx']:.4f}, cy={fit25_unf['cy']:.4f}", flush=True)
print(f"Max diff: {np.max(np.abs(fit25_raw['intr_vals'] - fit25_unf['intr_vals'])):.2e} (elapsed {time.time()-t0:.1f}s)", flush=True)

print("\n=== 2. FULL PARAMETER UNCERTAINTY & MODEL VARIANTS ===", flush=True)
fit30_raw = calibrate_ba(b30, K30, d30)
fit_comb = calibrate_ba(b25 + b30, K25, d25)
fit25_nok3 = calibrate_ba(b25, K25, d25, fix_k3=True)
fit30_nok3 = calibrate_ba(b30, K30, d30, fix_k3=True)
fit_comb_nok3 = calibrate_ba(b25 + b30, K25, d25, fix_k3=True)
fit25_fixar = calibrate_ba(b25, K25, d25, fix_aspect=True)
fit30_fixar = calibrate_ba(b30, K30, d30, fix_aspect=True)
fit25_paper = calibrate_ba(b25, K25, d25, fix_aspect=True, fit_paper_aspect=True)
fit30_paper = calibrate_ba(b30, K30, d30, fix_aspect=True, fit_paper_aspect=True)
fit_comb_paper = calibrate_ba(b25 + b30, K25, d25, fix_aspect=True, fit_paper_aspect=True)

def print_fit(label, f):
    print(f"\n--- {label} (RMS={f['rms']:.4f} px, max_err={f['max_err']:.3f} px) ---")
    for n, v, s in zip(f["names"], f["intr_vals"], f["intr_stds"]):
        print(f"  {n:<10}: {v:12.6f}  +- {s:10.6f}")
    if "fy" in f["names"]:
        print(f"  fy/fx ratio: {f['fy']/f['fx']:.6f} ({(f['fy']/f['fx']-1)*100:+.3f}%)")

for lbl, f in [
    ("D2.5 (5-dist, default)", fit25_raw),
    ("D3.0 (5-dist, default)", fit30_raw),
    ("Combined D2.5+D3.0 (5-dist)", fit_comb),
    ("D2.5 (k3=0)", fit25_nok3),
    ("D3.0 (k3=0)", fit30_nok3),
    ("Combined (k3=0)", fit_comb_nok3),
    ("D2.5 (fx=fy, square paper)", fit25_fixar),
    ("D3.0 (fx=fy, square paper)", fit30_fixar),
    ("D2.5 (fx=fy + paper sq_y_ratio)", fit25_paper),
    ("D3.0 (fx=fy + paper sq_y_ratio)", fit30_paper),
    ("Combined (fx=fy + paper sq_y_ratio)", fit_comb_paper),
]:
    print_fit(lbl, f)

print("\n=== 3. KEY PARAMETER CORRELATIONS ===", flush=True)
for lbl, f in [("D2.5", fit25_raw), ("D3.0", fit30_raw), ("Combined", fit_comb)]:
    nm = f["names"]
    C = f["corr"]
    print(f"  {lbl}: corr(fx,fy)={C[nm.index('fx'), nm.index('fy')]:.3f}, corr(k1,k2)={C[nm.index('k1'), nm.index('k2')]:.3f}, corr(k2,k3)={C[nm.index('k2'), nm.index('k3')]:.3f}, corr(fx,k1)={C[nm.index('fx'), nm.index('k1')]:.3f}")

print("\n=== 4. PRINTER ANISOTROPY DIAGNOSTIC: PER-IMAGE RMS & PLANE RMS ===", flush=True)
def check_roll_plane(boards, fit, label):
    by_img = {}
    for i, b in enumerate(boards):
        R = rodrigues_batch(fit["rvecs"][i:i+1])[0]
        ctr = R @ np.array([120.0, 70.0 * fit["sq_y"], 0.0]) + fit["tvecs"][i]
        by_img.setdefault(b["filename"][:4], []).append((ctr, fit["per_board_rms"][i]))
    print(f"  [{label}] total RMS={fit['rms']:.4f}")
    for fn, items in sorted(by_img.items()):
        ctrs = np.array([x[0] for x in items])
        rmss = [x[1] for x in items]
        cc = ctrs - ctrs.mean(axis=0)
        _, _, vt = np.linalg.svd(cc)
        prms = math.sqrt(float(np.mean((cc @ vt[-1]) ** 2)))
        print(f"    {fn}: img_RMS={np.mean(rmss):.4f} px, PlaneRMS={prms:.2f} mm")

check_roll_plane(b25, fit25_raw, "D2.5: fx!=fy (camera aspect)")
check_roll_plane(b25, fit25_fixar, "D2.5: fx=fy (square camera & paper)")
check_roll_plane(b25, fit25_paper, "D2.5: fx=fy + paper Y-scale")
check_roll_plane(b30, fit30_raw, "D3.0: fx!=fy (camera aspect)")
check_roll_plane(b30, fit30_paper, "D3.0: fx=fy + paper Y-scale")

print("\n=== 5. CROSS-VALIDATION (TRANSFER TEST) ===", flush=True)
for src_name, f in [("D2.5_calib", fit25_raw), ("D3.0_calib", fit30_raw), ("Combined_calib", fit_comb), ("D2.5_nok3", fit25_nok3), ("D3.0_nok3", fit30_nok3), ("Comb_paper", fit_comb_paper)]:
    r25, m25, z25, _ = eval_transfer(b25, f["fx"], f["fy"], f["cx"], f["cy"], f["dist"], f["sq_y"])
    r30, m30, z30, _ = eval_transfer(b30, f["fx"], f["fy"], f["cx"], f["cy"], f["dist"], f["sq_y"])
    print(f"  {src_name:<16} -> on D2.5: RMS={r25:.4f} (max {m25:.2f}, Z_mean={z25:.3f}m) | on D3.0: RMS={r30:.4f} (max {m30:.2f}, Z_mean={z30:.3f}m)")

print("\n=== 6. RADIAL DISTORTION PIXEL SHIFT CURVE (center to corner) ===", flush=True)
print(f"{'Radius(px)':>10} {'Frac':>6} | {'D2.5(px)':>10} {'D3.0(px)':>10} {'Comb(px)':>10} {'D2.5-D3.0':>10} | {'D2.5_nok3':>10} {'D3.0_nok3':>10}")
for frac in [0.25, 0.50, 0.75, 0.90, 1.00]:
    r_px = frac * math.sqrt(1224.0**2 + 1024.0**2)
    vals = []
    for f in [fit25_raw, fit30_raw, fit_comb, fit25_nok3, fit30_nok3]:
        fm = 0.5 * (f["fx"] + f["fy"])
        rn = r_px / fm
        k1, k2, p1, p2, k3 = f["dist"]
        dr_px = (k1 * rn**2 + k2 * rn**4 + k3 * rn**6) * r_px
        vals.append(dr_px)
    print(f"{r_px:>10.1f} {frac*100:>5.0f}% | {vals[0]:>10.2f} {vals[1]:>10.2f} {vals[2]:>10.2f} {vals[0]-vals[1]:>+10.2f} | {vals[3]:>10.2f} {vals[4]:>10.2f}")

print("\n=== 7. IMAGE SHARPNESS (LAPLACIAN VARIANCE & GRADIENT AROUND BOARDS) ===", flush=True)
for name, boards in [("T2_D2.5_CA_S2", b25), ("T2_D3.0_CA_S2", b30)]:
    cdir = os.path.join(BASE, name, "calibration")
    by_fn = {}
    for b in boards:
        by_fn.setdefault(b["filename"], []).append(b["imgp"])
    laps, grads = [], []
    for fn, blist in sorted(by_fn.items()):
        im = np.array(Image.open(os.path.join(cdir, fn)).convert("L"), dtype=np.float64)
        fn_laps, fn_grads = [], []
        for pts in blist:
            x0, y0 = np.maximum(np.floor(pts.min(axis=0)).astype(int) - 5, 0)
            x1, y1 = np.minimum(np.ceil(pts.max(axis=0)).astype(int) + 5, [im.shape[1]-1, im.shape[0]-1])
            patch = im[y0:y1, x0:x1]
            lap = -4*patch[1:-1, 1:-1] + patch[:-2, 1:-1] + patch[2:, 1:-1] + patch[1:-1, :-2] + patch[1:-1, 2:]
            gx = patch[:, 2:] - patch[:, :-2]
            fn_laps.append(np.var(lap))
            fn_grads.append(np.percentile(np.abs(gx), 99))
        laps.append(np.mean(fn_laps))
        grads.append(np.mean(fn_grads))
        print(f"  {name} {fn[:4]}: LapVar={np.mean(fn_laps):7.1f}, GradP99={np.mean(fn_grads):5.1f}")
    print(f"  => {name} MEAN: LapVar={np.mean(laps):.1f}, GradP99={np.mean(grads):.1f}")

print(f"\nDone in {time.time()-t0:.1f}s", flush=True)
