"""Bibliography and citation-context audit for PMC9778593 (10.3390/healthcare10122395).

Downloads PMC9778593.xml from NCBI E-utilities if not already cached locally,
parses all 142 references, and reports:
  - Uncited references and duplicate DOIs / titles
  - Coauthor self-citations with in-text citation contexts
  - Potentially off-topic references based on title/journal keyword matching
  - Live OpenAlex DOI resolution and retraction status check
"""

import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

import requests
from lxml import etree

OUT_DIR = Path(__file__).parent
XML_PATH = OUT_DIR / "PMC9778593.xml"
REFS_OUT = OUT_DIR / "pmc9778593_refs_audit.json"

PMCID = "PMC9778593"
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
HEADERS = {"User-Agent": "BC-Research-Audit/1.0 (reproducible literature check)"}

BREAST_ML_RE = re.compile(
    r"breast|mammog|mammo|histopath|histolog|patholog|wsi|whole[- ]slide|biops|tumor|tumour|"
    r"cancer|carcinom|oncolog|neoplasm|adenocarc|metastas|deep learn|convolutional|\bcnn\b|"
    r"neural network|machine learn|transformer|resnet|vgg|inception|densenet|u-net|unet|"
    r"autoencoder|gan\b|generative adversarial|multiple instance|mil\b|segmentation|"
    r"classification|object detection|transfer learn|imagenet|dataset|breakhis|iciar|bach|"
    r"camelyon|tcga|mias|ddsm|cbis|inbreast|idc|mitosis|stain|color normal|radiolog|"
    r"ultrasound|mri|medical imag|biomedical|diagnostic|computer-aided|\bcad\b|lymph node|"
    r"axillary|her2|er/pr|brca|tp53|genom|survival|chemotherapy|prognos|attention mechanism|"
    r"grad-cam|explainab|interpretab|federated|xgboost|random forest|svm|support vector|knn|"
    r"scikit|pytorch|tensorflow|keras|review|survey|meta-analysis|prisma|feature extraction|"
    r"image processing|lesion|nodule|cyst|benign|malignan|docking|biomarker",
    re.IGNORECASE,
)


def txt(el) -> str:
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def ensure_xml() -> Path:
    if not XML_PATH.exists():
        print(f"Downloading {PMCID} XML from NCBI E-utilities...")
        r = requests.get(
            EFETCH_URL,
            params={"db": "pmc", "id": PMCID, "retmode": "xml"},
            headers=HEADERS,
            timeout=30,
        )
        r.raise_for_status()
        XML_PATH.write_bytes(r.content)
    return XML_PATH


def parse_refs(art) -> list[dict]:
    refs = []
    for ref in art.xpath(".//ref-list/ref"):
        rid = ref.get("id", "")
        label = txt(ref.find("label")).rstrip(".")
        ec = ref.find(".//element-citation")
        raw = txt(ref)
        if ec is None:
            refs.append({
                "id": rid, "num": label, "raw": raw, "doi": None,
                "title": "", "journal": "", "year": "", "authors": [], "surnames": [],
            })
            continue
        title = txt(ec.find("article-title")) or txt(ec.find("chapter-title")) or txt(ec.find("source"))
        journal = txt(ec.find("source"))
        year = txt(ec.find("year"))
        doi_el = ec.xpath("./pub-id[@pub-id-type='doi']")
        doi = txt(doi_el[0]).lower().strip() if doi_el else None
        pmid_el = ec.xpath("./pub-id[@pub-id-type='pmid']")
        pmid = txt(pmid_el[0]).strip() if pmid_el else None
        surnames = [txt(n.find("surname")).lower() for n in ec.xpath(".//person-group/name") if n.find("surname") is not None]
        authors_fmt = [
            f"{txt(n.find('given-names'))} {txt(n.find('surname'))}".strip()
            for n in ec.xpath(".//person-group/name")
        ]
        refs.append({
            "id": rid,
            "num": label,
            "authors": authors_fmt,
            "surnames": surnames,
            "title": title,
            "journal": journal,
            "year": year,
            "doi": doi,
            "pmid": pmid,
            "pub_type": ec.get("publication-type", ""),
            "raw": raw,
        })
    return refs


