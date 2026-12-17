import json
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = "/home/winrain/projects/MonoDistVision/test_dataset"
OUT = "/home/winrain/.gemini/antigravity/brain/65662b10-134c-4a83-8b6c-aa130d157650/scratch"
os.makedirs(OUT, exist_ok=True)

for name in ["T2_D2.5_CA_S2", "T2_D3.0_CA_S2"]:
    cdir = os.path.join(BASE, name, "calibration")
    with open(os.path.join(cdir, "calib_corners_cache.json"), "r") as f:
        cache = json.load(f)
    pat_w, pat_h = cache["pat_w"], cache["pat_h"]
    entries = cache["entries"]
    fnames = sorted(entries.keys())
    print(f"=== {name} (pat={pat_w}x{pat_h}, {len(fnames)} images) ===")

    thumbs = []
    scale = 0.25  # 2448x2048 -> 612x512
    for fn in fnames:
        img_path = os.path.join(cdir, fn)
        im = Image.open(img_path).convert("RGB")
        w, h = im.size
        tw, th = int(w * scale), int(h * scale)
        im_small = im.resize((tw, th), Image.BILINEAR)
        draw = ImageDraw.Draw(im_small)

        boards = entries[fn]["boards"]
        print(f"  {fn}: {len(boards)} boards")
        for bi, b in enumerate(boards):
            pts = np.array(b, dtype=np.float64) * scale
            # Draw bounding polygon of corners
            c00 = tuple(pts[0])
            c10 = tuple(pts[pat_w - 1])
            c01 = tuple(pts[(pat_h - 1) * pat_w])
            c11 = tuple(pts[-1])
            draw.line([c00, c10, c11, c01, c00], fill=(0, 255, 0), width=2)
            # Corner 0 = RED circle
            r = 5
            draw.ellipse([c00[0]-r, c00[1]-r, c00[0]+r, c00[1]+r], fill=(255, 0, 0))
            # X direction (0 -> pat_w-1) = YELLOW
            draw.line([c00, c10], fill=(255, 255, 0), width=3)
            # Y direction (0 -> (pat_h-1)*pat_w) = CYAN
            draw.line([c00, c01], fill=(0, 255, 255), width=3)
            ctr = pts.mean(axis=0)
            draw.text((ctr[0]-12, ctr[1]-6), f"B{bi+1}", fill=(255, 80, 80))

        draw.rectangle([0, 0, tw, 24], fill=(0, 0, 0))
        draw.text((6, 5), f"{fn[:4]} ({len(boards)} boards)", fill=(255, 255, 255))
        thumbs.append(im_small)

    # Make 2x4 grid
    cols, rows = 4, 2
    grid = Image.new("RGB", (cols * tw, rows * th), (30, 30, 30))
    for i, t in enumerate(thumbs):
        r_idx, c_idx = divmod(i, cols)
        grid.paste(t, (c_idx * tw, r_idx * th))
    out_path = os.path.join(OUT, f"{name}_contact_sheet.png")
    grid.save(out_path)
    print(f"Saved {out_path}")
