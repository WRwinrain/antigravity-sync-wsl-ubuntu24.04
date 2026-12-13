import zipfile
import xml.etree.ElementTree as ET
import hashlib
import difflib
import json
import os
import re

NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'w14': 'http://schemas.microsoft.com/office/word/2010/wordml',
    'w15': 'http://schemas.microsoft.com/office/word/2012/wordml',
    'w16cid': 'http://schemas.microsoft.com/office/word/2016/wordml/cid',
    'w16cex': 'http://schemas.microsoft.com/office/word/2016/wordml/cex',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'pic': 'http://schemas.openxmlformats.org/drawingml/2006/picture',
    'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
    'v': 'urn:schemas-microsoft-com:vml',
    'mc': 'http://schemas.openxmlformats.org/markup-compatibility/2006',
    'wps': 'http://schemas.microsoft.com/office/word/2010/wordprocessingShape',
}

W = '{' + NS['w'] + '}'
W14 = '{' + NS['w14'] + '}'
W15 = '{' + NS['w15'] + '}'
R = '{' + NS['r'] + '}'
A = '{' + NS['a'] + '}'

V17_PATH = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17.docx'
FB_PATH = '/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17-교수님피드백(메모).docx'
OUT_DIR = '/home/winrain/.gemini/antigravity/brain/6264647e-f4f6-460c-b052-6f28be94bc91/scratch'

def list_zip(path):
    with zipfile.ZipFile(path, 'r') as z:
        info = {}
        for item in z.infolist():
            data = z.read(item.filename)
            info[item.filename] = {
                'size': item.file_size,
                'sha256': hashlib.sha256(data).hexdigest()[:12]
            }
        return info

print("=== ZIP CONTENTS COMPARISON ===")
z1 = list_zip(V17_PATH)
z2 = list_zip(FB_PATH)
all_files = sorted(set(z1.keys()) | set(z2.keys()))
for f in all_files:
    i1 = z1.get(f)
    i2 = z2.get(f)
    if i1 != i2:
        print(f"  DIFF {f}: v17={i1} | fb={i2}")

def get_run_props(r_elem):
    rPr = r_elem.find(W + 'rPr')
    if rPr is None:
        return {}
    props = {}
    color = rPr.find(W + 'color')
    if color is not None:
        props['color'] = color.attrib.get(W + 'val')
    hl = rPr.find(W + 'highlight')
    if hl is not None:
        props['highlight'] = hl.attrib.get(W + 'val')
    shd = rPr.find(W + 'shd')
    if shd is not None:
        props['shd'] = shd.attrib.get(W + 'fill')
    if rPr.find(W + 'strike') is not None:
        val = rPr.find(W + 'strike').attrib.get(W + 'val', 'true')
        if val not in ('0', 'false'):
            props['strike'] = True
    if rPr.find(W + 'dstrike') is not None:
        props['dstrike'] = True
    b = rPr.find(W + 'b')
    if b is not None:
        val = b.attrib.get(W + 'val', 'true')
        if val not in ('0', 'false'):
            props['bold'] = True
    i = rPr.find(W + 'i')
    if i is not None:
        val = i.attrib.get(W + 'val', 'true')
        if val not in ('0', 'false'):
            props['italic'] = True
    u = rPr.find(W + 'u')
    if u is not None:
        val = u.attrib.get(W + 'val', 'single')
        if val != 'none':
            props['underline'] = val
    return props

