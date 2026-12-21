import os
import json
import glob
import cv2
import numpy as np

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"
flags_orig = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FAST_CHECK

# 1. Check D0.5/008 R4_BR [1028:2448, 860:2048] and R6_BC [489:1958, 860:2048]
print("=== 1. D0.5/008 R4_BR & R6_BC NEIGHBOR ABLATION ===")
img05 = cv2.imread(os.path.join(BASE, "T2_D0.5_CA_S2/calibration/008. Image_20260828205835017.bmp"), cv2.IMREAD_GRAYSCALE)
h, w = img05.shape
bg = int(np.percentile(img05, 90))

# R4_BR: x=1028..2448, y=860..2048
x1, y1, x2, y2 = int(w*0.42), int(h*0.42), w, h
print(f"raw R4_BR [{x1}:{x2},{y1}:{y2}]:", cv2.findChessboardCorners(img05[y1:y2, x1:x2], (12, 8), flags_orig)[0])
for name, boxes in [
    ("only BR",       [(1630, 1450, 2448, 2048)]),
    ("BR + BC(part)", [(1028, 1440, 2448, 2048)]),
    ("BR + MR(part)", [(1630, 860, 2448, 2048)]),
    ("BR + MC(part)", [(1630, 1450, 2448, 2048), (1028, 860, 1660, 1350)]),
]:
    tmp = np.full((y2-y1, x2-x1), bg, dtype=np.uint8)
    for bx1, by1, bx2, by2 in boxes:
        tmp[max(0,by1-y1):min(y2-y1,by2-y1), max(0,bx1-x1):min(x2-x1,bx2-x1)] = img05[max(y1,by1):min(y2,by2), max(x1,bx1):min(x2,bx2)]
    ok, _ = cv2.findChessboardCorners(tmp, (12, 8), flags_orig)
    print(f"  R4_BR {name:16s}: {ok}")

# R6_BC: x=489..1958, y=860..2048
x1, y1, x2, y2 = int(w*0.20), int(h*0.42), int(w*0.80), h
print(f"raw R6_BC [{x1}:{x2},{y1}:{y2}]:", cv2.findChessboardCorners(img05[y1:y2, x1:x2], (12, 8), flags_orig)[0])
for name, boxes in [
    ("only BC",       [(805, 1440, 1630, 2048)]),
    ("BC + BL(part)", [(489, 1420, 1630, 2048)]),
    ("BC + BR(part)", [(805, 1440, 1958, 2048)]),
    ("BC + BL + BR",  [(489, 1420, 1958, 2048)]),
    ("BC + MC(part)", [(805, 1440, 1630, 2048), (825, 860, 1660, 1350)]),
]:
    tmp = np.full((y2-y1, x2-x1), bg, dtype=np.uint8)
    for bx1, by1, bx2, by2 in boxes:
        tmp[max(0,by1-y1):min(y2-y1,by2-y1), max(0,bx1-x1):min(x2-x1,bx2-x1)] = img05[max(y1,by1):min(y2,by2), max(x1,bx1):min(x2,bx2)]
    ok, _ = cv2.findChessboardCorners(tmp, (12, 8), flags_orig)
    print(f"  R6_BC {name:16s}: {ok}")

