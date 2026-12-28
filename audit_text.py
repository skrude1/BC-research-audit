"""Full-text structure and synonym-substitution ("tortured phrase") audit for PMC9778593.

Fetches the full-text JATS XML for PMC9778593 (DOI: 10.3390/healthcare10122395)
from NCBI E-utilities if not already cached locally, dumps a readable structured
transcript to pmc9778593_dump.txt, and reports section-by-section counts of
suspected automated synonym-substitution artifacts alongside standard terms.
"""

import re
from pathlib import Path

import requests
from lxml import etree

OUT_DIR = Path(__file__).parent
XML_PATH = OUT_DIR / "PMC9778593.xml"
DUMP_PATH = OUT_DIR / "pmc9778593_dump.txt"

PMCID = "PMC9778593"
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
HEADERS = {"User-Agent": "BC-Research-Audit/1.0 (reproducible literature check)"}

STRICT_TORTURED = [
    ("bosom disease", r"\bbosom disease\b"),
    ("malignant bosom growth", r"malignant bosom growth"),
    ("bosom", r"\bbosom\b"),
    ("cellular breakdowns in the lungs", r"cellular breakdowns? in the lungs"),
    ("malignant growth", r"malignant growth"),
    ("hereditary transformations", r"hereditary transformations?"),
    ("metastatic infections", r"metastatic infections?"),
    ("profound learning", r"profound learning"),
    ("profound neural", r"profound neural"),
    ("counterfeit", r"\bcounterfeit\b"),
    ("irregular timberland", r"irregular timberland"),
    ("arbitrary backwoods", r"arbitrary backwoods"),
    ("arbitrary woodland", r"arbitrary woodland"),
    ("affectability", r"\baffectability\b"),
    ("explicitness", r"\bexplicitness\b"),
    ("brain network", r"\bbrain networks?\b"),
    ("convolutional brain", r"convolutional brain"),
    ("bolster vector", r"bolster vector"),
    ("guileless bayes", r"guileless bayes"),
    ("calculated relapse", r"calculated relapse"),
    ("colossal information", r"colossal information"),
    ("informational index", r"informational index|informational collection"),
    ("picture grouping/order", r"picture (?:grouping|order|arrangement)"),
    ("trauma center(s)", r"\btrauma centers?\b"),
    ("emergency room", r"\bemergency room\b"),
    ("harmony study", r"\bharmony study\b"),
    ("lunit extension", r"\blunit extension\b"),
    ("camelyon amazing test", r"camelyon amazing test"),
    ("lymph hub", r"\blymph hub\b"),
    ("paraffin-inserted", r"paraffin-inserted"),
    ("super-durable tissue", r"super-durable tissue"),
    ("agricultural nations", r"agricultural nations"),
    ("endurance rate(s)", r"\bendurance rates?\b"),
    ("disease libraries", r"disease libraries"),
]

NORMAL_TERMS = [
    ("breast cancer", r"\bbreast cancer\b"),
    ("lung cancer", r"\blung cancer\b"),
    ("deep learning", r"\bdeep learning\b"),
    ("genetic mutation", r"\bgenetic mutations?\b"),
    ("classification", r"\bclassification\b"),
    ("accuracy", r"\baccuracy\b"),
    ("sensitivity", r"\bsensitivity\b"),
    ("specificity", r"\bspecificity\b"),
    ("neural network", r"\bneural networks?\b"),
    ("dataset", r"\bdatasets?\b"),
    ("malignancy", r"\bmalignanc(?:y|ies)\b"),
]


def txt(el) -> str:
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def txt_with_refs(el) -> str:
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip() if el is not None else ""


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


