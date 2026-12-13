import zipfile
import xml.etree.ElementTree as ET
from PIL import Image

FB_PATH = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17-교수님피드백(메모).docx'
IMG2_PATH = '/home/winrain/.gemini/antigravity/brain/6264647e-f4f6-460c-b052-6f28be94bc91/scratch/image2.png'

im = Image.open(IMG2_PATH).convert('RGB')
W, H = im.size
px = im.load()
print(f"image2 size: {W}x{H}")

def vbands(x, thresh=15):
    print(f"=== Vertical bands at x={x} ===")
    prev = px[x, 0]
    sy = 0
    for y in range(1, H):
        cur = px[x, y]
        if sum(abs(a-b) for a,b in zip(cur, prev)) > thresh:
            if y - sy >= 2:
                print(f"  y={sy:4d}..{y-1:4d} (h={y-sy:3d}): #{prev[0]:02x}{prev[1]:02x}{prev[2]:02x}")
            sy = y
            prev = cur
    print(f"  y={sy:4d}..{H-1:4d} (h={H-sy:3d}): #{prev[0]:02x}{prev[1]:02x}{prev[2]:02x}")

def hbands(y, thresh=15):
    print(f"=== Horizontal bands at y={y} ===")
    prev = px[0, y]
    sx = 0
    for x in range(1, W):
        cur = px[x, y]
        if sum(abs(a-b) for a,b in zip(cur, prev)) > thresh:
            if x - sx >= 2:
                print(f"  x={sx:4d}..{x-1:4d} (w={x-sx:4d}): #{prev[0]:02x}{prev[1]:02x}{prev[2]:02x}")
            sx = x
            prev = cur
    print(f"  x={sx:4d}..{W-1:4d} (w={W-sx:4d}): #{prev[0]:02x}{prev[1]:02x}{prev[2]:02x}")

hbands(80)
hbands(250, 8)
vbands(60, 10)
vbands(1200, 10)
vbands(1800, 15)
vbands(2500, 15)

# Find exact badge bounds around x=100..250
print("=== Badges at x=160 ===")
vbands(160, 15)

# Find exact grid lines in the timeline region at y=980 (blank white/tinted area)
hbands(980, 5)
hbands(1000, 5)
hbands(1120, 5)

with zipfile.ZipFile(FB_PATH) as z:
    for fn in ['word/comments.xml', 'word/commentsExtended.xml', 'word/commentsIds.xml', 'word/commentsExtensible.xml']:
        print(f"\n=== {fn} ===")
        print(z.read(fn).decode('utf-8'))

