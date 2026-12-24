from pathlib import Path
from collections import defaultdict
import csv, io, json, time, urllib.request, zipfile
import xml.etree.ElementTree as ET

OUT = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}

def fetch_bytes(url, retries=3, timeout=25):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.2 * (attempt + 1))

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

def write_bilingual(stem, en_header, he_header, rows_en, rows_he=None):
    if rows_he is None:
        rows_he = rows_en
    for suffix, header, rows in [('en', en_header, rows_en), ('he', he_header, rows_he)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows_en)} rows ({rows_en[0][0]} to {rows_en[-1][0]}) | latest={rows_en[-1]}", flush=True)

def fetch_single_series(sid, last=120, lang='en'):
    d = fetch_json(f"https://apis.cbs.gov.il/series/data/list?id={sid}&format=json&download=false&lang={lang}&last={last}")
    series = (d.get('DataSet') or {}).get('Series') or []
    return series[0] if series else {}

# ------------------------------------------------------------------
# 1. Monthly Israeli Departures & Returns Abroad (CBS [27,2,1])
# ------------------------------------------------------------------
print("=== 1. Monthly Israeli Departures & Returns Abroad (Thousands) ===", flush=True)
dep_ids = [36750, 36776, 36730]  # Original Departures, Original Returns, Seasonally Adjusted Departures
for sid in dep_ids:
    s_he = fetch_single_series(sid, last=1, lang='he')
    print(f"  Verify HE ID={sid}: calc={txt(s_he.get('calc'))} | {' > '.join(leaves_of(s_he)[-2:])}", flush=True)

dep_map = defaultdict(dict)
for sid in dep_ids:
    s = fetch_single_series(sid, last=100)
    for o in s.get('obs') or []:
        tp, val = str(o.get('TimePeriod') or ''), o.get('Value')
        if tp and val not in (None, ''):
            dep_map[sid][tp] = round(float(val), 1)
dep_periods = sorted(set().union(*(dep_map[i].keys() for i in dep_ids)))
dep_rows = [[p] + [dep_map[i].get(p, '') for i in dep_ids] for p in dep_periods]
write_bilingual(
    'israeli_departures_monthly',
    ['Month', 'Israeli Departures (Thousands)', 'Israeli Returns (Thousands)', 'Departures Seasonally Adj. (Thousands)'],
    ['חודש', 'יציאות ישראלים לחו"ל (אלפים)', 'חזרות ישראלים מחו"ל (אלפים)', 'יציאות מנוכות עונתיות (אלפים)'],
    dep_rows
)

# ------------------------------------------------------------------
# 2. National Expenditure on Culture, Entertainment & Sport by Financing Sector (CBS [40,4,3])
# ------------------------------------------------------------------
print("\n=== 2. National Expenditure on Culture & Sport by Financing Sector (NIS Millions) ===", flush=True)
cul_ids = [621623, 621638, 621667, 621653, 621680]
cul_map = defaultdict(dict)
for sid in cul_ids:
    s = fetch_single_series(sid, last=40)
    for o in s.get('obs') or []:
        tp, val = str(o.get('TimePeriod') or ''), o.get('Value')
        if tp and val not in (None, ''):
            cul_map[sid][tp[:4]] = round(float(val), 1)
cul_years = sorted(set().union(*(cul_map[i].keys() for i in cul_ids)))
# CBS mixes units inside the four sector series: some years hold NIS millions, others the
# constant 100.0 (a percentage of itself). Keep amounts only. Where exactly one sector is
# missing, it is the total minus the other three; otherwise leave the year blank.
cul_rows = []
for y in cul_years:
    total = cul_map[cul_ids[0]].get(y, '')
    parts = [None if cul_map[i].get(y) in (None, 100.0) else cul_map[i][y] for i in cul_ids[1:]]
    if total != '' and parts.count(None) == 1:
        parts[parts.index(None)] = round(total - sum(p for p in parts if p is not None), 1)
    if None in parts:
        parts = [''] * 4
    elif abs(sum(parts) - total) > 1:
        raise SystemExit(f'Culture sectors do not add up in {y}')
    cul_rows.append([y, total] + parts)
write_bilingual(
    'culture_expenditure_financing',
    ['Year', 'Total Expenditure (NIS M)', 'Households (NIS M)', 'Local Authorities (NIS M)',
     'Central Government (NIS M)', 'Non-Profit Institutions (NIS M)'],
    ['שנה', 'סה"כ הוצאה (מיליוני ש"ח)', 'משקי בית (מיליוני ש"ח)', 'רשויות מקומיות (מיליוני ש"ח)',
     'ממשלה ומוסדות לאומיים (מיליוני ש"ח)', 'מלכ"רים (מיליוני ש"ח)'],
    cul_rows
)

# ------------------------------------------------------------------
# 3. Well-Being & Economic Comparison by District (CBS [45,5])
# ------------------------------------------------------------------
print("\n=== 3. Regional Well-Being & Economic Indicators by District (CBS [45,5]) ===", flush=True)
d_dist_en = fetch_json("https://apis.cbs.gov.il/series/catalog/level?id=3&subject=45&format=json&download=false&lang=en&pageSize=60")
d_dist_he = fetch_json("https://apis.cbs.gov.il/series/catalog/level?id=3&subject=45&format=json&download=false&lang=he&pageSize=60")
he_dist = {tuple(c['path']): c['name'] for c in ((d_dist_he.get('catalogs') or {}).get('catalog') or []) if (c.get('path') or [])[:2] == [45, 5]}
dists = [c for c in ((d_dist_en.get('catalogs') or {}).get('catalog') or []) if (c.get('path') or [])[:2] == [45, 5]]