# What if we test R6_BC AFTER simulating R0(MC) and R3(BL) already masked with expand=1.12 vs expand=1.35!
print("\n=== 2. EFFECT OF MASK EXPAND=1.12 LEAVING RESIDUAL OUTER SQUARES ===")
cache05 = json.load(open(os.path.join(BASE, "T2_D0.5_CA_S2/calibration/calib_corners_cache.json")))
boards08 = [np.array(b, dtype=np.float32).reshape(-1, 1, 2) for b in cache05["entries"]["008. Image_20260828205835017.bmp"]["boards"]]
for exp in [1.12, 1.35, 1.50]:
    work = img05.copy()
    # mask MC (boards08[0]), TL (boards08[1]), BL (boards08[2])
    for b in boards08[:3]:
        pts = b.reshape(-1, 2)
        hull = cv2.convexHull(pts).reshape(-1, 2)
        c = hull.mean(axis=0)
        cv2.fillConvexPoly(work, (c + (hull - c) * exp).astype(np.int32), int(img05.mean()) if exp==1.12 else bg)
    ok_r4, _ = cv2.findChessboardCorners(work[int(h*0.42):h, int(w*0.42):w], (12, 8), flags_orig)
    ok_r6, _ = cv2.findChessboardCorners(work[int(h*0.42):h, int(w*0.20):int(w*0.80)], (12, 8), flags_orig)
    ok_r5, _ = cv2.findChessboardCorners(work[0:int(h*0.58), int(w*0.20):int(w*0.80)], (12, 8), flags_orig)
    ok_r2, _ = cv2.findChessboardCorners(work[0:int(h*0.58), int(w*0.42):w], (12, 8), flags_orig)
    print(f"  after masking MC,TL,BL (exp={exp:.2f}): R2_TR={ok_r2}, R4_BR={ok_r4}, R5_TC={ok_r5}, R6_BC={ok_r6}")

# 2B. Same check on D0.5/008: why did R1_TL succeed when TL+TC are both inside R1_TL [0:1419, 0:1187]?
# And why did R3_BL succeed when BL+BC are both inside R3_BL [0:1419, 860:2048]?
# And what happens to R4_BR if we widen the gap between BC and BR (shift BR right by +30/+60/+100px)?
print("\n=== 3. GAP WIDTH THRESHOLD TEST (synthetically widening gap between BC and BR in D0.5/008) ===")
bc_crop = img05[1440:2048, 1028:1615]  # partial BC inside R4_BR
br_crop = img05[1440:2048, 1645:2448]  # full BR inside R4_BR
for gap_px in [20, 35, 50, 65, 80, 100, 120, 150]:
    canvas = np.full((608, bc_crop.shape[1] + gap_px + br_crop.shape[1]), bg, dtype=np.uint8)
    canvas[:, :bc_crop.shape[1]] = bc_crop
    canvas[:, bc_crop.shape[1]+gap_px:] = br_crop
    ok, c = cv2.findChessboardCorners(canvas, (12, 8), flags_orig)
    print(f"  BC(part)+BR gap={gap_px:3d}px ({gap_px/60:.2f}×sq): {ok}")

# 3B. Same gap width test on D0.3/001 TC(part)+MC+BC(part) vertically!
print("\n=== 4. GAP WIDTH THRESHOLD TEST (synthetically widening vert gap around MC in D0.3/001) ===")
img03 = cv2.imread(os.path.join(BASE, "T2_D0.3_CA_S2/calibration/001. Image_20260828221301819.bmp"), cv2.IMREAD_GRAYSCALE)
bg03 = int(np.percentile(img03, 90))
# TC bottom half: y=409..655, MC full: y=700..1355, BC top half: y=1395..1638, x=780..1650
tc_part = img03[409:655, 780:1650]
mc_full = img03[700:1355, 780:1650]
bc_part = img03[1395:1638, 780:1650]
for gap_px in [40, 60, 80, 100, 120, 150, 180, 220]:
    ch = tc_part.shape[0] + gap_px + mc_full.shape[0] + gap_px + bc_part.shape[0]
    canvas = np.full((ch, 870), bg03, dtype=np.uint8)
    y = 0
    canvas[y:y+tc_part.shape[0], :] = tc_part; y += tc_part.shape[0] + gap_px
    canvas[y:y+mc_full.shape[0], :] = mc_full; y += mc_full.shape[0] + gap_px
    canvas[y:y+bc_part.shape[0], :] = bc_part
    ok, c = cv2.findChessboardCorners(canvas, (5, 5), flags_orig)
    print(f"  TC(part)+MC+BC(part) gap={gap_px:3d}px ({gap_px/105:.2f}×sq): {ok}")

