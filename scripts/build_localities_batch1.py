from pathlib import Path
import csv, json, time, urllib.request

OUT = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}

def fetch_bytes(url, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))

def fetch_json(url):
    return json.loads(fetch_bytes(url).decode('utf-8'))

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

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}", flush=True)

def extract_obs_by_year(s):
    m = {}
    for o in s.get('obs') or []:
        tp, val = str(o.get('TimePeriod') or ''), o.get('Value')
        if tp and val not in (None, ''):
            m[tp[:4]] = round(float(val), 2)
    return m

# ------------------------------------------------------------------
# 1. Housing Cost Burden (>=30% Net Income) by Decile (CBS [45,2,4,1])
# ------------------------------------------------------------------
print("=== 1. Housing Cost Burden (>=30% Net Income) by Decile ===", flush=True)
d = fetch_json("https://apis.cbs.gov.il/series/data/path?id=45,2,4,1&format=json&download=false&lang=en&pageSize=30")
h_map = {}
for s in (d.get('DataSet') or {}).get('Series') or []:
    leaf = leaves_of(s)[-1].lower()
    obs = extract_obs_by_year(s)
    if not obs:
        continue
    key = None
    if leaf == 'total':
        key = 'total'
    elif 'bottom decile' in leaf:
        key = 'd1'
    elif 'decile 2' in leaf:
        key = 'd2'
    elif 'decile 3' in leaf:
        key = 'd3'
    elif 'decile 5' in leaf:
        key = 'd5'
    elif 'decile 8' in leaf:
        key = 'd8'
    elif 'top decile' in leaf:
        key = 'd10'
    elif 'rented' in leaf:
        key = 'rented'
    if key:
        h_map[key] = (s['id'], obs)

print("  Matched IDs:", {k: v[0] for k, v in h_map.items()}, flush=True)
h_cols = [
    ('total',  'Total Households (%)',   'סה"כ משקי בית (%)'),
    ('d1',     'Bottom Decile (D1) (%)', 'עשירון תחתון (1) (%)'),
    ('d2',     'Decile 2 (%)',           'עשירון 2 (%)'),
    ('d3',     'Decile 3 (%)',           'עשירון 3 (%)'),
    ('d5',     'Decile 5 (%)',           'עשירון 5 (%)'),
    ('d8',     'Decile 8 (%)',           'עשירון 8 (%)'),
    ('d10',    'Top Decile (D10) (%)',   'עשירון עליון (10) (%)'),
]
h_active = [(k, en, he) for k, en, he in h_cols if k in h_map]
h_years = sorted(set().union(*(h_map[k][1].keys() for k, _, _ in h_active)))
h_rows = [[y] + [h_map[k][1].get(y, '') for k, _, _ in h_active] for y in h_years]
write_bilingual('housing_cost_burden', ['Year'] + [x[1] for x in h_active], ['שנה'] + [x[2] for x in h_active], h_rows)

# ------------------------------------------------------------------
# 2 & 3. Public Transit Satisfaction & Cultural Attendance (by Group/Religiosity)
# ------------------------------------------------------------------
def build_social_groups(path_id, stem, title):
    print(f"=== {title} (CBS [{path_id}]) ===", flush=True)
    d = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={path_id}&format=json&download=false&lang=en&pageSize=40")
    matched = {}
    for s in (d.get('DataSet') or {}).get('Series') or []:
        leaf = leaves_of(s)[-1]
        ll = leaf.lower()
        obs = extract_obs_by_year(s)
        if not obs:
            continue
        key = None
        if ll == 'total':
            key = 'total'
        elif ll == 'jews':
            key = 'jews'
        elif ll == 'arabs':
            key = 'arabs'
        elif 'secular' in ll and 'arab' not in ll:
            key = 'secular'
        elif 'traditional' in ll and 'arab' not in ll:
            key = 'traditional'
        elif 'religious' in ll and 'very' not in ll and 'ultra' not in ll and 'arab' not in ll:
            key = 'religious'
        elif 'ultra-orthodox' in ll and 'arab' not in ll:
            key = 'haredi'
        if not key:
            continue
        score = (max(obs), len(obs))
        if key not in matched or score > matched[key][2]:
            matched[key] = (s['id'], obs, score, leaf)
    print("  Matched:", {k: f"{v[0]} ({v[3]})" for k, v in matched.items()}, flush=True)
    order = [
        ('total',       'Total (%)',            'סה"כ (%)'),
        ('jews',        'Jews (%)',             'יהודים (%)'),
        ('arabs',       'Arabs (%)',            'ערבים (%)'),
        ('secular',     'Secular Jews (%)',     'יהודים חילונים (%)'),
        ('traditional', 'Traditional Jews (%)', 'יהודים מסורתיים (%)'),
        ('religious',   'Religious Jews (%)',   'יהודים דתיים (%)'),
        ('haredi',      'Ultra-Orthodox (%)',   'חרדים (%)'),
    ]
    active = [(k, en, he) for k, en, he in order if k in matched]
    years = sorted(set().union(*(matched[k][1].keys() for k, _, _ in active)))
    rows = [[y] + [matched[k][1].get(y, '') for k, _, _ in active] for y in years]
    write_bilingual(stem, ['Year'] + [x[1] for x in active], ['שנה'] + [x[2] for x in active], rows)