dist_rows_en, dist_rows_he = [], []
for idx, c in enumerate(dists):
    p = c['path']
    d_en = c['name']
    d_he = he_dist.get(tuple(p), d_en)
    series = []
    for page in (1, 2):
        dd = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={p[0]},{p[1]},{p[2]}&format=json&download=false&lang=en&last=1&pageSize=100&page={page}")
        batch = (dd.get('DataSet') or {}).get('Series') or []
        series.extend(batch)
        if len(batch) < 100:
            break
    m = {}
    for s in series:
        full = ' > '.join(leaves_of(s)).lower()
        obs = (s.get('obs') or [{}])[-1]
        val = obs.get('Value')
        if val in (None, ''):
            continue
        v = round(float(val), 1)
        if 'employment rate aged 15' in full:
            m['emp'] = v
        elif 'gross median income of all households from work' in full:
            m['inc'] = round(float(val) / 1000.0, 2) if float(val) > 500 else round(float(val), 2)
        elif '30% or more of their total net household income on housing' in full and 'owned' not in full and 'rental' not in full:
            m['burden'] = v
        elif 'trust in the healthcare system' in full:
            m['health'] = v
        elif 'satisfied with their life' in full or 'life satisfaction' in full:
            m['life'] = v
        elif 'feel safe walking alone' in full or 'safe walking alone' in full:
            m['safe'] = v
    if idx == 0:
        print(f"  Tel Aviv sample matched ({len(series)} total series): {m}", flush=True)
    row_vals = [m.get('emp', ''), m.get('burden', ''), m.get('health', ''), m.get('life', ''), m.get('safe', '')]
    dist_rows_en.append([d_en] + row_vals)
    dist_rows_he.append([d_he] + row_vals)

write_bilingual(
    'districts_wellbeing',
    ['District', 'Employment Rate (%)', 'Housing Cost Burden ≥30% (%)', 'Trust in Healthcare (%)', 'Life Satisfaction (%)', 'Feel Safe After Dark (%)'],
    ['מחוז', 'שיעור תעסוקה (%)', 'הוצאה לדיור מעל 30% מההכנסה (%)', 'אמון במערכת הבריאות (%)', 'שביעות רצון מהחיים (%)', 'תחושת ביטחון בחשיכה (%)'],
    dist_rows_en, dist_rows_he
)

# ------------------------------------------------------------------
# 4. Inspect Herzliya [45,3] series labels (to fix blanks in large_cities_wellbeing)
# ------------------------------------------------------------------
print("\n=== 4. Inspecting Herzliya Indicator Labels ([45,3]) ===", flush=True)
d_c_en = fetch_json("https://apis.cbs.gov.il/series/catalog/level?id=3&subject=45&format=json&download=false&lang=en&pageSize=60")
herz = [c for c in ((d_c_en.get('catalogs') or {}).get('catalog') or []) if (c.get('path') or [])[:2] == [45, 3] and 'herz' in c['name'].lower()]
if herz:
    hp = herz[0]['path']
    h_series = []
    for page in (1, 2):
        dd = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={hp[0]},{hp[1]},{hp[2]}&format=json&download=false&lang=en&last=1&pageSize=100&page={page}")
        batch = (dd.get('DataSet') or {}).get('Series') or []
        h_series.extend(batch)
        if len(batch) < 100:
            break
    print(f"  Herzliya path={hp} | total series={len(h_series)}", flush=True)
    for s in h_series:
        lv = leaves_of(s)
        full = ' > '.join(lv[3:])
        if any(k in full.lower() for k in ['employ', 'dwell', 'area', 'life', '30%', 'density', 'safe', 'income', 'trust', 'transit', 'transport']):
            obs = (s.get('obs') or [{}])[-1]
            print(f"    {obs.get('TimePeriod')}={obs.get('Value')} | {full}", flush=True)

# ------------------------------------------------------------------
# 5. Inspect Official CBS 2021 Municipal Socio-Economic Index Excel (24_24_230t1.xlsx)
# ------------------------------------------------------------------
print("\n=== 5. Inspecting Official CBS 2021 Socio-Economic Index Excel ===", flush=True)
try:
    xbytes = fetch_bytes("https://www.cbs.gov.il/he/mediarelease/doclib/2024/230/24_24_230t1.xlsx")
    with zipfile.ZipFile(io.BytesIO(xbytes)) as zf:
        sheets = [n for n in zf.namelist() if n.startswith('xl/worksheets/sheet')]
        print("  Sheets:", sheets, flush=True)
        ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        sst = []
        if 'xl/sharedStrings.xml' in zf.namelist():
            root_s = ET.fromstring(zf.read('xl/sharedStrings.xml'))
            for si in root_s.findall('m:si', ns):
                sst.append(''.join(t.text or '' for t in si.findall('.//m:t', ns)))
        root = ET.fromstring(zf.read(sorted(sheets)[0]))
        rows_preview = []
        for row in root.findall('.//m:sheetData/m:row', ns)[:18]:
            vals = []
            for c in row.findall('m:c', ns):
                t = c.attrib.get('t')
                v = c.find('m:v', ns)
                if v is None:
                    vals.append('')
                elif t == 's':
                    vals.append(sst[int(v.text)].strip().replace('\n', ' '))
                else:
                    vals.append(v.text)
            if any(vals):
                rows_preview.append(vals)
        for i, r in enumerate(rows_preview):
            print(f"  Row {i:2d}: {r[:10]}", flush=True)
except Exception as e:
    print(f"  Excel error: {e}", flush=True)
