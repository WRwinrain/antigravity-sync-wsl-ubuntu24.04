import os
import glob
import cv2
import numpy as np

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"
OUT = "/home/winrain/.gemini/antigravity/brain/438ce1fc-444d-4b48-a154-b271405e6e6a/scratch/deep_vis"
os.makedirs(OUT, exist_ok=True)

flags_orig = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FAST_CHECK

# ==============================================================================
# EXPERIMENT 1: WHY DOES R0_center FAIL ON D0.3/001 AND R2_TR FAIL ON D0.5/008?
# ==============================================================================
print("=== EXP 1A: D0.3/001 R0_center (489..1958, 409..1638) ===")
img03 = cv2.imread(os.path.join(BASE, "T2_D0.3_CA_S2/calibration/001. Image_20260828221301819.bmp"), cv2.IMREAD_GRAYSCALE)
h, w = img03.shape
r0 = img03[int(h*0.20):int(h*0.80), int(w*0.20):int(w*0.80)]
print("  raw R0_center (60%x60%):", cv2.findChessboardCorners(r0, (5, 5), flags_orig)[0])
# Mask out everything OUTSIDE center board [780:1650, 660:1390] inside R0_center, keeping EXACT SAME R0_center size!
r0_masked_neighbors = np.full_like(r0, int(np.percentile(r0, 90)))
# center board in global coords: x=780..1650, y=660..1390 -> local to R0 (x0=489, y0=409)
x0, y0 = int(w*0.20), int(h*0.20)
r0_masked_neighbors[660-y0:1390-y0, 780-x0:1650-x0] = img03[660:1390, 780:1650]
print("  R0_center with neighbors masked out (same crop size!):", cv2.findChessboardCorners(r0_masked_neighbors, (5, 5), flags_orig)[0])

# Test masking out neighbors one side at a time (L, R, T, B)
for side, sl in [
    ("mask_left_col",   (slice(None), slice(0, 780-x0))),
    ("mask_right_col",  (slice(None), slice(1650-x0, None))),
    ("mask_top_row",    (slice(0, 660-y0), slice(None))),
    ("mask_bot_row",    (slice(1390-y0, None), slice(None))),
    ("mask_L+R",        None),
    ("mask_T+B",        None),
]:
    tmp = r0.copy()
    v = int(np.percentile(r0, 90))
    if side == "mask_L+R":
        tmp[:, :780-x0] = v
        tmp[:, 1650-x0:] = v
    elif side == "mask_T+B":
        tmp[:660-y0, :] = v
        tmp[1390-y0:, :] = v
    else:
        tmp[sl] = v
    ok, c = cv2.findChessboardCorners(tmp, (5, 5), flags_orig)
    print(f"  R0_center {side:16s}: {ok}")

# Also test: what if we ONLY mask out the dashed cut lines? Or blur slightly? Or try different block sizes?
for k in [3, 5, 7, 11]:
    bl = cv2.GaussianBlur(r0, (k, k), 0)
    ok, _ = cv2.findChessboardCorners(bl, (5, 5), flags_orig)
    print(f"  R0_center GaussianBlur({k}): {ok}")

# Test WITHOUT adaptive thresh (Otsu / fixed thresh) on raw R0_center!
for fl_name, fl in [
    ("0 (no flags)", 0),
    ("NORMALIZE_IMAGE", cv2.CALIB_CB_NORMALIZE_IMAGE),
    ("ADAPTIVE_THRESH", cv2.CALIB_CB_ADAPTIVE_THRESH),
    ("ADAPTIVE+FILTER", cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_FILTER_QUADS),
]:
    ok, c = cv2.findChessboardCorners(r0, (5, 5), fl)
    print(f"  R0_center flags={fl_name:20s}: {ok}")


