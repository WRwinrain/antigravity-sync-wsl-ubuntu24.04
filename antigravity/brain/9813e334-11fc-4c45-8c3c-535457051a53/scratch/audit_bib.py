import json, re, sys
sys.path.insert(0, ".")
from paper_scripts.references_registry import BIB_DB

oa = json.load(open("/tmp/oa_audit_36.json"))
by_doi = {}
for w in oa.get("results", []):
    d = (w.get("doi") or "").lower().replace("https://doi.org/", "").strip()
    by_doi[d] = w

print(f"OpenAlex returned {len(by_doi)} / 36 DOIs\n")

missing = []
for k, v in BIB_DB.items():
    m = re.search(r"https?://doi\.org/([^\s]+)", v)
    if not m:
        print(f"[NO-DOI] {k}: {v}")
        continue
    doi = m.group(1).rstrip(".").lower()
    w = by_doi.get(doi)
    if not w:
        missing.append((k, doi, v))
        print(f"[!!! NOT FOUND IN OPENALEX !!!] {k} | doi={doi}")
        print(f"    BIB: {v}\n")
        continue
    aus = [a["author"]["display_name"] for a in w.get("authorships", [])]
    bib = w.get("biblio") or {}
    src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name", "")
    pages = f"{bib.get('first_page')}-{bib.get('last_page')}" if bib.get('first_page') else ""
    print(f"[FOUND] {k} | doi={doi}")
    print(f"    BIB: {v}")
    print(f"    OA : [{w.get('publication_year')}] {w.get('display_name')}")
    print(f"         Authors ({len(aus)}): {', '.join(aus[:6])}{' ...' if len(aus)>6 else ''}")
    print(f"         Venue: {src} | Vol={bib.get('volume')} Iss={bib.get('issue')} Pages={pages} | Cites={w.get('cited_by_count')}\n")

print("Summary missing DOIs:", [k for k, _, _ in missing])
