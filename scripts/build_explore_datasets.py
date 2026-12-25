from pathlib import Path
from collections import defaultdict
import csv, json, time, urllib.error, urllib.request

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_DATA = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data'
RAW_LAB = f'{RAW_DATA}/lab'
HEADERS = {'User-Agent': 'IsraelDataHub/1.0 (https://github.com/NIRMALSHANKAR13/israel-data-hub)'}

YEARS = list(range(2015, 2026))  # Automatically skips any year not yet published

# Standardized concise EN + official HE names for major trading partners (ISO3)
PARTNER_NAMES = {
    'USA': ('United States', 'ארצות הברית'),
    'CHN': ('China', 'סין'),
    'DEU': ('Germany', 'גרמניה'),
    'IRL': ('Ireland', 'אירלנד'),
    'NLD': ('Netherlands', 'הולנד'),
    'GBR': ('United Kingdom', 'בריטניה'),
    'IND': ('India', 'הודו'),
    'CHE': ('Switzerland', 'שווייץ'),
    'TUR': ('Türkiye', 'טורקיה'),
    'ITA': ('Italy', 'איטליה'),
    'BEL': ('Belgium', 'בלגיה'),
    'FRA': ('France', 'צרפת'),
    'ESP': ('Spain', 'ספרד'),
    'JPN': ('Japan', 'יפן'),
    'KOR': ('South Korea', 'דרום קוריאה'),
    'RUS': ('Russia', 'רוסיה'),
    'HKG': ('Hong Kong', 'הונג קונג'),
    'TWN': ('Taiwan', 'טאיוואן'),
    'SGP': ('Singapore', 'סינגפור'),
    'BRA': ('Brazil', 'ברזיל'),
    'CAN': ('Canada', 'קנדה'),
    'POL': ('Poland', 'פולין'),
    'CZE': ('Czechia', 'צ׳כיה'),
    'HUN': ('Hungary', 'הונגריה'),
    'ROU': ('Romania', 'רומניה'),
    'GRC': ('Greece', 'יוון'),
    'CYP': ('Cyprus', 'קפריסין'),
    'AUT': ('Austria', 'אוסטריה'),
    'SWE': ('Sweden', 'שוודיה'),
    'DNK': ('Denmark', 'דנמרק'),
    'FIN': ('Finland', 'פינלנד'),
    'NOR': ('Norway', 'נורווגיה'),
    'PRT': ('Portugal', 'פורטוגל'),
    'AUS': ('Australia', 'אוסטרליה'),
    'MEX': ('Mexico', 'מקסיקו'),
    'ZAF': ('South Africa', 'דרום אפריקה'),
    'THA': ('Thailand', 'תאילנד'),
    'VNM': ('Vietnam', 'וייטנאם'),
    'MYS': ('Malaysia', 'מלזיה'),
    'IDN': ('Indonesia', 'אינדונזיה'),
    'PHL': ('Philippines', 'הפיליפינים'),
    'UKR': ('Ukraine', 'אוקראינה'),
    'ARE': ('United Arab Emirates', 'איחוד האמירויות'),
    'EGY': ('Egypt', 'מצרים'),
    'JOR': ('Jordan', 'ירדן'),
    'MAR': ('Morocco', 'מרוקו'),
    'BHR': ('Bahrain', 'בחריין'),
    'ARG': ('Argentina', 'ארגנטינה'),
    'CHL': ('Chile', 'צ׳ילה'),
    'COL': ('Colombia', 'קולומביה'),
    'PER': ('Peru', 'פרו'),
    'AZE': ('Azerbaijan', 'אזרבייג׳ן'),
    'KAZ': ('Kazakhstan', 'קזחסטן'),
    'UZB': ('Uzbekistan', 'אוזבקיסטן'),
    'GEO': ('Georgia', 'גאורגיה'),
    'BGR': ('Bulgaria', 'בולגריה'),
    'SVK': ('Slovakia', 'סלובקיה'),
    'SVN': ('Slovenia', 'סלובניה'),
    'HRV': ('Croatia', 'קרואטיה'),
    'LTU': ('Lithuania', 'ליטא'),
    'LVA': ('Latvia', 'לטביה'),
    'EST': ('Estonia', 'אסטוניה'),
    'LUX': ('Luxembourg', 'לוקסמבורג'),
    'NZL': ('New Zealand', 'ניו זילנד'),
    'NGA': ('Nigeria', 'ניגריה'),
    'KEN': ('Kenya', 'קניה'),
    'ETH': ('Ethiopia', 'אתיופיה'),
    'PAN': ('Panama', 'פנמה'),
    'CRI': ('Costa Rica', 'קוסטה ריקה'),
    'ECU': ('Ecuador', 'אקוודור'),
    'SRB': ('Serbia', 'סרביה'),
    'MDA': ('Moldova', 'מולדובה'),
    'BLR': ('Belarus', 'בלארוס'),
    'S19': ('Other Asia, nes', 'אסיה (אחר)'),
}