def extract_intext_contexts(art) -> dict[str, list[str]]:
    ctx_map: dict[str, list[str]] = defaultdict(list)
    for p in art.xpath(".//body//p"):
        pt = txt(p)
        for xr in p.xpath(".//xref[@ref-type='bibr']"):
            rid = xr.get("rid", "")
            for r in rid.split():
                lab = txt(xr)
                idx = pt.find(f"[{lab}]")
                if idx == -1:
                    idx = pt.find(lab)
                if idx != -1:
                    s_start = max(0, pt.rfind(".", 0, idx) + 1)
                    s_end = pt.find(".", idx)
                    s_end = len(pt) if s_end == -1 else s_end + 1
                    snippet = pt[s_start:s_end].strip()
                else:
                    snippet = pt[:220]
                ctx_map[r].append(snippet[:320])
    for el in art.xpath(".//table-wrap//td | .//table-wrap//th | .//fig//caption"):
        et = txt(el)
        for xr in el.xpath(".//xref[@ref-type='bibr']"):
            for r in xr.get("rid", "").split():
                ctx_map[r].append(f"[TABLE/FIG] {et[:240]}")
    return ctx_map


def openalex_batch_check(dois: list[str]) -> dict[str, dict]:
    out = {}
    clean = [d.strip().lower() for d in dois if d and d.startswith("10.")]
    batch_size = 35
    for i in range(0, len(clean), batch_size):
        chunk = clean[i:i + batch_size]
        flt = "doi:" + "|".join(f"https://doi.org/{d}" for d in chunk)
        try:
            r = requests.get(
                "https://api.openalex.org/works",
                params={
                    "filter": flt,
                    "per-page": 50,
                    "select": "id,doi,title,publication_year,is_retracted,cited_by_count,type",
                },
                headers=HEADERS,
                timeout=25,
            )
            if r.status_code != 200:
                print(f"OpenAlex batch {i} HTTP {r.status_code}: {r.text[:150]}")
                continue
            for w in r.json().get("results", []):
                wd = (w.get("doi") or "").replace("https://doi.org/", "").lower()
                if wd:
                    out[wd] = w
        except Exception as e:
            print(f"OpenAlex batch {i} error: {e}")
        time.sleep(0.3)
    return out


