# Corrections

Errors found in published tables and what was done about them. Newest first. If you used one of these tables before the date shown, check your figures again.

## 30 December 2026

### Withdrawn: party results of the 1949–2013 elections

The votes, vote shares and seats of each list in the 1st–19th Knesset elections were read from the website of the Israel Democracy Institute, whose terms ask for written permission. Permission has been requested. Until it is given, these years are left out of `knesset_all_elections`, `knesset_all_lists_1949_2026`, `knesset_threshold_summary_1949_2026`, `explore_knesset_all_lists`, `explore_knesset_blocs`, `lab_knesset_blocs_coalition` and `wasted_votes_threshold`. These tables now start in 2015 and use the Central Elections Committee and data.gov.il only. Turnout, valid votes and the threshold since 1949 (`voter_turnout`) and the opening-day figures from the Knesset's open data (`knesset_fragmentation`) are not affected.

### Corrected at the same time

- `knesset_all_lists_1949_2026`, `explore_knesset_all_lists`: three small lists had the English name of another list with the same number of votes: New Order and Olam Hadash (New World), shown as "HaBrit HaMeshutefet" (2020) and "Biblical Bloc Party" (2021), and Shema (2021), shown as "The Israelis". The English names of all 127 small lists of 2015–2022 are now this project's own translations of the committee's Hebrew names.
- `knesset_all_elections`: vote shares have two decimals in every election, and a party has one name throughout (for example Yisrael Beiteinu, Labor, Joint List). The 2026 vote counts were rounded to ten thousand and are now given in full. No seat changed.

## 26 December 2026

First data refresh since version 2.16.0, and corrections to text and refresh scripts.

- `lab_aliyah_waves_annual`, `explore_aliyah_waves`: the 2020–2022 figures entered on 24 December came from the 2023 Statistical Abstract. They are replaced by those in the current CBS Table 2.35. Totals: 19,676 to 19,714 (2020), 25,497 to 25,496 (2021) and 74,714 to 74,807 (2022). With 2023 and 2024 they add up to the CBS total for 2020–2024 (197,154), which the earlier figures did not.
- Routine changes at the sources: `explore_trade_bilateral` (none larger than $0.01 million), the December 2026 exchange rates (the month is not over) and the number of bills tabled in the 11th Knesset (992 to 997).
- `README.md`, `LICENSE-DATA.md` and `CITATION.cff` named the OECD as a source, and `README.md` and `data/README.md` named WITS. No table uses either. The OECD comparison figures come from the World Bank.
- The website described the labor force chart as covering 2012–2026. `labor_force` starts in January 2025, and so does the unemployment rate in `job_vacancies`. The page text and the notes in `data/datasets.csv` now say so.
- The website said that attainment in `education_higher_religiosity` rose in every group. Among secular Jews it fell, from 70.6% in 2016 to 66.7% in 2024. The page text is corrected.
- Refresh scripts: a test run on 25 December rejected three steps, so nothing was published from it. (1) The trade sector table was checked before its HS ranges were added to the names. (2) `divorces_by_religion` and `trust_judiciary_religiosity` were first written in a wrong version that a later script replaced; now only the right version is written. (3) CBS answers arrived with years missing in `marriages_by_religion` and `health_expenditure`. Each series in the society tables is now requested on its own and requested again while years are missing (`scripts/cbs_series.py`).

## 25 December 2026

Labels, groups and definitions. No published figure changed.

- `explore_knesset_localities`, Locality Type: regrouped by a written rule (`docs/CODEBOOK.md`, `scripts/build_locality_types.py`). Before, 47 regional councils were in "Secular / Core Center" wherever they were, among them Shomeron, Gush Ezyon and Har Hevron. "Secular / Core Center" and "Periphery (Jewish/Mixed)" are replaced by three groups based on official districts. "FSU Strongholds" is now "High-Immigration Towns", because it counts immigrants from every country, and "Haredi Localities" is now "High Haredi Vote", because it is based on votes. No vote, turnout or ballot figure changed. A Data Lab link saved with one of the old types may open another type.
- `explore_knesset_parties_k18_k26.json`: added the lists that were counted in the Religious Zionism column but missing here: The Jewish Home (2022), Otzma Yehudit (2019 September and 2020) and Otzma LeYisrael (2013). Each share is the column minus the list already shown.
- Definitions completed from the sources: constant-price wages are in January 2011 prices; the vacancy rate is unfilled jobs divided by filled and unfilled jobs together, in businesses with five or more employee jobs; the trust question is quoted in `docs/CODEBOOK.md`.
- `wb_arms_security_trade`: the headings of the arms columns said "USD M". SIPRI trend-indicator values measure the volume of weapons delivered, not money. They now say "Millions".
- `explore_knesset_localities_he`: the filter "all authorities" said 255. The table covers 251 at most.

## 24 December 2026 (version 2.16.0)

### Values corrected

