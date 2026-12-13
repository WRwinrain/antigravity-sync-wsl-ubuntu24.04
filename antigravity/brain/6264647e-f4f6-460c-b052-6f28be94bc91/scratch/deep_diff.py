import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
import json
import difflib
import re

V17_PATH = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17.docx'
FB_PATH = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17-교수님피드백(메모).docx'
OUT_DIR = '/home/winrain/.gemini/antigravity/brain/6264647e-f4f6-460c-b052-6f28be94bc91/scratch'

# 1. Inspect why document.xml size dropped from 5.5MB to 787KB
def tag_stats(path):
    with zipfile.ZipFile(path) as z:
        data = z.read('word/document.xml')
    root = ET.fromstring(data)
    counts = Counter()
    for elem in root.iter():
        tag = elem.tag.split('}')[-1]
        ns = elem.tag.split('}')[0].lstrip('{') if '}' in elem.tag else ''
        counts[(ns.split('/')[-1], tag)] += 1
    return counts, len(data)

c1, s1 = tag_stats(V17_PATH)
c2, s2 = tag_stats(FB_PATH)
print(f"=== DOCUMENT.XML TAG STATS (v17={s1:,} bytes, fb={s2:,} bytes) ===")
all_tags = sorted(set(c1.keys()) | set(c2.keys()))
for t in all_tags:
    if c1[t] != c2[t]:
        print(f"  {t[0]}:{t[1]:30s} v17={c1[t]:6d}  fb={c2[t]:6d}  diff={c2[t]-c1[t]:+d}")

# Check exact byte sizes of top-level children in body
def body_child_sizes(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('word/document.xml'))
    body = root.find('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}body')
    sizes = []
    for i, ch in enumerate(body):
        raw = ET.tostring(ch, encoding='utf-8')
        sizes.append((i, ch.tag.split('}')[-1], len(raw)))
    return sizes

bs1 = body_child_sizes(V17_PATH)
bs2 = body_child_sizes(FB_PATH)
print("\n=== LARGEST SIZE DIFFS IN BODY CHILDREN ===")
diffs = []
for (i1, t1, sz1), (i2, t2, sz2) in zip(bs1, bs2):
    if abs(sz2 - sz1) > 2000:
        diffs.append((i1, t1, t2, sz1, sz2, sz2 - sz1))
for d in sorted(diffs, key=lambda x: abs(x[5]), reverse=True)[:25]:
    print(f"  Block {d[0]:03d} ({d[1]}/{d[2]}): v17={d[3]:8,d}  fb={d[4]:8,d}  diff={d[5]:+9,d}")

# 2. Check math elements (oMath) and drawings/shapes
def extract_special_elements(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('word/document.xml'))
    omaths = []
    for m in root.iter('{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath'):
        omaths.append(''.join(m.itertext()))
    drawings = []
    for d in root.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}drawing'):
        drawings.append(''.join(d.itertext()))
    picts = []
    for p in root.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pict'):
        picts.append(''.join(p.itertext()))
    return omaths, drawings, picts

m1, d1, p1 = extract_special_elements(V17_PATH)
m2, d2, p2 = extract_special_elements(FB_PATH)
print(f"\n=== SPECIAL ELEMENTS ===")
print(f"oMath count: v17={len(m1)}, fb={len(m2)}, equal={m1==m2}")
if m1 != m2:
    for line in difflib.unified_diff(m1, m2, lineterm=''):
        print("  MATH:", line)
print(f"drawing count: v17={len(d1)}, fb={len(d2)}, equal={d1==d2}")
print(f"pict count: v17={len(p1)}, fb={len(p2)}, equal={p1==p2}")

# 3. Check formatting differences (color, highlight, strike, underline, bold, italic, shd) per block
with open(f'{OUT_DIR}/v17_blocks.json', encoding='utf-8') as f:
    v17_data = json.load(f)
with open(f'{OUT_DIR}/fb_blocks.json', encoding='utf-8') as f:
    fb_data = json.load(f)

def summarize_styled_runs(runs):
    out = []
    for r in runs:
        p = r.get('props', {})
        # focus on noticeable feedback formatting: color, highlight, strike, underline, shd, bold, italic
        sig = {k: v for k, v in p.items() if k in ('color', 'highlight', 'strike', 'dstrike', 'underline', 'shd', 'bold', 'italic')}
        if r['text']:
            out.append((r['text'], tuple(sorted(sig.items()))))
    # merge adjacent runs with same style
    merged = []
    for txt, sig in out:
        if merged and merged[-1][1] == sig:
            merged[-1] = (merged[-1][0] + txt, sig)
        else:
            merged.append((txt, sig))
    return merged