def extract_text_from_p(p_elem, track_comments=False):
    parts = []
    runs_info = []
    # Walk children recursively carefully to capture ins, del, hyperlink, fldSimple, commentRangeStart/End, txbxContent
    def walk(node, in_del=False, in_ins=False, ins_meta=None, del_meta=None):
        tag = node.tag
        if tag == W + 'del':
            meta = (node.attrib.get(W + 'author'), node.attrib.get(W + 'date'))
            for child in node:
                walk(child, in_del=True, in_ins=in_ins, ins_meta=ins_meta, del_meta=meta)
            return
        if tag == W + 'ins':
            meta = (node.attrib.get(W + 'author'), node.attrib.get(W + 'date'))
            for child in node:
                walk(child, in_del=in_del, in_ins=True, ins_meta=meta, del_meta=del_meta)
            return
        if tag == W + 'commentRangeStart':
            cid = node.attrib.get(W + 'id')
            if track_comments:
                parts.append(f'[[COMMENT_START:{cid}]]')
            return
        if tag == W + 'commentRangeEnd':
            cid = node.attrib.get(W + 'id')
            if track_comments:
                parts.append(f'[[COMMENT_END:{cid}]]')
            return
        if tag == W + 'commentReference':
            cid = node.attrib.get(W + 'id')
            if track_comments:
                parts.append(f'[[COMMENT_REF:{cid}]]')
            return
        if tag == W + 'r':
            props = get_run_props(node)
            r_text = []
            for child in node:
                ctag = child.tag
                if ctag == W + 't':
                    r_text.append(child.text or '')
                elif ctag == W + 'delText':
                    r_text.append(child.text or '')
                elif ctag == W + 'tab':
                    r_text.append('\t')
                elif ctag == W + 'br':
                    r_text.append('\n')
                elif ctag == W + 'cr':
                    r_text.append('\n')
                elif ctag == W + 'commentReference':
                    if track_comments:
                        r_text.append(f"[[COMMENT_REF:{child.attrib.get(W+'id')}]]")
                elif ctag == W + 'drawing':
                    # check for blip r:embed or txbxContent
                    blips = child.findall('.//' + A + 'blip')
                    blip_ids = [b.attrib.get(R + 'embed') for b in blips]
                    if blip_ids:
                        r_text.append(f'[IMAGE:{",".join(filter(None, blip_ids))}]')
                    # check text boxes inside drawing
                    txbxs = child.findall('.//' + W + 'txbxContent')
                    for tb in txbxs:
                        tb_texts = [''.join(t.text or '' for t in p.findall('.//' + W + 't')) for p in tb.findall(W + 'p')]
                        r_text.append('[TEXTBOX:' + ' / '.join(tb_texts) + ']')
                elif ctag == W + 'pict':
                    txbxs = child.findall('.//' + W + 'txbxContent')
                    for tb in txbxs:
                        tb_texts = [''.join(t.text or '' for t in p.findall('.//' + W + 't')) for p in tb.findall(W + 'p')]
                        r_text.append('[VML_TEXTBOX:' + ' / '.join(tb_texts) + ']')
            txt = ''.join(r_text)
            if in_del:
                parts.append(f'{{-DEL({del_meta}): {txt}-}}')
            elif in_ins:
                parts.append(f'{{+INS({ins_meta}): {txt}+}}')
            else:
                parts.append(txt)
            if txt.strip() or props:
                runs_info.append({
                    'text': txt,
                    'props': props,
                    'in_del': in_del,
                    'in_ins': in_ins,
                })
            return
        # Handle AlternateContent carefully so we don't duplicate Choice + Fallback
        if tag == '{' + NS['mc'] + '}AlternateContent':
            choice = node.find('{' + NS['mc'] + '}Choice')
            if choice is not None:
                for child in choice:
                    walk(child, in_del, in_ins, ins_meta, del_meta)
            else:
                fb = node.find('{' + NS['mc'] + '}Fallback')
                if fb is not None:
                    for child in fb:
                        walk(child, in_del, in_ins, ins_meta, del_meta)
            return
        for child in node:
            walk(child, in_del, in_ins, ins_meta, del_meta)
    walk(p_elem)
    return ''.join(parts), runs_info