| Table | What was wrong | What changed | Source of the correct value |
|---|---|---|---|
| `vital_statistics` | Births in 2004 and 2005 repeated the 2007 and 2008 figures (151,679 and 156,923). The CBS series API carries this error. Marriages and divorces were empty for 2004–2012, and the 2003 totals were wrong. | Births: 145,207 (2004) and 143,913 (2005). Natural increase recalculated. Marriages and divorces filled for 2003–2012. | CBS Statistical Abstract 2024, Table 2.29 |
| `marriages_by_religion`, `divorces_by_religion` | Totals, Jews and Muslims were empty for 2004–2012 and wrong for 2003. | Filled or replaced for 2003–2012. | CBS Table 2.29 |
| `lab_aliyah_waves_annual`, `explore_aliyah_waves` | The row "2020" held the total for 2020–2024 (197,154). 2021 and 2022 were missing. | 2020: 19,676. 2021: 25,497. 2022: 74,714. | CBS Statistical Abstract 2023, Table 2.53 |
| `culture_expenditure_financing` | Four sector columns showed 100.0 in 2006–2016, 2018 and 2019. The CBS series mix amounts with percentages. | Amounts kept for 2017 and 2020–2023. The missing sector in 2018 and in 2019 is the total minus the other three. 2006–2016 left blank. | CBS series 621623 and the sector series; the amounts add up to the total in every year kept |
| `knesset_all_lists_1949_2026`, `knesset_threshold_summary_1949_2026`, `knesset_all_elections`, `explore_knesset_all_lists`, `wasted_votes_threshold` | Ten vote counts were misprinted on the web pages they were read from. The largest: Rafi in 1965 had 42,654 votes instead of 95,328. | All ten corrected (list below). The Gallagher index for 1965 falls from 3.52 to 1.16 and the effective number of parties rises from 4.61 to 4.92. | These tables now start in 2015 (see 30 December 2026). List votes then added up to the official valid votes in every election from 1951 to 2013. |
| `voter_turnout`, `knesset_threshold_summary_1949_2026` | Turnout in 1961 (83.0) and 2003 (68.9), the 1949 threshold (1.0), and some eligible or valid vote totals disagreed between tables. | 1961: 81.6. 2003: 67.8. 1949 threshold: 0.83. The two tables now agree. | CBS Table 27.2, IDI, Central Elections Committee |
| `lab_knesset_blocs_coalition` | The 26th Knesset coalition was given as 58 seats, which is the number of votes for the government. | 54 seats, margin −7. | Press reports, 10–13 December 2026 |
| `explore_localities_255` | All 79 municipalities, including Jerusalem and Tel Aviv, were labelled "Regional Council". | Labelled "Municipality (City)". | CBS municipal status codes |
| `localities_coords.json` | Shomeron was placed in Jerusalem and El'ad south of Lod. Qiryat Motzkin and Qiryat Bialik shared one point. | Four points corrected. | GeoNames, Wikipedia |
| `population_by_group` | Foreigners in 2020 shown as 0.0; column heading misspelled "Forigners". | Blank; "Foreigners". | CBS did not publish the figure |
| Several Knesset tables | The 8th Knesset was labelled 1974 in some tables and 1973 in others. | 1973 (the election year) everywhere. | |

Vote counts corrected: 1959 Herut 138,599 → 130,515 and Progress and Work 3,561 → 4,651; 1965 Rafi 42,654 → 95,328 and Cooperation and Brotherhood 16,034 → 16,464; 1984 Progressive List for Peace 38,102 → 38,012; 1988 Tehiya 70,370 → 70,730 and Silent Power 1,574 → 1,579; 1992 Tzomet 165,366 → 166,366; 1996 Meretz 226,775 → 226,275 and Men's Rights in the Family 2,388 → 2,338.

### Data lost in automatic refreshes and restored

| Table | What happened |
|---|---|
| `wages_hightech` | The refresh of 24 December 2026 emptied the real-wage column (177 months). Restored. |
| `explore_trade_partners`, `explore_trade_sectors` | The refresh of 22 December 2026 dropped the 569 Trade Balance rows. Recalculated. |

### Withdrawn

| Table | Reason |
|---|---|
| `explore_trade_hs4` | The free UN Comtrade preview returned only part of the product list, so totals and rankings were wrong. |
| `lab_boi_monetary_monthly` | The three series were never identified and take negative values. |

The files are in `archive/withdrawn-2026-12/`.

### Labels and descriptions

- Immigration tables from the Ministry of Aliyah and Integration were credited to the CBS.
- `explore_knesset_localities` was described as covering 255 authorities. It covers 251.
- `emigration_origin` and `emigration_retention` cover Jews and Others only. The titles now say so.
- The break in `population_by_group` in 2023, calculated columns and other limits are described in `data/datasets.csv`.
- `lab_cities_knesset25` called the two camps of 2022 "Right-Religious" and "Center-Left". They are now named as the Netanyahu camp and its opponents, because Yisrael Beiteinu is in the second.
- Annual averages (`lab_*_annual`) no longer include the unfinished year 2026.

### Quantitative Studio

- Lags, differences, year-on-year changes and moving averages follow the calendar. Before, a gap such as 1995–2003 counted as one year.
- p-values for time series use Newey–West errors. Significance stars are hidden when the Durbin–Watson statistic is below 1.5.
- A new figure shows the correlation of period-to-period changes, which reveals series that only share a trend.

### Known and not yet corrected

- Deaths in 2004: the CBS API gives 37,776 and the printed Table 2.29 gives 37,938. The API value is kept.
- 1949 election: the list votes add up to 434,677, seven fewer than the official total.
- Immigration in 1982: the CBS table prints 85.7% for Europe and America, but the counts in the same row give 81.7%. The printed value is kept.
- Divorces in 1995: the four groups add up to 9,410, eight more than the CBS total of 9,402.
- Bills: `knesset_legislation` and `lab_knesset_bills_odata` give slightly different totals for the 2nd to 14th Knesset (for example 337 and 350 for the 3rd). The reason has not been established.
- `explore_knesset_localities` still lacks four authorities, and its build script is not in the repository.
