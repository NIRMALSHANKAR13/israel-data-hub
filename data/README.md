# Data Dictionary & Schema Conventions (`data/`)

This folder holds the cleaned, harmonized, bilingual (**English & Hebrew**) datasets powering the [Israel Data Hub](https://nirmalshankarmani.com/israel-data-hub/) and [Data Lab](https://nirmalshankarmani.com/israel-data-hub/data-lab/). GitHub displays this guide automatically when browsing `data/`.

---

## 1. File Formats & Naming Conventions

- **Tabular Time Series & Cross-Sections (`.csv`):** UTF-8 encoded, comma-delimited tables ready for Python (`pandas`), R, Stata, or Excel.
- **Structured Metadata & Web Bundles (`.json`):** Pre-structured series and catalog indices consumed by the interactive Apache ECharts dashboards.
- **Spatial files:** `israel_districts.geojson` holds the boundaries of the six districts (WGS84, `EPSG:4326`). `localities_coords.json` holds one map point per local authority, not a boundary.
- **Index:** [`datasets.csv`](datasets.csv) lists every table with its source, coverage, size, build script and notes.
- **Column definitions:** [`columns.csv`](columns.csv) says what every column of every table means, in English, with its unit and source series. `origin` is `label` (names the row), `published` (as the source gives it, apart from rounding or units), `calculated` (worked out by this project) or `classified` (a grouping chosen by this project). `to_confirm` marks open questions. If you change a heading or add a table, change this file too; the tests check that they match.
- **Language Suffixes:** Where separate language editions exist, `_en` denotes English labels and `_he` denotes Hebrew labels; the two all-elections files (`knesset_all_lists_1949_2026.csv`, `knesset_threshold_summary_1949_2026.csv`) hold both languages or none. Both start in 2015; the file names are kept so that existing links still work.

> **Opening Hebrew CSVs in Microsoft Excel:** Double-clicking a UTF-8 CSV in Excel can garble Hebrew characters. Instead, open a blank workbook and use **Data → From Text/CSV → File Origin: `65001: Unicode (UTF-8)`**.

---

## 2. Geographic & Locality Identifiers

- **255 Local Authorities:** `explore_localities_255` covers all **255 local authorities**: 79 municipalities, 122 local councils and 54 regional councils. The election table `explore_knesset_localities` covers 251 of them (250 in 2013 and 2015, 246 in 2009); Bustan El-Marj, Emeq Lod, Mazkeret Batya and Ofaqim are missing.
- **Joining locality tables:** the tables do not carry the numeric CBS locality code (`semel`). They join on the exact English or Hebrew name used in `explore_localities_255`. English spellings differ between agencies, and `major_cities` tables use other spellings (for example Herzliya and Herzliyya), so check unmatched names.

---

## 3. Values, Missing Data & Methodological Notes

- **Missing Values vs. Zeros:**
  - `NaN` or an empty cell means data was **not reported, not applicable, or suppressed** by the upstream agency for that period or locality.
  - `0` represents an **observed zero** (e.g., zero votes cast or zero recorded events). Do not impute blank cells as zero without checking the upstream series notes.
- **Dates & Frequencies:** Annual series use four-digit calendar years (`YYYY`); monthly series follow `YYYY-MM` (ISO 8601).
- **Emigration Methodology Break:** Long-term and monthly Israeli emigration tables incorporate the **revised CBS 275/90-day definition** rather than legacy continuous-year definitions. Avoid splicing pre- and post-revision figures without noting the methodological change.
- **Two immigration counts:** `aliyah_annual`, `aliyah_monthly` and `aliyah_by_origin` are from the Ministry of Aliyah and Integration. `lab_aliyah_waves_annual` and `explore_aliyah_waves` are from the CBS. The totals differ because the two bodies treat immigrating citizens and tourists who changed status differently. Do not mix them.
- **Immigration by continent:** the CBS counted the Asian republics of the former USSR in Europe until 1995 and in Asia from 1996.
- **Marriages and divorces:** from 2006 the totals include cases outside the four religious groups, so the groups add up to less than the total.
- **Annual averages (`lab_*_annual`)** include complete calendar years only.
- **Trade Classifications:** Sectoral trade series follow Harmonized System 2-digit (**HS2**) product codes sourced from UN Comtrade.
- **International Benchmarks:** Cross-domain macro, defense, innovation, health, education, and climate series retrieved via the World Bank WDI API retain the underlying definitions of their originating partner agencies (**SIPRI**, **IMF**, **ILO**, **UNESCO**, **WIPO**, **ITU**, **WHO**, **FAO**).

---

## 4. Reproducibility & Archival Scope

- **No Raw Proprietary Files:** Unprocessed source dumps and restricted survey microdata are excluded from this repository (`.gitignore`d under `raw/`). Almost every table has a build script in [`../scripts/`](../scripts/), named in `datasets.csv`. The exceptions are `explore_knesset_localities` (no script here) and a few small tables whose values are typed into their script. Values that replace an upstream error are in [`../scripts/official_overrides.py`](../scripts/official_overrides.py).
- **Licensing & Attribution:** This project's own contribution is under **[CC BY 4.0](../LICENSE-DATA.md)**. Underlying raw statistics remain subject to the attribution terms of their respective upstream publishers listed in the root [`README.md`](../README.md).