from pathlib import Path
from collections import defaultdict
import csv, io, json, re, urllib.request
import openpyxl

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_LAB = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'}

def get_bytes(url, timeout=30):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def to_float(v):
    if v is None:
        return None
    s = str(v).strip().replace(',', '').replace('−', '-')
    if not s or s in ('..', '-', 'na', 'NA', 'null'):
        return None
    try:
        return float(s)
    except ValueError:
        return None

def title_case_locality(s):
    s = re.sub(r'\s+', ' ', str(s or '').strip())
    words = []
    for w in s.split(' '):
        parts = [p.capitalize() if p else p for p in w.split('-')]
        words.append('-'.join(parts))
    return ' '.join(words)

# ==============================================================================
# 1. GENERAL GOVERNMENT EXPENDITURE BY FUNCTION (CBS ST25-01, 2018-2025)
# ==============================================================================
print("=== 1. Building General Government Expenditure by Function (CBS ST25-01) ===", flush=True)
wb_gov = openpyxl.load_workbook(io.BytesIO(get_bytes(
    "https://www.cbs.gov.il/he/publications/DocLib/2026/25.ShnatonGeneralGovernmentSector/st25_01.xlsx"
)), data_only=True)
ws_gov = wb_gov[wb_gov.sheetnames[0]]

yr_row = list(ws_gov.iter_rows(min_row=4, max_row=4, values_only=True))[0]
year_cols = []
for ci, cell in enumerate(yr_row):
    m = re.search(r'(20\d{2})', str(cell or ''))
    if m:
        year_cols.append((ci, m.group(1)))

gov_en, gov_he = [], []
for r in ws_gov.iter_rows(min_row=6, max_row=15, values_only=True):
    en_name = str(r[0] or '').strip()
    he_name = str(r[9] or '').strip() if len(r) > 9 else en_name
    if not en_name or 'total' in en_name.lower():
        continue
    for ci, yr in year_cols:
        val = to_float(r[ci]) if ci < len(r) else None
        if val is not None:
            gov_en.append([yr, en_name, round(val, 1)])
            gov_he.append([yr, he_name, round(val, 1)])

gov_en.sort(key=lambda x: (-int(x[0]), -x[2]))
gov_he.sort(key=lambda x: (-int(x[0]), -x[2]))
gov_years = sorted({r[0] for r in gov_en})
gov_span = f"{gov_years[0]}–{gov_years[-1]}"

