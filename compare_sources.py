"""Side-by-side passage comparison between PMC9778593 and three earlier OA papers.

Fetches full-text JATS XML via NCBI E-utilities for:
  - Target: PMC9778593 (10.3390/healthcare10122395, Nov 2022)
  - Source A: PMC7211235 (10.1155/2020/1963814, 2020)
  - Source B: PMC8405682 (10.1038/s41598-021-96855-x, 2021)
  - Source C: PMC7670411 (10.1038/s41467-020-19334-3, 2020)

Prints matching passages side-by-side and checks whether each source paper
(and the CONCORD survival study) appears in PMC9778593's reference list.
"""

from pathlib import Path
import time

import requests
from lxml import etree

OUT_DIR = Path(__file__).parent
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
HEADERS = {"User-Agent": "BC-Research-Audit/1.0 (reproducible literature check)"}

COMPARISONS = [
    {
        "label": "A. Iranian regional cancer registry & CONCORD survival figures",
        "source_pmc": "PMC7211235",
        "source_kws": ["regional cancer surveillance", "CONCORD", "Malaysia", "95.6"],
        "target_kws": ["provincial disease reconnaissance", "Harmony study", "Malaysia (68%)", "95.6%"],
    },
    {
        "label": "B. Oncotype DX 21-gene assay, RS7 footnote & Lunit SCOPE",
        "source_pmc": "PMC8405682",
        "source_kws": ["paraffin-embedded (FFPE)", "MKI67", "RS7"],
        "target_kws": ["paraffin-inserted (FFPE)", "MKI67", "RS7"],
    },
    {
        "label": "C. H&E staining, IHC limitations & TMA datasets",
        "source_pmc": "PMC7670411",
        "source_kws": ["thinly sectioned onto microscope slides", "IHC staining is expensive", "tissue microarrays (TMAs)"],
        "target_kws": ["delicately segmenting", "magnifying instrument slides", "trauma center"],
    },
]


def txt(el) -> str:
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def fetch_xml(pmcid: str, use_cache: bool = False):
    cache = OUT_DIR / f"{pmcid}.xml"
    if use_cache and cache.exists():
        raw = cache.read_bytes()
    else:
        r = requests.get(
            EFETCH_URL,
            params={"db": "pmc", "id": pmcid, "retmode": "xml"},
            headers=HEADERS,
            timeout=30,
        )
        r.raise_for_status()
        raw = r.content
        if use_cache:
            cache.write_bytes(raw)
        time.sleep(0.4)
    return etree.fromstring(raw, etree.XMLParser(recover=True, huge_tree=True))


def get_meta(root) -> tuple[str, str]:
    title_els = root.xpath(".//article-title")
    doi_els = root.xpath(".//article-meta/article-id[@pub-id-type='doi']")
    title = txt(title_els[0]) if title_els else ""
    doi = txt(doi_els[0]) if doi_els else ""
    return title, doi


def find_paragraphs(root, kws: list[str], min_hits: int = 2, limit: int = 2) -> list[str]:
    scored = []
    for p in root.xpath(".//body//p"):
        pt = txt(p)
        hits = sum(1 for k in kws if k.lower() in pt.lower())
        if hits >= min_hits:
            scored.append((hits, pt))
    scored.sort(key=lambda x: -x[0])
    return [pt for _, pt in scored[:limit]]


def main() -> None:
    target_root = fetch_xml("PMC9778593", use_cache=True)
    t_title, t_doi = get_meta(target_root)
    print(f"TARGET: PMC9778593 | DOI: {t_doi}\n  {t_title}\n")

    for comp in COMPARISONS:
        print("=" * 78)
        print(comp["label"])
        src_root = fetch_xml(comp["source_pmc"], use_cache=False)
        s_title, s_doi = get_meta(src_root)
        print(f"SOURCE: {comp['source_pmc']} | DOI: {s_doi}\n  {s_title}")

        src_paras = find_paragraphs(src_root, comp["source_kws"], min_hits=1, limit=2)
        tgt_paras = find_paragraphs(target_root, comp["target_kws"], min_hits=1, limit=2)

        print("\n--- Earlier Source Paragraph(s) ---")
        for i, sp in enumerate(src_paras, 1):
            print(f"[{i}] {sp[:1000]}")

        print("\n--- Corresponding PMC9778593 Paragraph(s) ---")
        for i, tp in enumerate(tgt_paras, 1):
            print(f"[{i}] {tp[:1000]}")
        print()

    print("=" * 78)
    print("REFERENCE LIST PRESENCE CHECK IN PMC9778593")
    refs = target_root.xpath(".//ref-list/ref")
    checks = [
        ("PMC7211235 (10.1155/2020/1963814)", ["1963814", "10 years cancer registry"]),
        ("PMC8405682 (10.1038/s41598-021-96855-x)", ["s41598-021-96855-x", "lunit"]),
        ("PMC7670411 (10.1038/s41467-020-19334-3)", ["s41467-020-19334-3", "hormonal receptor status"]),
        ("CONCORD study (Allemani)", ["concord", "allemani"]),
    ]
    for label, needles in checks:
        found = [txt(r.find("label")).rstrip(".") for r in refs if any(n in txt(r).lower() for n in needles)]
        print(f"  {label}: found in ref-list? {found or 'No'}")


if __name__ == "__main__":
    main()
