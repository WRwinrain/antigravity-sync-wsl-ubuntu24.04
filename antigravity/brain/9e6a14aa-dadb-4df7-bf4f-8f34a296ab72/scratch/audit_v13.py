"""Comprehensive automated QA audit for v13.docx."""

import re
import zipfile
import xml.etree.ElementTree as ET

V12 = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v12-1.docx"
V13 = "/home/winrain/projects/MonoDistVision/순천향대학교 연구 개발에 대한 문의사항 답변서_v13.docx"
OUT_TXT = "/home/winrain/.gemini/antigravity/brain/9e6a14aa-dadb-4df7-bf4f-8f34a296ab72/scratch/v13_extracted.txt"

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def extract_text(path):
    lines = []
    with zipfile.ZipFile(path) as z:
        doc = ET.fromstring(z.read("word/document.xml"))
        body = doc.find(f"{W}body")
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
    return lines


def check_zip_integrity(path):
    print("=== 1. ZIP & OOXML INTEGRITY ===")
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        for n in names:
            if n.endswith(".xml") or n.endswith(".rels"):
                ET.fromstring(z.read(n))
        ct = z.read("[Content_Types].xml").decode("utf-8")
        print("PNG in Content_Types:", 'Extension="png"' in ct)
        rels = ET.fromstring(z.read("word/_rels/document.xml.rels"))
        rel_map = {el.attrib["Id"]: el.attrib["Target"] for el in rels}
        doc_xml = z.read("word/document.xml").decode("utf-8")
        used_rids = set(re.findall(r'r:(?:embed|id)="([^"]+)"', doc_xml))
        missing_rids = [rid for rid in used_rids if rid not in rel_map]
        missing_targets = []
        for rid in used_rids:
            if rid in rel_map:
                tgt = rel_map[rid]
                full = tgt.replace("../", "") if tgt.startswith("../") else f"word/{tgt}"
                if full not in names:
                    missing_targets.append((rid, full))
        print("All XML well-formed: YES")
        print("Used rIds:", sorted(used_rids))
        print("Missing rIds:", missing_rids)
        print("Missing targets:", missing_targets)


def extract_questions(lines):
    qs = []
    for l in lines:
        m = re.match(r"^(Q\d+\.|\[질의 원문\])\s*(.+)$", l)
        if m:
            qs.append(l)
    return qs


