"""Write data/datasets.csv: one row per published table with its source, coverage, builder and notes."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'

NOTES = {
    'vital_statistics': 'Births for 2004-2005 and totals for 2003-2012 come from CBS Statistical Abstract 2024, Table 2.29, because the CBS series API is wrong or empty for them.',
    'marriages_by_religion': '2003-2012 totals, Jews and Muslims come from CBS Table 2.29. No data for 1996-2002. Totals may include cases outside the four groups.',
    'divorces_by_religion': '2003-2012 totals, Jews and Muslims come from CBS Table 2.29. No data for 1996-2002. From 2006 totals include about 600-760 cases a year outside the four groups.',
    'culture_expenditure_financing': 'Sector amounts exist from 2017. 2018 local authorities and 2019 households are the total minus the other three sectors. CBS series 621638, 621653, 621667 and 621680 mix amounts and percentages.',
    'wages_hightech': 'Real wages are CBS series 613384.',
    'emigration': 'Rebuilt from CBS tables t2 and t11 of the 2010-2024 emigration release; 2025 is from CBS release 404/2026. Covers Jews and Others. Israelis are counted under the revised 275/90-day definition.',
    'emigration_monthly': '2025 covers January to September only.',
    'lab_aliyah_waves_annual': 'CBS moved the Asian republics of the former USSR from Europe to Asia in 1996. Excludes immigrating citizens from 1970. CBS counts differ from the Ministry of Aliyah series.',
    'explore_aliyah_waves': 'See lab_aliyah_waves_annual.',
    'aliyah_annual': 'Ministry of Aliyah and Integration count. It differs from the CBS count, mainly in the treatment of immigrating citizens and tourists who changed status.',
    'voter_turnout': 'Turnout for 2003 is 67.8% (CBS and the committee\'s own counts); the committee\'s history page prints 68.9%.',
    'knesset_all_elections': 'Starts in 2015. Results for 1949-2013 were withdrawn on 30 December 2026; see CORRECTIONS.md.',
    'explore_knesset_all_lists': 'See knesset_all_elections.',
    'lab_knesset_blocs_coalition': 'Starts in 2015. K26 coalition: 54 seats from press reports of 10-13 December 2026, because the Knesset does not publish one figure. The confidence vote was 58-50.',
    'explore_knesset_blocs': 'Starts in 2015. Bloc labels are this project\'s classification; see docs/CODEBOOK.md.',
    'lab_cities_knesset25': 'Blocs here are the 2022 pro- and anti-Netanyahu camps, not the ideological blocs of explore_knesset_blocs.',
    'explore_knesset_localities': 'Covers 251 of 255 authorities (250 in 2013 and 2015, 246 in 2009). Locality Type is set by scripts/build_locality_types.py. The script that built the vote figures is not in the repository, so they cannot be rebuilt yet.',
    'explore_localities_255': '79 municipalities, 122 local councils and 54 regional councils.',
    'explore_trade_partners': 'Goods only. Trade Balance is exports minus imports, calculated here.',
    'explore_trade_sectors': 'Goods only. Trade Balance is exports minus imports, calculated here.',
    'state_budget_allocations': 'Typed in by hand from the Knesset publications; not refreshed automatically.',
    'population_by_group': 'Break in 2023: the CBS then began to show foreigners separately, so Jews and Others is not comparable with earlier years. CBS did not publish foreigners for 2020; the 0.0 in its feed is treated as missing.',
    'emigration_origin': 'Jews and Others only. Russia and Ukraine are part of Former USSR. The listed countries do not cover all birthplaces.',
    'emigration_retention': 'Jews and Others only, so the parts add up to less than all departures. Veteran Foreign-Born is calculated here as a residual.',
    'emigration_education': 'Percentages of departing or returning adults, as published by the CBS.',
    'knesset_legislation': 'Total Bills is 1 to 20 lower than in lab_knesset_bills_odata for the 2nd-14th Knesset. Both count the same Knesset bill table; the reason for the gap has not been established.',
    'lab_knesset_bills_odata': 'See knesset_legislation.',
    'labor_force': 'The employment rate is calculated here: participation x (1 - unemployment). The CBS series starts in January 2025.',
    'job_vacancies': 'The unemployment rate starts in January 2025; the high-tech vacancy rate in May 2013.',
    'lab_job_vacancies_annual': 'The unemployment rate has one year only: 2025.',
    'knesset_fragmentation': 'The effective number of parties (Laakso-Taagepera) is calculated here from opening-day seats.',
    'major_cities_socioeconomic': 'The 20 largest cities include no Arab-majority city (Nazareth ranks 22nd and Rahat 24th).',
    'large_cities_wellbeing': 'Large cities only; no Arab-majority city is included.',
    'vdem_democracy_israel': 'Taken from Our World in Data, not directly from V-Dem. Point estimates; V-Dem also publishes uncertainty intervals, which are not included here.',
    'wb_governance_wgi': 'Point estimates. The World Bank also publishes standard errors, which are not included here.',
    'wasted_votes_threshold': 'Starts in 2015. Calculated here from knesset_all_lists_1949_2026.csv.',
    'knesset_all_lists_1949_2026': 'Starts in 2015; the file name is kept so that links still work. English names of small lists are translated by this project.',
    'knesset_threshold_summary_1949_2026': 'Starts in 2015; the file name is kept so that links still work.',
}
# Tables that are not in a catalogue
SOURCES = {
    'cultural_attendance': 'Israel Central Bureau of Statistics (CBS)',
    'districts_wellbeing': 'Israel Central Bureau of Statistics (CBS)',
    'governments_stability': 'Knesset (open data)',
    'household_deciles_income_exp': 'Israel Central Bureau of Statistics (CBS)',
    'knesset26_results': 'Central Elections Committee (CEC)',
    'knesset_all_lists_1949_2026': 'Central Elections Committee (CEC) & data.gov.il',
    'knesset_threshold_summary_1949_2026': 'Calculated here from knesset_all_lists_1949_2026.csv',
    'municipal_socioeconomic_clusters': 'Israel Central Bureau of Statistics (CBS)',
    'private_debt': 'Bank of Israel (BOI)',
    'state_budget_allocations': 'Knesset, "The State Budget in Numbers" (2022, 2024) and Knesset Finance Committee (2026)',
}
SKIP = {'refresh_pipeline.py', 'data_guard.py', 'official_overrides.py', 'build_dataset_index.py', 'build_catalog.py',
        'add_bloc_breakdown.py', 'build_wave4.py'}


def main():
    entries = {}
    for f in ('catalog.json', 'explore_catalog.json'):
        for d in json.loads((DATA / f).read_text(encoding='utf-8'))['datasets']:
            entries[d['en_url'].rsplit('/', 1)[1][:-7]] = d
    scripts = {p.name: p.read_text(encoding='utf-8') for p in [*sorted((ROOT / 'scripts').glob('*.py')), ROOT / 'fetch_demography.py']
               if p.name not in SKIP}
    rows = []
    for p in sorted(DATA.rglob('*.csv')):
        if p.name in ('datasets.csv', 'columns.csv') or p.name.endswith('_he.csv'):
            continue
        stem = p.name[:-7] if p.name.endswith('_en.csv') else p.stem
        table = list(csv.reader(open(p, encoding='utf-8-sig')))
        first = [m[0] for r in table[1:] for m in [re.search(r'(?:19|20)\d{2}', r[0])] if m]
        entry = entries.get(stem, {})
        pattern = re.compile(r'[\'"/]' + re.escape(stem) + r'(?:_\{|_en|_he|\.csv|[\'"])')
        builders = [n for n, text in scripts.items() if pattern.search(text)]
        built = [n for n in builders if n.startswith(('build_', 'fetch_', 'sync_', 'patch_'))]
        rows.append([
            stem, entry.get('title_en', ''), p.relative_to(ROOT).as_posix(), 'yes' if p.name.endswith('_en.csv') else 'one bilingual file',
            entry.get('source_en') or SOURCES.get(stem, ''), entry.get('span') or (f'{min(first)}-{max(first)}' if first else ''),
            len(table) - 1, len(table[0]), '; '.join(built), 'yes' if entry else 'no', NOTES.get(stem, ''),
        ])
    with open(DATA / 'datasets.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['id', 'title', 'english_file', 'hebrew_version', 'source', 'coverage', 'rows', 'columns', 'built_by', 'in_data_lab', 'notes'])
        w.writerows(rows)
    print(f'{len(rows)} tables listed; without a builder: {[r[0] for r in rows if not r[8]]}; without a source: {[r[0] for r in rows if not r[4]]}')


if __name__ == '__main__':
    main()