print("\n=== EXP 1B: D0.5/008 R2_TR (x=42%..100%, y=0..58%) & R5_TC (x=20%..80%, y=0..58%) & R4_BR ===")
img05 = cv2.imread(os.path.join(BASE, "T2_D0.5_CA_S2/calibration/008. Image_20260828205835017.bmp"), cv2.IMREAD_GRAYSCALE)
h, w = img05.shape
# R2_TR: x1=1028, y1=0, x2=2448, y2=1187
x1, y1, x2, y2 = int(w*0.42), 0, w, int(h*0.58)
r2 = img05[y1:y2, x1:x2]
print(f"  raw R2_TR [{x1}:{x2}, {y1}:{y2}]:", cv2.findChessboardCorners(r2, (12, 8), flags_orig)[0])
# Mask out MC and TC and MR inside R2_TR to see WHICH neighbor breaks TR!
# In D0.5/008: TL=[0:825,0:620], TC=[825:1640,0:620], TR=[1635:2448,0:620], MC=[825:1660,680:1350], MR=[1660:2448,680:1350]
for name, keep_boxes in [
    ("only TR",       [(1635, 0, 2448, 620)]),
    ("only MR",       [(1660, 680, 2448, 1187)]),
    ("TR + TC(part)", [(1028, 0, 2448, 620)]),
    ("TR + MR(part)", [(1635, 0, 2448, 1187)]),
    ("TR + MC(part)", [(1635, 0, 2448, 620), (1028, 680, 1660, 1187)]),
    ("TR+TC+MR (no MC)", [(1028, 0, 2448, 620), (1660, 680, 2448, 1187)]),
    ("ALL in R2 (no mask)", [(1028, 0, 2448, 1187)]),
]:
    tmp = np.full_like(r2, int(np.percentile(r2, 90)))
    for bx1, by1, bx2, by2 in keep_boxes:
        tmp[max(0,by1-y1):min(y2-y1,by2-y1), max(0,bx1-x1):min(x2-x1,bx2-x1)] = img05[max(y1,by1):min(y2,by2), max(x1,bx1):min(x2,bx2)]
    ok, c = cv2.findChessboardCorners(tmp, (12, 8), flags_orig)
    cstr = f"c=({c.reshape(-1,2)[:,0].mean()+x1:.0f},{c.reshape(-1,2)[:,1].mean()+y1:.0f})" if ok else ""
    print(f"  R2_TR {name:22s}: {ok} {cstr}")

# Also test R5_TC [489:1958, 0:1187] in D0.5/008!
x1, y1, x2, y2 = int(w*0.20), 0, int(w*0.80), int(h*0.58)
r5 = img05[y1:y2, x1:x2]
print(f"\n  raw R5_TC [{x1}:{x2}, {y1}:{y2}]:", cv2.findChessboardCorners(r5, (12, 8), flags_orig)[0])
for name, keep_boxes in [
    ("only TC",        [(825, 0, 1640, 620)]),
    ("TC + TL(part)",  [(489, 0, 1640, 620)]),
    ("TC + TR(part)",  [(825, 0, 1958, 620)]),
    ("TC + TL + TR",   [(489, 0, 1958, 620)]),
    ("TC + MC(part)",  [(825, 0, 1640, 620), (825, 680, 1660, 1187)]),
]:
    tmp = np.full_like(r5, int(np.percentile(r5, 90)))
    for bx1, by1, bx2, by2 in keep_boxes:
        tmp[max(0,by1-y1):min(y2-y1,by2-y1), max(0,bx1-x1):min(x2-x1,bx2-x1)] = img05[max(y1,by1):min(y2,by2), max(x1,bx1):min(x2,bx2)]
    ok, c = cv2.findChessboardCorners(tmp, (12, 8), flags_orig)
    print(f"  R5_TC {name:22s}: {ok}")

# Also test R1_TL [0:1419, 0:1187] in D0.5/014 (remember TL is cut off at x=0, while TC and ML are partially inside!)
img05_14 = cv2.imread(os.path.join(BASE, "T2_D0.5_CA_S2/calibration/014. Image_20260828210607346.bmp"), cv2.IMREAD_GRAYSCALE)
x1, y1, x2, y2 = int(w*0.20), 0, int(w*0.80), int(h*0.58)
r5_14 = img05_14[y1:y2, x1:x2]
print(f"\n  D0.5/014 raw R5_TC [{x1}:{x2}, {y1}:{y2}]:", cv2.findChessboardCorners(r5_14, (12, 8), flags_orig)[0])
for name, keep_boxes in [
    ("only TC",        [(800, 100, 1635, 760)]),
    ("TC + TL(part)",  [(489, 100, 1635, 760)]),
    ("TC + TR(part)",  [(800, 50, 1958, 760)]),
    ("TC + TL + TR",   [(489, 50, 1958, 760)]),
]:
    tmp = np.full_like(r5_14, int(np.percentile(r5_14, 90)))
    for bx1, by1, bx2, by2 in keep_boxes:
        tmp[max(0,by1-y1):min(y2-y1,by2-y1), max(0,bx1-x1):min(x2-x1,bx2-x1)] = img05_14[max(y1,by1):min(y2,by2), max(x1,bx1):min(x2,bx2)]
    ok, c = cv2.findChessboardCorners(tmp, (12, 8), flags_orig)
    print(f"  D0.5/014 R5_TC {name:18s}: {ok}")


