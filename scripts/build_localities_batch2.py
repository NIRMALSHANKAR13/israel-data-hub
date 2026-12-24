from pathlib import Path
from collections import defaultdict
import csv, json, time, urllib.request

OUT = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}

def fetch_bytes(url, retries=3, timeout=20):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.2 * (attempt + 1))

def fetch_json(url, timeout=20):
    return json.loads(fetch_bytes(url, timeout=timeout).decode('utf-8'))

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

def fetch_single_series(sid, last=150):
    d = fetch_json(f"https://apis.cbs.gov.il/series/data/list?id={sid}&format=json&download=false&lang=en&last={last}")
    series = (d.get('DataSet') or {}).get('Series') or []
    return series[0] if series else {}

# 1. Reshape cultural_attendance (2021) into a 7-row categorical bar chart
print("=== 1. Reshaping Cultural Attendance (2021 Snapshot by Group) ===", flush=True)
cult_en = [
    ['Total',            33.1],
    ['Jews',             35.9],
    ['Arabs',            20.7],
    ['Secular Jews',     44.1],
    ['Traditional Jews', 34.2],
    ['Religious Jews',   28.8],
    ['Ultra-Orthodox',   18.8],
]
cult_he = [
    ['סה"כ',             33.1],
    ['יהודים',           35.9],
    ['ערבים',            20.7],
    ['יהודים חילונים',   44.1],
    ['יהודים מסורתיים',  34.2],
    ['יהודים דתיים',     28.8],
    ['חרדים',            18.8],
]
write_bilingual(
    'cultural_attendance',
    ['Population / Religiosity Group', 'Attended Cultural, Arts or Sports Events (2021, %)'],
    ['קבוצת אוכלוסייה / דתיות', 'השתתפות באירועי תרבות, אמנות וספורט (2021, %)'],
    cult_en, cult_he
)

# 2. Annual Construction Area: Begun vs. Completed (1995-2025, CBS [44,2] & [44,3])
print("=== 2. Construction Area Begun vs. Completed (Annual, 1000s Sq.M) ===", flush=True)
con_ids = [552020, 552021, 552022, 552017, 552018, 552019]
con_map = defaultdict(dict)
for sid in con_ids:
    s = fetch_single_series(sid, last=40)
    for o in s.get('obs') or []:
        tp, val = str(o.get('TimePeriod') or ''), o.get('Value')
        if tp and val not in (None, '') and int(tp[:4]) >= 1995:
            con_map[sid][tp[:4]] = round(float(val), 1)
con_years = sorted(set().union(*(con_map[i].keys() for i in con_ids)))
con_rows = [[y] + [con_map[i].get(y, '') for i in con_ids] for y in con_years]
write_bilingual(
    'construction_area_annual',
    ['Year', 'Total Begun (1000s m²)', 'Residential Begun (1000s m²)', 'Non-Residential Begun (1000s m²)',
     'Total Completed (1000s m²)', 'Residential Completed (1000s m²)', 'Non-Residential Completed (1000s m²)'],
    ['שנה', 'סה"כ התחלות (אלפי מ"ר)', 'מגורים – התחלות (אלפי מ"ר)', 'לא למגורים – התחלות (אלפי מ"ר)',
     'סה"כ גמר בנייה (אלפי מ"ר)', 'מגורים – גמר (אלפי מ"ר)', 'לא למגורים – גמר (אלפי מ"ר)'],
    con_rows
)

# 3. Dwellings Permits, Starts & Completions Index (Quarterly, 2015=100, CBS [44,8])
print("=== 3. Dwellings Construction Stages Index (Quarterly, 2015=100) ===", flush=True)
d44 = fetch_json("https://apis.cbs.gov.il/series/data/path?id=44,8&format=json&download=false&lang=en&last=60&pageSize=20")
stage_pick = {}
for s in (d44.get('DataSet') or {}).get('Series') or []:
    leaf = leaves_of(s)[-1].lower()
    dtype = txt(s.get('data_type')) or txt(s.get('calc')) or txt(s.get('deduction'))
    obs = {str(o['TimePeriod']): round(float(o['Value']), 1) for o in (s.get('obs') or []) if o.get('TimePeriod') and o.get('Value') not in (None, '')}
    print(f"  [44,8] ID={s['id']} | dtype={dtype} | n={len(obs)} | {leaf}", flush=True)
    for k, pat in [('permits', 'permits'), ('begun', 'begun'), ('completed', 'completed')]:
        if pat in leaf:
            if k not in stage_pick or 'season' in dtype.lower():
                stage_pick[k] = (s['id'], dtype, obs)

