import json
from pathlib import Path

files = [
    ("serror2021", "/tmp/oa_fix_serror.json"),
    ("stuber2023", "/tmp/oa_fix_stuber.json"),
    ("chen2021tpds", "/tmp/oa_fix_chen.json"),
    ("ye2020", "/tmp/oa_fix_ye.json"),
    ("panda2023", "/tmp/oa_fix_panda.json"),
    ("sota_biblio", "/tmp/oa_sota_biblio.json"),
    ("sota_extra", "/tmp/oa_sota_extra.json"),
]

for name, fp in files:
    p = Path(fp)
    if not p.exists():
        continue
    d = json.loads(p.read_text())
    cnt = d.get("meta", {}).get("count")
    print(f"\n=== {name} (count={cnt}) ===")
    for x in d.get("results", []):
        aus = ", ".join(a["author"]["display_name"] for a in x.get("authorships", []))
        v = ((x.get("primary_location") or {}).get("source") or {}).get("display_name", "")
        b = x.get("biblio") or {}
        yr = x.get("publication_year")
        ti = x.get("display_name")
        doi = x.get("doi")
        pages = f"{b.get('first_page')}-{b.get('last_page')}"
        print(f"  [{yr}] {ti}")
        print(f"    Authors: {aus}")
        print(f"    Venue: {v} | Vol={b.get('volume')} Iss={b.get('issue')} Pages={pages} | DOI={doi}")