def extract_document_blocks(docx_path, track_comments=False):
    blocks = []
    with zipfile.ZipFile(docx_path, 'r') as z:
        xml_data = z.read('word/document.xml')
        # Also load rels to map image ids to filenames
        rels = {}
        if 'word/_rels/document.xml.rels' in z.namelist():
            rroot = ET.fromstring(z.read('word/_rels/document.xml.rels'))
            for rel in rroot:
                rels[rel.attrib.get('Id')] = rel.attrib.get('Target')
        root = ET.fromstring(xml_data)
        body = root.find(W + 'body')
        idx = 0
        tbl_idx = 0
        for child in body:
            if child.tag == W + 'p':
                txt, runs = extract_text_from_p(child, track_comments=track_comments)
                pStyle = None
                pPr = child.find(W + 'pPr')
                if pPr is not None:
                    ps = pPr.find(W + 'pStyle')
                    if ps is not None:
                        pStyle = ps.attrib.get(W + 'val')
                blocks.append({
                    'type': 'p',
                    'idx': idx,
                    'style': pStyle,
                    'text': txt,
                    'runs': runs,
                })
                idx += 1
            elif child.tag == W + 'tbl':
                tbl_idx += 1
                rows = []
                for r_i, tr in enumerate(child.findall(W + 'tr')):
                    cells = []
                    for c_i, tc in enumerate(tr.findall(W + 'tc')):
                        cell_ps = []
                        cell_runs = []
                        for p in tc.findall(W + 'p'):
                            ptxt, pruns = extract_text_from_p(p, track_comments=track_comments)
                            cell_ps.append(ptxt)
                            cell_runs.extend(pruns)
                        # also check nested tables
                        for ntbl in tc.findall(W + 'tbl'):
                            ntxt = ''.join(ntbl.itertext())
                            cell_ps.append('[NESTED_TBL:' + ntxt + ']')
                        cells.append({
                            'text': '\n'.join(cell_ps),
                            'runs': cell_runs,
                        })
                    rows.append(cells)
                blocks.append({
                    'type': 'tbl',
                    'idx': idx,
                    'tbl_idx': tbl_idx,
                    'rows': rows,
                })
                idx += 1
            else:
                blocks.append({
                    'type': child.tag.split('}')[-1],
                    'idx': idx,
                    'text': ''.join(child.itertext()),
                })
                idx += 1
    return blocks, rels

def extract_comments(docx_path):
    comments = {}
    with zipfile.ZipFile(docx_path, 'r') as z:
        if 'word/comments.xml' not in z.namelist():
            return {}
        root = ET.fromstring(z.read('word/comments.xml'))
        for c in root.findall(W + 'comment'):
            cid = c.attrib.get(W + 'id')
            author = c.attrib.get(W + 'author')
            date = c.attrib.get(W + 'date')
            initials = c.attrib.get(W + 'initials')
            paras = []
            para_ids = []
            for p in c.findall(W + 'p'):
                pid = p.attrib.get(W14 + 'paraId')
                if pid:
                    para_ids.append(pid)
                txt, _ = extract_text_from_p(p, track_comments=False)
                paras.append(txt)
            comments[cid] = {
                'id': cid,
                'author': author,
                'initials': initials,
                'date': date,
                'text': '\n'.join(paras),
                'para_ids': para_ids,
                'parent_para_id': None,
                'done': None,
            }
        # commentsExtended.xml for threading and done status
        if 'word/commentsExtended.xml' in z.namelist():
            eroot = ET.fromstring(z.read('word/commentsExtended.xml'))
            para_to_cid = {}
            for cid, cinfo in comments.items():
                for pid in cinfo['para_ids']:
                    para_to_cid[pid] = cid
            for ce in eroot.findall(W15 + 'commentEx'):
                pid = ce.attrib.get(W15 + 'paraId')
                parent_pid = ce.attrib.get(W15 + 'paraIdParent')
                done = ce.attrib.get(W15 + 'done')
                cid = para_to_cid.get(pid)
                if cid:
                    comments[cid]['done'] = done
                    if parent_pid:
                        comments[cid]['parent_para_id'] = parent_pid
                        comments[cid]['parent_cid'] = para_to_cid.get(parent_pid)
    return comments

def check_tracked_changes(docx_path):
    with zipfile.ZipFile(docx_path, 'r') as z:
        xml_data = z.read('word/document.xml')
        root = ET.fromstring(xml_data)
        tags = ['ins', 'del', 'rPrChange', 'pPrChange', 'tblPrChange', 'trPrChange', 'tcPrChange', 'sectPrChange', 'moveFrom', 'moveTo']
        found = {}
        for t in tags:
            elems = root.findall('.//' + W + t)
            if elems:
                found[t] = len(elems)
        return found

print("\n=== TRACKED CHANGES CHECK ===")
print("v17:", check_tracked_changes(V17_PATH))
print("fb :", check_tracked_changes(FB_PATH))

print("\n=== COMMENTS CHECK ===")
c1 = extract_comments(V17_PATH)
c2 = extract_comments(FB_PATH)
print(f"v17 comments count: {len(c1)}")
print(f"fb  comments count: {len(c2)}")

