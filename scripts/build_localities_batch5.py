from pathlib import Path
from collections import defaultdict
import csv, io, json, re, time, urllib.request, zipfile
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
    print(f"OK {stem}: {len(rows_en)} rows ({rows_en[0][0]} to {rows_en[-1][0]}) | sample={rows_en[0]}", flush=True)

# ------------------------------------------------------------------
# 1. Patch large_cities_wellbeing (CBS [45,3] - normalized spaces, zero blanks)
# ------------------------------------------------------------------
print("=== 1. Patching Large Cities Well-Being & Housing (CBS [45,3]) ===", flush=True)
d_en = fetch_json("https://apis.cbs.gov.il/series/catalog/level?id=3&subject=45&format=json&download=false&lang=en&pageSize=60")
d_he = fetch_json("https://apis.cbs.gov.il/series/catalog/level?id=3&subject=45&format=json&download=false&lang=he&pageSize=60")
he_city_map = {tuple(c['path']): c['name'] for c in ((d_he.get('catalogs') or {}).get('catalog') or []) if (c.get('path') or [])[:2] == [45, 3]}
cities = [c for c in ((d_en.get('catalogs') or {}).get('catalog') or []) if (c.get('path') or [])[:2] == [45, 3]]

city_rows_en, city_rows_he = [], []
for c in cities:
    p = c['path']
    cname_en = c['name'].strip()
    cname_he = he_city_map.get(tuple(p), cname_en).strip()
    series = []
    for page in (1, 2):
        dd = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={p[0]},{p[1]},{p[2]}&format=json&download=false&lang=en&last=1&pageSize=100&page={page}")
        batch = (dd.get('DataSet') or {}).get('Series') or []
        series.extend(batch)
        if len(batch) < 100:
            break
    m = {}
    for s in series:
        full = ' '.join(' > '.join(leaves_of(s)).lower().split())
        obs = (s.get('obs') or [{}])[-1]
        tp, val = str(obs.get('TimePeriod') or ''), obs.get('Value')
        if not tp or tp.startswith('2100') or val in (None, ''):
            continue
        v = round(float(val), 1)
        if 'employment rate aged 15' in full:
            m['emp'] = v
        elif '30% or more of their total net household income on housing' in full and 'owned' not in full and 'rental' not in full:
            m['burden'] = v
        elif 'satisfaction with the living area' in full:
            m['area'] = v
        elif 'satisfaction with public transportation' in full:
            m['transit'] = v
        elif 'life satisfaction' in full:
            m['life'] = v
        elif 'feeling safe walking alone' in full:
            m['safe'] = v
    row_vals = [m.get('emp', ''), m.get('burden', ''), m.get('area', ''), m.get('transit', ''), m.get('life', ''), m.get('safe', '')]
    city_rows_en.append([cname_en] + row_vals)
    city_rows_he.append([cname_he] + row_vals)

paired = sorted(zip(city_rows_en, city_rows_he), key=lambda x: (x[0][1] if x[0][1] != '' else -1), reverse=True)
city_rows_en = [x[0] for x in paired]
city_rows_he = [x[1] for x in paired]
write_bilingual(
    'large_cities_wellbeing',
    ['City', 'Employment Rate (%)', 'Housing Cost Burden ≥30% (%)', 'Neighborhood Satisfaction (%)', 'Public Transit Satisfaction (%)', 'Life Satisfaction (%)', 'Feel Safe After Dark (%)'],
    ['עיר', 'שיעור תעסוקה (%)', 'הוצאה לדיור מעל 30% מההכנסה (%)', 'שביעות רצון מאזור המגורים (%)', 'שביעות רצון מתחבורה ציבורית (%)', 'שביעות רצון מהחיים (%)', 'תחושת ביטחון בחשיכה (%)'],
    city_rows_en, city_rows_he
)
blanks = sum(1 for r in city_rows_en for cell in r[1:] if cell == '')
print(f"  Blank cells across all {len(city_rows_en)} cities x 6 metrics: {blanks}", flush=True)
print(f"  Last row: {city_rows_en[-1]}", flush=True)

# ------------------------------------------------------------------
# 2 & 3. Official CBS 2021 Municipal Socio-Economic Index (24_24_230t1.xlsx)
# ------------------------------------------------------------------
print("\n=== 2 & 3. Parsing Official CBS 2021 Municipal Socio-Economic Index ===", flush=True)
xbytes = fetch_bytes("https://www.cbs.gov.il/he/mediarelease/doclib/2024/230/24_24_230t1.xlsx")

def col_to_idx(ref):
    letters = ''.join(ch for ch in ref if ch.isalpha())
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch.upper()) - ord('A') + 1)
    return idx - 1

with zipfile.ZipFile(io.BytesIO(xbytes)) as zf:
    ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    sst = []
    if 'xl/sharedStrings.xml' in zf.namelist():
        for si in ET.fromstring(zf.read('xl/sharedStrings.xml')).findall('m:si', ns):
            sst.append(''.join(t.text or '' for t in si.findall('.//m:t', ns)))
    sheet_name = sorted(n for n in zf.namelist() if n.startswith('xl/worksheets/sheet'))[0]
    root = ET.fromstring(zf.read(sheet_name))
    grid_rows = []
    for row in root.findall('.//m:sheetData/m:row', ns):
        rmap = {}
        for c in row.findall('m:c', ns):
            ci = col_to_idx(c.attrib.get('r', 'A1'))
            t = c.attrib.get('t')
            v = c.find('m:v', ns)
            if v is None:
                continue
            rmap[ci] = sst[int(v.text)].strip().replace('\n', ' ') if t == 's' else (v.text or '').strip()
        if rmap:
            grid_rows.append(rmap)

