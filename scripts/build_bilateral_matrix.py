from pathlib import Path
from collections import defaultdict
import csv, json, time, urllib.error, urllib.request

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_LAB = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'
HEADERS = {'User-Agent': 'IsraelDataHub/1.0 (https://github.com/NIRMALSHANKAR13/israel-data-hub)'}

# (ISO3, fallback Comtrade M49 code, EN label, HE label, name keywords)
TARGET_PARTNERS = [
    ('USA', 842, 'United States',        'ארצות הברית',     ('usa', 'united states')),
    ('CHN', 156, 'China',                'סין',              ('china',)),
    ('DEU', 276, 'Germany',              'גרמניה',           ('germany',)),
    ('IND', 699, 'India',                'הודו',             ('india',)),
    ('GBR', 826, 'United Kingdom',       'בריטניה',          ('united kingdom',)),
    ('NLD', 528, 'Netherlands',          'הולנד',            ('netherlands',)),
    ('IRL', 372, 'Ireland',              'אירלנד',           ('ireland',)),
    ('FRA', 251, 'France',               'צרפת',             ('france',)),
    ('ITA', 381, 'Italy',                'איטליה',           ('italy',)),
    ('JPN', 392, 'Japan',                'יפן',              ('japan',)),
    ('KOR', 410, 'South Korea',          'קוריאה הדרומית',   ('korea',)),
    ('TUR', 792, 'Türkiye',              'טורקיה',           ('türkiye', 'turkiye', 'turkey')),
    ('ARE', 784, 'United Arab Emirates', 'איחוד האמירויות',  ('united arab emirates',)),
]

YEAR_BATCHES = ['2021,2022', '2023,2024', '2025']

def sector_for_hs2(c):
    if 1 <= c <= 24: return ('Agriculture, Food & Beverages [HS 01–24]', 'חקלאות, מזון ומשקאות [HS 01–24]')
    if c == 27: return ('Mineral Fuels, Oil & Gas [HS 27]', 'דלקים מינרליים, נפט וגז [HS 27]')
    if c == 30: return ('Pharmaceuticals [HS 30]', 'תרופות ומוצרים פרמצבטיים [HS 30]')
    if c in (25, 26, 68, 69, 70): return ('Minerals, Stone & Glass [HS 25–26, 68–70]', 'מינרלים, אבן וזכוכית [HS 25–26, 68–70]')
    if 28 <= c <= 38: return ('Chemicals & Fertilizers [HS 28–38]', 'כימיקלים ודשנים [HS 28–38]')
    if c in (39, 40): return ('Plastics & Rubber [HS 39–40]', 'פלסטיק וגומי [HS 39–40]')
    if (41 <= c <= 43) or (50 <= c <= 67): return ('Textiles, Apparel & Leather [HS 41–43, 50–67]', 'טקסטיל, הלבשה ועור [HS 41–43, 50–67]')
    if (44 <= c <= 49) or c == 94: return ('Wood, Paper & Furniture [HS 44–49, 94]', 'עץ, נייר וריהוט [HS 44–49, 94]')
    if c == 71: return ('Diamonds & Precious Metals [HS 71]', 'יהלומים ומתכות יקרות [HS 71]')
    if 72 <= c <= 83: return ('Base Metals & Metal Products [HS 72–83]', 'מתכות בסיס ומוצרי מתכת [HS 72–83]')
    if c == 84: return ('Machinery & Computers [HS 84]', 'מכונות, מחשבים וציוד מכני [HS 84]')
    if c == 85: return ('Electrical & Electronics [HS 85]', 'חשמל ואלקטרוניקה [HS 85]')
    if c == 87: return ('Motor Vehicles & Parts [HS 87]', 'כלי רכב וחלקי חילוף [HS 87]')
    if c in (86, 88, 89): return ('Aircraft, Ships & Rail [HS 86, 88–89]', 'כלי טיס, כלי שיט ורכבות [HS 86, 88–89]')
    if c == 90: return ('Optical, Medical & Precision [HS 90]', 'אופטיקה, ציוד רפואי ומדידה [HS 90]')
    if c == 93: return ('Arms & Ammunition [HS 93]', 'נשק ותחמושת [HS 93]')
    return ('Other & Unspecified Goods [HS 91–92, 95–99]', 'סחורות אחרות ובלתי מסווגות [HS 91–99]')