def main() -> None:
    ensure_xml()
    root = etree.fromstring(XML_PATH.read_bytes(), etree.XMLParser(recover=True, huge_tree=True))
    art = root.xpath(".//article")[0]
    refs = parse_refs(art)
    ctx_map = extract_intext_contexts(art)
    print(f"Parsed {len(refs)} references.")

    uncited = [r for r in refs if r["id"] not in ctx_map]
    print(f"Uncited references in body/table/fig: {len(uncited)} -> {[u['num'] for u in uncited]}")

    doi_counts = Counter(r["doi"] for r in refs if r["doi"])
    dup_dois = {d: c for d, c in doi_counts.items() if c > 1}
    print(f"Duplicate DOIs: {dup_dois}")

    norm_titles: dict[str, list[str]] = defaultdict(list)
    for r in refs:
        nt = re.sub(r"[^a-z0-9]+", " ", r["title"].lower()).strip()
        if len(nt) > 15:
            norm_titles[nt].append(r["num"])
    dup_titles = {t: ns for t, ns in norm_titles.items() if len(ns) > 1}
    print(f"Duplicate normalized titles: {dup_titles}")

    # Coauthor self-citation check for the 5 listed authors:
    # Muhammad Shahid Iqbal, Waqas Ahmad, Roohallah Alizadehsani, Sadiq Hussain, Rizwan Rehman
    self_cites = []
    for r in refs:
        matched = []
        for a in r.get("authors", []):
            parts = a.lower().split()
            if not parts:
                continue
            sn = parts[-1]
            gn = parts[0] if len(parts) > 1 else ""
            if (
                (sn == "iqbal" and gn.startswith("m"))
                or (sn == "ahmad" and gn.startswith("w"))
                or (sn == "alizadehsani")
                or (sn == "hussain" and gn.startswith("s"))
                or (sn == "rehman" and gn.startswith("r"))
            ):
                matched.append(a)
        if matched:
            self_cites.append({
                "num": r["num"],
                "id": r["id"],
                "matched_authors": matched,
                "authors": r.get("authors", []),
                "year": r["year"],
                "title": r["title"],
                "journal": r["journal"],
                "doi": r["doi"],
                "contexts": ctx_map.get(r["id"], [])[:2],
            })

    print(f"\n=== SELF-CITATIONS (matched coauthors): {len(self_cites)} / {len(refs)} ===")
    for sc in self_cites:
        print(f"  [{sc['num']}] ({sc['year']}) {', '.join(sc['matched_authors'])} | {sc['journal']}")
        print(f"       Title: {sc['title']}")
        for c in sc["contexts"]:
            print(f"       Cited: {c[:240]}")

    suspect_offtopic = []
    for r in refs:
        if not BREAST_ML_RE.search(r["title"] + " " + r["journal"]):
            suspect_offtopic.append({
                "num": r["num"],
                "year": r["year"],
                "authors": r.get("authors", [])[:3],
                "title": r["title"],
                "journal": r["journal"],
                "doi": r["doi"],
                "contexts": ctx_map.get(r["id"], [])[:2],
            })

    print(f"\n=== POTENTIALLY OFF-TOPIC REFERENCES ({len(suspect_offtopic)}) ===")
    for o in suspect_offtopic:
        print(f"  [{o['num']}] ({o['year']}) {o['journal']} | {o['title']}")
        for c in o["contexts"]:
            print(f"       Cited: {c[:240]}")

    all_dois = [r["doi"] for r in refs if r["doi"]]
    print(f"\n=== OPENALEX CHECK ({len(all_dois)} refs have DOIs out of {len(refs)}) ===")
    oa = openalex_batch_check(all_dois)
    print(f"Matched {len(oa)}/{len(set(all_dois))} DOIs in OpenAlex.")

    retracted = []
    unmatched_dois = []
    title_mismatches = []
    for r in refs:
        d = r["doi"]
        if not d:
            continue
        w = oa.get(d)
        if not w:
            unmatched_dois.append((r["num"], d, r["title"][:80]))
            continue
        if w.get("is_retracted"):
            retracted.append((r["num"], d, w.get("title"), w.get("publication_year")))
        rt_words = set(re.findall(r"[a-z0-9]{3,}", r["title"].lower()))
        wt_words = set(re.findall(r"[a-z0-9]{3,}", (w.get("title") or "").lower()))
        if rt_words and wt_words:
            jacc = len(rt_words & wt_words) / len(rt_words | wt_words)
            if jacc < 0.35:
                title_mismatches.append((r["num"], d, r["title"][:80], (w.get("title") or "")[:80], round(jacc, 2)))

    print(f"Retracted references: {len(retracted)} -> {retracted}")
    print(f"Unmatched DOIs in OpenAlex: {len(unmatched_dois)}")
    for u in unmatched_dois[:15]:
        print("  UNMATCHED:", u)
    print(f"DOI/title mismatches (Jaccard < 0.35): {len(title_mismatches)}")
    for m in title_mismatches[:15]:
        print("  MISMATCH:", m)

    yc = Counter(r["year"] for r in refs)
    print("\n=== YEAR DISTRIBUTION ===")
    for y in sorted(yc.keys()):
        print(f"  {y or '(missing)'}: {yc[y]}")

    jc = Counter(r["journal"] for r in refs)
    print("\n=== TOP 12 CITED JOURNALS ===")
    for j, c in jc.most_common(12):
        print(f"  {c:3d}  {j}")

    REFS_OUT.write_text(
        json.dumps({
            "total_refs": len(refs),
            "uncited": [u["num"] for u in uncited],
            "dup_dois": dup_dois,
            "dup_titles": dup_titles,
            "self_cites": self_cites,
            "suspect_offtopic": suspect_offtopic,
            "retracted": retracted,
            "unmatched_dois": unmatched_dois,
            "title_mismatches": title_mismatches,
            "year_dist": dict(sorted(yc.items())),
            "top_journals": jc.most_common(15),
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nSaved full ref audit to {REFS_OUT.name}")


if __name__ == "__main__":
    main()
