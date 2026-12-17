import json, os, numpy as np
from PIL import Image, ImageDraw

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"
OUT = "/home/winrain/.gemini/antigravity/brain/65662b10-134c-4a83-8b6c-aa130d157650/scratch"

# Create 1:1 center board crop comparison: D2.5_001 (1.55m), D2.5_006 (2.09m), D3.0_001 (2.99m)
crops = []
specs = [
    ("T2_D2.5_CA_S2", "001. Image_20260828161229792.bmp", "D2.5 001 (Z=1.55m)"),
    ("T2_D2.5_CA_S2", "006. Image_20260828162927295.bmp", "D2.5 006 (Z=2.09m)"),
    ("T2_D3.0_CA_S2", "001. Image_20260828170349757.bmp", "D3.0 001 (Z=2.99m)"),
]
for ds, fn, label in specs:
    cdir = os.path.join(BASE, ds, "calibration")
    with open(os.path.join(cdir, "calib_corners_cache.json")) as f:
        cache = json.load(f)
    boards = cache["entries"][fn]["boards"]
    # Pick board closest to image center (1224, 1024)
    best_b = min(boards, key=lambda b: np.linalg.norm(np.mean(b, axis=0) - np.array([1224, 1024])))
    ctr = np.mean(best_b, axis=0)
    im = Image.open(os.path.join(cdir, fn)).convert("RGB")
    cx, cy = int(ctr[0]), int(ctr[1])
    crop = im.crop((cx - 180, cy - 180, cx + 180, cy + 180))
    draw = ImageDraw.Draw(crop)
    draw.rectangle([0, 0, 360, 22], fill=(0, 0, 0))
    draw.text((6, 4), label, fill=(255, 255, 0))
    crops.append(crop)

comb = Image.new("RGB", (360 * 3, 360))
for i, c in enumerate(crops):
    comb.paste(c, (i * 360, 0))
out_path = os.path.join(OUT, "sharpness_compare_1to1.png")
comb.save(out_path)
print("Saved", out_path)

# Also check exact RMS at OpenCV's saved K, dist vs BA optimum
import sys
sys.path.append(OUT)
from deep_eval import load_dataset, eval_transfer
res25, b25, K25, d25, _, _, _ = load_dataset("T2_D2.5_CA_S2")
res30, b30, K30, d30, _, _, _ = load_dataset("T2_D3.0_CA_S2")
r25_self, _, z25_self, _ = eval_transfer(b25, K25[0,0], K25[1,1], K25[0,2], K25[1,2], d25)
r25_on30, _, z25_on30, _ = eval_transfer(b30, K25[0,0], K25[1,1], K25[0,2], K25[1,2], d25)
r30_self, _, z30_self, _ = eval_transfer(b30, K30[0,0], K30[1,1], K30[0,2], K30[1,2], d30)
r30_on25, _, z30_on25, _ = eval_transfer(b25, K30[0,0], K30[1,1], K30[0,2], K30[1,2], d30)
print(f"Saved D2.5 K,dist -> on D2.5: RMS={r25_self:.6f} (Z={z25_self:.4f}m) | on D3.0: RMS={r25_on30:.6f} (Z={z25_on30:.4f}m)")
print(f"Saved D3.0 K,dist -> on D2.5: RMS={r30_on25:.6f} (Z={z30_on25:.4f}m) | on D3.0: RMS={r30_self:.6f} (Z={z30_self:.4f}m)")