with open(LAB_DIR / 'explore_gov_expenditure_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['Year', 'Budget Function', 'Expenditure (NIS M)']); w.writerows(gov_en)
with open(LAB_DIR / 'explore_gov_expenditure_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['שנה', 'תחום הוצאה', 'הוצאה (מיליון ש"ח)']); w.writerows(gov_he)
print(f"  OK explore_gov_expenditure: {len(gov_en)} rows | Years: {gov_span}", flush=True)

# ==============================================================================
# 2. INBOUND TOURISM BY COUNTRY OF CITIZENSHIP (CBS API [27, 4, 5])
# ==============================================================================
print("\n=== 2. Building Inbound Tourism by Citizenship (CBS API [27, 4, 5]) ===", flush=True)
t_en_json = json.loads(get_bytes(
    "https://apis.cbs.gov.il/series/data/path?id=27,4,5&format=json&download=false&lang=en&PageSize=200&last=150"
).decode('utf-8'))
t_he_json = json.loads(get_bytes(
    "https://apis.cbs.gov.il/series/data/path?id=27,4,5&format=json&download=false&lang=he&PageSize=200&last=150"
).decode('utf-8'))

he_by_id = {s.get('id'): s for s in t_he_json.get('DataSet', {}).get('Series', [])}
en_series = t_en_json.get('DataSet', {}).get('Series', [])

SKIP_TOUR = ('total', 'continent', 'asia', 'europe', 'america', 'africa', 'oceania', 'other', 'unknown', 'not known', 'unclassified')

# Extract country name from path/name and aggregate annual totals (in Thousands)
country_yr_vals = defaultdict(lambda: defaultdict(list))  # (en_name, he_name) -> yr -> [vals]
country_totals = defaultdict(float)

for s in en_series:
    sid = s.get('id')
    s_he = he_by_id.get(sid, {})
    # CBS series path/title usually holds the country in path[-1]['name'] or s['path'] or s['title']
    def _cbs_label(obj):
        path = obj.get('path')
        if isinstance(path, list) and path:
            last = path[-1]
            return last.get('name') if isinstance(last, dict) else str(last)
        if isinstance(path, dict) and path:
            def _lvl_key(k):
                m = re.search(r'\d+', str(k))
                return (int(m.group()) if m else 99, str(k))
            best = ''
            for k in sorted(path.keys(), key=_lvl_key):
                v = path[k]
                if isinstance(v, dict) and v.get('name'):
                    best = v['name']
                elif isinstance(v, str) and v.strip():
                    best = v.strip()
            if best:
                return best
        return obj.get('name') or obj.get('title') or ''

    en_lbl = _cbs_label(s)
    he_lbl = _cbs_label(s_he) or en_lbl
    en_lbl, he_lbl = str(en_lbl).strip(), str(he_lbl).strip()
    if not en_lbl or any(k in en_lbl.lower() for k in SKIP_TOUR):
        continue

    # Prefer original (non-seasonally-adjusted) series if calc is present
    calc_val = (s.get('calc') or {}).get('value')
    if calc_val not in (None, 0, 1):
        continue

    obs = s.get('obs') or []
    is_monthly = any('-' in str(o.get('TimePeriod', '')) for o in obs[:10])
    by_yr_tmp = defaultdict(list)
    for o in obs:
        tp = str(o.get('TimePeriod', '')).strip()
        val = to_float(o.get('Value'))
        if val is None or val < 0:
            continue
        m = re.match(r'^((?:19|20)\d{2})', tp)
        if not m:
            continue
        yr = m.group(1)
        if int(yr) < 2015:
            continue
        by_yr_tmp[yr].append(val)

    for yr, vals in by_yr_tmp.items():
        if is_monthly and len(vals) < 11:
            continue
        ann = sum(vals) if is_monthly else vals[-1]
        if ann > 0:
            country_yr_vals[(en_lbl, he_lbl)][yr].append(ann)

# Deduplicate if multiple series map to same country (keep max/primary)
clean_tour = defaultdict(dict)
for (en_lbl, he_lbl), ym in country_yr_vals.items():
    for yr, vals in ym.items():
        v = round(max(vals), 1)
        clean_tour[(en_lbl, he_lbl)][yr] = v
        country_totals[(en_lbl, he_lbl)] += v

top_tour_countries = [k for k, _ in sorted(country_totals.items(), key=lambda x: -x[1])[:30]]
tour_en, tour_he = [], []
for (en_lbl, he_lbl) in top_tour_countries:
    for yr, v in clean_tour[(en_lbl, he_lbl)].items():
        tour_en.append([yr, en_lbl, v])
        tour_he.append([yr, he_lbl, v])

tour_en.sort(key=lambda x: (-int(x[0]), -x[2]))
tour_he.sort(key=lambda x: (-int(x[0]), -x[2]))
tour_years = sorted({r[0] for r in tour_en})
tour_span = f"{tour_years[0]}–{tour_years[-1]}" if tour_years else ""

with open(LAB_DIR / 'explore_tourism_citizenship_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['Year', 'Country of Citizenship', 'Tourist Arrivals (Thousands)']); w.writerows(tour_en)
with open(LAB_DIR / 'explore_tourism_citizenship_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['שנה', 'ארץ אזרחות', 'כניסות תיירים (אלפים)']); w.writerows(tour_he)
print(f"  OK explore_tourism_citizenship: {len(tour_en)} rows | {len(top_tour_countries)} countries | Years: {tour_span}", flush=True)

# ==============================================================================
# 3. ALL 255 ISRAELI LOCAL AUTHORITIES (CBS PUB 1955 t01.xlsx)
# ==============================================================================
print("\n=== 3. Building All 255 Israeli Local Authorities (CBS Pub 1955) ===", flush=True)
wb_loc = openpyxl.load_workbook(io.BytesIO(get_bytes(
    "https://www.cbs.gov.il/he/publications/DocLib/2025/1955/t01.xlsx"
)), data_only=True)
ws_loc = wb_loc[wb_loc.sheetnames[0]]

loc_en, loc_he = [], []
parsed_count = 0

for r in ws_loc.iter_rows(min_row=11, max_row=ws_loc.max_row, values_only=True):
    he_name = str(r[2] or '').strip() if len(r) > 2 else ''
    en_raw = str(r[49] or '').strip() if len(r) > 49 else ''
    pop = to_float(r[3]) if len(r) > 3 else None
    cluster = to_float(r[6]) if len(r) > 6 else None
    if not he_name or not en_raw or pop is None or cluster is None:
        continue

    en_name = title_case_locality(en_raw)
    # Code 0 (municipality) is falsy, so `r[0] or ''` would lose it.
    st_code = '' if r[0] is None else str(r[0]).strip().removesuffix('.0')
    if st_code == '0':
        m_en, m_he = 'Municipality (City)', 'עירייה'
    elif st_code == '99':
        m_en, m_he = 'Local Council', 'מועצה מקומית'
    elif st_code:
        m_en, m_he = 'Regional Council', 'מועצה אזורית'
    else:
        raise SystemExit(f'No municipal status code for {en_name}')

    cl_int = int(round(cluster))
    med_age = round(to_float(r[7]) or 0, 1)
    schooling = round(to_float(r[16]) or 0, 1)
    acad_pct = round(to_float(r[19]) or 0, 1)
    income = int(round(to_float(r[37]) or 0))
    pop_int = int(round(pop))

    # Emit both "All 255 Localities" and specific "Cluster X" slices, and "All Types" + specific type
    for slice_en, slice_he in [('All 255 Localities', 'כל 255 הרשויות'), (f'Cluster {cl_int}', f'אשכול {cl_int}')]:
        for tp_en, tp_he in [('All Municipal Types', 'כל סוגי הרשויות'), (m_en, m_he)]:
            loc_en.append([slice_en, tp_en, en_name, pop_int, income, acad_pct, schooling, med_age])
            loc_he.append([slice_he, tp_he, he_name, pop_int, income, acad_pct, schooling, med_age])
    parsed_count += 1

# Order periods: All 255 first, then Cluster 10 down to Cluster 1
order_en = {'All 255 Localities': 0, **{f'Cluster {i}': 11 - i for i in range(1, 11)}}
order_he = {'כל 255 הרשויות': 0, **{f'אשכול {i}': 11 - i for i in range(1, 11)}}
type_en = {'All Municipal Types': 0, 'Municipality (City)': 1, 'Local Council': 2, 'Regional Council': 3}
type_he = {'כל סוגי הרשויות': 0, 'עירייה': 1, 'מועצה מקומית': 2, 'מועצה אזורית': 3}

loc_en.sort(key=lambda x: (order_en.get(x[0], 99), type_en.get(x[1], 9), -x[3]))
loc_he.sort(key=lambda x: (order_he.get(x[0], 99), type_he.get(x[1], 9), -x[3]))

with open(LAB_DIR / 'explore_localities_255_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['Socio-Economic Cluster', 'Municipal Type', 'Local Authority', 'Population', 'Avg. Monthly Income Per Capita (NIS)', 'Academic Degree Holders (%)', 'Avg. Years of Schooling', 'Median Age'])
    w.writerows(loc_en)
with open(LAB_DIR / 'explore_localities_255_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['אשכול חברתי-כלכלי', 'מעמד מוניציפלי', 'רשות מקומית', 'אוכלוסייה', 'הכנסה חודשית ממוצעת לנפש (ש"ח)', 'בעלי תואר אקדמי (%)', 'שנות לימוד ממוצעות', 'גיל חציוני'])
    w.writerows(loc_he)
print(f"  OK explore_localities_255: {parsed_count} local authorities ({len(loc_en)} sliced rows)", flush=True)

# ==============================================================================
# 4. MERGE INTO data/explore_catalog.json
# ==============================================================================
cat_path = DATA / 'explore_catalog.json'
ecat = json.loads(cat_path.read_text(encoding='utf-8'))

wave3a_ids = {'explore_gov_expenditure', 'explore_tourism_citizenship', 'explore_localities_255'}
ecat['datasets'] = [d for d in ecat['datasets'] if d['id'] not in wave3a_ids]

ecat['datasets'].extend([
    {
        'id': 'explore_gov_expenditure',
        'title_en': 'General Government Expenditure by Function (COFOG)',
        'title_he': 'הוצאות המגזר הממשלתי לפי מטרה (COFOG)',
        'subtitle_en': 'Annual public spending across Defense, Education, Health, Social Protection, and Economic Affairs (NIS Millions).',
        'subtitle_he': 'הוצאה ציבורית שנתית לפי תחומים: ביטחון, חינוך, בריאות, רווחה ועניינים כלכליים (מיליוני ש"ח).',
        'span': gov_span,
        'source_en': 'Israel Central Bureau of Statistics (CBS, ST25-01)',
        'source_he': 'הלשכה המרכזית לסטטיסטיקה (למ"ס, לוח 25.1)',
        'en_url': f'{RAW_LAB}/explore_gov_expenditure_en.csv',
        'he_url': f'{RAW_LAB}/explore_gov_expenditure_he.csv',
        'time_col': 0, 'filter_col': None, 'category_col': 1, 'value_cols': [2],
        'unit_prefix_en': '₪', 'unit_en': 'M', 'unit_prefix_he': '₪', 'unit_he': 'מיליון',
        'default_top_n': 10, 'chronological_asc': False
    },
    {
        'id': 'explore_tourism_citizenship',
        'title_en': 'Inbound Tourism by Country of Citizenship',
        'title_he': 'תיירות נכנסת לישראל לפי ארץ אזרחות',
        'subtitle_en': 'Top 30 visitor source countries (Thousands of tourist arrivals).',
        'subtitle_he': '30 ארצות המקור המובילות של תיירים נכנסים לישראל (אלפים).',
        'span': tour_span,
        'source_en': 'Israel Central Bureau of Statistics (CBS API)',
        'source_he': 'הלשכה המרכזית לסטטיסטיקה (למ"ס)',
        'en_url': f'{RAW_LAB}/explore_tourism_citizenship_en.csv',
        'he_url': f'{RAW_LAB}/explore_tourism_citizenship_he.csv',
        'time_col': 0, 'filter_col': None, 'category_col': 1, 'value_cols': [2],
        'unit_prefix_en': '', 'unit_en': 'K', 'unit_prefix_he': '', 'unit_he': 'אלף',
        'default_top_n': 10, 'chronological_asc': False
    },
    {
        'id': 'explore_localities_255',
        'title_en': 'All 255 Israeli Local Authorities (Socio-Economic Profile)',
        'title_he': 'כל 255 הרשויות המקומיות בישראל (פרופיל חברתי-כלכלי)',
        'subtitle_en': 'Slice all 255 municipalities and councils by Socio-Economic Cluster (1–10) and Municipal Type across 5 indicators.',
        'subtitle_he': 'פילוח כל 255 העיריות והמועצות לפי אשכול חברתי-כלכלי (1–10) ומעמד מוניציפלי ב-5 מדדים.',
        'span': '255 Localities',
        'source_en': 'Israel Central Bureau of Statistics (CBS Pub. 1955)',
        'source_he': 'הלשכה המרכזית לסטטיסטיקה (למ"ס, פרסום 1955)',
        'en_url': f'{RAW_LAB}/explore_localities_255_en.csv',
        'he_url': f'{RAW_LAB}/explore_localities_255_he.csv',
        'time_col': 0, 'filter_col': 1, 'category_col': 2, 'value_cols': [3, 4, 5, 6, 7],
        'unit_prefix_en': '', 'unit_en': '', 'unit_prefix_he': '', 'unit_he': '',
        'default_top_n': 15, 'chronological_asc': False
    }
])

ecat['version'] = '1.1'
cat_path.write_text(json.dumps(ecat, ensure_ascii=False, indent=2), encoding='utf-8')
print(f"\n=== WAVE 3A COMPLETE: explore_catalog.json now has {len(ecat['datasets'])} interactive modules ===")