def main():
    check_zip_integrity(V13)

    v12_lines = extract_text(V12)
    v13_lines = extract_text(V13)
    full_v13 = "\n".join(v13_lines)
    with open(OUT_TXT, "w", encoding="utf-8") as f:
        f.write(full_v13)
    print(f"\nExtracted {len(v13_lines)} lines ({len(full_v13)} chars) to {OUT_TXT}")

    # 2. Question preservation check
    print("\n=== 2. QUESTION PRESERVATION (v12-1 vs v13) ===")
    q12 = extract_questions(v12_lines)
    q13 = extract_questions(v13_lines)
    print(f"v12-1 questions: {len(q12)}, v13 questions: {len(q13)}")
    for i, (a, b) in enumerate(zip(q12, q13), 1):
        if a != b:
            print(f"  DIFF Q#{i}:\n    v12-1: {a}\n    v13  : {b}")
    if len(q12) == len(q13) and all(a == b for a, b in zip(q12, q13)):
        print("ALL QUESTIONS 100% IDENTICAL!")

    # 3. Forbidden terms check
    print("\n=== 3. FORBIDDEN TERMS CHECK ===")
    forbidden = [
        "비전공자", "발산", "스케일 붕괴", "계약", "실시간 처리 별도",
        "실시간 스트리밍", "실시간 동시 취득", "시간 동기화", "원자료 확인 필요",
        "별도 원자료", "확인된 자료가 없어", "개별 최저", "개별 1.92%",
        ";", "[1] Table V", "(2020)"
    ]
    for term in forbidden:
        hits = [f"L{idx+1}: {ln[:90]}" for idx, ln in enumerate(v13_lines) if term in ln]
        status = "OK (0)" if not hits else f"FAIL ({len(hits)}) -> {hits[:3]}"
        print(f"  {term!r}: {status}")

    # 4. Reference coverage check
    print("\n=== 4. REFERENCE COVERAGE [1]..[15] ===")
    ref_split = full_v13.find("참고문헌")
    body_only = full_v13[:ref_split]
    refs_only = full_v13[ref_split:]
    cited = set()
    for m in re.findall(r"\[(\d+(?:[,~–\-]\s*\d+)*)\]", body_only):
        for part in m.split(","):
            part = part.strip()
            if re.search(r"[~–\-]", part):
                a, b = re.split(r"[~–\-]", part)
                for k in range(int(a.strip()), int(b.strip()) + 1):
                    cited.add(k)
            else:
                cited.add(int(part))
    defined = set(int(x) for x in re.findall(r"^\[(\d+)\]", refs_only, re.M))
    print("Cited in body:", sorted(cited))
    print("Defined in refs:", sorted(defined))
    print("Uncited refs:", sorted(defined - cited))
    print("Undefined cites:", sorted(cited - defined))

    # 5. Abbreviation sync check (Table 4 vs Body after Table 4)
    print("\n=== 5. ABBREVIATION SYNC CHECK ===")
    ch0_pos = full_v13.find("0.  연구개발 수행 경과")
    if ch0_pos == -1:
        ch0_pos = full_v13.find("0.")
    after_glossary = full_v13[ch0_pos:ref_split]
    abbrs = ["AI", "SW", "HW", "ToF", "AbsRel", "REL", "MAPE", "FPS", "K", "GT", "RANSAC", "Huber-IRLS", "ICP", "GPU"]
    for ab in abbrs:
        cnt = len(re.findall(rf"(?<![A-Za-z]){re.escape(ab)}(?![A-Za-z])", after_glossary))
        print(f"  {ab:11s}: {cnt} occurrences in Ch0~Ch6")
    extra_check = ["RMSE", "FOV", "VRAM", "CAD", "I2C", "FP16", "TensorRT", "LiDAR", "IR", "IMU", "VGA", "Zero-shot"]
    print("  Other acronyms appearing in Ch0~Ch6:")
    for ab in extra_check:
        cnt = len(re.findall(rf"(?<![A-Za-z]){re.escape(ab)}(?![A-Za-z])", after_glossary))
        if cnt:
            print(f"    {ab:11s}: {cnt}")

    # 6. Word frequency & long sentence check
    print("\n=== 6. STYLE, REPETITION & READABILITY STATS ===")
    for w in ["별도", "필요", "가능", "검증", "실시간"]:
        cnt = body_only.count(w)
        print(f"  {w}: {cnt}회 (v12-1 대비 크게 축소 여부 확인)")
    # Find longest sentences (>160 chars)
    long_sents = []
    for idx, ln in enumerate(v13_lines, 1):
        if ln.startswith("--- TABLE") or idx * 0:
            continue
        for s in re.split(r"(?<=[.?!])\s+", ln):
            if len(s) > 165 and "http" not in s and "|" not in s:
                long_sents.append((idx, len(s), s[:110]))
    print(f"  Sentences > 165 chars: {len(long_sents)}")
    for idx, l, s in long_sents[:15]:
        print(f"    L{idx} ({l}자): {s}...")

    # 7. Korean grammar / typo quick patterns
    print("\n=== 7. KOREAN GRAMMAR / TYPO PATTERNS ===")
    typo_pats = [
        (r"되어지", "이중 피동 (~되어지-)"),
        (r"할 수 있을 것으로", "장황한 이중 추측"),
        (r"으로로|을를|는는|가가\s|이이\s", "중복 조사 의심"),
        (r"됬|됬다|됬음|안되|되야", "맞춤법 오류 (됐/안 돼/돼야)"),
        (r"갯수", "맞춤법 (개수)"),
        (r"데이타", "외래어 표기 (데이터)"),
        (r"센서값", "띄어쓰기/통일 확인 (센서값 vs 센서 값)"),
        (r"오차율율|거리리|모델델", "오타 반복"),
        (r"\.\.", "이중 마침표"),
        (r"  +", "이중 공백 (표/제목 제외)"),
    ]
    for pat, desc in typo_pats:
        hits = []
        for idx, ln in enumerate(v13_lines, 1):
            if pat == r"  +" and (ln.startswith("수신:") or "  vs  " in ln or ln.startswith("0.") or re.match(r"^\d\.\s\s", ln) or "|" in ln):
                continue
            if re.search(pat, ln):
                hits.append(f"L{idx}: {ln[:80]}")
        print(f"  {desc}: {len(hits)} {hits[:3] if hits else ''}")


if __name__ == "__main__":
    main()