# 4. Check black outer border line effect on D0.3/001 MC + TC + BC (gap=55px) AND on D0.3/008!
print("\n=== 5. BLACK OUTER BORDER LINE EFFECT ON D0.3/008 (WHERE CORNERS SNAPPED TO BORDER!) ===")
img03_08 = cv2.imread(os.path.join(BASE, "T2_D0.3_CA_S2/calibration/008. Image_20260828223515504.bmp"), cv2.IMREAD_GRAYSCALE)
cache03 = json.load(open(os.path.join(BASE, "T2_D0.3_CA_S2/calibration/calib_corners_cache.json")))
objp = np.zeros((25, 3), dtype=np.float32)
objp[:, :2] = np.mgrid[0:5, 0:5].T.reshape(-1, 2) * 8.0

# 5. Calibrate D0.3 cached boards: ALL 17 vs EXCLUDING the 4 bad/bridged boards (005 B1, 006 B3, 008 B2, 008 B3)
all_obj, all_img, clean_obj, clean_img = [], [], [], []
bad_set = {("005", 0), ("006", 2), ("008", 1), ("008", 2)}
for fn, ent in sorted(cache03["entries"].items()):
    for bi, b in enumerate(ent.get("boards", [])):
        arr = np.array(b, dtype=np.float32).reshape(-1, 1, 2)
        all_obj.append(objp); all_img.append(arr)
        if (fn[:3], bi) not in bad_set:
            clean_obj.append(objp); clean_img.append(arr)
r1, m1, d1, _, _ = cv2.calibrateCamera(all_obj, all_img, (2448, 2048), None, None)
r2, m2, d2, _, _ = cv2.calibrateCamera(clean_obj, clean_img, (2448, 2048), None, None)
print(f"  D0.3 ALL 17 cached boards  : rms={r1:.4f}, fx={m1[0,0]:.1f}, fy={m1[1,1]:.1f}, cx={m1[0,2]:.1f}, cy={m1[1,2]:.1f}, k3={d1.ravel()[4]:.2f}")
print(f"  D0.3 CLEAN 13 cached boards: rms={r2:.4f}, fx={m2[0,0]:.1f}, fy={m2[1,1]:.1f}, cx={m2[0,2]:.1f}, cy={m2[1,2]:.1f}, k3={d2.ravel()[4]:.2f}")

# Check per-board error on CLEAN 13 to see if ANY other cached board was subtly bad!
_, _, _, rv2, tv2 = cv2.calibrateCamera(clean_obj, clean_img, (2448, 2048), None, None)
idx = 0
for fn, ent in sorted(cache03["entries"].items()):
    for bi, b in enumerate(ent.get("boards", [])):
        if (fn[:3], bi) in bad_set:
            continue
        proj, _ = cv2.projectPoints(clean_obj[idx], rv2[idx], tv2[idx], m2, d2)
        err = float(np.sqrt(np.mean(np.sum((clean_img[idx].reshape(-1, 2) - proj.reshape(-1, 2)) ** 2, axis=1))))
        print(f"    clean {fn[:3]} B#{bi+1}: err={err:.3f}px")
        idx += 1

# 6. Check adaptiveThreshold binarization of D0.3/001 and D0.5/008 to inspect black border line + quad connectivity!
print("\n=== 6. CHECKING BORDER LINE PIXEL INTENSITY & ADAPTIVE THRESHOLD CONNECTIVITY ===")
# Check pixel thickness & darkness of the black border line in D0.3/001 vs D0.5/008 vs D0.7/001
for label, p, x_sl, y_row in [
    ("D0.3/001 MC top border", "T2_D0.3_CA_S2/calibration/001. Image_20260828221301819.bmp", slice(920, 1000), slice(695, 725)),
    ("D0.5/008 TC top border", "T2_D0.5_CA_S2/calibration/008. Image_20260828205835017.bmp", slice(860, 910), slice(15, 45)),
    ("D0.7/001 TC top border", "T2_D0.7_CA_S2/calibration/001. Image_20260828193611805.bmp", slice(950, 990), slice(0, 35)),
]:
    im = cv2.imread(os.path.join(BASE, p), cv2.IMREAD_GRAYSCALE)
    patch = im[y_row, x_sl]
    # average horizontally over a white square's top edge to see the border line dip!
    prof = patch.mean(axis=1)
    print(f"  {label}: min={prof.min():.1f}, max={prof.max():.1f}, profile={[int(v) for v in prof[:18]]}")
