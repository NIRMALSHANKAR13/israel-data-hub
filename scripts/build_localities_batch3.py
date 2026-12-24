from pathlib import Path
from collections import defaultdict
import csv, json, time, urllib.request

OUT = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}

def fetch_json(url, retries=3, timeout=25):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.2 * (attempt + 1))

def txt(v):
    if isinstance(v, dict):
        return str(v.get('name') or v.get('desc') or v.get('value') or '')
    return str(v or '')

def leaves_of(s):
    p = s.get('path')
    if isinstance(p, dict):
        return [txt(v).strip() for _, v in sorted(p.items()) if txt(v).strip()]
    if isinstance(p, list):
        return [txt(x).strip() for x in p if txt(x).strip()]
    return []

def write_bilingual(stem, en_header, he_header, rows_en, rows_he=None):
    if rows_he is None:
        rows_he = rows_en
    for suffix, header, rows in [('en', en_header, rows_en), ('he', he_header, rows_he)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows_en)} rows ({rows_en[0][0]} to {rows_en[-1][0]}) | latest={rows_en[-1]}", flush=True)

def fetch_single_series(sid, last=100, lang='en'):
    d = fetch_json(f"https://apis.cbs.gov.il/series/data/list?id={sid}&format=json&download=false&lang={lang}&last={last}")
    series = (d.get('DataSet') or {}).get('Series') or []
    return series[0] if series else {}

# ------------------------------------------------------------------
# 1. Upgrade dwellings_stage_index (full 100-month history via data/list)
# ------------------------------------------------------------------
print("=== 1. Upgrading Dwellings Construction Stages Index (100 months) ===", flush=True)
for sid in (574217, 574218, 574219):
    s_he = fetch_single_series(sid, last=1, lang='he')
    print(f"  Check HE ID={sid}: data_type={txt(s_he.get('data_type'))} | calc={txt(s_he.get('calc'))} | path={' > '.join(leaves_of(s_he)[-2:])}", flush=True)

# 574218/574215/574212 are the middle (Seasonally Adjusted) series for Permits, Begun, Completed
dw_ids = [574218, 574215, 574212]
dw_map = defaultdict(dict)
for sid in dw_ids:
    s = fetch_single_series(sid, last=100)
    for o in s.get('obs') or []:
        tp, val = str(o.get('TimePeriod') or ''), o.get('Value')
        if tp and val not in (None, ''):
            dw_map[sid][tp] = round(float(val), 1)
dw_periods = sorted(set().union(*(dw_map[i].keys() for i in dw_ids)))
dw_rows = [[p] + [dw_map[i].get(p, '') for i in dw_ids] for p in dw_periods]
write_bilingual(
    'dwellings_stage_index',
    ['Month', 'Permits Issued (2015=100)', 'Dwellings Begun (2015=100)', 'Dwellings Completed (2015=100)'],
    ['חודש', 'היתרי בנייה (2015=100)', 'התחלות בנייה (2015=100)', 'גמר בנייה (2015=100)'],
    dw_rows
)

# ------------------------------------------------------------------
# 2. Cinema Tickets Sold by District (CBS [53,6])
# ------------------------------------------------------------------
print("\n=== 2. Cinema Tickets Sold by District (CBS [53,6]) ===", flush=True)
d53 = fetch_json("https://apis.cbs.gov.il/series/data/path?id=53,6&format=json&download=false&lang=en&last=1&pageSize=50")
cin_ids = {}
for s in (d53.get('DataSet') or {}).get('Series') or []:
    lv = leaves_of(s)
    if len(lv) >= 2 and 'tickets sold' in lv[-2].lower():
        cin_ids[lv[-1]] = int(s['id'])
print("  Matched Cinema IDs:", cin_ids, flush=True)

cin_order = [
    ('Total',              'Total (Thousands)',       'סה"כ (אלפים)'),
    ('District Tel Aviv',  'Tel Aviv (Thousands)',    'מחוז תל אביב (אלפים)'),
    ('District Central',   'Central (Thousands)',     'מחוז המרכז (אלפים)'),
    ('District Haifa',     'Haifa (Thousands)',       'מחוז חיפה (אלפים)'),
    ('District Jerusalem', 'Jerusalem (Thousands)',   'מחוז ירושלים (אלפים)'),
    ('District Southern',  'Southern (Thousands)',    'מחוז הדרום (אלפים)'),
    ('District Northern',  'Northern (Thousands)',    'מחוז הצפון (אלפים)'),
]
# Match flexibly in case CBS omits 'District ' prefix on some districts
cin_resolved = []
for target, en_col, he_col in cin_order:
    sid = cin_ids.get(target)
    if not sid:
        key_word = target.replace('District ', '').lower()
        for k, v in cin_ids.items():
            if key_word in k.lower():
                sid = v
                break
    if sid:
        cin_resolved.append((sid, en_col, he_col))

