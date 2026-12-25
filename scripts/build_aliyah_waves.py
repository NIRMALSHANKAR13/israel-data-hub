from pathlib import Path
from datetime import datetime
import csv, io, json, re, urllib.request
import openpyxl
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from official_overrides import ALIYAH_BY_CONTINENT

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_LAB = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'
URL = 'https://www.cbs.gov.il/he/publications/DocLib/2026/2.ShnatonPopulation/st02_35.xlsx'
HEADERS = {'User-Agent': 'IsraelDataHub/1.0 (https://github.com/NIRMALSHANKAR13/israel-data-hub)'}

def to_num(v):
    if v is None:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(',', '')
    if not s or s in ('..', '-', '–', '—', 'x', 'X'):
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0

def parse_year_label(val):
    if val is None:
        return None
    s = str(val).strip()
    if '15.5' in s and '31.12.1948' in s:
        return 1948
    # Footnote marks may sit before or after the year: "(5)2020", "2020 (5)", "2020*".
    # Multi-year rows such as "2020-2024" are period totals and must never be read as one year.
    s = re.sub(r'\(\d+\)|\*', '', s).strip()
    if re.fullmatch(r'(?:19|20)\d{2}', s):
        y = int(s)
        return y if 1948 <= y <= datetime.now().year else None
    return None

req = urllib.request.Request(URL, headers=HEADERS)
with urllib.request.urlopen(req, timeout=30) as r:
    wb = openpyxl.load_workbook(io.BytesIO(r.read()), data_only=True)

records = {}  # year -> dict

for sheet_name in wb.sheetnames:
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    p_col = None
    for row in rows:
        for idx, cell in enumerate(row):
            if parse_year_label(cell) is not None and idx >= 8:
                p_col = idx
                break
        if p_col is not None:
            break
    if p_col is None:
        continue

    for row in rows:
        if len(row) <= p_col:
            continue
        yr = parse_year_label(row[p_col])
        if yr is None:
            continue
        total = int(round(to_num(row[p_col - 1])))
        if total <= 0:
            continue
        asia = int(round(to_num(row[p_col - 2])))
        africa = int(round(to_num(row[p_col - 3])))
        europe = int(round(to_num(row[p_col - 4])))
        amer_oc = int(round(to_num(row[p_col - 5])))
        not_known = int(round(to_num(row[p_col - 6])))
        pct_as_af = round(to_num(row[p_col - 7]), 1)
        pct_eu_am = round(to_num(row[p_col - 8]), 1)

        records[yr] = {
            'total': total,
            'europe': europe,
            'asia': asia,
            'africa': africa,
            'amer_oc': amer_oc,
            'not_known': not_known,
            'pct_eu_am': pct_eu_am,
            'pct_as_af': pct_as_af,
        }

for yr, rec in ALIYAH_BY_CONTINENT.items():
    if yr not in records:
        records[yr] = dict(rec)
        print(f"NOTE {yr}: not found in the current table; used the figures in official_overrides.py")

years = sorted(records.keys())
missing = sorted(set(range(1948, years[-1] + 1)) - set(years))
if missing:
    raise SystemExit(f"Missing years in the CBS table: {missing}")
for yr, rec in records.items():
    parts = sum(rec[k] for k in ('europe', 'asia', 'africa', 'amer_oc', 'not_known'))
    if abs(parts - rec['total']) > 5:
        print(f"WARN {yr}: continents add to {parts}, total is {rec['total']}")

span = f"{years[0]}–{years[-1]}"

# 1. Explore & Slice CSVs (newest -> oldest)
CONTINENTS = [
    ('europe',    'Europe',            'אירופה'),
    ('asia',      'Asia',              'אסיה'),
    ('africa',    'Africa',            'אפריקה'),
    ('amer_oc',   'America & Oceania', 'אמריקה ואוקיאניה'),
    ('not_known', 'Not Known',         'לא ידוע'),
]

exp_en, exp_he = [], []
for yr in reversed(years):
    rec = records[yr]
    for key, en_lbl, he_lbl in CONTINENTS:
        exp_en.append([str(yr), en_lbl, rec[key]])
        exp_he.append([str(yr), he_lbl, rec[key]])

