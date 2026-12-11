"""Build 순천향대학교 연구 개발에 대한 문의사항 답변서_v15.docx from v14.docx:
- Preserves 100% of v14's natural Korean edits, styling, 67 tables, and 2 high-DPI charts.
- Fixes all 7 grammar/typo/duplication bugs introduced in v14.
- Applies 3 minor consistency fixes (4. Q5 original wording, 3-3 A7 '5 FPS 이상임', unified '(' spacing).
- Restores all 29 native Microsoft Word OMML (<m:oMath>, Cambria Math) equations cleanly.
"""

import copy
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

SCRATCH = "/home/winrain/.gemini/antigravity/brain/9e6a14aa-dadb-4df7-bf4f-8f34a296ab72/scratch"
sys.path.insert(0, SCRATCH)
from omml_helpers import build_equation, M_NS

BASE = "/home/winrain/projects/MonoDistVision"
V14_DOCX = os.path.join(BASE, "순천향대학교 연구 개발에 대한 문의사항 답변서_v14.docx")
V15_DOCX = os.path.join(BASE, "순천향대학교 연구 개발에 대한 문의사항 답변서_v15.docx")

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
XML_NS = "http://www.w3.org/XML/1998/namespace"

ET.register_namespace("w", W_NS)
ET.register_namespace("m", M_NS)
ET.register_namespace("r", R_NS)
ET.register_namespace("wp", WP_NS)
ET.register_namespace("a", A_NS)
ET.register_namespace("pic", PIC_NS)

EQ_TOKEN_RE = re.compile(r"\[\[([A-Za-z0-9_]+)\]\]")

# 1. Exact text replacements (7 mandatory grammar/typo fixes + 2 minor fixes)
TEXT_FIXES = [
    # 7 mandatory v14 grammar/typo fixes
    ("총 8종의 AI 모델와 1D·8×8 ToF", "총 8종의 AI 모델과 1D·8×8 ToF"),
    ("기준값(GT) 및 위치 정합 및 반복 측정의 신뢰도를", "기준값(GT), 위치 정합 및 반복 측정의 신뢰도를"),
    ("극심한 빛이 카메라 영상이 과다 노출되어 포화되게 하고", "극심한 빛으로 카메라 영상이 과다 노출(포화)되고"),
    ("ToF 센서가 정상적으로 거리값 출력과 통신이 정상적으로 이루어지는지",
     "ToF 센서의 거리값 출력과 통신이 정상적으로 이루어지는지"),
    ("최종 깊이 및 절대거리 계산의 공통의 3단계 절차로", "최종 깊이 및 절대거리 계산의 공통 3단계 절차로"),
    ("카메라에 직접 보이는 카메라에 보이는 표면만", "카메라에 직접 보이는 표면만"),
    ("오차율 유지 정도을 비교하는", "오차율 유지 정도를 비교하는"),
    # 2 minor fixes (original Q wording & KPI phrasing)
    ("어느 수준의 3D 형상 재구성이 가능한가?", "어느 정도 수준의 3D 형상 재구성이 가능한가?"),
    ("환산한 FPS 5 이상임.", "환산한 5 FPS 이상임."),
]

