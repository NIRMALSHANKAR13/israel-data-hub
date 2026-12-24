# Israel Data Hub

[![Code License: MIT](https://img.shields.io/badge/Code_License-MIT-blue.svg)](LICENSE)
[![Data License: CC BY 4.0](https://img.shields.io/badge/Data_License-CC_BY_4.0-lightgrey.svg)](LICENSE-DATA.md)
[![Live Portal](https://img.shields.io/badge/Portal-nirmalshankarmani.com-7A1C2E.svg)](https://nirmalshankarmani.com/israel-data-hub/)

Open, reproducible, bilingual (**English & Hebrew**) datasets and automated ETL pipelines covering Israeli polity and elections, demography and migration, economy, trade, labor, housing and localities across 255 local authorities, culture, tourism, defense, innovation, energy, climate, and society.

Maintained by **Nirmalshankar M** (PhD Candidate, Centre for West Asian Studies, Jawaharlal Nehru University, New Delhi) as the public data backbone for the [Israel Data Hub](https://nirmalshankarmani.com/israel-data-hub/) and [Data Lab](https://nirmalshankarmani.com/israel-data-hub/data-lab/).

---

## Thematic Coverage

- **Polity, Governance & Elections:** Longitudinal Knesset ballot returns, turnout, and locality-level mappings across 255 local authorities (paired with GeoJSON boundaries), alongside parliamentary open data and governance indicators.
- **Demography & Migration:** Vital statistics, population groups, fertility, annual and monthly Aliyah by origin, long-term and monthly emigration (incorporating revised CBS 90/275-day thresholds), return migration, retention, and city breakdowns.
- **Economy, Trade & Labor:** Macroeconomic indicators, CPI and policy rates, state budget execution, FDI, bilateral trade flows and HS2 product sectors, high-tech employment and wages, and labor market time series.
- **Culture, Housing, Tourism & Localities:** Municipal socioeconomic clusters and geocoded profiles across 255 authorities; construction area begun and completed, housing prices and rent YoY, dwellings pipeline index, housing cost burden by income decile; national culture expenditure, cinema tickets by district, inbound tourism, departures abroad, and air transport receipts.
- **Defense & Security:** Long-run defense expenditure, armed forces personnel, and arms transfers (1960–2025).
- **Innovation & Digital:** R&D intensity, high-tech exports, patent filings (1980–2025), and internet, broadband, and mobile adoption (1990–2025).
- **Energy, Climate & Resources:** CO₂ emissions, electricity generation, and renewables (1970–2025), alongside water stress, air quality, and land use (1961–2024).
- **Society, Education, Health & Quality of Life:** State-religion and democracy indices, education, health, inequality, and social indicator series.

---

## Upstream Open APIs & Sources

Data is collected programmatically via open APIs and official public releases from:

| Source | Domain |
| :--- | :--- |
| **Israel Central Bureau of Statistics (CBS)** | Demography, migration, vital statistics, housing, construction, tourism, culture, labor, socioeconomic clusters |
| **Central Elections Committee (CEC)** | Knesset election returns by locality |
| **data.gov.il** (incl. Ministry of Aliyah & Integration) | Monthly Aliyah, locality datasets, public datastore tables |
| **The Knesset & Ministry of Finance** | Parliamentary open data and state budget execution |
| **Bank of Israel (SDMX API)** | Policy rates, financial, and macroeconomic indicators |
| **BudgetKey** | Public budget and fiscal data |
| **World Bank Open Data / WDI & WITS** | Cross-domain API series—incorporating compiled series from **SIPRI** (defense & arms transfers), **IMF**, **ILO**, **UNESCO** (R&D & education), **WIPO** (patents), **ITU** (digital & broadband), **WHO** (health), and **FAO** (water & land use) |
| **OECD & UN Comtrade** | Comparative international benchmarks, partner-country and HS2 sector trade flows |
| **Institutional Surveys & Indices** | Public aggregate series including IDI Democracy Index, Hiddush Religion & State Index, and INES |

---

## Repository Structure

```text
israel-data-hub/
├── data/               # Cleaned, harmonized bilingual datasets (CSV / JSON / GeoJSON)
├── scripts/            # Python ETL scripts for API pulls, parsing, and validation
├── .github/workflows/  # Automated data refresh pipelines (GitHub Actions)
├── CITATION.cff        # Machine-readable citation metadata
├── LICENSE             # MIT License (code and scripts)
├── LICENSE-DATA.md     # CC BY 4.0 License (cleaned datasets and docs)
└── README.md           # Project overview and usage guide
```

*(Raw archival source files in `raw/` are excluded via `.gitignore` to keep the repository lightweight and respect upstream distribution terms.)*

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
*(A versioned Zenodo DOI will be added upon the public release.)*

---

## AI Assistance Disclosure

Generative AI tools were used as a technical assistant during the development of this repository—specifically for drafting and refactoring Python ETL scripts, GitHub Actions workflows, interactive frontend code, and documentation formatting.

**No statistical figures, election returns, demographic counts, or survey series were generated or estimated by AI.** All datasets are retrieved programmatically from the official upstream APIs and public releases listed above. The maintainer designed the repository architecture, selected all sources, reviewed the code and outputs, and assumes full scholarly responsibility for the curated data and documentation.

---

## License & Disclaimer

- **Code (`scripts/`, `.github/`):** Licensed under the [MIT License](LICENSE).
- **Curated Datasets & Documentation (`data/`, `README.md`):** Licensed under [CC BY 4.0](LICENSE-DATA.md).
- **Disclaimer:** This is an independent academic open-data project and is not affiliated with any government agency or statistical bureau. Always verify critical figures against official upstream releases.

## Contact & Issues

Found a broken series, schema mismatch, or methodology question? Open a [GitHub Issue](https://github.com/NIRMALSHANKAR13/israel-data-hub/issues) or reach out via [nirmalshankarmani.com/contact/](https://nirmalshankarmani.com/contact/).