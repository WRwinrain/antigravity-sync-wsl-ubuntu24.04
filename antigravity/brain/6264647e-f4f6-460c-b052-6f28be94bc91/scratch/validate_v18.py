import zipfile
import xml.etree.ElementTree as ET
import difflib
import re

BASE = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v17-교수님피드백(메모).docx"
V1 = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v18(교수님메모유지).docx"
V2 = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v18(수정표시_메모포함).docx"

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"
W15 = "{http://schemas.microsoft.com/office/word/2012/wordml}"
W16CID = "{http://schemas.microsoft.com/office/word/2016/wordml/cid}"
W16CEX = "{http://schemas.microsoft.com/office/word/2018/wordml/cex}"

def validate_docx(path, label):
    print(f"\n================ VALIDATING {label} ================")
    with zipfile.ZipFile(path, "r") as z:
        # 1. Verify every XML file parses cleanly & has no ns0:/ns1: & declares all mc:Ignorable prefixes
        for fn in z.namelist():
            if fn.endswith(".xml") or fn.endswith(".rels"):
                data = z.read(fn)
                text = data.decode("utf-8")
                ET.fromstring(data)
                assert not re.search(r"\bns\d+:", text), f"{fn} has nsN prefix!"
                m_ign = re.search(r'mc:Ignorable="([^"]+)"', text)
                if m_ign:
                    m_root = re.search(r"<[A-Za-z0-9_:-]+([^>]*)>", text)
                    declared = set(re.findall(r'xmlns:([A-Za-z0-9_-]+)=', m_root.group(1)))
                    for pref in m_ign.group(1).split():
                        assert pref in declared, f"{fn}: Ignorable prefix '{pref}' not declared!"
        print("  [PASS] All XML/.rels files parse cleanly, zero ns0/ns1, all mc:Ignorable declared.")

        # 2. Check comment integrity across document.xml & comments*.xml
        doc = ET.fromstring(z.read("word/document.xml"))
        starts = [e.attrib[W + "id"] for e in doc.iter(W + "commentRangeStart")]
        ends = [e.attrib[W + "id"] for e in doc.iter(W + "commentRangeEnd")]
        refs = [e.attrib[W + "id"] for e in doc.iter(W + "commentReference")]

        c_root = ET.fromstring(z.read("word/comments.xml"))
        c_ids = [c.attrib[W + "id"] for c in c_root.findall(W + "comment")]
        c_para_ids = {}
        c_authors = {}
        c_texts = {}
        for c in c_root.findall(W + "comment"):
            cid = c.attrib[W + "id"]
            c_authors[cid] = c.attrib[W + "author"]
            c_texts[cid] = "".join(c.itertext())
            p = c.find(W + "p")
            c_para_ids[cid] = p.attrib[W14 + "paraId"]

        assert len(starts) == len(set(starts)), f"Duplicate starts: {starts}"
        assert len(ends) == len(set(ends)), f"Duplicate ends: {ends}"
        assert len(refs) == len(set(refs)), f"Duplicate refs: {refs}"
        assert set(starts) == set(ends) == set(refs) == set(c_ids), (
            f"Comment ID mismatch! starts={set(starts)-set(c_ids)}, c_ids={set(c_ids)-set(starts)}, "
            f"ends={set(ends)-set(c_ids)}, refs={set(refs)-set(c_ids)}"
        )

        # Check commentsExtended, commentsIds, commentsExtensible match 1:1
        ce_root = ET.fromstring(z.read("word/commentsExtended.xml"))
        ci_root = ET.fromstring(z.read("word/commentsIds.xml"))
        cx_root = ET.fromstring(z.read("word/commentsExtensible.xml"))

        ce_pids = {e.attrib[W15 + "paraId"]: e.attrib.get(W15 + "paraIdParent") for e in ce_root.findall(W15 + "commentEx")}
        ci_map = {e.attrib[W16CID + "paraId"]: e.attrib[W16CID + "durableId"] for e in ci_root.findall(W16CID + "commentId")}
        cx_dids = {e.attrib[W16CEX + "durableId"] for e in cx_root.findall(W16CEX + "commentExtensible")}

        assert set(c_para_ids.values()) == set(ce_pids.keys()) == set(ci_map.keys()), "paraId mismatch across comments*.xml!"
        assert set(ci_map.values()) == cx_dids, "durableId mismatch between commentsIds and commentsExtensible!"
        for pid, parent in ce_pids.items():
            if parent:
                assert parent in ce_pids, f"Dangling parent paraId: {parent}"

        print(f"  [PASS] Comments 1:1 verified: {len(c_ids)} comments (starts=ends=refs=comments=extended=ids=extensible).")

        # Check duplicate w14:paraId inside document.xml
        doc_pids = [e.attrib[W14 + "paraId"] for e in doc.iter() if (W14 + "paraId") in e.attrib]
        assert len(doc_pids) == len(set(doc_pids)), f"Duplicate paraId in document.xml! {len(doc_pids)} vs {len(set(doc_pids))}"
        print(f"  [PASS] All {len(doc_pids)} w14:paraId attributes in document.xml are unique.")

        # Check oMath count & drawings count
        omaths = list(doc.iter("{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath"))
        drawings = list(doc.iter(W + "drawing"))
        print(f"  [PASS] oMath={len(omaths)} (expected 29), drawings={len(drawings)} (expected 2).")
        assert len(omaths) == 29 and len(drawings) == 2

        # Check EDIT_BLUE count
        blue_runs = [r for r in doc.iter(W + "r") if r.find(W + "rPr") is not None and r.find(W + "rPr").find(W + "color") is not None and r.find(W + "rPr").find(W + "color").attrib.get(W + "val") == "0066CC"]
        print(f"  [INFO] Blue (#0066CC) highlighted runs: {len(blue_runs)}")

        # Print all comments with reply structure
        pid_to_cid = {v: k for k, v in c_para_ids.items()}
        for cid in sorted(c_ids, key=lambda x: int(x)):
            parent_pid = ce_pids[c_para_ids[cid]]
            parent_cid = pid_to_cid.get(parent_pid) if parent_pid else None
            rel_str = f" (REPLY -> #{parent_cid})" if parent_cid is not None else ""
            print(f"    C[{cid:2s}] {c_authors[cid]:8s}{rel_str}: {c_texts[cid]}")

        # Return plain text of body for cross-version equality check
        body_text = "".join(doc.find(W + "body").itertext())
        return body_text

