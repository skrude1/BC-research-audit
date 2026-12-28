# BC Research Audit — Reproducible Text & Bibliography Check for PMC9778593

Reproducible Python scripts documenting verifiable textual overlaps, automated synonym-substitution artifacts ("tortured phrases"), and bibliographic/table discrepancies in the following published open-access review article:

* **Title:** *Breast Cancer Dataset, Classification and Detection Using Deep Learning*
* **Journal:** *Healthcare* (MDPI), 2022, 10(12), 2395
* **Identifiers:** [`PMC9778593`](https://europepmc.org/article/PMC/9778593) · PMID `36553919` · DOI [`10.3390/healthcare10122395`](https://doi.org/10.3390/healthcare10122395)
* **Authors:** Muhammad Shahid Iqbal, Waqas Ahmad, Roohallah Alizadehsani, Sadiq Hussain, Rizwan Rehman
* **Editorial timeline (from JATS XML `<history>`):** Received `2022-11-13` · Accepted `2022-11-25` (12 calendar days) · Published online `2022-11-29`

> **Scope note:** Everything in this repository reports objectively verifiable observations from public open-access APIs (NCBI E-utilities and OpenAlex). It does not make claims about author intent or allege fabricated experimental data (this is a review article with no original experiments).

---

## Summary of Verifiable Findings

### 1. Automated Synonym-Substitution Artifacts & Style Seams

Several sections of the manuscript (e.g., `1. Introduction p1`, `3.3 p3–p13`, `5. Conclusions`) contain standard academic English with no flagged phrases, while other specific paragraphs contain unusual substitutions affecting medical acronyms, proper study names, and software names:

| Standard Term / Name | Text Printed in `PMC9778593` | Section |
|---|---|---|
| ERs (estrogen receptors) | `trauma centers` / `emergency room tests` | Sec 1 p2, Sec 3.3 p2 |
| CONCORD study | `The Harmony study` | Sec 4 p4 |
| Lunit SCOPE | `Lunit Extension` | Sec 2 p2 |
| CAMELYON16 Grand Challenge | `Camelyon Amazing Test 2016` | Sec 3.4 p2 |
| *npj Breast Cancer* | `Nature database, bosom malignant growth` | Sec 3.3 p1 |
| lymph node / involvement | `lymph hub` / `lymph hub contribution` | Sec 2 p2, Sec 4 p4 |
| lung cancer | `cellular breakdowns in the lungs` | Sec 2 p3 |
| breast cancer | `bosom disease` / `malignant bosom growth` | Sec 2 p2–p3, Sec 3.3 p1, Sec 4 p2–p4 |
| developing countries | `agricultural nations` | Sec 4 p3 |
| 5-year net survival rate | `5-year net endurance rate` | Sec 4 p4 |
| paraffin-embedded / permanent tissue | `paraffin-inserted` / `super-durable tissue` | Sec 2 p2 |
| cancer registries … prevention efforts | `Disease libraries … anticipation endeavors` | Sec 4 p4 |

### 2. Side-by-Side Textual Overlaps With Three Earlier Open-Access Papers

Running `compare_sources.py` compares `PMC9778593` directly against three earlier open-access articles:

1. **`PMC7211235`** ([`10.1155/2020/1963814`](https://doi.org/10.1155/2020/1963814), 2020) — **not listed anywhere in `PMC9778593`'s reference list** (and neither is the `CONCORD` study):
   * Earlier source: *"based on the data from **our regional cancer surveillance system**... A relatively better breast cancer-specific survival proportions and mortality rates in the area were observed compared to the overall breast cancer-specific survival proportions in the country."*
   * `PMC9778593` (Sec 4 p2): *"Information obtained from **our provincial disease reconnaissance framework** revealed the status of breast cancer growth endurance and mortality rate in northwestern Iran [99]."* (None of the five listed authors report an affiliation in Iran.)
   * Earlier source: *"The **CONCORD** study reported that the **5-year net survival** ... **81–86 percent** ... **Malaysia (68 percent), India (60 percent), Mongolia (57 percent), and South Africa (53 percent)** ... **95.6, 80.8, and 69.5 percent**, respectively."*
   * `PMC9778593` (Sec 4 p4): *"The **Harmony** study indicates that the **5-year net endurance rate** ... **81–86%** ... **Malaysia (68%), India (60%), Mongolia (57%), and South Africa (53%)** ... **95.6%, 80.8%, and 69.5%**, respectively [111]."*
2. **`PMC8405682`** (*Scientific Reports*, 2021, [`10.1038/s41598-021-96855-x`](https://doi.org/10.1038/s41598-021-96855-x)) — listed as ref `[49]` in Sec 3.3, **not cited in Sec 2 p2** where the matching text appears (ref `[25]` is cited instead, a 2002 *Modern Pathology* RT-PCR fixation-duration study):
   * Earlier source: *"...the mitotic count is associated with the **RS7**, a comprehensive pathological examination of mitosis and other cell–cell interactions..."* (footnote superscript `7` attached to `RS`)
   * `PMC9778593` (Sec 2 p2): *"...and that the mitotic count is linked to the **RS7**, a careful obsessive evaluation of mitosis and other cell-cell collaborations includes the **RS7**."*
3. **`PMC7670411`** (*Nature Communications*, 2020, [`10.1038/s41467-020-19334-3`](https://doi.org/10.1038/s41467-020-19334-3)) — listed as ref `[61]` in Table 2/3, **not cited in Sec 1 p2** where the matching text appears:
   * Earlier source: *"a patient's **sample** is **thinly sectioned onto microscope slides for staining** ... **IHC staining is expensive and time-consuming** ... **single-center datasets of tissue microarrays (TMAs)**."*
   * `PMC9778593` (Sec 1 p2): *"After **delicately segmenting** a patient's **example** onto **magnifying instrument slides for staining** ... **IHC staining is both time-consuming and expensive** ... **single-focus tissue microarray datasets (TMAs)** [11]."*

### 3. Bibliography Audit (142 References)

Running `audit_references.py` checks all 142 references parsed from `PMC9778593.xml` and queries OpenAlex for DOI existence and retraction status:

* **OpenAlex check:** `110 / 111` DOIs matched (`1` unmatched is a `medRxiv` preprint string with a `v1` suffix), **0 retracted references** found.
* **Coauthor self-citations:** **17 / 142 (12.0%)** match listed coauthors (primarily Roohallah Alizadehsani and Sadiq Hussain), including multiple off-topic citations:
  * `[38]` *A knowledge discovery in motion sickness* — cited for *"automated diagnosis of diseases such as breast cancer [37,38]."*
  * `[37]` *Automatic Myocarditis Diagnosis* — cited for breast cancer diagnosis.
  * `[122]` *Analysis of driver performance...* — cited immediately after `XGBoost` (`"utilized XGBoost [122]"`).
  * `[32]`, `[75]`, `[76]` (COVID-19), `[39]` (epileptic seizures), `[40]` (wearable devices), `[69]`, `[70]`, `[71]`, `[77]`, `[135]`, `[137]` (cardiac/coronary-artery studies).
* **Grossly mismatched citations in Sec 2 and Sec 4:**
  * `[26]` *The consensus molecular subtypes of colorectal cancer* (*Nat. Med.*, 2015) — cited for breast carcinoma being the most common malignancy in women.
  * `[96]` *Projections on the number of individuals with atrial fibrillation in the European Union, from 2000 to 2060* (*Eur. Heart J.*, 2013) — cited for breast cancer survival projections (2020–2040).
  * `[108]` *Training region-based object detectors with online hard example mining* (*CVPR 2016*) — cited for global CONCORD 5-year breast cancer survival rates.
  * `[111]` *Visualization and analysis of gene expression in tissue sections by spatial transcriptomics* (*Science*, 2016) — cited for Iran's 1-, 3-, and 5-year breast cancer survival rates.
  * `[112–116]` spatial RNA profiling / transcriptomics papers and CellProfiler software — cited for treatment modalities and breast cancer survival in Iran.
  * `[118]` *Deep residual learning for image recognition* (ResNet, *CVPR 2016*) — cited for tumor size, lymph node involvement, and socioeconomic factors affecting breast cancer survival.

### 4. Table & Figure Observations

* **Table 1** (20 rows): 5 different dataset rows link to the same generic `https://data.world/datasets/breast-cancer` page; `Atp5b In Breast Cancer` appears twice with identical links; `Breakhis` appears twice.
* **Table 2**: Lists dataset/challenge names in the `Approach` column (`CBIS-DDSM` for `[50]`, `ICIAR` for `[48]`) and lists `CCN` and `50%` accuracy for `Lunit SCOPE` (`[49]`).
* **Table 3** (open-source code links): Links `[49]` (`Lunit SCOPE`) to `github.com/huiqu18/GeneMutationFromHE`, and links `[42]` (Lotter et al., *Nat. Med.*) to three unrelated repositories (`py-wsi`, `AttentionDeepMIL`, `Cutout`).
* **Figures 2–10**: Figure captions do not include source attribution or license notes despite depicting models from other cited studies.

---

## Reproducing the Audit

```bash
pip install -r requirements.txt

# 1. Download PMC9778593.xml, dump full text/tables/captions, and report phrase counts
python audit_text.py

# 2. Audit all 142 references (self-citations, off-topic matches, OpenAlex DOI/retraction check)
python audit_references.py

# 3. Print side-by-side passages from PMC7211235, PMC8405682, and PMC7670411
python compare_sources.py
```

On Windows PowerShell, set `$env:PYTHONIOENCODING='utf-8'` before running if your console defaults to a non-UTF-8 codepage.

Generated caches (`*.xml`, `*.json`, `pmc9778593_dump.txt`) are excluded by `.gitignore` and recreated automatically on demand.
