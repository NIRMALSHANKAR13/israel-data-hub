"""Checks on every published table. Standard library only: python3 tests/test_data.py"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
LAB = DATA / 'lab'
sys.path.insert(0, str(ROOT / 'scripts'))
from official_overrides import OFFICIAL_VALID_VOTES  # noqa: E402

errors, count = [], 0


def check(ok, message):
    global count
    count += 1
    if not ok:
        errors.append(message)


def read(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.reader(f))


def table(stem, lang='en'):
    p = DATA / f'{stem}_{lang}.csv'
    return read(p if p.exists() else LAB / f'{stem}_{lang}.csv')


def num(cell):
    try:
        return float(cell)
    except ValueError:
        return None


def numbers(row):
    return [num(c) for c in row]


# 1. Every file is rectangular, has no repeated rows, and matches its other language
for p in sorted(DATA.rglob('*.csv')):
    rows, name = read(p), p.name
    check(len(rows) > 1, f'{name}: no data')
    check(all(len(r) == len(rows[0]) for r in rows), f'{name}: rows of different length')
    check(len({tuple(r) for r in rows}) == len(rows), f'{name}: repeated rows')
    check(all(any(r[i].strip() for r in rows[1:]) for i in range(len(rows[0]))), f'{name}: a column is empty')
    if name.endswith('_en.csv'):
        he = p.with_name(name[:-7] + '_he.csv')
        check(he.exists(), f'{name}: no Hebrew version')
        if he.exists():
            other = read(he)
            same = len(rows) == len(other) and all(
                [a for a in numbers(x[1:]) if a is not None] == [b for b in numbers(y[1:]) if b is not None]
                for x, y in zip(rows[1:], other[1:]))
            check(same, f'{name}: numbers differ from the Hebrew version')

# 2. The catalogues point to files that exist and use the real column headings
cat = json.loads((DATA / 'catalog.json').read_text(encoding='utf-8'))
ecat = json.loads((DATA / 'explore_catalog.json').read_text(encoding='utf-8'))
ids = [d['id'] for d in cat['datasets'] + ecat['datasets']]
check(len(ids) == len(set(ids)), 'catalogue ids are not unique')
for d in cat['datasets'] + ecat['datasets']:
    for lang in ('en', 'he'):
        p = DATA / d[f'{lang}_url'].split('/main/data/')[1]
        check(p.exists(), f"{d['id']}: {p.name} is missing")
        if p.exists():
            width = len(read(p)[0])
            check(all(s['col'] < width for s in d.get('series', [])), f"{d['id']}: column number out of range")
for p in cat['presets']:
    check(p['dsA'] in ids and p['dsB'] in ids, f"preset {p.get('en')} uses a missing dataset")

# 3. Vital statistics add up
for r in table('vital_statistics')[1:]:
    if r[1] and r[2]:
        check(int(r[1]) - int(r[2]) == int(r[3]), f'vital_statistics {r[0]}: natural increase')
births = {r[0]: r[1] for r in table('vital_statistics')[1:]}
check(not {births['2004'], births['2005']} & {births['2007'], births['2008']}, 'births of 2004-2005 repeat 2007-2008')
for stem in ('marriages_by_religion', 'divorces_by_religion'):
    for r in table(stem)[1:]:
        n = numbers(r[1:])
        check(n[0] is not None, f'{stem} {r[0]}: no total')
        if None not in n:
            # From 2006 the CBS totals also hold cases that belong to none of the four groups (up to about 6%)
            check(-10 <= n[0] - sum(n[1:]) <= n[0] * 0.08, f'{stem} {r[0]}: religions add up to {sum(n[1:])}, total is {n[0]}')

# 4. Culture spending: sectors are amounts, not percentages
for r in table('culture_expenditure_financing')[1:]:
    n = numbers(r[1:])
    check(100.0 not in n, f'culture {r[0]}: percentage in an amount column')
    if None not in n:
        check(abs(n[0] - sum(n[1:])) <= 1, f'culture {r[0]}: sectors do not add up')

# 5. Immigration
waves = {int(r[0]): numbers(r[1:]) for r in table('lab_aliyah_waves_annual')[1:]}
check(sorted(waves) == list(range(1948, max(waves) + 1)), 'aliyah waves: a year is missing')
for y, r in waves.items():
    check(sum(r[1:5]) <= r[0] * 1.001, f'aliyah waves {y}: continents exceed the total')
    check(r[0] < 260000, f'aliyah waves {y}: {r[0]} is too large for one year')
for annual, monthly, cols in (('aliyah_annual', 'aliyah_monthly', 1), ('emigration', 'emigration_monthly', 2)):
    by_year, months = defaultdict(lambda: [0] * cols), Counter()
    for r in table(monthly)[1:]:
        months[r[0][:4]] += 1
        for i in range(cols):
            by_year[r[0][:4]][i] += num(r[1 + i]) or 0
    for r in table(annual)[1:]:
        if months[r[0]] == 12:
            check(all(abs(num(r[1 + i]) - by_year[r[0]][i]) <= 1 for i in range(cols)), f'{annual} {r[0]}: months do not add up')

# 6. Elections
lists = defaultdict(list)
for r in csv.DictReader(open(DATA / 'knesset_all_lists_1949_2026.csv', encoding='utf-8-sig')):
    lists[int(r['knesset'])].append(r)
turnout = {int(re.search(r'\d+', r[0])[0]): numbers(r[1:]) for r in table('voter_turnout')[1:]}
summary = {int(r['knesset']): r for r in csv.DictReader(open(DATA / 'knesset_threshold_summary_1949_2026.csv', encoding='utf-8-sig'))}
check(sorted(lists) == list(range(20, 27)), 'party results must cover the 20th-26th Knesset')
check(sorted(turnout) == list(range(1, 27)), 'turnout: a Knesset is missing')
for k, votes in OFFICIAL_VALID_VOTES.items():
    check(abs(turnout[k][2] - votes / 1e6) <= 0.006, f'K{k}: valid votes differ from the official total')
for k, rows in lists.items():
    votes, seats = sum(int(r['votes']) for r in rows), sum(int(r['seats']) for r in rows)
    s = summary[k]
    check(seats == 120, f'K{k}: {seats} seats')
    check(votes == int(s['valid_votes']), f'K{k}: lists do not add up to the summary')
    # Nobody with more votes than a seated list may have no seat; seats must follow votes roughly
    for r in rows:
        if int(r['seats']) >= 3:
            ratio = (int(r['votes']) / votes) / (int(r['seats']) / 120)
            check(0.75 < ratio < 1.35, f"K{k} {r['list_name_en']}: votes and seats do not match ({ratio:.2f})")
    check(abs(turnout[k][0] - float(s['turnout_pct'])) <= 0.11, f'K{k}: two turnout figures')
    check(abs(turnout[k][1] - int(s['eligible_voters']) / 1e6) <= 0.006, f'K{k}: two figures for eligible voters')
    check(abs(turnout[k][2] - votes / 1e6) <= 0.006, f'K{k}: two figures for valid votes')
    check(turnout[k][3] == float(s['threshold_pct']), f'K{k}: two thresholds')
results = Counter()
for r in table('knesset_all_elections')[1:]:
    k = int(re.match(r'\d+', r[0])[0])
    results[k] += int(r[2])
    check(any(int(x['seats']) == int(r[2]) and abs(float(x['vote_share_valid_pct']) - float(r[3])) <= 0.006 for x in lists[k]),
          f'{r[0]} {r[1]}: differs from the full list table')
check(results == {k: 120 for k in lists}, f'party results: seats per Knesset {dict(results)}')
for r in table('lab_knesset_blocs_coalition')[1:]:
    n = numbers(r[1:])
    check(sum(n[:5]) == 120, f'{r[0]}: blocs do not add up to 120')
    if n[5] is not None:
        check(n[5] - 61 == n[6], f'{r[0]}: coalition margin')

# 7. Local authorities
types = Counter(r[1] for r in table('explore_localities_255')[1:] if r[0].startswith('All'))
check(types['Municipality (City)'] == 79 and types['Local Council'] == 122 and types['Regional Council'] == 54, f'municipal types: {types}')
for name, (lon, lat) in json.loads((LAB / 'localities_coords.json').read_text(encoding='utf-8')).items():
    check(34.2 < lon < 35.95 and 29.4 < lat < 33.4, f'{name}: outside the map')

# 8. Trade balance equals exports minus imports
for stem in ('explore_trade_partners', 'explore_trade_sectors'):
    v = {(r[0], r[1], r[2]): float(r[3]) for r in table(stem)[1:]}
    balance = [k for k in v if k[1] == 'Trade Balance']
    check(len(balance) > 100, f'{stem}: no Trade Balance rows')
    for y, _, c in balance:
        net = v.get((y, 'Exports', c), 0) - v.get((y, 'Imports', c), 0)
        check(abs(net - v[y, 'Trade Balance', c]) < 0.02, f'{stem} {y} {c}: balance')

# 9. Annual averages use complete years only
for annual, monthly in (('lab_cpi_inflation_annual', 'cpi_inflation'), ('lab_wages_hightech_annual', 'wages_hightech'),
                        ('lab_hightech_jobs_annual', 'hightech_jobs'), ('lab_job_vacancies_annual', 'job_vacancies'),
                        ('lab_boi_rate_fx_annual', 'boi_rate_fx'), ('lab_housing_prices_annual', 'housing_prices')):
    months = Counter(r[0][:4] for r in table(monthly)[1:])
    last = table(annual)[-1][0]
    check(months[last] >= 12, f'{annual}: {last} has only {months[last]} months')

# 10. data/columns.csv defines every column of every table, under its present heading
defined = read(DATA / 'columns.csv')
check(defined[0] == ['table', 'position', 'column_en', 'column_he', 'definition', 'unit', 'origin', 'source_series', 'to_confirm'],
      'columns.csv: unexpected headings')
by_table = defaultdict(list)
for r in defined[1:]:
    by_table[r[0]].append(r)
    check(len(r[4]) > 10 and r[5] and r[6] in ('label', 'published', 'calculated', 'classified'), f'columns.csv {r[0]} "{r[2]}": incomplete')
index = read(DATA / 'datasets.csv')
check({r[0] for r in index[1:]} == set(by_table), 'columns.csv and datasets.csv list different tables')
for r in index[1:]:
    p = ROOT / r[2]
    english = read(p)[0]
    hebrew = read(p.with_name(p.name[:-7] + '_he.csv'))[0] if p.name.endswith('_en.csv') else [''] * len(english)
    want = [[str(i), e, h] for i, (e, h) in enumerate(zip(english, hebrew), 1)]
    check([x[1:4] for x in by_table[r[0]]] == want, f'{r[0]}: headings differ from columns.csv; update its rows there')

# 11. Locality types follow the written rule, in both languages, and party shares add up to the Religious Zionism column
sys.path.insert(0, str(ROOT / 'scripts'))
import build_locality_types as types  # noqa: E402
en, he = types.read('en'), types.read('he')
kind = types.assign(en[1:])
check(len(en) == len(he) and len(kind) == 251, 'explore_knesset_localities: English and Hebrew rows differ')
for e, h in zip(en[1:], he[1:]):
    label = types.LABELS[kind[e[2]]]
    want = types.LABELS['all'] if e[1] == types.LABELS['all'][0] else label
    check((e[1], h[1]) == want and e[12].endswith(' | ' + label[0]) and h[12].endswith(' | ' + label[1]),
          f'{e[0]} {e[2]}: Locality Type breaks the rule; run scripts/build_locality_types.py')
shares = json.loads((LAB / 'explore_knesset_parties_k18_k26.json').read_text(encoding='utf-8'))['elections']
for term, lists in (('K25', ('rzp_otzma', 'jewish_home')), ('K23', ('yamina', 'otzma')), ('K22', ('yamina', 'otzma')),
                    ('K21', ('urwp', 'new_right_k21')), ('K19', ('jewish_home', 'otzma_leyisrael'))):
    for e in en[1:]:
        if e[0].startswith(term):
            check(abs(sum(shares[term][e[2]][x] for x in lists) - float(e[9])) < 0.035, f'{term} {e[2]}: party shares differ from the bloc')

if __name__ == '__main__':
    print(f'{count - len(errors)} of {count} checks passed')
    print('\n'.join(errors))
    sys.exit(bool(errors))
