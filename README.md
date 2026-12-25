# Israel Data Hub

[![Code License: MIT](https://img.shields.io/badge/Code_License-MIT-blue.svg)](LICENSE)
[![Data License: see LICENSE-DATA](https://img.shields.io/badge/Data_License-see_LICENSE--DATA-lightgrey.svg)](LICENSE-DATA.md)
[![Live Portal](https://img.shields.io/badge/Portal-nirmalshankarmani.com-7A1C2E.svg)](https://nirmalshankarmani.com/israel-data-hub/)

Open, bilingual (**English & Hebrew**) datasets, with the Python scripts that build them, covering Israeli polity and elections, demography and migration, economy, trade, labor, housing and localities for up to 255 local authorities, culture, tourism, defense, innovation, energy, climate, and society.

Maintained by **Nirmalshankar M** (PhD Candidate, Centre for West Asian Studies, Jawaharlal Nehru University, New Delhi) as the public data backbone for the [Israel Data Hub](https://nirmalshankarmani.com/israel-data-hub/) and [Data Lab](https://nirmalshankarmani.com/israel-data-hub/data-lab/).

---

## Thematic Coverage

- **Polity, Governance & Elections:** Longitudinal Knesset ballot returns, turnout, and results for 251 of the 255 local authorities (one map point for each authority, and GeoJSON boundaries for the six districts), alongside parliamentary open data and governance indicators.
- **Demography & Migration:** Vital statistics, population groups, fertility, annual and monthly Aliyah by origin, long-term and monthly emigration (incorporating revised CBS 90/275-day thresholds), return migration, retention, and city breakdowns.
- **Economy, Trade & Labor:** Macroeconomic indicators, CPI and policy rates, state budget execution, FDI, bilateral trade flows and HS2 product sectors, high-tech employment and wages, and labor market time series.
- **Culture, Housing, Tourism & Localities:** Municipal socioeconomic clusters and geocoded profiles across 255 authorities; construction area begun and completed, housing prices and rent YoY, dwellings pipeline index, housing cost burden by income decile; national culture expenditure, cinema tickets by district, inbound tourism, departures abroad, and air transport receipts.
- **Defense & Security:** Long-run defense expenditure, armed forces personnel, and arms transfers (1960–2025).
- **Innovation & Digital:** R&D intensity, high-tech exports, patent filings (1980–2025), and internet, broadband, and mobile adoption (1990–2025).
- **Energy, Climate & Resources:** CO₂ emissions, electricity generation, and renewables (1970–2025), alongside water stress, air quality, and land use (1961–2024).
- **Society, Education, Health & Quality of Life:** V-Dem democracy indices, marriages and divorces by religion, education, health, inequality, and social indicator series.

---

## Upstream Open APIs & Sources

Most tables are pulled from open APIs. Some come from published CBS and Israel Democracy Institute tables, and a few small ones were typed in by hand (`voter_turnout`, `knesset26_results`, `state_budget_allocations`, `cultural_attendance`, the 2025 row of `emigration`, the coalition sizes, and the values in [`scripts/official_overrides.py`](scripts/official_overrides.py)). [`data/datasets.csv`](data/datasets.csv) lists the source, coverage and build script of every table.

Sources:

| Source | Domain |
| :--- | :--- |
| **Israel Central Bureau of Statistics (CBS)** | Demography, migration, vital statistics, housing, construction, tourism, culture, labor, socioeconomic clusters |
| **Central Elections Committee (CEC)** | Knesset election returns, national and by locality |
| **Israel Democracy Institute (IDI)** | Results of the 1949–2013 elections, party names |
| **data.gov.il** (incl. Ministry of Aliyah & Integration) | Monthly Aliyah, locality datasets, public datastore tables |
| **The Knesset & Ministry of Finance** | Parliamentary open data and state budget execution |
| **Bank of Israel (SDMX API)** | Policy rates, financial, and macroeconomic indicators |
| **World Bank Open Data / WDI** | Cross-domain API series, including the OECD average and the countries Israel is compared with—incorporating compiled series from **SIPRI** (defense & arms transfers), **IMF**, **ILO**, **UNESCO** (R&D & education), **WIPO** (patents), **ITU** (digital & broadband), **WHO** (health), and **FAO** (water & land use) |
| **UN Comtrade** | Trade flows by partner country and HS2 sector |
| **V-Dem Institute** (through Our World in Data) | Democracy indices |
| **geoBoundaries, OpenStreetMap contributors, Wikipedia** | District boundaries and locality map points |

---

## Repository Structure

```text
israel-data-hub/
├── data/               # Cleaned, harmonized bilingual datasets (CSV / JSON / GeoJSON)
├── assets/             # Quantitative Studio (JavaScript and CSS used by the Data Lab)
├── scripts/            # Python scripts that build the tables, plus the refresh guard
├── tests/              # Automatic checks on the data, the guard and the statistics
├── docs/               # Codebook, and checksums of archived source files
├── archive/            # Withdrawn tables, kept for the record
├── .github/workflows/  # Data checks on every change; manual data refresh
├── CORRECTIONS.md      # Every known error and what was changed
├── CITATION.cff        # Machine-readable citation metadata
├── LICENSE             # MIT License (code and scripts)
├── LICENSE-DATA.md     # CC BY 4.0 License (cleaned datasets and docs)
└── README.md           # Project overview and usage guide
```

*(Raw archival source files in `raw/` are excluded via `.gitignore` to keep the repository lightweight and respect upstream distribution terms.)*

### Checking and refreshing the data

```bash
pip install -r requirements.txt
python3 tests/test_data.py      # about 11,300 checks on the published tables
python3 tests/test_guard.py     # checks on the refresh guard
python3 tests/test_refresh.py   # checks on the refresh scripts
node tests/test_quant.js        # checks on the statistics
python3 scripts/refresh_pipeline.py --scope cbs_macro --dry-run
```

A refresh keeps the old table whenever the new one loses rows, columns, categories or values, and reports it. The GitHub workflow proposes changes as a pull request; it does not write to `main`.

### Known limits

- `explore_knesset_localities` has no build script in this repository, so it cannot be rebuilt from source yet.
- `labor_force`, and the unemployment rate in `job_vacancies`, start in January 2025, because the CBS series they use starts then.
- In several Social Survey tables, figures by religiosity start in 2016, later than the totals.
- Tables are joined on locality names, not on the numeric CBS code.
- The emigration tables need CBS files that are not in the repository. Their checksums are in [`docs/SOURCE_FILES.md`](docs/SOURCE_FILES.md).
- Party blocs are this project's own classification. See [`docs/CODEBOOK.md`](docs/CODEBOOK.md).

---

## How to Cite

If you use datasets or scripts from this repository in academic work, policy briefs, or journalism, please cite both the **Israel Data Hub** and the relevant upstream agency (e.g., CBS, CEC, or World Bank).

**Chicago:**
> Nirmalshankar M. 2026. *Israel Data Hub: Open Bilingual Datasets on Israeli Politics, Demography, Economy, and Society*. GitHub Repository. https://github.com/NIRMALSHANKAR13/israel-data-hub.

**BibTeX:**
```bibtex
@misc{nirmalshankar2026israeldatahub,
  author       = {Nirmalshankar M},
  title        = {Israel Data Hub: Open Bilingual Datasets on Israeli Politics, Demography, Economy, and Society},
  year         = {2026},
  publisher    = {GitHub},
  howpublished = {\url{https://github.com/NIRMALSHANKAR13/israel-data-hub}},
  note         = {Live portal: https://nirmalshankarmani.com/israel-data-hub/}
}
```
There is no DOI yet. For a fixed version, cite the commit hash or release tag you used.

---

## AI Assistance Disclosure

Generative AI tools were used as a technical assistant during the development of this repository—specifically for drafting and refactoring Python scripts, GitHub Actions workflows, interactive frontend code, data checks, column definitions, and documentation.

**No statistical figures, election returns, demographic counts, or survey series were generated or estimated by AI.** All values come from the sources listed above; where a value was typed in or corrected by hand, this is recorded in `scripts/official_overrides.py` and [`CORRECTIONS.md`](CORRECTIONS.md). The maintainer designed the repository architecture, selected all sources, reviewed the code and outputs, and assumes full scholarly responsibility for the curated data and documentation.

---

## License & Disclaimer

- **Code (`scripts/`, `tests/`, `assets/`, `.github/`, `fetch_demography.py`):** [MIT License](LICENSE).
- **This project's own contribution to the data and documentation:** [CC BY 4.0](LICENSE-DATA.md). The underlying figures stay under the terms of their publishers.
- **Disclaimer:** This is an independent academic open-data project and is not affiliated with any government agency or statistical bureau. Always verify critical figures against official upstream releases.

## Contact & Issues

Corrections are logged in [`CORRECTIONS.md`](CORRECTIONS.md). Found a broken series, schema mismatch, or methodology question? Open a [GitHub Issue](https://github.com/NIRMALSHANKAR13/israel-data-hub/issues) or reach out via [nirmalshankarmani.com/contact/](https://nirmalshankarmani.com/contact/).