EXCLUDE_ISO = {'W00', 'X1', 'X2', '_X', 'S19', '', 'XX'}

def hs2_to_sector(code_str):
    s = str(code_str or '').strip()
    if not s.isdigit() or len(s) > 2:
        return None
    c = int(s)
    if 1 <= c <= 24:    return ('Agriculture, Food & Beverages [HS 01–24]', 'חקלאות, מזון ומשקאות [HS 01–24]')
    if c in (25, 26, 68, 69, 70): return ('Minerals, Stone & Glass [HS 25–26, 68–70]', 'מינרלים, אבן וזכוכית [HS 25–26, 68–70]')
    if c == 27:         return ('Mineral Fuels, Oil & Gas [HS 27]', 'דלקים מינרליים, נפט וגז [HS 27]')
    if c == 30:         return ('Pharmaceuticals [HS 30]', 'תרופות ומוצרים פרמצבטיים [HS 30]')
    if 28 <= c <= 38:   return ('Chemicals & Fertilizers [HS 28–38]', 'כימיקלים ודשנים [HS 28–38]')
    if c in (39, 40):   return ('Plastics & Rubber [HS 39–40]', 'פלסטיק וגומי [HS 39–40]')
    if (41 <= c <= 43) or (50 <= c <= 67): return ('Textiles, Apparel & Leather [HS 41–43, 50–67]', 'טקסטיל, הלבשה ועור [HS 41–43, 50–67]')
    if (44 <= c <= 49) or c == 94: return ('Wood, Paper & Furniture [HS 44–49, 94]', 'עץ, נייר וריהוט [HS 44–49, 94]')
    if c == 71:         return ('Diamonds & Precious Metals [HS 71]', 'יהלומים ומתכות יקרות [HS 71]')
    if 72 <= c <= 83:   return ('Base Metals & Metal Products [HS 72–83]', 'מתכות בסיס ומוצרי מתכת [HS 72–83]')
    if c == 84:         return ('Machinery & Computers [HS 84]', 'מכונות, מחשבים וציוד מכני [HS 84]')
    if c == 85:         return ('Electrical & Electronics [HS 85]', 'חשמל ואלקטרוניקה [HS 85]')
    if c == 87:         return ('Motor Vehicles & Parts [HS 87]', 'כלי רכב וחלקי חילוף [HS 87]')
    if c in (86, 88, 89): return ('Aircraft, Ships & Rail [HS 86, 88–89]', 'כלי טיס, כלי שיט ורכבות [HS 86, 88–89]')
    if c == 90:         return ('Optical, Medical & Precision [HS 90]', 'אופטיקה, ציוד רפואי ומדידה [HS 90]')
    if c == 93:         return ('Arms & Ammunition [HS 93]', 'נשק ותחמושת [HS 93]')
    return ('Other & Unspecified Goods [HS 91–92, 95–99]', 'סחורות אחרות ובלתי מסווגות [HS 91–99]')

