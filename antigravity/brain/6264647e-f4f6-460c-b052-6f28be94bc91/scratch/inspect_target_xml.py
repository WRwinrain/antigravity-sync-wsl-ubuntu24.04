import zipfile
import xml.etree.ElementTree as ET

FB_PATH = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17-교수님피드백(메모).docx'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

with zipfile.ZipFile(FB_PATH) as z:
    doc_bytes = z.read('word/document.xml')
    print("=== document.xml header (first 1600 chars) ===")
    print(doc_bytes[:1600].decode('utf-8'))

root = ET.fromstring(doc_bytes)
body = root.find(W + 'body')
children = list(body)

# Print exact XML of key target blocks
# Let's identify indices matching our earlier block list
targets = [8, 16, 20, 25, 27, 51, 92, 97, 138, 145, 193, 202, 214, 239, 240, 241, 278, 279, 280, 282, 284, 285, 289, 327, 341, 345, 357, 368, 369, 370, 371]

def dump_elem(idx):
    el = children[idx]
    raw = ET.tostring(el, encoding='unicode')
    print(f"\n--- BLOCK[{idx}] ({el.tag.split('}')[-1]}, len={len(raw)}) ---")
    print(raw[:2200])
    if len(raw) > 2200:
        print(f"... [truncated {len(raw)-2200} chars]")

for idx in [25, 27, 97, 240, 241, 280, 284, 285, 369, 370, 371]:
    dump_elem(idx)

# Also inspect TBL[43] (5-col table in 3-2 Q1) and TBL[66] (4-col table in 5장)
tbl_count = 0
for idx, el in enumerate(children):
    if el.tag == W + 'tbl':
        tbl_count += 1
        if tbl_count in (3, 6, 43, 56):
            raw = ET.tostring(el, encoding='unicode')
            print(f"\n=== TBL[{tbl_count}] (Block {idx}, len={len(raw)}) ===")
            print(raw[:3000])
