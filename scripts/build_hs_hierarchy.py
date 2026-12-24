from pathlib import Path
from collections import defaultdict
import csv, json, time, urllib.error, urllib.request

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_LAB = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'
HEADERS = {'User-Agent': 'IsraelDataHub/1.0 (https://github.com/NIRMALSHANKAR13/israel-data-hub)'}

YEARS = list(range(2015, 2026))

HS2_HE = {
    '71': 'יהלומים ומתכות יקרות',
    '84': 'מכונות ומחשבים',
    '85': 'חשמל ואלקטרוניקה',
    '90': 'אופטיקה, רפואה ומדידה',
    '27': 'דלקים, נפט וגז',
    '30': 'תרופות',
    '28': 'כימיקלים אי-אורגניים',
    '29': 'כימיקלים אורגניים',
    '38': 'מוצרים כימיים שונים',
    '39': 'פלסטיק ומוצריו',
    '87': 'כלי רכב',
    '88': 'כלי טיס וחלל',
    '93': 'נשק ותחמושת',
}

def sector_for_hs2(c):
    if 1 <= c <= 24: return ('Agriculture & Food (HS 01–24)', 'חקלאות ומזון (HS 01–24)')
    if c == 27: return ('Fuels, Oil & Gas (HS 27)', 'דלקים וגז (HS 27)')
    if c == 30: return ('Pharmaceuticals (HS 30)', 'תרופות (HS 30)')
    if c in (25, 26, 68, 69, 70): return ('Minerals, Stone & Glass (HS 25–26, 68–70)', 'מינרלים וזכוכית (HS 25–26, 68–70)')
    if 28 <= c <= 38: return ('Chemicals & Fertilizers (HS 28–38)', 'כימיקלים ודשנים (HS 28–38)')
    if c in (39, 40): return ('Plastics & Rubber (HS 39–40)', 'פלסטיק וגומי (HS 39–40)')
    if (41 <= c <= 43) or (50 <= c <= 67): return ('Textiles & Apparel (HS 41–43, 50–67)', 'טקסטיל והלבשה (HS 41–43, 50–67)')
    if (44 <= c <= 49) or c == 94: return ('Wood, Paper & Furniture (HS 44–49, 94)', 'עץ, נייר וריהוט (HS 44–49, 94)')
    if c == 71: return ('Diamonds & Precious Metals (HS 71)', 'יהלומים ומתכות יקרות (HS 71)')
    if 72 <= c <= 83: return ('Base Metals (HS 72–83)', 'מתכות בסיס (HS 72–83)')
    if c == 84: return ('Machinery & Computers (HS 84)', 'מכונות ומחשבים (HS 84)')
    if c == 85: return ('Electrical & Electronics (HS 85)', 'חשמל ואלקטרוניקה (HS 85)')
    if c == 87: return ('Motor Vehicles (HS 87)', 'כלי רכב (HS 87)')
    if c in (86, 88, 89): return ('Aerospace, Ships & Rail (HS 86, 88–89)', 'תעופה, שיט ורכבות (HS 86, 88–89)')
    if c == 90: return ('Optical, Medical & Precision (HS 90)', 'אופטיקה ורפואה (HS 90)')
    if c == 93: return ('Arms & Ammunition (HS 93)', 'נשק ותחמושת (HS 93)')
    return ('Other Goods (HS 91–92, 95–99)', 'סחורות אחרות (HS 91–99)')

