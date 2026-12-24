from pathlib import Path
from collections import defaultdict
import csv, json, time, urllib.request
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from official_overrides import MARRIAGES, apply_triplet

OUT = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}

def fetch_json(url, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))

def txt(v):
    if isinstance(v, dict):
        return str(v.get('name') or v.get('desc') or v.get('value') or '')
    return str(v or '')

def fetch_series_map(ids, start_year=None):
    id_str = ','.join(str(i) for i in ids)
    url = f"https://apis.cbs.gov.il/series/data/list?id={id_str}&format=json&download=false&lang=en&pageSize=100"
    d = fetch_json(url)
    out = defaultdict(dict)
    for s in (d.get('DataSet') or {}).get('Series') or []:
        sid = int(s['id'])
        for o in s.get('obs') or []:
            tp = str(o.get('TimePeriod') or '')
            val = o.get('Value')
            if not tp or val is None or val == '':
                continue
            yr = tp[:4]
            if start_year and int(yr) < start_year:
                continue
            out[sid][yr] = round(float(val), 2)
    return out

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}", flush=True)

def build_from_ids(stem, id_list, en_cols, he_cols, start_year=None, as_int=False, overrides=None):
    m = fetch_series_map(id_list, start_year=start_year)
    years = sorted(set().union(*(m[i].keys() for i in id_list)))
    rows = []
    for y in years:
        vals = []
        for i in id_list:
            v = m[i].get(y, '')
            if v != '' and as_int:
                v = int(round(v))
            vals.append(v)
        if any(v != '' for v in vals):
            rows.append([y] + vals)
    if overrides:
        apply_triplet(rows, overrides)
    write_bilingual(stem, ['Year'] + en_cols, ['שנה'] + he_cols, rows)

# 1. Life Satisfaction by Religiosity & Population Group (CBS [45,2,8,1])
print("=== 1. Life Satisfaction by Religiosity & Group ===", flush=True)
build_from_ids(
    'life_satisfaction_religiosity',
    [653275, 653266, 653267, 653271, 653272, 653273, 653274],
    ['Total (%)', 'Jews (%)', 'Arabs (%)', 'Secular Jews (%)', 'Traditional Jews (%)', 'Religious Jews (%)', 'Ultra-Orthodox (%)'],
    ['סה"כ (%)', 'יהודים (%)', 'ערבים (%)', 'יהודים חילונים (%)', 'יהודים מסורתיים (%)', 'יהודים דתיים (%)', 'חרדים (%)'],
)

# 2. General Interpersonal Trust / Social Cohesion (CBS [45,2,8,7])
print("=== 2. Social Cohesion: General Interpersonal Trust ===", flush=True)
build_from_ids(
    'social_trust',
    [656656, 653334, 653335, 653332, 653333],
    ['Total (%)', 'Jews (%)', 'Arabs (%)', 'Men (%)', 'Women (%)'],
    ['סה"כ (%)', 'יהודים (%)', 'ערבים (%)', 'גברים (%)', 'נשים (%)'],
)

# 3. Life Expectancy by Sex & Population Group (CBS [4,3])
print("=== 3. Life Expectancy by Sex & Population Group ===", flush=True)
build_from_ids(
    'life_expectancy',
    [70059, 70060, 70061, 70062, 70031, 70032],
    ['All Men (Years)', 'All Women (Years)', 'Jewish Men (Years)', 'Jewish Women (Years)', 'Arab Men (Years)', 'Arab Women (Years)'],
    ['כלל הגברים (שנים)', 'כלל הנשים (שנים)', 'גברים יהודים (שנים)', 'נשים יהודיות (שנים)', 'גברים ערבים (שנים)', 'נשים ערביות (שנים)'],
    start_year=1996,
)

# 4. National Expenditure on Health (CBS [4,5,2])
print("=== 4. National Expenditure on Health (% GDP & Consumption) ===", flush=True)
build_from_ids(
    'health_expenditure',
    [621462, 621463, 621464],
    ['Health Expenditure (% of GDP)', 'Current Health Exp. (% of Consumption)', 'Health Capital Formation (% of Fixed Investment)'],
    ['הוצאה לאומית לבריאות (% מהתמ"ג)', 'הוצאה שוטפת (% מהצריכה האזרחית)', 'השקעה בנכסים קבועים בבריאות (%)'],
    start_year=1995,
)

# 5. Registered Domestic Marriages by Religion (CBS [2,2,1])
print("=== 5. Domestic Religious Marriages by Community ===", flush=True)
build_from_ids(
    'marriages_by_religion',
    [3739, 3740, 3742, 3743, 3744],
    ['Total Marriages', 'Jewish (Rabbinate)', 'Muslim (Sharia)', 'Christian (Church)', 'Druze'],
    ['סה"כ נישואין', 'יהודים (רבנות)', 'מוסלמים (שרעי)', 'נוצרים (כנסייה)', 'דרוזים'],
    start_year=1995,
    as_int=True,
    overrides=MARRIAGES,
)

# ------------------------------------------------------------------
# PROBE REMAINING LIVE CBS PATHS FOR BATCH 2 (WITH HEBREW TITLES)
# ------------------------------------------------------------------
print("\n=== PROBE: Exact Hebrew Titles for Civic Governance [45,2,6] ===", flush=True)
for sub in (1, 2, 4, 5):
    d_he = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id=45,2,6,{sub}&format=json&download=false&lang=he&last=1&pageSize=30")
    series = (d_he.get('DataSet') or {}).get('Series') or []
    print(f"  [45,2,6,{sub}] ({len(series)} series):")
    for s in series[:4]:
        obs = (s.get('obs') or [{}])[-1]
        p = s.get('path')
        p_txt = ' > '.join(txt(v) for v in (p.values() if isinstance(p, dict) else (p or [])))
        print(f"    ID={s.get('id')} | {obs.get('TimePeriod')}={obs.get('Value')} | {p_txt[-85:]}")

print("\n=== PROBE: Exact Total/Jews/Arabs IDs for Remaining [45,2] Indicators ===", flush=True)
for path_id, label in [
    ("45,2,3,14", "Trust in Healthcare System"),
    ("45,2,2,3",  "Feel Safe Walking Alone After Dark"),
    ("45,2,9,7",  "Gini Index"),
    ("45,2,9,11", "Satisfied with Economic Situation"),
    ("45,2,8,6",  "Feeling Discrimination"),
    ("45,2,5,2",  "Post-Secondary & Higher Education (Age 30+)"),
    ("45,2,5,4",  "Matriculation Entitlement (Age 26)"),
    ("45,2,5,5",  "University Entrance Requirements (Age 26)"),
]:
    d = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={path_id}&format=json&download=false&lang=en&last=1&pageSize=30")
    series = (d.get('DataSet') or {}).get('Series') or []
    print(f"\n  [{path_id}] {label} ({len(series)} series):")
    for s in series:
        p = s.get('path')
        leaf = txt(list(p.values())[-1] if isinstance(p, dict) else (p[-1] if p else ''))
        if any(k in leaf.lower() for k in ['total', 'jews', 'arabs', 'ultra-orthodox', 'secular', 'religious', 'traditional', 'gini']):
            obs = (s.get('obs') or [{}])[-1]
            print(f"    ID={s.get('id')} | {obs.get('TimePeriod')}={obs.get('Value')} | {leaf}")