with open(LAB_DIR / 'explore_aliyah_waves_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['Year', 'Origin Continent', 'Immigrants (Olim)'])
    w.writerows(exp_en)

with open(LAB_DIR / 'explore_aliyah_waves_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['שנה', 'יבשת מוצא', 'עולים'])
    w.writerows(exp_he)

# 2. Compare Indicators CSVs (YEAR axis, chronological 1948 -> 2025)
cmp_hdr_en = [
    'Year',
    'Total Immigrants (Olim)',
    'Europe',
    'Asia',
    'Africa',
    'America & Oceania',
    'Europe / America Share (%)',
    'Asia / Africa Share (%)'
]
cmp_hdr_he = [
    'שנה',
    'סה"כ עולים',
    'אירופה',
    'אסיה',
    'אפריקה',
    'אמריקה ואוקיאניה',
    'חלק אירופה ואמריקה (%)',
    'חלק אסיה ואפריקה (%)'
]

cmp_rows = []
for yr in years:
    r = records[yr]
    cmp_rows.append([
        str(yr), r['total'], r['europe'], r['asia'], r['africa'], r['amer_oc'],
        r['pct_eu_am'], r['pct_as_af']
    ])

with open(LAB_DIR / 'lab_aliyah_waves_annual_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(cmp_hdr_en); w.writerows(cmp_rows)
with open(LAB_DIR / 'lab_aliyah_waves_annual_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(cmp_hdr_he); w.writerows(cmp_rows)

# 3. Register in data/explore_catalog.json
ecat_p = DATA / 'explore_catalog.json'
ecat = json.loads(ecat_p.read_text(encoding='utf-8'))
ecat['datasets'] = [d for d in ecat['datasets'] if d['id'] != 'explore_aliyah_waves']
ecat['datasets'].append({
    'id': 'explore_aliyah_waves',
    'title_en': 'Long-Run Aliyah Waves by Continent (1948–2025)',
    'title_he': 'גלי עלייה ארוכי טווח לפי יבשת מוצא (1948–2025)',
    'subtitle_en': 'Annual immigration to Israel by continent of last residence since statehood (CBS Statistical Abstract Table 2.35).',
    'subtitle_he': 'עולים לישראל לפי יבשת מגורים אחרונה מאז קום המדינה (שנתון סטטיסטי למ"ס, לוח 2.35).',
    'span': span,
    'source_en': 'Central Bureau of Statistics (CBS Statistical Abstract, Table 2.35)',
    'source_he': 'הלשכה המרכזית לסטטיסטיקה (שנתון סטטיסטי, לוח 2.35)',
    'en_url': f'{RAW_LAB}/explore_aliyah_waves_en.csv',
    'he_url': f'{RAW_LAB}/explore_aliyah_waves_he.csv',
    'time_col': 0,
    'filter_col': None,
    'category_col': 1,
    'value_cols': [2],
    'unit_prefix_en': '',
    'unit_en': '',
    'unit_prefix_he': '',
    'unit_he': '',
    'default_top_n': 5,
    'chronological_asc': False
})
ecat_p.write_text(json.dumps(ecat, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

# 4. Register in data/catalog.json (YEAR axis)
cat_p = DATA / 'catalog.json'
cat = json.loads(cat_p.read_text(encoding='utf-8'))
cat['datasets'] = [d for d in cat['datasets'] if d['id'] != 'lab_aliyah_waves_annual']
cat['datasets'].append({
    'id': 'lab_aliyah_waves_annual',
    'axis': 'YEAR',
    'domain': 'demographics',
    'span': span,
    'en_url': f'{RAW_LAB}/lab_aliyah_waves_annual_en.csv',
    'he_url': f'{RAW_LAB}/lab_aliyah_waves_annual_he.csv',
    'title_en': 'Long-Run Aliyah Waves by Continent',
    'title_he': 'גלי עלייה ארוכי טווח לפי יבשת מוצא',
    'source_en': 'Central Bureau of Statistics (CBS Table 2.35)',
    'source_he': 'הלשכה המרכזית לסטטיסטיקה (לוח 2.35)',
    'series': [{'col': i, 'en': cmp_hdr_en[i], 'he': cmp_hdr_he[i]} for i in range(1, len(cmp_hdr_en))]
})
cat_p.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

print(f"OK Item 8A: {len(years)} years ({span}) | 1948={records[1948]['total']:,} | 1990={records.get(1990, {}).get('total', 0):,} | {years[-1]}={records[years[-1]]['total']:,}")
