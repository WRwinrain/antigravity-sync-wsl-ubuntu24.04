"""Exhaustive structural, numeric, equation, citation, and line-by-line diff: v13 (scratch) vs v14.docx."""

import os
import re
import zipfile
import difflib
import xml.etree.ElementTree as ET
from collections import Counter

BASE = "/home/winrain/projects/MonoDistVision"
SCRATCH = "/home/winrain/.gemini/antigravity/brain/9e6a14aa-dadb-4df7-bf4f-8f34a296ab72/scratch"
V13_TXT = os.path.join(SCRATCH, "v13_extracted.txt")
V14_DOCX = os.path.join(BASE, "순천향대학교 연구 개발에 대한 문의사항 답변서_v14.docx")

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"


def inspect_docx(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        media = sorted(n for n in names if n.startswith("word/media/"))
        raw = z.read("word/document.xml").decode("utf-8")
        doc = ET.fromstring(raw)
        body = doc.find(f"{W}body")
        omaths = ["".join(o.itertext()) for o in doc.iter(f"{M}oMath")]
        tbls = doc.findall(f".//{W}tbl")
        tbl_headers = len(doc.findall(f".//{W}tblHeader"))
        cant_splits = len(doc.findall(f".//{W}cantSplit"))
        fills = sorted(set(re.findall(r'w:fill="([0-9A-Fa-f]{6})"', raw)))
        fonts = sorted(set(re.findall(r'w:eastAsia="([^"]+)"', raw)))
        lines = []
        t_idx = 0
        for ch in body:
            tag = ch.tag.replace(W, "")
            if tag == "p":
                t = "".join(ch.itertext()).strip()
                if t:
                    lines.append(t)
            elif tag == "tbl":
                t_idx += 1
                lines.append(f"--- TABLE {t_idx} ---")
                for tr in ch.findall(f"{W}tr"):
                    cells = []
                    for tc in tr.findall(f"{W}tc"):
                        ps = ["".join(p.itertext()).strip() for p in tc.findall(f"{W}p")]
                        cells.append(" / ".join(x for x in ps if x))
                    lines.append(" | ".join(cells))
        return {
            "size": os.path.getsize(path),
            "media": media,
            "omaths": omaths,
            "num_tables": len(tbls),
            "tbl_headers": tbl_headers,
            "cant_splits": cant_splits,
            "fills": fills,
            "fonts": fonts,
            "lines": lines,
            "full_text": "\n".join(lines),
        }


def main():
    with open(V13_TXT, encoding="utf-8") as f:
        v13_full = f.read()
    v13_lines = v13_full.splitlines()

    d14 = inspect_docx(V14_DOCX)
    with open(os.path.join(SCRATCH, "v14_extracted.txt"), "w", encoding="utf-8") as f:
        f.write(d14["full_text"])

    print("=== 1. STRUCTURAL & FORMATTING SUMMARY (v13 baseline vs v14) ===")
    print(f"  file size   : v13=666,706 B  |  v14={d14['size']:,} B")
    print(f"  media       : v13=['word/media/chart_1.png', 'word/media/chart_2.png']  |  v14={d14['media']}")
    print(f"  tables      : v13=67  |  v14={d14['num_tables']}")
    print(f"  tblHeaders  : v14={d14['tbl_headers']}")
    print(f"  cantSplits  : v14={d14['cant_splits']}")
    print(f"  fills       : v14={d14['fills']}")
    print(f"  fonts       : v14={d14['fonts']}")
    print(f"  omath count : v13=29  |  v14={len(d14['omaths'])}")
    print(f"  v14 omaths  : {d14['omaths']}")
    print(f"  text lines  : v13={len(v13_lines)}  |  v14={len(d14['lines'])}")
    print(f"  total chars : v13={len(v13_full)}  |  v14={len(d14['full_text'])}")

    diff = list(difflib.unified_diff(v13_lines, d14["lines"], fromfile="v13", tofile="v14", n=0, lineterm=""))
    with open(os.path.join(SCRATCH, "diff_v13_to_v14.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(diff))
    print(f"\nUnified diff lines (n=0): {len(diff)}")

    # 2. Numeric tokens diff
    num_re = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?%p?|\d+(?:\.\d+)?\s*(?:FPS|ms|cm|mm|m|개월|주일|장|건|종|개|°)")
    c13 = Counter(num_re.findall(v13_full))
    c14 = Counter(num_re.findall(d14["full_text"]))
    print("\n=== 2. NUMERIC TOKEN DIFFS ===")
    for tok in sorted(set(c13) | set(c14)):
        if c13[tok] != c14[tok]:
            print(f"  {tok:18s}: v13={c13[tok]} -> v14={c14[tok]}")

    # 3. Forbidden / rule check
    print("\n=== 3. FORBIDDEN / RULE CHECK ON v14 ===")
    alerts = 0
    for term in [
        "비전공자", "발산", "스케일 붕괴", "계약", "실시간 처리 별도",
        "실시간 스트리밍", "실시간 동시 취득", "시간 동기화", "원자료 확인 필요",
        "개별 최저", "개별 1.92%", ";", "[1] Table V", "(2020)"
    ]:
        cnt = d14["full_text"].count(term)
        if cnt:
            alerts += 1
            print(f"  ALERT {term!r}: {cnt}회 in v14")
    if alerts == 0:
        print("  ALL CLEAR (0 alerts)")

    # 4. Questions diff
    q13 = [l for l in v13_lines if re.match(r"^(Q\d+\.|\[질의 원문\])", l)]
    q14 = [l for l in d14["lines"] if re.match(r"^(Q\d+\.|\[질의 원문\])", l)]
    print(f"\n=== 4. QUESTIONS CHECK: v13={len(q13)}, v14={len(q14)} ===")
    q_diffs = 0
    for i, (a, b) in enumerate(zip(q13, q14), 1):
        if a != b:
            q_diffs += 1
            print(f"  Q#{i} CHANGED:\n    v13: {a}\n    v14: {b}")
    if q_diffs == 0 and len(q13) == len(q14):
        print("  ALL 46 QUESTIONS IDENTICAL!")

    # 5. Citations & References diff
    def get_cites(txt):
        pos = txt.find("참고문헌")
        return re.findall(r"\[\d+(?:[,~–\-]\s*\d+)*\]", txt[:pos] if pos != -1 else txt)

    ci13 = get_cites(v13_full)
    ci14 = get_cites(d14["full_text"])
    print(f"\n=== 5. CITATIONS CHECK: v13={len(ci13)}, v14={len(ci14)} ===")
    if ci13 != ci14:
        print("  v13:", ci13)
        print("  v14:", ci14)
    else:
        print("  ALL IN-TEXT CITATIONS 100% IDENTICAL!")

    r13 = v13_full[v13_full.find("참고문헌"):]
    r14 = d14["full_text"][d14["full_text"].find("참고문헌"):]
    print("  References section identical:", r13 == r14)
    if r13 != r14:
        for dl in difflib.unified_diff(r13.splitlines(), r14.splitlines(), lineterm=""):
            print("   ", dl[:140])


if __name__ == "__main__":
    main()