print("\n=== BLOCK-BY-BLOCK TEXT & FORMATTING DIFFERENCES ===")
b1 = v17_data['blocks']
b2 = fb_data['blocks']
assert len(b1) == len(b2), f"Length mismatch: {len(b1)} vs {len(b2)}"

# Track current heading for context
cur_heading = "(Start)"
diff_records = []

for i, (blk1, blk2) in enumerate(zip(b1, b2)):
    assert blk1['type'] == blk2['type'], f"Type mismatch at {i}"
    if blk1['type'] == 'p':
        st = blk1.get('style') or ''
        t1 = blk1['text']
        t2 = blk2['text']
        if st.startswith('Heading') or re.match(r'^(\d+\.|[가-힣]\.|[①-⑩]|\[|■|●|◆)', t1.strip()):
            if len(t1.strip()) > 0 and len(t1.strip()) < 120:
                cur_heading = f"P[{i}] {t1.strip()}"
        s1_runs = summarize_styled_runs(blk1['runs'])
        s2_runs = summarize_styled_runs(blk2['runs'])
        text_changed = (t1 != t2)
        style_changed = (s1_runs != s2_runs)
        if text_changed or style_changed:
            diff_records.append({
                'loc': f'P[{i}]',
                'heading': cur_heading,
                'text_changed': text_changed,
                'style_changed': style_changed,
                'v17_text': t1,
                'fb_text': t2,
                'v17_runs': s1_runs if style_changed else None,
                'fb_runs': s2_runs if style_changed else None,
            })
    elif blk1['type'] == 'tbl':
        assert len(blk1['rows']) == len(blk2['rows']), f"Row count mismatch in TBL {blk1['tbl_idx']}"
        for ri, (r1, r2) in enumerate(zip(blk1['rows'], blk2['rows'])):
            assert len(r1) == len(r2), f"Col count mismatch in TBL {blk1['tbl_idx']} R{ri}"
            for ci, (c1, c2) in enumerate(zip(r1, r2)):
                t1 = c1['text']
                t2 = c2['text']
                s1_runs = summarize_styled_runs(c1['runs'])
                s2_runs = summarize_styled_runs(c2['runs'])
                text_changed = (t1 != t2)
                style_changed = (s1_runs != s2_runs)
                if text_changed or style_changed:
                    diff_records.append({
                        'loc': f"TBL[{blk1['tbl_idx']}] R{ri}C{ci} (Block {i})",
                        'heading': cur_heading,
                        'text_changed': text_changed,
                        'style_changed': style_changed,
                        'v17_text': t1,
                        'fb_text': t2,
                        'v17_runs': s1_runs if style_changed else None,
                        'fb_runs': s2_runs if style_changed else None,
                    })

print(f"Total blocks/cells with ANY text or style difference: {len(diff_records)}")
text_diffs = [d for d in diff_records if d['text_changed']]
style_only = [d for d in diff_records if not d['text_changed'] and d['style_changed']]
print(f"  - Text changed: {len(text_diffs)}")
print(f"  - Style-only changed: {len(style_only)}")

with open(f'{OUT_DIR}/detailed_diffs.json', 'w', encoding='utf-8') as f:
    json.dump(diff_records, f, ensure_ascii=False, indent=2)

print("\n--- TEXT CHANGES ---")
for d in text_diffs:
    print(f"\n[{d['loc']}] under {d['heading']}")
    print(f"  v17: {d['v17_text']}")
    print(f"  fb : {d['fb_text']}")
    # char-level inline diff
    sm = difflib.SequenceMatcher(None, d['v17_text'], d['fb_text'])
    inline = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            inline.append(d['v17_text'][i1:i2])
        elif tag == 'replace':
            inline.append(f"[-{d['v17_text'][i1:i2]}-|+{d['fb_text'][j1:j2]}+]")
        elif tag == 'delete':
            inline.append(f"[-{d['v17_text'][i1:i2]}-]")
        elif tag == 'insert':
            inline.append(f"[+{d['fb_text'][j1:j2]}+]")
    print(f"  DIFF: {''.join(inline)}")

print("\n--- STYLE-ONLY CHANGES (first 40) ---")
for d in style_only[:40]:
    # filter out trivial differences if any
    print(f"\n[{d['loc']}] under {d['heading']}")
    print(f"  v17_runs: {d['v17_runs']}")
    print(f"  fb_runs : {d['fb_runs']}")
