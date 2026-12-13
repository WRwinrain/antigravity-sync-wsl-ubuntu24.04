import zipfile
import xml.etree.ElementTree as ET
import hashlib

V17 = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17.docx"
V18_1 = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v18(교수님메모유지).docx"
V18_2 = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v18(수정표시_메모포함).docx"

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"

def load_doc(path):
    with zipfile.ZipFile(path, "r") as z:
        doc = ET.fromstring(z.read("word/document.xml"))
        body = list(doc.find(W + "body"))
        media = {n: hashlib.sha256(z.read(n)).hexdigest()[:16] for n in z.namelist() if n.startswith("word/media/")}
        hf = {n: "".join(ET.fromstring(z.read(n)).itertext()) for n in z.namelist() if any(k in n for k in ("header", "footer", "footnote", "endnote"))}
        styles_hash = hashlib.sha256(z.read("word/styles.xml")).hexdigest()[:16] if "word/styles.xml" in z.namelist() else None
        num_hash = hashlib.sha256(z.read("word/numbering.xml")).hexdigest()[:16] if "word/numbering.xml" in z.namelist() else None
        return body, doc, media, hf, styles_hash, num_hash

b17, d17, m17, hf17, st17, nu17 = load_doc(V17)
b18, d18, m18, hf18, st18, nu18 = load_doc(V18_1)
b18_2, d18_2, m18_2, hf18_2, st18_2, nu18_2 = load_doc(V18_2)

print("=== 1. PACKAGE-LEVEL PRESERVATION ===")
print(f"Blocks: v17={len(b17)}, v18_1={len(b18)}, v18_2={len(b18_2)} (expected +11 inserted blocks = {len(b17)+11})")
print(f"Media v17  : {m17}")
print(f"Media v18_1: {m18} (image1 identical={m17['word/media/image1.png']==m18['word/media/image1.png']})")
print(f"Media v18_2: {m18_2} (matches v18_1={m18==m18_2})")
print(f"Headers/Footers/Notes identical: v17==v18_1 ({hf17==hf18}), v17==v18_2 ({hf17==hf18_2})")
print(f"styles.xml hash identical: v17==v18_1 ({st17==st18}), v18_1==v18_2 ({st18==st18_2})")
print(f"numbering.xml hash identical: v17==v18_1 ({nu17==nu18}), v18_1==v18_2 ({nu18==nu18_2})")

# 2. Equations exact comparison
om17 = ["".join(e.itertext()) for e in d17.iter(M + "oMath")]
om18 = ["".join(e.itertext()) for e in d18.iter(M + "oMath")]
om18_2 = ["".join(e.itertext()) for e in d18_2.iter(M + "oMath")]
print(f"\n=== 2. EQUATIONS (oMath) ===")
print(f"Count: v17={len(om17)}, v18_1={len(om18)}, v18_2={len(om18_2)}")
print(f"100% identical text: v17==v18_1 ({om17==om18}), v17==v18_2 ({om17==om18_2})")

# 3. Map all 393 original blocks from v17 to their exact counterpart in v18!
# Known insertion points in v18 (indices in b18):
# After orig B[97]: +1 (p_video_q4) -> at new idx 98
# After orig B[241]: +3 (p_q5_sub1..3) -> at new idx 243, 244, 245
# After orig B[285]: +1 (p_video_q7) -> at new idx 290
# After orig B[369]: +4 (p_62_issue, sp_before_tbl, cost_tbl, p_disclaimer) -> at new idx 375..378
# After orig B[371]: +2 (p_62_dec1..2) -> at new idx 381..382
inserted_v18_indices = {98, 243, 244, 245, 290, 375, 376, 377, 378, 381, 382}
orig_mapped_v18 = [el for idx, el in enumerate(b18) if idx not in inserted_v18_indices]
assert len(orig_mapped_v18) == len(b17), f"Mapping length mismatch: {len(orig_mapped_v18)} vs {len(b17)}"

print(f"\n=== 3. BLOCK-BY-BLOCK AUDIT OF ALL {len(b17)} ORIGINAL v17 BLOCKS ===")
unchanged_blocks = 0
changed_blocks = []
total_tbl_cells = 0
unchanged_tbl_cells = 0
changed_tbl_cells = []

def block_text(el):
    return "".join(el.itertext())

