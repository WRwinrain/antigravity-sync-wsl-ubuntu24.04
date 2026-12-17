import json
from pathlib import Path

def rec(inv):
    if not inv:
        return ""
    w = sorted((p, k) for k, ps in inv.items() for p in ps)
    return " ".join(k for _, k in w)

def dump_oa(fp, label, filter_ids=None):
    p = Path(fp)
    if not p.exists():
        return
    d = json.loads(p.read_text())
    print(f"\n==================== {label} (total={d.get('meta', {}).get('count')}) ====================")
    for i, x in enumerate(d.get("results", []), 1):
        if filter_ids is not None and x.get("id") not in filter_ids:
            continue
        aus = ", ".join(a["author"]["display_name"] for a in x.get("authorships", []))
        v = ((x.get("primary_location") or {}).get("source") or {}).get("display_name", "")
        yr = x.get("publication_year")
        ti = x.get("display_name")
        doi = x.get("doi")
        wid = x.get("id")
        cites = x.get("cited_by_count")
        print(f"{i}. [{yr}] {ti}")
        print(f"   Authors: {aus}")
        print(f"   Venue: {v} | Cites: {cites} | DOI: {doi} | OpenAlex: {wid}")
        ab = rec(x.get("abstract_inverted_index"))
        if ab:
            print(f"   Abstract: {ab}")

targets = {
    "https://openalex.org/W7128802286",
    "https://openalex.org/W4410076822",
    "https://openalex.org/W4413977885",
    "https://openalex.org/W7211905492",
    "https://openalex.org/W7204198126",
    "https://openalex.org/W7168098753",
    "https://openalex.org/W4416234744",
    "https://openalex.org/W4405306365",
    "https://openalex.org/W4391853622",
    "https://openalex.org/W4410294624",
    "https://openalex.org/W4313365261",
}

seen = set()
print("==================== FULL ABSTRACTS OF TOP Q1-Q5 MATCHES ====================")
for fp in ["/tmp/oa_q1_tsn_offload.json", "/tmp/oa_q2_qbv_rl.json", "/tmp/oa_q3_tsn_d3qn_shield.json", "/tmp/oa_q5_qbv_mec.json"]:
    for x in json.loads(Path(fp).read_text()).get("results", []):
        if x["id"] in targets and x["id"] not in seen:
            seen.add(x["id"])
            aus = ", ".join(a["author"]["display_name"] for a in x.get("authorships", []))
            v = ((x.get("primary_location") or {}).get("source") or {}).get("display_name", "")
            print(f"\n* [{x.get('publication_year')}] {x.get('display_name')}")
            print(f"  Authors: {aus}")
            print(f"  Venue: {v} | Cites: {x.get('cited_by_count')} | DOI: {x.get('doi')} | OpenAlex: {x.get('id')}")
            print(f"  Abstract: {rec(x.get('abstract_inverted_index'))}")

dump_oa("/tmp/oa_q6_tsn_acronym_offload_rl.json", "Q6: TSN + offloading + RL")
dump_oa("/tmp/oa_q7_hu2025.json", "Q7: Hu et al. 2025 lookup")

ax = json.loads(Path("/tmp/arxiv_q3_ids.json").read_text())
print(f"\n==================== arXiv Q3 exact IDs (count={ax.get('results_count')}) ====================")
for i, w in enumerate(ax.get("papers", []), 1):
    ti = (w.get("title") or "").replace("\n", " ")
    au = ", ".join(w.get("authors", []))
    ab = (w.get("summary") or "").replace("\n", " ")
    print(f"\n{i}. [{(w.get('published') or '')[:10]}] {ti}")
    print(f"   Authors: {au}")
    print(f"   ID: {w.get('id')} | PDF: {w.get('pdf_url')} | DOI: {w.get('doi')} | JRef: {w.get('journal_ref')}")
    print(f"   Abstract: {ab}")