print("  Picked [44,8]:", {k: f"{v[0]} ({v[1]})" for k, v in stage_pick.items()}, flush=True)
q_periods = sorted(p for p in set().union(*(v[2].keys() for v in stage_pick.values())) if p >= '2015-01')
q_rows = [[p, stage_pick['permits'][2].get(p, ''), stage_pick['begun'][2].get(p, ''), stage_pick['completed'][2].get(p, '')] for p in q_periods]
write_bilingual(
    'dwellings_stage_index',
    ['Quarter', 'Permits Issued (2015=100)', 'Dwellings Begun (2015=100)', 'Dwellings Completed (2015=100)'],
    ['רבעון', 'היתרי בנייה (2015=100)', 'התחלות בנייה (2015=100)', 'גמר בנייה (2015=100)'],
    q_rows
)

# 4. Monthly Inbound Tourism (Visitors, Tourists, Day Visitors, By Air, 2015-2026)
print("=== 4. Monthly Inbound Visitor Arrivals (Thousands, 2015-2026) ===", flush=True)
tour_ids = [37608, 37609, 37610, 37612]
tour_map = defaultdict(dict)
for sid in tour_ids:
    s = fetch_single_series(sid, last=150)
    for o in s.get('obs') or []:
        tp, val = str(o.get('TimePeriod') or ''), o.get('Value')
        if tp and val not in (None, '') and tp >= '2015-01':
            tour_map[sid][tp] = round(float(val), 1)
t_periods = sorted(set().union(*(tour_map[i].keys() for i in tour_ids)))
t_rows = [[p] + [tour_map[i].get(p, '') for i in tour_ids] for p in t_periods]
write_bilingual(
    'inbound_tourism_monthly',
    ['Month', 'Total Visitors (Thousands)', 'Tourists (Thousands)', 'Day Visitors (Thousands)', 'Arrivals by Air (Thousands)'],
    ['חודש', 'סה"כ כניסות מבקרים (אלפים)', 'תיירים (אלפים)', 'מבקרי יום (אלפים)', 'כניסות דרך האוויר (אלפים)'],
    t_rows
)

# Safe, lightweight probes for remaining Card 05 modules
def safe_level(subj, lvl, pref, label):
    print(f"\n=== LEVEL {lvl} [{subj}] {label} ===", flush=True)
    try:
        d = fetch_json(f"https://apis.cbs.gov.il/series/catalog/level?id={lvl}&subject={subj}&format=json&download=false&lang=en&pageSize=60")
        for c in (d.get('catalogs') or {}).get('catalog') or []:
            p = c.get('path') or []
            if p[:len(pref)] == pref:
                print(f"  {p} | {c.get('name')}", flush=True)
    except Exception as e:
        print(f"  Error: {e}", flush=True)

def safe_series(path_id, label, limit=8):
    print(f"\n=== SERIES [{path_id}] {label} ===", flush=True)
    try:
        d = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={path_id}&format=json&download=false&lang=en&last=1&pageSize=30")
        series = (d.get('DataSet') or {}).get('Series') or []
        print(f"  ({len(series)} series in page)", flush=True)
        for s in series[:limit]:
            obs = (s.get('obs') or [{}])[-1]
            print(f"  ID={s['id']} | {obs.get('TimePeriod')}={obs.get('Value')} ({txt(s.get('unit'))}) | {' > '.join(leaves_of(s)[2:])[-85:]}", flush=True)
    except Exception as e:
        print(f"  Error: {e}", flush=True)

safe_level(27, 3, [27, 5], "Hotels / Accommodation Sub-topics")
safe_level(27, 3, [27, 2], "Israeli Departures Sub-topics")
safe_level(40, 3, [40, 4], "Culture Expenditure Sub-topics")
safe_level(54, 3, [54, 2], "Employee Jobs by Geographic Area Sub-topics")
safe_level(71, 4, [71, 3], "Household Income & Exp by Decile")
safe_series("53,6",   "Cinema Theaters, Screens & Tickets by District", limit=12)
safe_series("45,5,1", "Well-Being by District (Tel Aviv sample)", limit=8)
safe_series("45,3,9", "Well-Being by Large City (Jerusalem sample)", limit=8)

print("\n=== DATA.GOV.IL: social_economic_cluster ===", flush=True)
try:
    pkg = fetch_json("https://data.gov.il/api/3/action/package_show?id=social_economic_cluster")
    for res in pkg['result'].get('resources', []):
        print(f"  Res: {res.get('format')} | {res.get('name')} | {res.get('url')}", flush=True)
        if str(res.get('format', '')).upper() == 'CSV' and res.get('url'):
            raw = fetch_bytes(res['url'])
            for enc in ('utf-8-sig', 'cp1255', 'latin-1'):
                try:
                    lines = raw.decode(enc).splitlines()[:4]
                    print(f"  Decoded ({enc}):", flush=True)
                    for ln in lines:
                        print("   ", ln[:110], flush=True)
                    break
                except Exception:
                    continue
except Exception as e:
    print(f"  Error: {e}", flush=True)
