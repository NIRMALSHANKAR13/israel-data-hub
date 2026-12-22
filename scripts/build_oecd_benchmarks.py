from pathlib import Path
import csv, json, urllib.request

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_LAB = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'
HEADERS = {'User-Agent': 'IsraelDataHub/1.0 (https://github.com/NIRMALSHANKAR13/israel-data-hub)'}

PEERS = {
    'ISR': ('Israel', 'ישראל'),
    'OED': ('OECD Average', 'ממוצע ה-OECD'),
    'USA': ('United States', 'ארצות הברית'),
    'DEU': ('Germany', 'גרמניה'),
    'GBR': ('United Kingdom', 'בריטניה'),
    'JPN': ('Japan', 'יפן'),
    'KOR': ('South Korea', 'קוריאה הדרומית'),
}

INDICATORS = [
    ('SP.DYN.TFRT.IN', 'Fertility Rate (births/woman)', 'שיעור פריון (לידות לאישה)', 2),
    ('GB.XPD.RSDV.GD.ZS', 'R&D Expenditure (% GDP)', 'הוצאה למו"פ (% מהתמ"ג)', 2),
    ('MS.MIL.XPND.GD.ZS', 'Military Expenditure (% GDP)', 'הוצאה צבאית (% מהתמ"ג)', 2),
    ('NY.GDP.PCAP.PP.CD', 'GDP per Capita, PPP (current Int$)', 'תמ"ג לנפש, PPP ($)', 0),
    ('SP.DYN.LE00.IN', 'Life Expectancy at Birth (years)', 'תוחלת חיים בלידה (שנים)', 1),
    ('SI.POV.GINI', 'Gini Index (0–100)', 'מדד ג\'יני (0–100)', 1),
]

def fetch_wb(iso_list, code):
    url = (
        f"https://api.worldbank.org/v2/country/{';'.join(iso_list)}/indicator/{code}"
        f"?date=2005:2025&per_page=1000&format=json"
    )
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.loads(r.read().decode('utf-8'))
    rows = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
    out = {}
    for item in rows or []:
        iso = item.get('countryiso3code') or (item.get('country') or {}).get('id')
        yr = str(item.get('date') or '').strip()
        val = item.get('value')
        if iso in PEERS and yr and val is not None:
            out[(yr, iso)] = float(val)
    return out

iso_keys = list(PEERS.keys())
rows_en, rows_he = [], []
years_seen = set()

for code, lbl_en, lbl_he, dec in INDICATORS:
    series_map = fetch_wb(iso_keys, code)
    count = 0
    for (yr, iso), val in sorted(series_map.items(), key=lambda x: (x[0][0], x[0][1]), reverse=True):
        years_seen.add(yr)
        rounded = round(val, dec) if dec > 0 else int(round(val))
        rows_en.append([yr, lbl_en, PEERS[iso][0], rounded])
        rows_he.append([yr, lbl_he, PEERS[iso][1], rounded])
        count += 1
    print(f"  {code}: {count} peer-year rows", flush=True)

with open(LAB_DIR / 'explore_oecd_benchmarks_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['Year', 'Benchmark Metric', 'Country / Group', 'Value'])
    w.writerows(rows_en)

with open(LAB_DIR / 'explore_oecd_benchmarks_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['שנה', 'מדד השוואה', 'מדינה / קבוצה', 'ערך'])
    w.writerows(rows_he)

ecat_p = DATA / 'explore_catalog.json'
ecat = json.loads(ecat_p.read_text(encoding='utf-8'))
ecat['datasets'] = [d for d in ecat['datasets'] if d['id'] != 'explore_oecd_benchmarks']
span = f"{min(years_seen)}–{max(years_seen)}" if years_seen else "2005–2025"

ecat['datasets'].append({
    'id': 'explore_oecd_benchmarks',
    'title_en': 'Israel vs. OECD Peer Benchmarks',
    'title_he': 'ישראל מול מדדי השוואה ב-OECD',
    'subtitle_en': 'Annual World Bank benchmarks comparing Israel against the OECD average and major peers.',
    'subtitle_he': 'מדדים שנתיים מהבנק העולמי המשווים את ישראל לממוצע ה-OECD ולמדינות נבחרות.',
    'span': span,
    'source_en': 'World Bank Open Data (CC BY 4.0)',
    'source_he': 'הבנק העולמי (נתונים פתוחים)',
    'en_url': f'{RAW_LAB}/explore_oecd_benchmarks_en.csv',
    'he_url': f'{RAW_LAB}/explore_oecd_benchmarks_he.csv',
    'time_col': 0,
    'filter_col': 1,
    'category_col': 2,
    'value_cols': [3],
    'unit_prefix_en': '',
    'unit_en': '',
    'unit_prefix_he': '',
    'unit_he': '',
    'default_top_n': 7,
    'chronological_asc': False
})
ecat_p.write_text(json.dumps(ecat, ensure_ascii=False, indent=2), encoding='utf-8')
print(f"Done: {len(rows_en)} rows | span={span} | catalog modules={len(ecat['datasets'])}")