cin_map = defaultdict(dict)
for sid, _, _ in cin_resolved:
    s = fetch_single_series(sid, last=30)
    for o in s.get('obs') or []:
        tp, val = str(o.get('TimePeriod') or ''), o.get('Value')
        if tp and val not in (None, ''):
            cin_map[sid][tp[:4]] = round(float(val) / 1000.0, 1)

cin_years = sorted(set().union(*(cin_map[sid].keys() for sid, _, _ in cin_resolved)))
cin_rows = [[y] + [cin_map[sid].get(y, '') for sid, _, _ in cin_resolved] for y in cin_years]
write_bilingual(
    'cinema_tickets_by_district',
    ['Year'] + [x[1] for x in cin_resolved],
    ['שנה'] + [x[2] for x in cin_resolved],
    cin_rows
)

# ------------------------------------------------------------------
# 3. Household Monthly Income & Expenditure by Decile (Latest Survey, CBS [71,3])
# ------------------------------------------------------------------
print("\n=== 3. Household Monthly Income & Expenditure by Decile (CBS [71,3]) ===", flush=True)
dec_paths = [
    ('gross',   '71,3,2,1',  'Gross Money Income (NIS)',            'הכנסה כספית ברוטו (ש"ח)'),
    ('net',     '71,3,2,3',  'Net Money Income (NIS)',              'הכנסה כספית נטו (ש"ח)'),
    ('cons',    '71,3,3,2',  'Total Consumption Exp. (NIS)',        'סה"כ הוצאה לתצרוכת (ש"ח)'),
    ('housing', '71,3,3,5',  'Housing Expenditure (NIS)',           'הוצאה לדיור (ש"ח)'),
    ('culture', '71,3,3,10', 'Education, Culture & Ent. (NIS)',     'חינוך, תרבות ובידור (ש"ח)'),
]
dec_vals = defaultdict(dict)
latest_yr = ''
for key, pid, _, _ in dec_paths:
    d71 = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={pid}&format=json&download=false&lang=en&last=1&pageSize=25")
    for s in (d71.get('DataSet') or {}).get('Series') or []:
        leaf = leaves_of(s)[-1].lower()
        obs = (s.get('obs') or [{}])[-1]
        val = obs.get('Value')
        if val in (None, ''):
            continue
        if obs.get('TimePeriod'):
            latest_yr = max(latest_yr, str(obs['TimePeriod'])[:4])
        dnum = None
        if 'bottom decile' in leaf:
            dnum = 1
        elif 'top decile' in leaf:
            dnum = 10
        else:
            for n in range(2, 10):
                if f'decile {n}' in leaf:
                    dnum = n
                    break
        if dnum:
            dec_vals[dnum][key] = int(round(float(val)))

print(f"  Latest Household Expenditure Survey year: {latest_yr}", flush=True)
dec_rows_en = [[f"Decile {n}"] + [dec_vals[n].get(k, '') for k, _, _, _ in dec_paths] for n in range(1, 11)]
dec_rows_he = [[f"עשירון {n}"] + [dec_vals[n].get(k, '') for k, _, _, _ in dec_paths] for n in range(1, 11)]
write_bilingual(
    'household_deciles_income_exp',
    ['Income Decile'] + [x[2] for x in dec_paths],
    ['עשירון הכנסה'] + [x[3] for x in dec_paths],
    dec_rows_en, dec_rows_he
)

# ------------------------------------------------------------------
# 4. Large Cities Comparison: Housing Burden, Density, Employment & Life Satisfaction ([45,3])
# ------------------------------------------------------------------
print("\n=== 4. Israel's Major Cities: Housing & Well-Being Snapshot (CBS [45,3]) ===", flush=True)
d_c_en = fetch_json("https://apis.cbs.gov.il/series/catalog/level?id=3&subject=45&format=json&download=false&lang=en&pageSize=60")
d_c_he = fetch_json("https://apis.cbs.gov.il/series/catalog/level?id=3&subject=45&format=json&download=false&lang=he&pageSize=60")
he_city_map = {tuple(c['path']): c['name'] for c in ((d_c_he.get('catalogs') or {}).get('catalog') or []) if (c.get('path') or [])[:2] == [45, 3]}
cities = [c for c in ((d_c_en.get('catalogs') or {}).get('catalog') or []) if (c.get('path') or [])[:2] == [45, 3]]