for i, (e1, e2) in enumerate(zip(b17, orig_mapped_v18)):
    assert e1.tag == e2.tag, f"Tag mismatch at orig block {i}: {e1.tag} vs {e2.tag}"
    tag = e1.tag.split("}")[-1]
    if tag == "tbl":
        trs1 = e1.findall(W + "tr")
        trs2 = e2.findall(W + "tr")
        assert len(trs1) == len(trs2), f"Row count mismatch at orig TBL block {i}"
        tbl_changed = False
        for ri, (tr1, tr2) in enumerate(zip(trs1, trs2)):
            tcs1 = tr1.findall(W + "tc")
            tcs2 = tr2.findall(W + "tc")
            assert len(tcs1) == len(tcs2), f"Col count mismatch at orig TBL block {i} R{ri}"
            for ci, (tc1, tc2) in enumerate(zip(tcs1, tcs2)):
                total_tbl_cells += 1
                t1 = block_text(tc1)
                t2 = block_text(tc2)
                if t1 == t2:
                    unchanged_tbl_cells += 1
                else:
                    tbl_changed = True
                    changed_tbl_cells.append((i, ri, ci, t1, t2))
        if tbl_changed:
            changed_blocks.append((i, tag, ""))
        else:
            unchanged_blocks += 1
    else:
        t1 = block_text(e1)
        t2 = block_text(e2)
        if t1 == t2:
            unchanged_blocks += 1
        else:
            changed_blocks.append((i, tag, t2[:90]))

print(f"Original blocks total     : {len(b17)}")
print(f"  - 100% UNCHANGED blocks : {unchanged_blocks}")
print(f"  - MODIFIED blocks       : {len(changed_blocks)}")
print(f"Original table cells total: {total_tbl_cells}")
print(f"  - 100% UNCHANGED cells  : {unchanged_tbl_cells}")
print(f"  - MODIFIED cells        : {len(changed_tbl_cells)}")

print("\n--- LIST OF ALL MODIFIED ORIGINAL PARAGRAPHS ---")
for i, tag, preview in changed_blocks:
    if tag != "tbl":
        print(f"  orig B[{i:03d}] <{tag}>: {preview}")

print("\n--- LIST OF ALL MODIFIED ORIGINAL TABLE CELLS ---")
for i, ri, ci, t1, t2 in changed_tbl_cells:
    print(f"  orig B[{i:03d}] R{ri}C{ci}: {t2[:95]}...")

print("\n--- LIST OF ALL 11 NEWLY INSERTED BLOCKS IN v18 ---")
for idx in sorted(inserted_v18_indices):
    el = b18[idx]
    tag = el.tag.split("}")[-1]
    print(f"  v18 B[{idx:03d}] <{tag}>: {block_text(el)[:100]}")

# 4. Check all 15 references [1]..[15]
print("\n=== 4. REFERENCES [1]~[15] CHECK ===")
refs17 = [block_text(b17[i]) for i in range(376, 392)]
refs18 = [block_text(orig_mapped_v18[i]) for i in range(376, 392)]
print(f"References header + [1]~[15] (16 blocks) 100% identical: {refs17 == refs18}")

# 5. Check all section headings & Q titles (every Q1..Q8 across chapters 1-5)
print("\n=== 5. ALL Q-HEADINGS & SECTION TITLES PRESERVATION ===")
q_diffs = []
for i, (e1, e2) in enumerate(zip(b17, orig_mapped_v18)):
    t1 = block_text(e1).strip()
    t2 = block_text(e2).strip()
    if t1.startswith(("Q", "0.", "1.", "2.", "3.", "4.", "5.", "6.", "■", "▸")):
        if t1 != t2:
            q_diffs.append((i, t1, t2))
print(f"Changed headings/Q-titles ({len(q_diffs)}):")
for i, t1, t2 in q_diffs:
    print(f"  orig B[{i:03d}]:\n    v17: {t1}\n    v18: {t2}")

# 6. Check V18_1 has ZERO unintended style regressions on untouched paragraphs
# Verify bold/color counts match expectations between v17_fb and v18_1 on all unchanged blocks
with zipfile.ZipFile("/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17-교수님피드백(메모).docx") as z:
    b_fb = list(ET.fromstring(z.read("word/document.xml")).find(W + "body"))

xml_identical_unchanged = 0
xml_diff_unchanged = []
for i, (efb, e18) in enumerate(zip(b_fb, orig_mapped_v18)):
    if i not in {x[0] for x in changed_blocks}:
        # compare serialized XML ignoring paraId/rsid if needed, actually untouched blocks weren't touched at all!
        if ET.tostring(efb) == ET.tostring(e18):
            xml_identical_unchanged += 1
        else:
            xml_diff_unchanged.append((i, block_text(efb)[:60]))
print(f"\n=== 6. RAW XML BYTE-LEVEL PRESERVATION OF UNTOUCHED BLOCKS (v17_fb -> v18_1) ===")
print(f"Untouched blocks count: {len(b_fb) - len(changed_blocks)}")
print(f"  - 100% RAW XML IDENTICAL: {xml_identical_unchanged}")
print(f"  - Raw XML differs       : {len(xml_diff_unchanged)} -> {xml_diff_unchanged}")