# Save full structured outputs
b1, rels1 = extract_document_blocks(V17_PATH, track_comments=False)
b2, rels2 = extract_document_blocks(FB_PATH, track_comments=False)
b2_with_c, _ = extract_document_blocks(FB_PATH, track_comments=True)

with open(os.path.join(OUT_DIR, 'v17_blocks.json'), 'w', encoding='utf-8') as f:
    json.dump({'blocks': b1, 'rels': rels1, 'comments': c1}, f, ensure_ascii=False, indent=2)
with open(os.path.join(OUT_DIR, 'fb_blocks.json'), 'w', encoding='utf-8') as f:
    json.dump({'blocks': b2, 'blocks_with_comments': b2_with_c, 'rels': rels2, 'comments': c2}, f, ensure_ascii=False, indent=2)

# Flatten to comparable lines (preserving block location)
def flatten_blocks(blocks, rels):
    lines = []
    for b in blocks:
        if b['type'] == 'p':
            txt = b['text']
            # Replace IMAGE rId with target filename for stable comparison
            def repl(m):
                ids = m.group(1).split(',')
                targets = [rels.get(i, i) for i in ids]
                return '[IMAGE:' + ','.join(targets) + ']'
            txt_norm = re.sub(r'\[IMAGE:([^\]]+)\]', repl, txt)
            lines.append(f"P[{b['idx']:04d}]({b.get('style') or ''}): {txt_norm}")
        elif b['type'] == 'tbl':
            for ri, row in enumerate(b['rows']):
                row_txt = ' | '.join(c['text'].replace('\n', '<br>') for c in row)
                def repl(m):
                    ids = m.group(1).split(',')
                    targets = [rels.get(i, i) for i in ids]
                    return '[IMAGE:' + ','.join(targets) + ']'
                row_txt = re.sub(r'\[IMAGE:([^\]]+)\]', repl, row_txt)
                lines.append(f"TBL[{b['tbl_idx']:02d}]R{ri:02d}: {row_txt}")
    return lines

l1 = flatten_blocks(b1, rels1)
l2 = flatten_blocks(b2, rels2)

# Also strip idx prefixes for pure content diff!
def strip_loc(lines):
    out = []
    for l in lines:
        if l.startswith('P['):
            # keep style? or just text
            m = re.match(r'^P\[\d+\]\([^)]*\): (.*)$', l, re.S)
            out.append(('P', m.group(1) if m else l))
        elif l.startswith('TBL['):
            m = re.match(r'^TBL\[\d+\]R\d+: (.*)$', l, re.S)
            out.append(('TBL', m.group(1) if m else l))
        else:
            out.append(('OTHER', l))
    return out

s1 = [f"{k}: {v}" for k, v in strip_loc(l1)]
s2 = [f"{k}: {v}" for k, v in strip_loc(l2)]

with open(os.path.join(OUT_DIR, 'v17_flat.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(l1))
with open(os.path.join(OUT_DIR, 'fb_flat.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(l2))

diff = list(difflib.unified_diff(s1, s2, fromfile='v17', tofile='v17_feedback', n=2, lineterm=''))
with open(os.path.join(OUT_DIR, 'text_diff.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(diff))

print(f"\nTotal blocks: v17={len(b1)}, fb={len(b2)}")
print(f"Total flat lines: v17={len(l1)}, fb={len(l2)}")
print(f"Unified diff lines: {len(diff)}")

# Also check headers, footers, footnotes, endnotes
print("\n=== HEADERS / FOOTERS / FOOTNOTES CHECK ===")
for name in all_files:
    if any(k in name for k in ['header', 'footer', 'footnote', 'endnote']):
        t1 = ''
        t2 = ''
        with zipfile.ZipFile(V17_PATH) as z:
            if name in z.namelist():
                t1 = ''.join(ET.fromstring(z.read(name)).itertext())
        with zipfile.ZipFile(FB_PATH) as z:
            if name in z.namelist():
                t2 = ''.join(ET.fromstring(z.read(name)).itertext())
        if t1 != t2:
            print(f"DIFF in {name}:\n  v17: {t1!r}\n  fb : {t2!r}")
        else:
            print(f"SAME {name}: {t1!r}")
