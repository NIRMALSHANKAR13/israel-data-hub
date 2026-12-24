from pathlib import Path
from collections import defaultdict
import csv, json, urllib.request
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from official_overrides import DIVORCES, apply_triplet

OUT = Path('data')
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}

def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode('utf-8'))

def txt(v):
    if isinstance(v, dict):
        return str(v.get('name') or v.get('desc') or v.get('value') or '')
    return str(v or '')

def fetch_series_map(ids, start_year=None):
    id_str = ','.join(str(i) for i in ids)
    d = fetch_json(f"https://apis.cbs.gov.il/series/data/list?id={id_str}&format=json&download=false&lang=en&pageSize=100")
    out = defaultdict(dict)
    units = {}
    for s in (d.get('DataSet') or {}).get('Series') or []:
        sid = int(s['id'])
        units[sid] = txt(s.get('unit'))
        for o in s.get('obs') or []:
            tp, val = str(o.get('TimePeriod') or ''), o.get('Value')
            if not tp or val is None or val == '':
                continue
            yr = tp[:4]
            if start_year and int(yr) < start_year:
                continue
            out[sid][yr] = round(float(val), 2)
    return out, units

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}", flush=True)

# Verify Hebrew label for 653215
d_he = fetch_json("https://apis.cbs.gov.il/series/data/list?id=653213,653215&format=json&download=false&lang=he&last=1")
for s in (d_he.get('DataSet') or {}).get('Series') or []:
    p = s.get('path')
    leaf = txt(list(p.values())[-1] if isinstance(p, dict) else (p[-1] if p else ''))
    print(f"  Verify HE ID={s['id']} | {leaf}", flush=True)

# 1. Patch trust_judiciary_religiosity
jud_ids = [653204, 653207, 653208, 653212, 653213, 653215, 653216]
m_jud, _ = fetch_series_map(jud_ids)
years = sorted(set().union(*(m_jud[i].keys() for i in jud_ids)))
rows_jud = [[y] + [m_jud[i].get(y, '') for i in jud_ids] for y in years]
write_bilingual(
    'trust_judiciary_religiosity',
    ['Year', 'Total (%)', 'Jews (%)', 'Arabs (%)', 'Secular Jews (%)', 'Traditional Jews (%)', 'Religious Jews (%)', 'Ultra-Orthodox (%)'],
    ['שנה', 'סה"כ (%)', 'יהודים (%)', 'ערבים (%)', 'יהודים חילונים (%)', 'יהודים מסורתיים (%)', 'יהודים דתיים (%)', 'חרדים (%)'],
    rows_jud
)

# 2. Patch divorces_by_religion (3810 = Christian raw count, not rate 3806)
div_ids = [3745, 3746, 3748, 3810, 3807]
m_div, u_div = fetch_series_map(div_ids, start_year=1995)
print("  Divorce units:", u_div, flush=True)
d_years = sorted(set().union(*(m_div[i].keys() for i in div_ids)))
rows_div = [[y] + [int(round(m_div[i][y])) if y in m_div[i] else '' for i in div_ids] for y in d_years]
apply_triplet(rows_div, DIVORCES)
write_bilingual(
    'divorces_by_religion',
    ['Year', 'Total Divorces', 'Jewish (Rabbinical Courts)', 'Muslim (Sharia Courts)', 'Christian (Church Courts)', 'Druze (Druze Courts)'],
    ['שנה', 'סה"כ גירושין', 'יהודים (בתי דין רבניים)', 'מוסלמים (בתי דין שרעיים)', 'נוצרים (בתי דין כנסייתיים)', 'דרוזים (בתי דין דרוזיים)'],
    rows_div
)