city_rows_en, city_rows_he = [], []
for c in cities:
    p = c['path']
    cname_en = c['name']
    cname_he = he_city_map.get(tuple(p), cname_en)
    d_city = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={p[0]},{p[1]},{p[2]}&format=json&download=false&lang=en&last=1&pageSize=100")
    metrics = {}
    for s in (d_city.get('DataSet') or {}).get('Series') or []:
        full = ' > '.join(leaves_of(s)).lower()
        obs = (s.get('obs') or [{}])[-1]
        val = obs.get('Value')
        if val in (None, ''):
            continue
        v = round(float(val), 1)
        if 'employment rate aged 15' in full:
            metrics['emp'] = v
        elif '30% or more of their total net household income on housing' in full and 'owned' not in full and 'rental' not in full:
            metrics['burden'] = v
        elif 'satisfied with their dwelling' in full or 'satisfied or very satisfied with their dwelling' in full:
            metrics['dwell_sat'] = v
        elif 'satisfied with their area of residence' in full or 'satisfied or very satisfied with their area of residence' in full:
            metrics['area_sat'] = v
        elif 'life satisfaction' in full or ('satisfied with their life' in full):
            metrics['life_sat'] = v
        elif 'trust in the healthcare system' in full:
            metrics['health_trust'] = v
    if metrics:
        row_vals = [
            metrics.get('emp', ''),
            metrics.get('burden', ''),
            metrics.get('dwell_sat', ''),
            metrics.get('area_sat', ''),
            metrics.get('health_trust', ''),
        ]
        city_rows_en.append([cname_en] + row_vals)
        city_rows_he.append([cname_he] + row_vals)

# Sort descending by Employment Rate
paired = sorted(zip(city_rows_en, city_rows_he), key=lambda x: (x[0][1] if x[0][1] != '' else -1), reverse=True)
city_rows_en = [x[0] for x in paired]
city_rows_he = [x[1] for x in paired]
write_bilingual(
    'large_cities_wellbeing',
    ['City', 'Employment Rate (%)', 'Housing Cost Burden ≥30% (%)', 'Satisfied with Dwelling (%)', 'Satisfied with Neighborhood (%)', 'Trust in Healthcare (%)'],
    ['עיר', 'שיעור תעסוקה (%)', 'הוצאה לדיור מעל 30% מההכנסה (%)', 'שביעות רצון מהדירה (%)', 'שביעות רצון מאזור המגורים (%)', 'אמון במערכת הבריאות (%)'],
    city_rows_en, city_rows_he
)

# ------------------------------------------------------------------
# COMPACT PROBE FOR FINAL 4 MODULES (DEPARTURES, HOTELS, CULTURE EXP, JOBS, SOCIO-ECON)
# ------------------------------------------------------------------
def safe_probe(path_id, label, limit=8):
    print(f"\n=== [{path_id}] {label} ===", flush=True)
    try:
        d = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={path_id}&format=json&download=false&lang=en&last=1&pageSize=40")
        series = (d.get('DataSet') or {}).get('Series') or []
        print(f"  ({len(series)} series)", flush=True)
        for s in series[:limit]:
            obs = (s.get('obs') or [{}])[-1]
            print(f"  ID={s['id']} | {obs.get('TimePeriod')}={obs.get('Value')} ({txt(s.get('unit'))}) | {' > '.join(leaves_of(s)[2:])[-85:]}", flush=True)
    except Exception as e:
        print(f"  Error: {e}", flush=True)

safe_probe("27,2,1", "Israeli Departures & Returns (Total)", limit=8)
safe_probe("40,4,3", "Culture Expenditure by Financing Sector", limit=10)
safe_probe("54,2,1", "Employee Jobs by District", limit=10)
safe_probe("54,2,3", "Employee Jobs by Major Cities", limit=10)

print("\n=== LEVEL 4 [27,5,1] Hotels Sub-topics ===", flush=True)
try:
    d27 = fetch_json("https://apis.cbs.gov.il/series/catalog/level?id=4&subject=27&format=json&download=false&lang=en&pageSize=60")
    for c in (d27.get('catalogs') or {}).get('catalog') or []:
        if (c.get('path') or [])[:3] == [27, 5, 1]:
            print(f"  {c.get('path')} | {c.get('name')}", flush=True)
except Exception as e:
    print(f"  Error: {e}", flush=True)

print("\n=== DATA.GOV.IL DATASTORE CHECK: social_economic_cluster ===", flush=True)
try:
    ds = fetch_json("https://data.gov.il/api/3/action/datastore_search?resource_id=7c860e04-9f8d-41c2-9f24-6249958d2081&limit=5")
    res = ds.get('result') or {}
    print(f"  total={res.get('total')} | fields={[f['id'] for f in res.get('fields', [])]}", flush=True)
    for rec in res.get('records', [])[:3]:
        print(" ", rec, flush=True)
except Exception as e:
    print(f"  Error: {e}", flush=True)
