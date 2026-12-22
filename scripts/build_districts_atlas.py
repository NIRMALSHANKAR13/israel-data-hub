from pathlib import Path
import csv, json

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_LAB = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'

CANONICAL = [
    ('jerusalem', 'Jerusalem District', 'מחוז ירושלים'),
    ('north',     'Northern District',  'מחוז הצפון'),
    ('haifa',     'Haifa District',     'מחוז חיפה'),
    ('centr',     'Central District',   'מחוז המרכז'),
    ('tel aviv',  'Tel Aviv District',  'מחוז תל אביב'),
    ('south',     'Southern District',  'מחוז הדרום'),
]

EN_TO_HE = {en: he for _, en, he in CANONICAL}

def match_district(raw):
    low = str(raw or '').strip().lower()
    if any(k in low for k in ('national', 'total', 'israel', 'ממוצע', 'סה"כ')):
        return None
    for kw, en, he in CANONICAL:
        if kw in low:
            return (en, he)
    if 'judea' in low or 'samaria' in low or 'יהודה' in low:
        return ('Judea & Samaria', 'יהודה ושומרון')
    return (raw.strip(), raw.strip())

# 1. Enrich data/lab/israel_districts.geojson with bilingual name_he labels
gj_path = LAB_DIR / 'israel_districts.geojson'
gj = json.loads(gj_path.read_text(encoding='utf-8'))
for feat in gj.get('features', []):
    props = feat.get('properties', {})
    en_name = props.get('name', '')
    props['name_he'] = EN_TO_HE.get(en_name, en_name)
    feat['properties'] = props
gj_path.write_text(json.dumps(gj, ensure_ascii=False), encoding='utf-8')

# 2. Normalize data/districts_wellbeing_en/he.csv into Explore & Slice format
src_en = list(csv.reader(open(DATA / 'districts_wellbeing_en.csv', encoding='utf-8-sig')))
src_he = list(csv.reader(open(DATA / 'districts_wellbeing_he.csv', encoding='utf-8-sig')))

hdr_en = ['Period', 'District', *src_en[0][1:]]
hdr_he = ['תקופה', 'מחוז', *src_he[0][1:]]
out_en, out_he = [], []

for r_en, r_he in zip(src_en[1:], src_he[1:]):
    if not r_en:
        continue
    m = match_district(r_en[0])
    if not m:
        continue
    d_en, d_he = m
    out_en.append(['Latest (CBS)', d_en, *[c.strip() for c in r_en[1:]]])
    out_he.append(['עדכני (למ"ס)', d_he, *[c.strip() for c in r_he[1:]]])

with open(LAB_DIR / 'explore_districts_wellbeing_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(hdr_en); w.writerows(out_en)

with open(LAB_DIR / 'explore_districts_wellbeing_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(hdr_he); w.writerows(out_he)

# 3. Register in data/explore_catalog.json with map_url
ecat_p = DATA / 'explore_catalog.json'
ecat = json.loads(ecat_p.read_text(encoding='utf-8'))
ecat['datasets'] = [d for d in ecat['datasets'] if d['id'] != 'explore_districts_wellbeing']

ecat['datasets'].append({
    'id': 'explore_districts_wellbeing',
    'title_en': 'Israel Districts Atlas: Well-Being & Quality of Life',
    'title_he': 'אטלס מחוזות ישראל: איכות חיים ורווחה',
    'subtitle_en': 'Interactive district choropleth comparing employment, housing burden, healthcare trust, life satisfaction, and safety across Israel\'s districts.',
    'subtitle_he': 'מפת מחוזות אינטראקטיבית המשווה תעסוקה, עומס דיור, אמון בבריאות, שביעות רצון מהחיים וביטחון אישי.',
    'span': '6 Districts',
    'source_en': 'Central Bureau of Statistics (CBS) & geoBoundaries (CC BY 4.0)',
    'source_he': 'הלשכה המרכזית לסטטיסטיקה (למ"ס) ו-geoBoundaries',
    'en_url': f'{RAW_LAB}/explore_districts_wellbeing_en.csv',
    'he_url': f'{RAW_LAB}/explore_districts_wellbeing_he.csv',
    'map_url': f'{RAW_LAB}/israel_districts.geojson',
    'map_name': 'israel_districts',
    'default_view': 'map',
    'time_col': 0,
    'filter_col': None,
    'category_col': 1,
    'value_cols': list(range(2, len(hdr_en))),
    'unit_prefix_en': '',
    'unit_en': '%',
    'unit_prefix_he': '',
    'unit_he': '%',
    'default_top_n': 0,
    'chronological_asc': False
})
ecat_p.write_text(json.dumps(ecat, ensure_ascii=False, indent=2), encoding='utf-8')

print(f"OK Item 4: {len(out_en)} districts written | metrics: {hdr_en[2:]}")
print(f"  GeoJSON features: {[(f['properties']['name'], f['properties']['name_he']) for f in gj['features']]}")
print(f"  Explore modules: {len(ecat['datasets'])}")