def fetch_comtrade(url, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8')).get('data', [])
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                wait = 7 * (attempt + 1)
                print(f"    HTTP {e.code}, retrying in {wait}s...", flush=True)
                time.sleep(wait)
            else:
                return []
        except Exception:
            time.sleep(4 * (attempt + 1))
    return []

# 1. Resolve exact partnerCodes Israel reports under in UN Comtrade v1
print("=== 1. Resolving Israel's UN Comtrade partner codes (2024 TOTAL) ===", flush=True)
probe_url = (
    "https://comtradeapi.un.org/public/v1/preview/C/A/HS?"
    "reporterCode=376&period=2024&partner2Code=0&motCode=0&customsCode=C00"
    "&flowCode=X,M&cmdCode=TOTAL&includeDesc=true"
)
probe_rows = fetch_comtrade(probe_url)
iso_to_code = {}
name_to_code = {}
for r in probe_rows:
    pc = r.get('partnerCode')
    if not pc or pc == 0:
        continue
    iso = str(r.get('partnerISO') or '').strip().upper()
    desc = str(r.get('partnerDesc') or '').strip().lower()
    if iso:
        iso_to_code[iso] = int(pc)
    if desc:
        name_to_code[desc] = int(pc)

resolved = []
for iso, fb_code, en_name, he_name, kws in TARGET_PARTNERS:
    code = iso_to_code.get(iso)
    if not code:
        for desc, pc in name_to_code.items():
            if any(kw in desc for kw in kws) and 'hong kong' not in desc and 'macao' not in desc and 'dem' not in desc:
                code = pc
                break
    code = code or fb_code
    resolved.append((code, en_name, he_name))
    print(f"  {en_name:22s} -> partnerCode={code}", flush=True)
time.sleep(2.5)

# 2. Fetch HS-2 trade per partner across 2021-2025
print("\n=== 2. Fetching bilateral HS-2 sector flows (2021–2025) ===", flush=True)
# Key: (year, partner_en, partner_he, sector_en, sector_he) -> {'X': usd, 'M': usd}
agg = defaultdict(lambda: {'X': 0.0, 'M': 0.0})
partner_totals = defaultdict(float)
years_seen = set()

for pcode, p_en, p_he in resolved:
    p_rows = 0
    for batch in YEAR_BATCHES:
        url = (
            f"https://comtradeapi.un.org/public/v1/preview/C/A/HS?"
            f"reporterCode=376&period={batch}&partnerCode={pcode}&partner2Code=0"
            f"&motCode=0&customsCode=C00&flowCode=X,M&cmdCode=AG2"
        )
        rows = fetch_comtrade(url)
        # Safety fallback if a 2-year batch ever hits the 500-row preview cap
        if len(rows) >= 500 and ',' in batch:
            rows = []
            for single_yr in batch.split(','):
                time.sleep(2.5)
                rows.extend(fetch_comtrade(url.replace(f"period={batch}", f"period={single_yr}")))
        for r in rows:
            yr = str(r.get('period') or '').strip()
            flow = str(r.get('flowCode') or '').strip()
            cmd = str(r.get('cmdCode') or '').strip()
            val = r.get('primaryValue')
            if not (yr.isdigit() and flow in ('X', 'M') and cmd.isdigit() and len(cmd) == 2 and val and float(val) > 0):
                continue
            sec_en, sec_he = sector_for_hs2(int(cmd))
            v_m = float(val) / 1e6
            agg[(yr, p_en, p_he, sec_en, sec_he)][flow] += v_m
            partner_totals[p_en] += v_m
            years_seen.add(yr)
            p_rows += 1
        time.sleep(2.5)
    print(f"  {p_en:22s}: {p_rows:4d} chapter-flow obs | total=${partner_totals[p_en]:,.0f}M", flush=True)

# 3. Write bilingual CSVs (ordered by Year desc, Partner volume desc, Trade volume desc)
partner_order = {p: idx for idx, (p, _) in enumerate(sorted(partner_totals.items(), key=lambda x: -x[1]))}
rows_en, rows_he = [], []

items_sorted = sorted(
    agg.items(),
    key=lambda kv: (-int(kv[0][0]), partner_order.get(kv[0][1], 99), -(kv[1]['X'] + kv[1]['M']))
)

for (yr, p_en, p_he, sec_en, sec_he), fm in items_sorted:
    x_val = round(fm['X'], 2)
    m_val = round(fm['M'], 2)
    bal = round(x_val - m_val, 2)
    if x_val == 0 and m_val == 0:
        continue
    rows_en.append([yr, p_en, sec_en, x_val, m_val, bal])
    rows_he.append([yr, p_he, sec_he, x_val, m_val, bal])

with open(LAB_DIR / 'explore_trade_bilateral_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['Year', 'Partner Country', 'Product Sector', 'Exports ($M)', 'Imports ($M)', 'Trade Balance ($M)'])
    w.writerows(rows_en)

with open(LAB_DIR / 'explore_trade_bilateral_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['שנה', 'מדינת שותפה', 'ענף מוצר', 'יצוא (מיליון $)', 'יבוא (מיליון $)', 'מאזן סחר (מיליון $)'])
    w.writerows(rows_he)

# 4. Register in data/explore_catalog.json
ecat_p = DATA / 'explore_catalog.json'
ecat = json.loads(ecat_p.read_text(encoding='utf-8'))
ecat['datasets'] = [d for d in ecat['datasets'] if d['id'] != 'explore_trade_bilateral']
span = f"{min(years_seen)}–{max(years_seen)}" if years_seen else "2021–2025"

ecat['datasets'].append({
    'id': 'explore_trade_bilateral',
    'title_en': 'Bilateral Trade: Partner × Product Matrix',
    'title_he': 'סחר דו-צדדי: מדינה × ענף מוצר',
    'subtitle_en': 'Exports, imports, and net trade balance by HS product sector for Israel\'s major bilateral trade partners.',
    'subtitle_he': 'יצוא, יבוא ומאזן סחר נטו לפי ענף HS מול שותפות הסחר המרכזיות של ישראל.',
    'span': span,
    'source_en': 'UN Comtrade (HS-2 Bilateral)',
    'source_he': 'UN Comtrade (דו-צדדי HS-2)',
    'en_url': f'{RAW_LAB}/explore_trade_bilateral_en.csv',
    'he_url': f'{RAW_LAB}/explore_trade_bilateral_he.csv',
    'time_col': 0,
    'filter_col': 1,
    'category_col': 2,
    'value_cols': [3, 4, 5],
    'unit_prefix_en': '$',
    'unit_en': 'M',
    'unit_prefix_he': '$',
    'unit_he': 'מיליון',
    'default_top_n': 10,
    'chronological_asc': False
})
ecat_p.write_text(json.dumps(ecat, ensure_ascii=False, indent=2), encoding='utf-8')
print(f"\nDone: {len(rows_en)} rows | span={span} | partners={len(partner_order)} | catalog modules={len(ecat['datasets'])}")