build_social_groups('45,2,4,6',  'public_transit_satisfaction', '2. Public Transportation Satisfaction')
build_social_groups('45,2,10,5', 'cultural_attendance',         '3. Attendance at Cultural, Arts & Sports Events')

# ------------------------------------------------------------------
# COMPACT PROBE FOR BATCH 2 (9 REMAINING MODULES)
# ------------------------------------------------------------------
def probe_series(path_id, label, limit=6):
    d = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={path_id}&format=json&download=false&lang=en&last=1&pageSize=60")
    series = (d.get('DataSet') or {}).get('Series') or []
    print(f"\n=== [{path_id}] {label} ({len(series)} series) ===", flush=True)
    for s in series[:limit]:
        obs = (s.get('obs') or [{}])[-1]
        print(f"  ID={s['id']} | {obs.get('TimePeriod')}={obs.get('Value')} ({txt(s.get('unit'))}) | {' > '.join(leaves_of(s)[2:])[-85:]}")

probe_series("44,8",   "Dwellings by Construction Stage (Permits/Starts)", limit=8)
probe_series("44,2",   "Construction Begun", limit=8)
probe_series("44,3",   "Construction Completed", limit=6)
probe_series("27,4",   "Movement of Visitors (Inbound Tourism)", limit=8)
probe_series("27,5",   "Accommodation Services (Hotels)", limit=8)
probe_series("27,2",   "Departures & Returns of Israelis", limit=6)
probe_series("53,6",   "Movie Theaters & Tickets by District", limit=10)
probe_series("54,2",   "Employee Jobs by Geographic Area", limit=8)
probe_series("45,5,1", "Well-Being by District (Tel Aviv sample)", limit=8)
probe_series("45,3,9", "Well-Being by Large City (Jerusalem sample)", limit=8)

print("\n=== [40,4] Culture Expenditure (% GDP / Level 3) ===", flush=True)
d40 = fetch_json("https://apis.cbs.gov.il/series/catalog/level?id=3&subject=40&format=json&download=false&lang=en&pageSize=50")
for c in (d40.get('catalogs') or {}).get('catalog') or []:
    if (c.get('path') or [])[:2] == [40, 4]:
        print(f"  {c.get('path')} | {c.get('name')}")

print("\n=== [71,3] Household Income & Exp by Decile (Level 4) ===", flush=True)
d71 = fetch_json("https://apis.cbs.gov.il/series/catalog/level?id=4&subject=71&format=json&download=false&lang=en&pageSize=60")
for c in (d71.get('catalogs') or {}).get('catalog') or []:
    if (c.get('path') or [])[:2] == [71, 3]:
        print(f"  {c.get('path')} | {c.get('name')}")

print("\n=== DATA.GOV.IL: social_economic_cluster ===", flush=True)
pkg = fetch_json("https://data.gov.il/api/3/action/package_show?id=social_economic_cluster")
for res in pkg['result'].get('resources', []):
    print(f"  Res: {res.get('format')} | {res.get('name')} | {res.get('url')}")
    if str(res.get('format', '')).upper() == 'CSV' and res.get('url'):
        raw = fetch_bytes(res['url'])
        for enc in ('utf-8-sig', 'cp1255', 'latin-1'):
            try:
                lines = raw.decode(enc).splitlines()[:4]
                print(f"  Decoded ({enc}) sample:")
                for ln in lines:
                    print("   ", ln[:110])
                break
            except Exception:
                continue
