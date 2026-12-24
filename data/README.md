# Data Dictionary & Schema Conventions (`data/`)

This folder holds the cleaned, harmonized, bilingual (**English & Hebrew**) datasets powering the [Israel Data Hub](https://nirmalshankarmani.com/israel-data-hub/) and [Data Lab](https://nirmalshankarmani.com/israel-data-hub/data-lab/). GitHub displays this guide automatically when browsing `data/`.

---

## 1. File Formats & Naming Conventions

- **Tabular Time Series & Cross-Sections (`.csv`):** UTF-8 encoded, comma-delimited tables ready for Python (`pandas`), R, Stata, or Excel.
- **Structured Metadata & Web Bundles (`.json`):** Pre-structured series and catalog indices consumed by the interactive Apache ECharts dashboards.
- **Spatial Boundaries (`.geojson`):** WGS84 (`EPSG:4326`) polygon and coordinate layers aligned to Israeli local authorities.
- **Language Suffixes:** Where separate language editions exist, `_en` denotes English labels and `_he` denotes Hebrew labels; otherwise, bilingual locality tables include parallel English and Hebrew name columns.

> **Opening Hebrew CSVs in Microsoft Excel:** Double-clicking a UTF-8 CSV in Excel can garble Hebrew characters. Instead, open a blank workbook and use **Data → From Text/CSV → File Origin: `65001: Unicode (UTF-8)`**.

---

## 2. Geographic & Locality Identifiers

- **255 Local Authorities:** Municipal and locality-level datasets (elections, socioeconomic clusters, housing, and demographic profiles) are standardized across Israel's **255 local authorities** (municipalities, local councils, and regional councils).
- **CBS Municipal Symbol (`semel` / locality code):** Official numeric codes issued by the Israel Central Bureau of Statistics (CBS) serve as the primary join key across electoral, socioeconomic, and GeoJSON files—always join on the numeric locality code rather than English transliterations, which vary across agencies.

---

## 3. Values, Missing Data & Methodological Notes

- **Missing Values vs. Zeros:**
  - `NaN` or an empty cell means data was **not reported, not applicable, or suppressed** by the upstream agency for that period or locality.
  - `0` represents an **observed zero** (e.g., zero votes cast or zero recorded events). Do not impute blank cells as zero without checking the upstream series notes.
- **Dates & Frequencies:** Annual series use four-digit calendar years (`YYYY`); monthly series follow `YYYY-MM` (ISO 8601).
- **Emigration Methodology Break:** Long-term and monthly Israeli emigration tables incorporate the **revised CBS 90/275-day residency thresholds** rather than legacy continuous-year definitions. Avoid splicing pre- and post-revision figures without noting the methodological change.
- **Trade Classifications:** Sectoral trade series follow Harmonized System 2-digit (**HS2**) product codes sourced from UN Comtrade / WITS.
- **International Benchmarks:** Cross-domain macro, defense, innovation, health, education, and climate series retrieved via the World Bank WDI API retain the underlying definitions of their originating partner agencies (**SIPRI**, **IMF**, **ILO**, **UNESCO**, **WIPO**, **ITU**, **WHO**, **FAO**).

---

## 4. Reproducibility & Archival Scope

- **No Raw Proprietary Files:** Unprocessed source dumps and restricted survey microdata are excluded from this repository (`.gitignore`d under `raw/`). Every table in `data/` is generated reproducibly by the ETL scripts in [`../scripts/`](../scripts/) and refreshed via `.github/workflows/`.
- **Licensing & Attribution:** Curated datasets and documentation in `data/` are licensed under **[CC BY 4.0](../LICENSE-DATA.md)**. Underlying raw statistics remain subject to the attribution terms of their respective upstream publishers listed in the root [`README.md`](../README.md).