# 2. Exact math-token substitutions per run (matching all 29 v13 OMML equations)
MATH_SUBS = [
    # 1-1 A1 bullet & Table 6 (2 equations)
    ("임계 정확도(δ₁, 오차", "임계 정확도([[delta1]], 오차"),
    ("δ₁ 정확도: SUN-RGBD", "[[delta1]] 정확도: SUN-RGBD"),
    # 1-4 A1 계산 원리 (6 equations)
    (
        "영상 픽셀 좌표 (u, v)와 카메라 광축 방향 깊이 Z, 실측 내부 파라미터 K를 이용해 3차원 좌표 P = Z·K⁻¹[u, v, 1]ᵀ를 복원함. 두 지점 사이 절대거리는 L = ‖P₂ − P₁‖₂이며, 카메라 원점에서 지점까지의 직선 거리는 ‖P‖₂임.",
        "영상 픽셀 좌표 [[uv_paren]]와 카메라 광축 방향 깊이 [[Z]], 실측 내부 파라미터 [[K]]를 이용해 3차원 좌표 [[backproj]]를 복원함. 두 지점 사이 절대거리는 [[dist_L]]이며, 카메라 원점에서 지점까지의 직선 거리는 [[norm_P]]임.",
    ),
    # 1-4 A1 쉬운 해설 (1 equation)
    ("양 끝점 깊이 차 ΔZ)", "양 끝점 깊이 차 [[dZ]])"),
    # 1-4 A1 기호 표 해설 열 (4 equations)
    ("초점거리(fx, fy)와 광축 중심점(cx, cy)을", "초점거리([[fx_fy]])와 광축 중심점([[cx_cy]])을"),
    ("직선 거리 ‖P‖₂와 구분)", "직선 거리 [[norm_P]]와 구분)"),
    ("두 3차원 좌표(P₁, P₂) 사이의", "두 3차원 좌표([[P1_P2]]) 사이의"),
    # 3-3 A3 외부 파라미터 & 위치 정합 (5 equations)
    ("가로 dx, 세로 dy, 앞뒤 dz, mm 단위", "가로 [[dx]], 세로 [[dy]], 앞뒤 [[dz]], mm 단위"),
    ("외부 파라미터(회전 R, 이동 t)를", "외부 파라미터(회전 [[R]], 이동 [[t]])를"),
    # 4. A2 본문 & 생성 원리 (5 equations)
    ("실측 카메라 내부 파라미터(K)를 이용하면 카메라에서 관측되는 객체 표면의 모든 유효 픽셀에 대해 3차원 좌표(X, Y, Z)를 계산해",
     "실측 카메라 내부 파라미터([[K]])를 이용하면 카메라에서 관측되는 객체 표면의 모든 유효 픽셀에 대해 3차원 좌표[[XYZ_paren]]를 계산해"),
    ("픽셀 좌표 (u, v)와 보정 깊이 Z를 역투영(P = Z·K⁻¹[u, v, 1]ᵀ)하여",
     "픽셀 좌표 [[uv_paren]]와 보정 깊이 [[Z]]를 역투영([[backproj]])하여"),
]

# Exact Col 1 cells of the 1-4 A1 symbol table (6 equations -> total 2+6+1+4+5+5+6 = 29!)
SYMBOL_TABLE_EXACT = {
    "P₁, P₂": "[[P1_P2]]",
    "u, v": "[[uv]]",
    "K": "[[K]]",
    "Z": "[[Z]]",
    "ΔZ": "[[dZ]]",
    "L": "[[L]]",
}


def get_run_style(r_el):
    rPr = r_el.find(f"{{{W_NS}}}rPr")
    sz = 19
    color = "1E293B"
    if rPr is not None:
        sz_el = rPr.find(f"{{{W_NS}}}sz")
        if sz_el is not None:
            sz = int(sz_el.attrib.get(f"{{{W_NS}}}val", "19"))
        c_el = rPr.find(f"{{{W_NS}}}color")
        if c_el is not None:
            color = c_el.attrib.get(f"{{{W_NS}}}val", "1E293B")
    return sz, color


def make_cloned_run(orig_r, new_text):
    nr = copy.deepcopy(orig_r)
    # Remove existing <w:t> and <w:br> children and insert single <w:t>
    for child in list(nr):
        if child.tag in (f"{{{W_NS}}}t", f"{{{W_NS}}}br"):
            nr.remove(child)
    t = ET.SubElement(nr, f"{{{W_NS}}}t")
    if new_text.startswith(" ") or new_text.endswith(" ") or "  " in new_text:
        t.set(f"{{{XML_NS}}}space", "preserve")
    t.text = new_text
    return nr


def expand_math_in_paragraph(p_el):
    """Replace any [[EQ_KEY]] inside <w:r> children of p_el with native <m:oMath> elements."""
    new_children = []
    changed = False
    for ch in list(p_el):
        if ch.tag != f"{{{W_NS}}}r":
            new_children.append(ch)
            continue
        txt = "".join(t.text or "" for t in ch.findall(f"{{{W_NS}}}t"))
        if "[[" not in txt:
            new_children.append(ch)
            continue
        changed = True
        sz, color = get_run_style(ch)
        eq_color = "1B365D" if color == "1B365D" else "1E293B"
        pos = 0
        for m in EQ_TOKEN_RE.finditer(txt):
            if m.start() > pos:
                new_children.append(make_cloned_run(ch, txt[pos:m.start()]))
            new_children.append(build_equation(m.group(1), sz=sz, color=eq_color))
            pos = m.end()
        if pos < len(txt):
            new_children.append(make_cloned_run(ch, txt[pos:]))
    if changed:
        for ch in list(p_el):
            p_el.remove(ch)
        for ch in new_children:
            p_el.append(ch)


