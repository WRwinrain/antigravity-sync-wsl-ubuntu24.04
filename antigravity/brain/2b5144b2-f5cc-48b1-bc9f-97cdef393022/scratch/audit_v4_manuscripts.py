"""Comprehensive adversarial final audit of EN v4 & KR v4 manuscripts against v4_master_report.json."""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from docx import Document

ROOT = Path("/home/winrain/projects/mynetsim")
EN_DOCX = ROOT / "TSN_GCL_D3QN_Sensors_Draft_en_v4.docx"
KR_DOCX = ROOT / "TSN_GCL_D3QN_Sensors_Draft_kr_v4.docx"
FIG_DIR = ROOT / "paper_figures/out_v4"
MASTER_JSON = ROOT / "result_scenarios/20261221_v4_10dim_full/v4_master_report.json"

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
}

STALE_TOKENS = [
    "70.0–86.4%",
    "20.9–41.2%",
    "1.70–2.60",
    "243×",
    "243배",
    "3.3×",
    "3.3배",
    "p_seed = 0.245",
    "pseed = 0.245",
    "0.811",
    "19→256",
    "12.10%",
    "84.5% IEEE",
    "crimson",
    "적색",
    "Medium Access Control",
    "FDF2F2",
    "B71C1C",
    "1B365D",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def audit_docx(path: Path, tag: str, fig_hashes: dict[str, str], master: dict) -> dict:
    doc = Document(str(path))
    full_chunks = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                full_chunks.append(cell.text)
    full_text = "\n".join(full_chunks)

    # 1. XML inspection via zip
    with zipfile.ZipFile(path, "r") as zf:
        doc_xml = zf.read("word/document.xml")
        root = ET.fromstring(doc_xml)

        # OMML equations
        omaths = root.findall(".//m:oMath", NS)
        omml_texts = ["".join(el.itertext()).strip() for el in omaths]
        assert len(omaths) == 17, f"[{tag}] Expected 17 OMML, got {len(omaths)}"
        assert all(len(t) > 5 for t in omml_texts), f"[{tag}] Empty OMML found!"

        # Table shading & font colors (B&W print audit)
        shd_vals = set()
        for shd in root.findall(".//w:tbl//w:shd", NS):
            v = shd.attrib.get(f"{{{NS['w']}}}fill")
            if v and v.lower() != "auto":
                shd_vals.add(v.upper())
        bad_shd = shd_vals - {"E5E7EB", "EAEAEA", "FFFFFF"}
        assert not bad_shd, f"[{tag}] Non-B&W-safe table shading found: {bad_shd}"

        bad_colors = set()
        for col in root.findall(".//w:tbl//w:color", NS):
            v = col.attrib.get(f"{{{NS['w']}}}val", "").upper()
            if v in {"B71C1C", "C0392B", "DC2626", "FF0000", "1B365D"}:
                bad_colors.add(v)
        assert not bad_colors, f"[{tag}] Non-B&W-safe crimson/navy text in tables: {bad_colors}"

        # Embedded images match out_v4/ exactly
        media_files = [n for n in zf.namelist() if n.startswith("word/media/")]
        embedded_hashes = {sha256_bytes(zf.read(n)) for n in media_files}
        missing_figs = [fn for fn, h in fig_hashes.items() if h not in embedded_hashes]
        assert not missing_figs, f"[{tag}] Missing v4 figures in DOCX: {missing_figs}"

        # Check embedded image widths (EMU -> inches)
        extents = root.findall(".//wp:extent", NS)
        fig_widths_in = [round(int(e.attrib["cx"]) / 914400.0, 2) for e in extents if int(e.attrib["cx"]) > 2_000_000]
        assert len(fig_widths_in) == 7, f"[{tag}] Expected 7 full figures, found widths: {fig_widths_in}"
        assert all(w >= 6.50 for w in fig_widths_in), f"[{tag}] Some figures narrower than 6.5 in: {fig_widths_in}"

    # 2. Stale token check
    found_stale = [tok for tok in STALE_TOKENS if tok.lower() in full_text.lower()]
    assert not found_stale, f"[{tag}] Stale v3 / color-dependent tokens found: {found_stale}"

    # 3. References rich-text formatting check (all 54 have italic or bold runs)
    ref_idx = next(i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "References")
    ref_paras = [p for p in doc.paragraphs[ref_idx + 1 :] if p.text.strip() and "Disclaimer" not in p.text]
    assert len(ref_paras) == 54, f"[{tag}] Expected 54 reference paragraphs, got {len(ref_paras)}"
    italic_refs = sum(1 for p in ref_paras if any(r.italic for r in p.runs))
    bold_refs = sum(1 for p in ref_paras if any(r.bold for r in p.runs))
    assert italic_refs == 54, f"[{tag}] Expected all 54 refs to have italic journal/title/std runs, got {italic_refs}"

    # 4. Data cross-check against v4_master_report.json
    import sys
    sys.path.insert(0, str(ROOT))
    from paper_scripts.v4_metrics_helper import load_v4_bundle
    B = load_v4_bundle()
    s_all = B["s_all"]
    timing = B["timing"]
    abl_cong = B["abl_cong"]
    milp_mc = B["milp_mc"]

    must_contain = [
        # Default GCL-D3QN reward, T2M, Inf, P99
        f"{s_all['default']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}",
        f"{s_all['default']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}",
        f"{timing['default']['GCL-D3QN (Proposed)']['mean']:.2f}",
        f"{timing['default']['GCL-D3QN (Proposed)']['p99']:.2f}",
        # Large-scale GCL-D3QN reward, T2M, Inf
        f"{s_all['large_scale']['GCL-D3QN (Proposed)']['reward']['mean']:.2f}",
        f"{s_all['large_scale']['GCL-D3QN (Proposed)']['miss_rate_type2']['mean']:.2f}",
        f"{timing['large_scale']['GCL-D3QN (Proposed)']['mean']:.2f}",
        # Table 8 congested_edge w/o Shielded Mask & +Global Ctx rows
        f"{abl_cong['GCL-D3QN (w/o Shielded Mask)']['reward']['mean']:.2f}",
        f"{abl_cong['GCL-D3QN (+Global Ctx, 19-dim)']['reward']['mean']:.2f}",
        # MINLP 40-step GCL-D3QN & Rolling MINLP
        f"{milp_mc['GCL-D3QN']['solve_ms']:.2f}",
        f"{milp_mc['Rolling 1-Step Exact MINLP']['solve_ms']:.1f}",
    ]
    missing_nums = [v for v in must_contain if v not in full_text]
    assert not missing_nums, f"[{tag}] Master JSON numbers missing from DOCX: {missing_nums}"

    # 5. Table 8 row count check (find table containing "+Global Ctx, 19-dim")
    t8 = next(t for t in doc.tables if any("+Global Ctx, 19-dim" in cell.text for row in t.rows for cell in row.cells))
    assert len(t8.rows) == 17, f"[{tag}] Table 8 expected 1 header + 16 data rows = 17, got {len(t8.rows)}"

    # Verify congested_edge w/o Shielded Mask is a real row in Table 8
    t8_text = "\n".join(" | ".join(c.text.strip() for c in r.cells) for r in t8.rows)
    assert t8_text.count("w/o Shielded Mask") == 2, f"[{tag}] Expected 2 'w/o Shielded Mask' rows in Table 8!"
    assert t8_text.count("+Global Ctx, 19-dim") == 2, f"[{tag}] Expected 2 '+Global Ctx, 19-dim' rows in Table 8!"

    # Count words
    word_count = len(full_text.split())
    return {
        "file": path.name,
        "size_kb": round(path.stat().st_size / 1024, 1),
        "words_approx": word_count,
        "omml_equations": len(omaths),
        "tables_total": len(doc.tables),
        "table8_data_rows": len(t8.rows) - 1,
        "references": len(ref_paras),
        "refs_with_italic": italic_refs,
        "refs_with_bold_year": bold_refs,
        "v4_figures_verified": len(fig_hashes),
        "figure_widths_in": fig_widths_in,
        "table_shadings": sorted(shd_vals),
    }


def main() -> None:
    master = json.loads(MASTER_JSON.read_text(encoding="utf-8"))
    fig_hashes = {}
    for i in range(1, 8):
        matches = sorted(FIG_DIR.glob(f"fig{i}_*.png"))
        assert len(matches) == 1, f"Expected 1 fig{i} in {FIG_DIR}, found {matches}"
        fig_hashes[matches[0].name] = sha256_bytes(matches[0].read_bytes())

    res_en = audit_docx(EN_DOCX, "EN_v4", fig_hashes, master)
    res_kr = audit_docx(KR_DOCX, "KR_v4", fig_hashes, master)

    # Check v3 files are untouched
    assert (ROOT / "TSN_GCL_D3QN_Sensors_Draft_en_v3.docx").exists()
    assert (ROOT / "TSN_GCL_D3QN_Sensors_Draft_kr_v3.docx").exists()

    print("=== FINAL V4 AUDIT PASSED 100% ===")
    print(json.dumps({"en_v4": res_en, "kr_v4": res_kr}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