def main() -> None:
    ensure_xml()
    print(f"Loaded XML: {XML_PATH.name} ({XML_PATH.stat().st_size} bytes)")

    root = etree.fromstring(XML_PATH.read_bytes(), etree.XMLParser(recover=True, huge_tree=True))
    art = root.xpath(".//article")[0]

    lines = []
    lines.append("=== METADATA ===")
    lines.append("Title: " + txt(art.find(".//article-title")))
    lines.append("Journal: " + txt(art.find(".//journal-title")))
    lines.append("Article type: " + str(art.get("article-type")))
    for aid in art.xpath(".//article-meta/article-id"):
        lines.append(f"ID ({aid.get('pub-id-type')}): {txt(aid)}")

    lines.append("\n=== HISTORY DATES ===")
    for d in art.xpath(".//article-meta/history/date"):
        lines.append(f"  {d.get('date-type')}: {txt(d.find('year'))}-{txt(d.find('month'))}-{txt(d.find('day'))}")
    for pd in art.xpath(".//article-meta/pub-date"):
        lines.append(f"  pub-date ({pd.get('pub-type')}): {txt(pd.find('year'))}-{txt(pd.find('month'))}-{txt(pd.find('day'))}")

    lines.append("\n=== AUTHORS & AFFILIATIONS ===")
    for c in art.xpath(".//contrib-group/contrib[@contrib-type='author']"):
        name = f"{txt(c.find('.//given-names'))} {txt(c.find('.//surname'))}"
        xrefs = [txt(x) for x in c.xpath("./xref[@ref-type='aff']")]
        lines.append(f"  {name} (aff={xrefs})")
    for aff in art.xpath(".//aff"):
        lines.append(f"  AFF [{aff.get('id')}]: {txt(aff)}")

    lines.append("\n=== ABSTRACT ===")
    lines.append(txt_with_refs(art.find(".//abstract")))

    lines.append("\n=== BODY SECTIONS ===")
    section_stats = []
    flagged_paragraphs = []

    def walk_sec(sec, depth: int = 0) -> None:
        st = txt(sec.find("title"))
        sec_text_parts = []
        p_idx = 0
        for child in sec:
            if child.tag == "p":
                p_idx += 1
                pt = txt_with_refs(child)
                sec_text_parts.append(pt)
                lines.append(f"\n[{'  ' * depth}{st} | p{p_idx}]")
                lines.append(pt)

                hits = []
                for name, pat in STRICT_TORTURED:
                    matches = re.findall(pat, pt, re.IGNORECASE)
                    if matches:
                        hits.append(f"{name}({len(matches)})")
                if hits:
                    refs = [txt(x) for x in child.xpath(".//xref[@ref-type='bibr']")]
                    flagged_paragraphs.append({
                        "section": st,
                        "paragraph": f"p{p_idx}",
                        "hits": hits,
                        "refs": refs,
                        "text": pt,
                    })
            elif child.tag == "sec":
                walk_sec(child, depth + 1)

        joined = " ".join(sec_text_parts)
        if joined.strip():
            t_counts = {n: len(re.findall(p, joined, re.IGNORECASE)) for n, p in STRICT_TORTURED}
            t_counts = {k: v for k, v in t_counts.items() if v > 0}
            n_counts = {n: len(re.findall(p, joined, re.IGNORECASE)) for n, p in NORMAL_TERMS}
            n_counts = {k: v for k, v in n_counts.items() if v > 0}
            section_stats.append({
                "section": st,
                "words": len(joined.split()),
                "tortured": t_counts,
                "normal": n_counts,
            })

    for top_sec in art.xpath("./body/sec"):
        walk_sec(top_sec)

    lines.append("\n=== TABLES ===")
    for tw in art.xpath(".//table-wrap"):
        lines.append(f"\n--- {txt(tw.find('label'))}: {txt(tw.find('caption'))} ---")
        tbl = tw.find(".//table")
        if tbl is not None:
            for tr in tbl.xpath(".//tr"):
                cells = [txt(c) for c in (tr.findall("th") + tr.findall("td"))]
                lines.append(" | ".join(cells))
        for fn in tw.xpath(".//fn"):
            lines.append("  FN: " + txt(fn))

    lines.append("\n=== FIGURES ===")
    for fig in art.xpath(".//fig"):
        lab = txt(fig.find("label"))
        cap = txt(fig.find("caption"))
        lines.append(f"  {lab}: {cap}")

    DUMP_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved full dump to {DUMP_PATH.name} ({len(lines)} lines)")

    print("\n=== EDITORIAL TIMELINE ===")
    for d in art.xpath(".//article-meta/history/date"):
        print(f"  {d.get('date-type')}: {txt(d.find('year'))}-{txt(d.find('month'))}-{txt(d.find('day'))}")
    for pd in art.xpath(".//article-meta/pub-date"):
        print(f"  pub-date ({pd.get('pub-type')}): {txt(pd.find('year'))}-{txt(pd.find('month'))}-{txt(pd.find('day'))}")

    print("\n=== SECTION-BY-SECTION SUSPECTED ARTIFACTS vs STANDARD TERMS ===")
    for s in section_stats:
        print(f"  [{s['section']}] ({s['words']} words)")
        print(f"    FLAGGED:  {s['tortured']}")
        print(f"    STANDARD: {s['normal']}")

    abs_txt = txt(art.find(".//abstract"))
    abs_hits = {n: len(re.findall(p, abs_txt, re.IGNORECASE)) for n, p in STRICT_TORTURED}
    abs_hits = {k: v for k, v in abs_hits.items() if v > 0}
    print("\n=== ABSTRACT FLAGGED HITS ===", abs_hits)

    print(f"\n=== PARAGRAPHS WITH FLAGGED PHRASES ({len(flagged_paragraphs)}) ===")
    for fp in flagged_paragraphs:
        print(f"\n[{fp['section']} | {fp['paragraph']}] HITS={fp['hits']} REFS={fp['refs']}")
        print(fp["text"])


if __name__ == "__main__":
    main()