t_base = "".join(ET.fromstring(zipfile.ZipFile(BASE).read("word/document.xml")).find(W + "body").itertext())
t_v1 = validate_docx(V1, "v18(교수님메모유지)")
t_v2 = validate_docx(V2, "v18(수정표시_메모포함)")

assert t_v1 == t_v2, "ERROR: Body text differs between V1 and V2!"
print("\n[PASS] V1 and V2 have 100% IDENTICAL body text!")

# Check unwanted leftovers
for bad in ["((0.3", "0.3~0.7m", "방안 도출", "대안 도출", "방안을 협의함", "추가 협의함", "추진 여부를 결정함", "과제 협의 전"]:
    if bad in t_v1:
        print(f"  [WARN] Found leftover '{bad}' in v18!")
    else:
        print(f"  [PASS] Zero leftover '{bad}' in v18.")

# Check exact paragraph-level diff between BASE and V1
def extract_lines(path):
    doc = ET.fromstring(zipfile.ZipFile(path).read("word/document.xml"))
    out = []
    for ch in doc.find(W + "body"):
        if ch.tag == W + "p":
            out.append("P: " + "".join(ch.itertext()))
        elif ch.tag == W + "tbl":
            for tr in ch.findall(W + "tr"):
                cells = ["".join(tc.itertext()).replace("\n", " ") for tc in tr.findall(W + "tc")]
                out.append("TBL: " + " | ".join(cells))
    return out

l_base = extract_lines(BASE)
l_v1 = extract_lines(V1)
diff = list(difflib.unified_diff(l_base, l_v1, fromfile="v17_fb", tofile="v18", n=0, lineterm=""))
print(f"\n=== FULL TEXT DIFF (v17_fb -> v18, {len(diff)} lines) ===")
for line in diff:
    print(line)