# ==============================================================================
# EXPERIMENT 2: WHAT HAPPENED ON D0.3/003 (and 005, 006, 008) TO CAUSE 15-23px ERROR?
# ==============================================================================
print("\n=== EXP 2: CHECKING D0.3 FALSE/SHIFTED DETECTIONS ===")
def inspect_d03_detections(mode_name, use_sb, downscale):
    bmps = sorted(glob.glob(os.path.join(BASE, "T2_D0.3_CA_S2/calibration/*.bmp")))
    objp = np.zeros((25, 3), dtype=np.float32)
    objp[:, :2] = np.mgrid[0:5, 0:5].T.reshape(-1, 2) * 8.0
    xs = [(0.0, 0.40), (0.30, 0.70), (0.60, 1.0)]
    ys = [(0.0, 0.40), (0.30, 0.70), (0.60, 1.0)]
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.001)
    all_obj, all_img, meta = [], [], []
    for bmp in bmps:
        img = cv2.imread(bmp)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        work = gray.copy()
        h, w = gray.shape
        fill_val = int(np.percentile(gray, 90))
        rois = [(int(w*xf1), int(h*yf1), int(w*xf2), int(h*yf2)) for yf1, yf2 in ys for xf1, xf2 in xs] + [(0,0,w,h)]
        centers = []
        boards = []
        for x1, y1, x2, y2 in rois:
            while len(boards) < 20:
                wc = work[y1:y2, x1:x2]
                oc = gray[y1:y2, x1:x2]
                sc = cv2.resize(wc, (int(wc.shape[1]*downscale), int(wc.shape[0]*downscale)), interpolation=cv2.INTER_AREA) if downscale != 1.0 else wc
                if use_sb:
                    ret, c = cv2.findChessboardCornersSB(sc, (5, 5), cv2.CALIB_CB_NORMALIZE_IMAGE)
                else:
                    ret, c = cv2.findChessboardCorners(sc, (5, 5), flags_orig)
                if not ret or c is None:
                    break
                if downscale != 1.0:
                    c = c / downscale
                c = cv2.cornerSubPix(oc, c.astype(np.float32), (11, 11), (-1, -1), criteria)
                gc = c.reshape(-1, 1, 2).copy()
                gc[:, 0, 0] += x1
                gc[:, 0, 1] += y1
                pts = gc[:, 0, :]
                hull = cv2.convexHull(pts).reshape(-1, 2)
                ctr = np.mean(hull, axis=0)
                cv2.fillConvexPoly(work, (ctr + (hull - ctr) * 1.55).astype(np.int32), fill_val)
                span = float(np.linalg.norm(pts.max(0) - pts.min(0)))
                dt = max(25.0, min(span * 0.45, 160.0))
                if not any(np.linalg.norm(ctr - pc) < min(dt, pt) for pc, pt in centers):
                    centers.append((ctr, dt))
                    boards.append(gc)
                    all_obj.append(objp)
                    all_img.append(gc)
                    meta.append((os.path.basename(bmp), len(boards), ctr))
    ret, mtx, dist, rvecs, tvecs = cv2.calibrateCamera(all_obj, all_img, (w, h), None, None)
    print(f"\n[{mode_name}] total={len(all_img)}, rms={ret:.4f}, fx={mtx[0,0]:.1f}, fy={mtx[1,1]:.1f}")
    # Print top 8 highest-error boards
    err_list = []
    for i in range(len(all_obj)):
        proj, _ = cv2.projectPoints(all_obj[i], rvecs[i], tvecs[i], mtx, dist)
        err = float(np.sqrt(np.mean(np.sum((all_img[i].reshape(-1, 2) - proj.reshape(-1, 2)) ** 2, axis=1))))
        err_list.append((err, meta[i][0], meta[i][1], meta[i][2], all_img[i]))
    err_list.sort(reverse=True)
    for err, fn, bi, ctr, gc in err_list[:8]:
        print(f"  err={err:6.2f}px  {fn[:3]} B#{bi} center=({ctr[0]:.0f},{ctr[1]:.0f})")
    # Save visual of the worst board for orig(0.5x) and SB(0.5x) and SB(0.25x)
    worst = err_list[0]
    vis = cv2.imread(os.path.join(BASE, "T2_D0.3_CA_S2/calibration", worst[1]))
    cv2.drawChessboardCorners(vis, (5, 5), worst[4], True)
    vis = cv2.resize(vis, (vis.shape[1]//2, vis.shape[0]//2))
    cv2.imwrite(os.path.join(OUT, f"worst_{mode_name}_{worst[1][:3]}_B{worst[2]}.jpg"), vis)

inspect_d03_detections("orig_0.5x", False, 0.5)
inspect_d03_detections("SB_0.5x", True, 0.5)
inspect_d03_detections("SB_0.25x", True, 0.25)