# Check header row columns
for idx, r in enumerate(grid_rows[:7]):
    if 0 in r and 'MUNICIPAL STATUS' in r[0]:
        print("  Header columns:", {k: v for k, v in sorted(r.items())}, flush=True)

authorities = []
for r in grid_rows:
    try:
        # Data rows have numeric rank (col 6), cluster (col 7), index value (col 5), pop (col 4)
        name_he = r.get(2, '').strip()
        pop = float(r.get(4, ''))
        val = float(r.get(5, ''))
        rank21 = int(round(float(r.get(6, ''))))
        clus21 = int(round(float(r.get(7, ''))))
        status = r.get(0, '').strip()
        code = r.get(1, '').strip()
        if not name_he or not (1 <= clus21 <= 10):
            continue
        authorities.append({
            'status': status, 'code': code, 'name_he': name_he,
            'pop': pop, 'val': val, 'rank21': rank21, 'clus21': clus21,
            'name_en_raw': r.get(10, '').strip()
        })
    except Exception:
        continue

total_auth = len(authorities)
total_pop = sum(a['pop'] for a in authorities)
print(f"  Parsed {total_auth} local authorities | Total Index Population = {total_pop/1e6:.2f}M", flush=True)

# Dataset A: Distribution across Clusters 1-10
by_c = defaultdict(lambda: {'count': 0, 'pop': 0.0, 'vals': []})
for a in authorities:
    c = by_c[a['clus21']]
    c['count'] += 1
    c['pop'] += a['pop']
    c['vals'].append(a['val'])

cl_rows_en, cl_rows_he = [], []
for cl in range(1, 11):
    c = by_c[cl]
    pop_k = round(c['pop'] / 1000.0, 1)
    pop_pct = round(100.0 * c['pop'] / total_pop, 1)
    avg_val = round(sum(c['vals']) / len(c['vals']), 2) if c['vals'] else ''
    vals = [c['count'], pop_k, pop_pct, avg_val]
    cl_rows_en.append([f"Cluster {cl}"] + vals)
    cl_rows_he.append([f"אשכול {cl}"] + vals)

write_bilingual(
    'municipal_socioeconomic_clusters',
    ['Socio-Economic Cluster (1=Lowest, 10=Highest)', 'Local Authorities (Count)', 'Population (Thousands)', 'Share of Population (%)', 'Mean Index Value'],
    ['אשכול חברתי-כלכלי (1=נמוך, 10=גבוה)', 'מספר רשויות מקומיות', 'אוכלוסייה (אלפים)', 'חלק מהאוכלוסייה (%)', 'ערך מדד ממוצע'],
    cl_rows_en, cl_rows_he
)

# Dataset B: Top 20 Largest Cities by 2021 Index Population
CITY_EN = {
    'ירושלים': 'Jerusalem',
    'תל אביב -יפו': 'Tel Aviv-Yafo',
    'תל אביב-יפו': 'Tel Aviv-Yafo',
    'חיפה': 'Haifa',
    'ראשון לציון': 'Rishon LeZion',
    'פתח תקווה': 'Petah Tikva',
    'אשדוד': 'Ashdod',
    'נתניה': 'Netanya',
    'בני ברק': 'Bnei Brak',
    'באר שבע': 'Beersheba',
    'חולון': 'Holon',
    'רמת גן': 'Ramat Gan',
    'אשקלון': 'Ashkelon',
    'רחובות': 'Rehovot',
    'בית שמש': 'Beit Shemesh',
    'בת ים': 'Bat Yam',
    'הרצליה': 'Herzliya',
    'כפר סבא': 'Kfar Saba',
    'חדרה': 'Hadera',
    'מודיעין-מכבים-רעות': "Modi'in-Maccabim-Re'ut",
    'לוד': 'Lod',
    'מודיעין עילית': "Modi'in Illit",
    'רעננה': "Ra'anana",
    'נצרת': 'Nazareth',
    'רמלה': 'Ramla',
    'רהט': 'Rahat',
    'נהריה': 'Nahariya',
    'קריית אתא': 'Kiryat Ata',
    'גבעתיים': 'Givatayim',
    'הוד השרון': 'Hod HaSharon',
    'קריית גת': 'Kiryat Gat',
    'אילת': 'Eilat',
    'עפולה': 'Afula',
    'אום אל-פחם': 'Umm al-Fahm',
    'ביתר עילית': 'Beitar Illit',
}

def lookup_en(he_name, fallback=''):
    if he_name in CITY_EN:
        return CITY_EN[he_name]
    norm = re.sub(r'\s*-\s*', '-', he_name).strip()
    if norm in CITY_EN:
        return CITY_EN[norm]
    return fallback or he_name

# Filter to municipalities (status == '0') and pick top 20 by population, then sort by Index Value desc
top20 = sorted([a for a in authorities if a['status'] == '0'], key=lambda x: x['pop'], reverse=True)[:20]
top20.sort(key=lambda x: x['val'], reverse=True)

mc_en, mc_he = [], []
for a in top20:
    en_name = lookup_en(a['name_he'], a['name_en_raw'])
    vals = [a['clus21'], a['rank21'], round(a['val'], 2), round(a['pop'] / 1000.0, 1)]
    mc_en.append([en_name] + vals)
    mc_he.append([a['name_he']] + vals)

write_bilingual(
    'major_cities_socioeconomic',
    ['Municipality', 'Socio-Economic Cluster (1–10)', 'National Rank (1–255)', 'Index Value', 'Population (Thousands)'],
    ['רשות מקומית', 'אשכול חברתי-כלכלי (1–10)', 'דירוג ארצי (1–255)', 'ערך מדד', 'אוכלוסייה (אלפים)'],
    mc_en, mc_he
)
print("  Top 20 cities (highest to lowest index):")
for r in mc_en:
    print("   ", r)