def fetch_comtrade(url, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8')).get('data', [])
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                wait = 8 * (attempt + 1)
                print(f"    [HTTP {e.code}] backing off {wait}s...", flush=True)
                time.sleep(wait)
            else:
                print(f"    [HTTP {e.code}] skipping", flush=True)
                return []
        except Exception as e:
            if attempt == retries - 1:
                print(f"    [ERR] {e}", flush=True)
                return []
            time.sleep(5 * (attempt + 1))
    return []

# ==============================================================================
# 1. UN COMTRADE: BILATERAL TRADE BY PARTNER COUNTRY
# ==============================================================================
print("=== 1. Fetching UN Comtrade: Israel Trade by Partner Country ===", flush=True)
partner_totals = defaultdict(float)
partner_desc_fallback = {}
partner_records = defaultdict(float)  # (yr, flow, iso) -> value_usd
partner_years = set()

for yr in YEARS:
    url = (
        f"https://comtradeapi.un.org/public/v1/preview/C/A/HS?"
        f"reporterCode=376&period={yr}&cmdCode=TOTAL&flowCode=X,M"
        f"&partner2Code=0&motCode=0&customsCode=C00&includeDesc=true"
    )
    rows = fetch_comtrade(url)
    kept = 0
    for r in rows:
        pcode = r.get('partnerCode')
        iso = str(r.get('partnerISO') or '').strip().upper()
        flow = str(r.get('flowCode') or '').strip().upper()
        val = r.get('primaryValue')
        desc = str(r.get('partnerDesc') or '').strip()
        if pcode == 0 or iso in EXCLUDE_ISO or 'nes' in desc.lower() or flow not in ('X', 'M') or not val or val <= 0:
            continue
        partner_records[(str(yr), flow, iso)] += float(val)
        partner_totals[iso] += float(val)
        partner_desc_fallback[iso] = desc
        kept += 1
    if kept:
        partner_years.add(str(yr))
    print(f"  {yr}: {len(rows):3d} raw rows -> {kept:3d} bilateral country records", flush=True)
    time.sleep(3.5)

top_isos = [iso for iso, _ in sorted(partner_totals.items(), key=lambda x: -x[1])[:35]]
unmapped_isos = [iso for iso in top_isos if iso not in PARTNER_NAMES]

p_rows_en, p_rows_he = [], []
for yr in sorted(partner_years, reverse=True):
    for flow, fl_en, fl_he in [('X', 'Exports', 'יצוא'), ('M', 'Imports', 'יבוא')]:
        # Sort descending by value within each (year, flow)
        yr_items = []
        for iso in top_isos:
            v = partner_records.get((yr, flow, iso), 0.0)
            if v > 0:
                yr_items.append((iso, round(v / 1e6, 2)))
        yr_items.sort(key=lambda x: -x[1])
        for iso, val_m in yr_items:
            en_name, he_name = PARTNER_NAMES.get(iso, (partner_desc_fallback.get(iso, iso), partner_desc_fallback.get(iso, iso)))
            p_rows_en.append([yr, fl_en, en_name, val_m])
            p_rows_he.append([yr, fl_he, he_name, val_m])

with open(LAB_DIR / 'explore_trade_partners_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['Year', 'Flow', 'Partner Country', 'Trade Value ($M)']); w.writerows(p_rows_en)
with open(LAB_DIR / 'explore_trade_partners_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['שנה', 'זרם סחר', 'מדינת שותפה', 'ערך סחר (מיליון $)']); w.writerows(p_rows_he)

# ==============================================================================
# 2. UN COMTRADE: MERCHANDISE TRADE BY PRODUCT SECTOR (HS2 -> 17 SECTORS)
# ==============================================================================
print("\n=== 2. Fetching UN Comtrade: Israel Trade by Product Sector (HS2) ===", flush=True)
sector_records = defaultdict(float)  # (yr, flow, en_sec, he_sec) -> value_usd
sector_years = set()

for yr in YEARS:
    url = (
        f"https://comtradeapi.un.org/public/v1/preview/C/A/HS?"
        f"reporterCode=376&period={yr}&partnerCode=0&partner2Code=0"
        f"&motCode=0&customsCode=C00&flowCode=X,M&cmdCode=AG2&includeDesc=true"
    )
    rows = fetch_comtrade(url)
    kept = 0
    for r in rows:
        flow = str(r.get('flowCode') or '').strip().upper()
        val = r.get('primaryValue')
        sec = hs2_to_sector(r.get('cmdCode'))
        if not sec or flow not in ('X', 'M') or not val or val <= 0:
            continue
        sector_records[(str(yr), flow, sec[0], sec[1])] += float(val)
        kept += 1
    if kept:
        sector_years.add(str(yr))
    print(f"  {yr}: {len(rows):3d} raw HS2 rows -> {kept:3d} aggregated", flush=True)
    time.sleep(3.5)

s_rows_en, s_rows_he = [], []
for yr in sorted(sector_years, reverse=True):
    for flow, fl_en, fl_he in [('X', 'Exports', 'יצוא'), ('M', 'Imports', 'יבוא')]:
        yr_items = [
            (en_s, he_s, round(v / 1e6, 2))
            for (y, fl, en_s, he_s), v in sector_records.items()
            if y == yr and fl == flow and v > 0
        ]
        yr_items.sort(key=lambda x: -x[2])
        for en_s, he_s, val_m in yr_items:
            s_rows_en.append([yr, fl_en, en_s, val_m])
            s_rows_he.append([yr, fl_he, he_s, val_m])

with open(LAB_DIR / 'explore_trade_sectors_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['Year', 'Flow', 'Product Sector', 'Trade Value ($M)']); w.writerows(s_rows_en)
with open(LAB_DIR / 'explore_trade_sectors_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['שנה', 'זרם סחר', 'ענף מוצר', 'ערך סחר (מיליון $)']); w.writerows(s_rows_he)

# ==============================================================================
# 3. TIDY ALIYAH BY ORIGIN COUNTRY (FROM EXISTING CBS CSVs)
# ==============================================================================
print("\n=== 3. Reshaping Existing Aliyah by Origin Country ===", flush=True)
al_en = [r for r in csv.reader(open(DATA / 'aliyah_by_origin_en.csv', encoding='utf-8-sig')) if any(c.strip() for c in r)]
al_he = [r for r in csv.reader(open(DATA / 'aliyah_by_origin_he.csv', encoding='utf-8-sig')) if any(c.strip() for c in r)]

a_rows_en, a_rows_he = [], []
al_years = []
for r_en, r_he in zip(al_en[1:], al_he[1:]):
    yr = r_en[0].strip()
    al_years.append(yr)
    for ci in range(1, min(len(al_en[0]), len(al_he[0]))):
        try:
            val = float(r_en[ci].replace(',', '').strip())
        except Exception:
            continue
        if val > 0:
            a_rows_en.append([yr, al_en[0][ci].strip(), int(round(val))])
            a_rows_he.append([yr, al_he[0][ci].strip(), int(round(val))])

a_rows_en.sort(key=lambda x: (-int(x[0]), -x[2]))
a_rows_he.sort(key=lambda x: (-int(x[0]), -x[2]))

with open(LAB_DIR / 'explore_aliyah_origin_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['Year', 'Origin Country', 'New Immigrants (Olim)']); w.writerows(a_rows_en)
with open(LAB_DIR / 'explore_aliyah_origin_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['שנה', 'ארץ מוצא', 'עולים חדשים']); w.writerows(a_rows_he)

# ==============================================================================
# 4. WRITE explore_catalog.json
# ==============================================================================
p_span = f"{min(partner_years)}–{max(partner_years)}" if partner_years else ""
s_span = f"{min(sector_years)}–{max(sector_years)}" if sector_years else ""
a_span = f"{min(al_years)}–{max(al_years)}" if al_years else ""

explore_catalog = {
    'version': '1.0',
    'datasets': [
        {
            'id': 'explore_trade_partners',
            'title_en': 'Foreign Trade by Partner Country',
            'title_he': 'סחר חוץ לפי מדינת שותפה',
            'subtitle_en': 'Top 35 merchandise export destinations and import suppliers (USD Millions).',
            'subtitle_he': '35 שותפות הסחר המובילות של ישראל ביצוא וביבוא סחורות (מיליוני דולר).',
            'span': p_span,
            'source_en': 'UN Comtrade (Official Merchandise Trade)',
            'source_he': 'UN Comtrade (נתוני סחר סחורות רשמיים)',
            'en_url': f'{RAW_LAB}/explore_trade_partners_en.csv',
            'he_url': f'{RAW_LAB}/explore_trade_partners_he.csv',
            'time_col': 0,
            'filter_col': 1,
            'category_col': 2,
            'value_cols': [3],
            'unit_prefix_en': '$', 'unit_en': 'M',
            'unit_prefix_he': '$', 'unit_he': 'מיליון',
            'default_top_n': 10,
            'chronological_asc': False
        },
        {
            'id': 'explore_trade_sectors',
            'title_en': 'Foreign Trade by Product Sector (HS)',
            'title_he': 'סחר חוץ לפי ענף מוצר (HS)',
            'subtitle_en': 'What Israel exports and imports across 17 standardized Harmonized System (HS) sectors (USD Millions).',
            'subtitle_he': 'מה ישראל מייצאת ומייבאת ב-17 ענפי סחורות מרכזיים (מיליוני דולר).',
            'span': s_span,
            'source_en': 'UN Comtrade (HS 2-Digit Chapters)',
            'source_he': 'UN Comtrade (פרקי סיווג HS)',
            'en_url': f'{RAW_LAB}/explore_trade_sectors_en.csv',
            'he_url': f'{RAW_LAB}/explore_trade_sectors_he.csv',
            'time_col': 0,
            'filter_col': 1,
            'category_col': 2,
            'value_cols': [3],
            'unit_prefix_en': '$', 'unit_en': 'M',
            'unit_prefix_he': '$', 'unit_he': 'מיליון',
            'default_top_n': 10,
            'chronological_asc': False
        },
        {
            'id': 'explore_aliyah_origin',
            'title_en': 'Immigration (Aliyah) by Country of Origin',
            'title_he': 'עלייה לישראל לפי ארץ מוצא',
            'subtitle_en': 'Annual arrivals of new immigrants (Olim) broken down by country of origin.',
            'subtitle_he': 'מספר העולים השנתי לישראל בפילוח לפי ארץ מוצא.',
            'span': a_span,
            'source_en': 'Ministry of Aliyah and Integration (data.gov.il)',
            'source_he': 'משרד העלייה והקליטה (data.gov.il)',
            'en_url': f'{RAW_LAB}/explore_aliyah_origin_en.csv',
            'he_url': f'{RAW_LAB}/explore_aliyah_origin_he.csv',
            'time_col': 0,
            'filter_col': None,
            'category_col': 1,
            'value_cols': [2],
            'unit_prefix_en': '', 'unit_en': '',
            'unit_prefix_he': '', 'unit_he': '',
            'default_top_n': 10,
            'chronological_asc': False
        },
        {
            'id': 'explore_knesset_elections',
            'title_en': 'Knesset Election Returns & Party History',
            'title_he': 'תוצאות הבחירות לכנסת והיסטוריית מפלגות',
            'subtitle_en': 'Slice any Knesset term (1949–2026) or trace individual party trajectories across elections.',
            'subtitle_he': 'פילוח כל כנסת (1949–2026) או מעקב אחר מגמת מפלגות לאורך מערכות הבחירות.',
            'span': '1949–2026',
            'source_en': 'Central Elections Committee (CEC) & Israel Democracy Institute (IDI)',
            'source_he': 'ועדת הבחירות המרכזית והמכון הישראלי לדמוקרטיה',
            'en_url': f'{RAW_DATA}/knesset_all_elections_en.csv',
            'he_url': f'{RAW_DATA}/knesset_all_elections_he.csv',
            'time_col': 0,
            'filter_col': None,
            'category_col': 1,
            'value_cols': [2, 3, 4],
            'unit_prefix_en': '', 'unit_en': '',
            'unit_prefix_he': '', 'unit_he': '',
            'default_top_n': 15,
            'chronological_asc': False
        }
    ]
}

with open(DATA / 'explore_catalog.json', 'w', encoding='utf-8') as f:
    json.dump(explore_catalog, f, ensure_ascii=False, indent=2)
if (DATA / 'knesset_all_lists_1949_2026.csv').exists():
    import subprocess, sys as _sys
    subprocess.run([_sys.executable, str(Path(__file__).resolve().parent / 'sync_knesset_all_lists_catalog.py')], check=True)

print("\n=== EXPLORE & SLICE QA SUMMARY ===")
print(f"Trade Partners: {len(p_rows_en)} EN / {len(p_rows_he)} HE | Years: {p_span} | Unmapped Hebrew ISOs: {unmapped_isos or 'NONE'}")
print(f"Trade Sectors:  {len(s_rows_en)} EN / {len(s_rows_he)} HE | Years: {s_span}")
print(f"Aliyah Origin:  {len(a_rows_en)} EN / {len(a_rows_he)} HE | Years: {a_span}")
print("Wrote data/explore_catalog.json (4 datasets)")