def fetch_comtrade(url, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8')).get('data', [])
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(8 * (attempt + 1))
            else:
                return []
        except Exception:
            time.sleep(5 * (attempt + 1))
    return []

# 1. Tag existing 17-sector CSVs with HS ranges (idempotent)
for stem in ('explore_trade_sectors',):
    for lang in ('en', 'he'):
        p = LAB_DIR / f'{stem}_{lang}.csv'
        if not p.exists():
            continue
        rows = list(csv.reader(open(p, encoding='utf-8-sig')))
        hdr, body = rows[0], rows[1:]
        tag_map_en = {
            'Agriculture, Food & Beverages': 'Agriculture, Food & Beverages [HS 01–24]',
            'Minerals, Stone & Glass': 'Minerals, Stone & Glass [HS 25–26, 68–70]',
            'Mineral Fuels, Oil & Gas': 'Mineral Fuels, Oil & Gas [HS 27]',
            'Pharmaceuticals': 'Pharmaceuticals [HS 30]',
            'Chemicals & Fertilizers': 'Chemicals & Fertilizers [HS 28–38]',
            'Plastics & Rubber': 'Plastics & Rubber [HS 39–40]',
            'Textiles, Apparel & Leather': 'Textiles, Apparel & Leather [HS 41–43, 50–67]',
            'Wood, Paper & Furniture': 'Wood, Paper & Furniture [HS 44–49, 94]',
            'Diamonds & Precious Metals': 'Diamonds & Precious Metals [HS 71]',
            'Base Metals & Metal Products': 'Base Metals & Metal Products [HS 72–83]',
            'Machinery & Computers': 'Machinery & Computers [HS 84]',
            'Electrical & Electronics': 'Electrical & Electronics [HS 85]',
            'Motor Vehicles & Parts': 'Motor Vehicles & Parts [HS 87]',
            'Aircraft, Ships & Rail': 'Aircraft, Ships & Rail [HS 86, 88–89]',
            'Optical, Medical & Precision': 'Optical, Medical & Precision [HS 90]',
            'Arms & Ammunition (HS93)': 'Arms & Ammunition [HS 93]',
            'Other & Unspecified Goods': 'Other & Unspecified Goods [HS 91–92, 95–99]',
        }
        tag_map_he = {
            'חקלאות, מזון ומשקאות': 'חקלאות, מזון ומשקאות [HS 01–24]',
            'מינרלים, אבן וזכוכית': 'מינרלים, אבן וזכוכית [HS 25–26, 68–70]',
            'דלקים מינרליים, נפט וגז': 'דלקים מינרליים, נפט וגז [HS 27]',
            'תרופות ומוצרים פרמצבטיים': 'תרופות ומוצרים פרמצבטיים [HS 30]',
            'כימיקלים ודשנים': 'כימיקלים ודשנים [HS 28–38]',
            'פלסטיק וגומי': 'פלסטיק וגומי [HS 39–40]',
            'טקסטיל, הלבשה ועור': 'טקסטיל, הלבשה ועור [HS 41–43, 50–67]',
            'עץ, נייר וריהוט': 'עץ, נייר וריהוט [HS 44–49, 94]',
            'יהלומים ומתכות יקרות': 'יהלומים ומתכות יקרות [HS 71]',
            'מתכות בסיס ומוצרי מתכת': 'מתכות בסיס ומוצרי מתכת [HS 72–83]',
            'מכונות, מחשבים וציוד מכני': 'מכונות, מחשבים וציוד מכני [HS 84]',
            'חשמל ואלקטרוניקה': 'חשמל ואלקטרוניקה [HS 85]',
            'כלי רכב וחלקי חילוף': 'כלי רכב וחלקי חילוף [HS 87]',
            'כלי טיס, כלי שיט ורכבות': 'כלי טיס, כלי שיט ורכבות [HS 86, 88–89]',
            'אופטיקה, ציוד רפואי ומדידה': 'אופטיקה, ציוד רפואי ומדידה [HS 90]',
            'נשק ותחמושת (HS93)': 'נשק ותחמושת [HS 93]',
            'סחורות אחרות ובלתי מסווגות': 'סחורות אחרות ובלתי מסווגות [HS 91–99]',
        }
        tmap = tag_map_en if lang == 'en' else tag_map_he
        new_body = [[r[0], r[1], tmap.get(r[2], r[2]), r[3]] for r in body]
        with open(p, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f); w.writerow(hdr); w.writerows(new_body)
        print(f"Tagged {p.name}")

# 2. Fetch HS-2 chapters & HS-4 products (recent years 2021-2025 for fast build)
hs2_rec = defaultdict(float)
hs2_desc = {}
hs4_rec = defaultdict(float)
hs4_desc = {}
years_ok = set()

for yr in range(2021, 2026):
    url2 = (
        f"https://comtradeapi.un.org/public/v1/preview/C/A/HS?"
        f"reporterCode=376&period={yr}&partnerCode=0&partner2Code=0"
        f"&motCode=0&customsCode=C00&flowCode=X,M&cmdCode=AG2&includeDesc=true"
    )
    rows2 = fetch_comtrade(url2)
    for r in rows2:
        code = str(r.get('cmdCode') or '').strip()
        flow = str(r.get('flowCode') or '').strip()
        val = r.get('primaryValue')
        if code.isdigit() and len(code) == 2 and flow in ('X', 'M') and val and val > 0:
            hs2_rec[(str(yr), flow, code)] += float(val)
            hs2_desc[code] = str(r.get('cmdDesc') or code).strip()[:55]
            years_ok.add(str(yr))
    time.sleep(3.5)

    url4 = (
        f"https://comtradeapi.un.org/public/v1/preview/C/A/HS?"
        f"reporterCode=376&period={yr}&partnerCode=0&partner2Code=0"
        f"&motCode=0&customsCode=C00&flowCode=X,M&cmdCode=AG4&includeDesc=true"
    )
    rows4 = fetch_comtrade(url4)
    for r in rows4:
        code = str(r.get('cmdCode') or '').strip()
        flow = str(r.get('flowCode') or '').strip()
        val = r.get('primaryValue')
        if code.isdigit() and len(code) == 4 and flow in ('X', 'M') and val and val > 0:
            hs4_rec[(str(yr), flow, code)] += float(val)
            hs4_desc[code] = str(r.get('cmdDesc') or code).strip()[:55]
    print(f"  {yr}: HS2={len(rows2)} rows, HS4={len(rows4)} rows", flush=True)
    time.sleep(3.5)

# Build HS-2 CSVs (with Exports, Imports, Trade Balance)
hs2_en, hs2_he = [], []
for yr in sorted(years_ok, reverse=True):
    for flow, fl_en, fl_he in [('X', 'Exports', 'יצוא'), ('M', 'Imports', 'יבוא')]:
        for code, val in sorted([(k[2], v) for k, v in hs2_rec.items() if k[0] == yr and k[1] == flow], key=lambda x: -x[1]):
            sec_en, sec_he = sector_for_hs2(int(code))
            lbl_en = f"[HS {code}] {hs2_desc.get(code, code)}"
            lbl_he = f"[HS {code}] {HS2_HE.get(code, hs2_desc.get(code, code))}"
            hs2_en.append([yr, f"{fl_en} · {sec_en}", lbl_en, round(val / 1e6, 2)])
            hs2_he.append([yr, f"{fl_he} · {sec_he}", lbl_he, round(val / 1e6, 2)])

with open(LAB_DIR / 'explore_trade_hs2_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['Year', 'Sector & Flow', 'HS Chapter', 'Trade Value ($M)']); w.writerows(hs2_en)
with open(LAB_DIR / 'explore_trade_hs2_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['שנה', 'ענף וזרם', 'פרק HS', 'ערך סחר (מיליון $)']); w.writerows(hs2_he)

# Build Top HS-4 CSVs (top 40 headings per flow across period)
top_hs4_totals = defaultdict(float)
for (_, _, code), val in hs4_rec.items():
    top_hs4_totals[code] += val
top_hs4 = {c for c, _ in sorted(top_hs4_totals.items(), key=lambda x: -x[1])[:40]}

hs4_en, hs4_he = [], []
for yr in sorted(years_ok, reverse=True):
    for flow, fl_en, fl_he in [('X', 'Exports', 'יצוא'), ('M', 'Imports', 'יבוא')]:
        for code, val in sorted([(k[2], v) for k, v in hs4_rec.items() if k[0] == yr and k[1] == flow and k[2] in top_hs4], key=lambda x: -x[1]):
            ch = code[:2]
            lbl_en = f"[HS {code}] {hs4_desc.get(code, code)}"
            lbl_he = f"[HS {code}] {HS2_HE.get(ch, 'פרק ' + ch)} ({code})"
            hs4_en.append([yr, f"{fl_en} · HS {ch}", lbl_en, round(val / 1e6, 2)])
            hs4_he.append([yr, f"{fl_he} · HS {ch}", lbl_he, round(val / 1e6, 2)])

# The free preview endpoint returns a partial list of HS-4 rows without warning. Publish only
# if HS-4 values add up to at least 95% of the HS-2 total for every year and flow.
def hs_total(rec, yr, flow):
    return sum(v for (y, f, _), v in rec.items() if y == yr and f == flow)

HS4_COMPLETE = bool(years_ok) and all(
    hs_total(hs4_rec, y, f) >= 0.95 * hs_total(hs2_rec, y, f) for y in years_ok for f in ('X', 'M'))
if HS4_COMPLETE:
    with open(LAB_DIR / 'explore_trade_hs4_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['Year', 'Flow & Chapter', 'HS Heading', 'Trade Value ($M)']); w.writerows(hs4_en)
    with open(LAB_DIR / 'explore_trade_hs4_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['שנה', 'זרם ופרק', 'סעיף HS', 'ערך סחר (מיליון $)']); w.writerows(hs4_he)
else:
    print('HS-4 table NOT written: the API returned an incomplete product list')

# Register in explore_catalog.json
cat_p = DATA / 'explore_catalog.json'
ecat = json.loads(cat_p.read_text(encoding='utf-8'))
ids = {'explore_trade_hs2', 'explore_trade_hs4'}
ecat['datasets'] = [d for d in ecat['datasets'] if d['id'] not in ids]
span = f"{min(years_ok)}–{max(years_ok)}" if years_ok else "2021–2025"
ecat['datasets'].extend([
    {
        'id': 'explore_trade_hs2',
        'title_en': 'Foreign Trade by HS-2 Chapter (Hierarchy)',
        'title_he': 'סחר חוץ לפי פרק HS (היררכיה)',
        'subtitle_en': 'All 2-digit Harmonized System chapters tagged with [HS XX] and grouped by broad sector.',
        'subtitle_he': 'כל פרקי הסיווג הדו-ספרתיים עם תגית [HS XX] וקיבוץ לענפים.',
        'span': span, 'source_en': 'UN Comtrade (HS-2)', 'source_he': 'UN Comtrade (HS-2)',
        'en_url': f'{RAW_LAB}/explore_trade_hs2_en.csv', 'he_url': f'{RAW_LAB}/explore_trade_hs2_he.csv',
        'time_col': 0, 'filter_col': 1, 'category_col': 2, 'value_cols': [3],
        'unit_prefix_en': '$', 'unit_en': 'M', 'unit_prefix_he': '$', 'unit_he': 'מיליון',
        'default_top_n': 15, 'chronological_asc': False
    },
    {
        'id': 'explore_trade_hs4',
        'title_en': 'Top HS-4 Product Headings (Drill-Down)',
        'title_he': 'סעיפי מוצר מובילים HS-4 (ירידה לפרטים)',
        'subtitle_en': '4-digit product codes ([HS XXXX]) filtered by flow and parent HS-2 chapter.',
        'subtitle_he': 'קודי מוצר בני 4 ספרות ([HS XXXX]) בסינון לפי זרם ופרק HS.',
        'span': span, 'source_en': 'UN Comtrade (HS-4)', 'source_he': 'UN Comtrade (HS-4)',
        'en_url': f'{RAW_LAB}/explore_trade_hs4_en.csv', 'he_url': f'{RAW_LAB}/explore_trade_hs4_he.csv',
        'time_col': 0, 'filter_col': 1, 'category_col': 2, 'value_cols': [3],
        'unit_prefix_en': '$', 'unit_en': 'M', 'unit_prefix_he': '$', 'unit_he': 'מיליון',
        'default_top_n': 15, 'chronological_asc': False
    }
])
cat_p.write_text(json.dumps(ecat, ensure_ascii=False, indent=2), encoding='utf-8')
print(f"Done: HS2={len(hs2_en)} rows, HS4={len(hs4_en)} rows, catalog total={len(ecat['datasets'])}")