def main():
    with zipfile.ZipFile(V14_DOCX, "r") as zin:
        doc_xml = zin.read("word/document.xml")
        doc = ET.fromstring(doc_xml)
        body = doc.find(f"{{{W_NS}}}body")

        fix_hits = {old: 0 for old, _ in TEXT_FIXES}
        math_hits = {old: 0 for old, _ in MATH_SUBS}
        paren_unified = 0
        sym_tbl_hits = 0

        # Locate 1-4 A1 symbol table specifically (header: 기호 | 명칭 | 단위 | 쉬운 해설)
        sym_table_cells = set()
        for tbl in body.findall(f".//{{{W_NS}}}tbl"):
            trs = tbl.findall(f"{{{W_NS}}}tr")
            if trs:
                hdr = ["".join(tc.itertext()).strip() for tc in trs[0].findall(f"{{{W_NS}}}tc")]
                if hdr == ["기호", "명칭", "단위", "쉬운 해설"]:
                    for tr in trs[1:]:
                        tcs = tr.findall(f"{{{W_NS}}}tc")
                        if tcs:
                            for pel in tcs[0].findall(f"{{{W_NS}}}p"):
                                sym_table_cells.add(pel)

        for p_el in body.iter(f"{{{W_NS}}}p"):
            runs = p_el.findall(f"{{{W_NS}}}r")

            # A) Unify parenthesis spacing in bold label runs (•, ①②③, ▸) -> remove space before '('
            if runs:
                r0 = runs[0]
                t_els = r0.findall(f"{{{W_NS}}}t")
                if len(t_els) == 1 and t_els[0].text:
                    s0 = t_els[0].text
                    if any(s0.startswith(pref) for pref in ("• ", "① ", "② ", "③ ", "▸ ")):
                        if " (" in s0:
                            new_s0 = s0.replace(" (", "(")
                            t_els[0].text = new_s0
                            paren_unified += 1

            # B) Symbol table Col 1 exact math tokens
            if p_el in sym_table_cells and len(runs) == 1:
                t_els = runs[0].findall(f"{{{W_NS}}}t")
                if len(t_els) == 1 and t_els[0].text in SYMBOL_TABLE_EXACT:
                    t_els[0].text = SYMBOL_TABLE_EXACT[t_els[0].text]
                    sym_tbl_hits += 1

            # C) Text fixes & inline math token substitutions on every <w:t>
            for r_el in runs:
                for t_el in r_el.findall(f"{{{W_NS}}}t"):
                    if not t_el.text:
                        continue
                    txt = t_el.text
                    for old, new in TEXT_FIXES:
                        if old in txt:
                            txt = txt.replace(old, new)
                            fix_hits[old] += 1
                    for old, new in MATH_SUBS:
                        if old in txt:
                            txt = txt.replace(old, new)
                            math_hits[old] += 1
                    if txt != t_el.text:
                        if txt.startswith(" ") or txt.endswith(" ") or "  " in txt:
                            t_el.set(f"{{{XML_NS}}}space", "preserve")
                        t_el.text = txt

            # D) Expand [[EQ_KEY]] into genuine <m:oMath> elements
            expand_math_in_paragraph(p_el)

        print("=== TEXT FIX HITS ===")
        for old, cnt in fix_hits.items():
            print(f"  [{cnt}] {old[:55]}")
        print(f"Parenthesis spacing unified in labels: {paren_unified} places")
        print(f"Symbol table Col 1 OMML replacements: {sym_tbl_hits} (expected 6)")
        print("=== INLINE MATH SUB HITS ===")
        for old, cnt in math_hits.items():
            print(f"  [{cnt}] {old[:55]}")

        assert all(cnt == 1 for cnt in fix_hits.values()), f"Some text fixes did not match once: {fix_hits}"
        assert sym_tbl_hits == 6, f"Expected 6 symbol table cells, got {sym_tbl_hits}"
        assert all(cnt == 1 for cnt in math_hits.values()), f"Some math subs did not match once: {math_hits}"

        out_doc_bytes = ET.tostring(doc, encoding="utf-8", xml_declaration=True)

        with zipfile.ZipFile(V15_DOCX, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "word/document.xml":
                    zout.writestr(item.filename, out_doc_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))

    print(f"\nSaved v15 DOCX: {V15_DOCX} ({os.path.getsize(V15_DOCX):,} bytes)")


if __name__ == "__main__":
    main()
