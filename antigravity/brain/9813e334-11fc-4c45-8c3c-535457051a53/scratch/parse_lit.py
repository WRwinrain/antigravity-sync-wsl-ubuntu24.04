import json
from pathlib import Path

def reconstruct_abstract(inv):
    if not inv:
        return ""
    words = []
    for w, positions in inv.items():
        for p in positions:
            words.append((p, w))
    words.sort()
    return " ".join(w for _, w in words)

oa_files = [
    ("Q1: TSN + offloading", "/tmp/oa_q1_tsn_offload.json"),
    ("Q2: 802.1Qbv/GCL + RL", "/tmp/oa_q2_qbv_rl.json"),
    ("Q3: TSN + D3QN/dueling/masking/shield", "/tmp/oa_q3_tsn_d3qn_shield.json"),
    ("Q4: TSN/802.1Qbv + EEE/802.3az/DVFS", "/tmp/oa_q4_tsn_eee_dvfs.json"),
    ("Q5: 802.1Qbv/GCL + offloading/MEC/edge", "/tmp/oa_q5_qbv_mec.json"),
]

for label, fp in oa_files:
    p = Path(fp)
    if not p.exists():
        continue
    d = json.loads(p.read_text())
    cnt = d.get("meta", {}).get("count")
    print(f"\n==================== {label} (total={cnt}) ====================")
    for i, w in enumerate(d.get("results", []), 1):
        yr = w.get("publication_year")
        ti = w.get("display_name")
        authors = ", ".join(a["author"]["display_name"] for a in w.get("authorships", [])[:4])
        src = (w.get("primary_location") or {}).get("source") or {}
        venue = src.get("display_name", "")
        cites = w.get("cited_by_count")
        doi = w.get("doi")
        wid = w.get("id")
        ab = reconstruct_abstract(w.get("abstract_inverted_index"))
        print(f"{i}. [{yr}] {ti}")
        print(f"   Authors: {authors} | Venue: {venue} | Cites: {cites}")
        print(f"   DOI: {doi} | OpenAlex: {wid}")
        if ab:
            print(f"   Abs: {ab[:380]}")

for label, fp in [
    ("arXiv Q1: TSN/Qbv/GCL + offloading", "/tmp/arxiv_q1_tsn_offload.json"),
    ("arXiv Q2: 802.1Qbv/GCL/TAS + RL", "/tmp/arxiv_q2_qbv_rl.json"),
]:
    p = Path(fp)
    if not p.exists():
        continue
    d = json.loads(p.read_text())
    print(f"\n==================== {label} (count={d.get('results_count')}) ====================")
    for i, w in enumerate(d.get("papers", []), 1):
        pub = (w.get("published") or "")[:10]
        ti = (w.get("title") or "").replace("\n", " ")
        au = ", ".join(w.get("authors", [])[:4])
        print(f"{i}. [{pub}] {ti}")
        print(f"   Authors: {au} | ID: {w.get('id')} | DOI: {w.get('doi')} | JRef: {w.get('journal_ref')}")
        ab = (w.get("summary") or "").replace("\n", " ")
        print(f"   Abs: {ab[:380]}")
