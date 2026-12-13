import zipfile
import xml.etree.ElementTree as ET
import json
import re

V17_PATH = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17.docx'
FB_PATH = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17-교수님피드백(메모).docx'
OUT_DIR = '/home/winrain/.gemini/antigravity/brain/6264647e-f4f6-460c-b052-6f28be94bc91/scratch'

with open(f'{OUT_DIR}/v17_blocks.json', encoding='utf-8') as f:
    v17 = json.load(f)
with open(f'{OUT_DIR}/fb_blocks.json', encoding='utf-8') as f:
    fb = json.load(f)
with open(f'{OUT_DIR}/detailed_diffs.json', encoding='utf-8') as f:
    diffs = json.load(f)

print("=== IMAGE RELS CHECK ===")
print("v17 rId8 ->", v17['rels'].get('rId8'), "| rId9 ->", v17['rels'].get('rId9'))
print("fb  rId12->", fb['rels'].get('rId12'), "| rId13->", fb['rels'].get('rId13'))

print("\n=== ALL DIRECT TEXT DIFFS (COMPLETE, UNTRUNCATED) ===")
import difflib
for idx, d in enumerate(diffs, 1):
    if d['v17_text'].startswith('[IMAGE:') and d['fb_text'].startswith('[IMAGE:'):
        print(f"\n#{idx} [{d['loc']}] IMAGE REF ID SHIFT ONLY: {d['v17_text']} -> {d['fb_text']}")
        continue
    print(f"\n#{idx} [{d['loc']}] Heading: {d['heading']}")
    sm = difflib.SequenceMatcher(None, d['v17_text'], d['fb_text'])
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != 'equal':
            ctx_l = d['v17_text'][max(0, i1-40):i1]
            ctx_r = d['v17_text'][i2:min(len(d['v17_text']), i2+40)]
            print(f"  OP={tag}: ...{ctx_l}【v17: {d['v17_text'][i1:i2]}】->【fb: {d['fb_text'][j1:j2]}】{ctx_r}...")

print("\n=== ALL PROFESSOR COMMENTS ===")
comments = fb['comments']
# Find where each comment appears in blocks_with_comments
blocks_c = fb['blocks_with_comments']

# Track headings
cur_heading = "(Document Start)"
# Map cid -> list of occurrences (block loc, heading, full text with markers, anchored text)
anchors = {cid: [] for cid in comments}

def scan_text(loc, heading, txt, extra_ctx=None):
    # find any [[COMMENT_START:X]] ... [[COMMENT_END:X]] or [[COMMENT_REF:X]]
    for cid in comments:
        s_tok = f'[[COMMENT_START:{cid}]]'
        e_tok = f'[[COMMENT_END:{cid}]]'
        r_tok = f'[[COMMENT_REF:{cid}]]'
        if s_tok in txt or e_tok in txt or r_tok in txt:
            anchors[cid].append({
                'loc': loc,
                'heading': heading,
                'text': txt,
                'has_start': s_tok in txt,
                'has_end': e_tok in txt,
                'has_ref': r_tok in txt,
                'extra_ctx': extra_ctx,
            })

for i, b in enumerate(blocks_c):
    if b['type'] == 'p':
        clean = re.sub(r'\[\[COMMENT_(?:START|END|REF):\d+\]\]', '', b['text']).strip()
        if (b.get('style') or '').startswith('Heading') or (clean and len(clean) < 120 and re.match(r'^(\d+\.|■|▸|●|Q\d+\.)', clean)):
            cur_heading = f"P[{i}] {clean}"
        scan_text(f"P[{i}]", cur_heading, b['text'])
    elif b['type'] == 'tbl':
        # check if table itself is a Q header (1x1 table)
        if len(b['rows']) == 1 and len(b['rows'][0]) == 1:
            t0 = re.sub(r'\[\[COMMENT_(?:START|END|REF):\d+\]\]', '', b['rows'][0][0]['text']).strip()
            if t0.startswith('Q') or len(t0) < 100:
                cur_heading = f"TBL[{b['tbl_idx']}] {t0}"
        header_row = [re.sub(r'\[\[COMMENT_(?:START|END|REF):\d+\]\]', '', c['text']).strip().replace('\n', ' ') for c in b['rows'][0]]
        for ri, row in enumerate(b['rows']):
            row_summary = [re.sub(r'\[\[COMMENT_(?:START|END|REF):\d+\]\]', '', c['text']).strip().replace('\n', ' ')[:50] for c in row]
            for ci, cell in enumerate(row):
                scan_text(
                    f"TBL[{b['tbl_idx']}] R{ri}C{ci} (Block {i})",
                    cur_heading,
                    cell['text'],
                    extra_ctx={'header_row': header_row, 'row_preview': row_summary}
                )

# Also extract exact span across entire document stream in case a comment spans multiple paragraphs/cells!
full_stream = []
for i, b in enumerate(blocks_c):
    if b['type'] == 'p':
        full_stream.append(b['text'])
    elif b['type'] == 'tbl':
        for row in b['rows']:
            for cell in row:
                full_stream.append(cell['text'])
joined = '\n'.join(full_stream)

for cid in sorted(comments.keys(), key=lambda x: int(x)):
    c = comments[cid]
    print(f"\n============================================================")
    print(f"COMMENT ID={cid} | Author={c['author']} ({c['initials']}) | Date={c['date']} | Done={c['done']} | Parent={c.get('parent_cid')}")
    print(f"MEMO CONTENT:\n{c['text']}")
    # Exact span in stream
    s_tok = f'[[COMMENT_START:{cid}]]'
    e_tok = f'[[COMMENT_END:{cid}]]'
    if s_tok in joined and e_tok in joined:
        si = joined.index(s_tok) + len(s_tok)
        ei = joined.index(e_tok)
        span = re.sub(r'\[\[COMMENT_(?:START|END|REF):\d+\]\]', '', joined[si:ei])
        print(f"EXACT ANCHORED SPAN:\n>>> {span} <<<")
    else:
        print("EXACT ANCHORED SPAN: (point comment or span markers missing)")
    print("LOCATIONS:")
    for a in anchors[cid]:
        print(f"  - Loc: {a['loc']} | Heading: {a['heading']}")
        if a['extra_ctx']:
            print(f"    Table header: {a['extra_ctx']['header_row']}")
        print(f"    Full block text:\n    {a['text']}")

# Check metadata in core.xml and people.xml
print("\n=== METADATA (core.xml / people.xml) ===")
with zipfile.ZipFile(FB_PATH) as z:
    print("core.xml:", z.read('docProps/core.xml').decode('utf-8'))
    if 'word/people.xml' in z.namelist():
        print("people.xml:", z.read('word/people.xml').decode('utf-8'))
