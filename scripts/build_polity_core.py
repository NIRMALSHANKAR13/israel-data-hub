from pathlib import Path
from collections import defaultdict
from datetime import date
import csv, io, json, time, urllib.parse, urllib.request, zipfile
import xml.etree.ElementTree as ET

OUT = DATA = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
KNESSET_BASE = 'https://knesset.gov.il/Odata/ParliamentInfo.svc'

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

def fetch_odata_all(url):
    rows = []
    while url:
        d = fetch_json(url)
        rows.extend(d.get('value', []))
        nxt = d.get('odata.nextLink') or d.get('@odata.nextLink')
        if nxt:
            if not nxt.startswith('http'):
                nxt = f'{KNESSET_BASE}/{nxt.lstrip("/")}'
            if '$format=json' not in nxt and '%24format=json' not in nxt:
                nxt += ('&' if '?' in nxt else '?') + '$format=json'
        url = nxt
    return rows

def write_bilingual(stem, en_header, he_header, en_rows, he_rows=None):
    he_rows = he_rows if he_rows is not None else en_rows
    for suffix, header, rows in [('en', en_header, en_rows), ('he', he_header, he_rows)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(en_rows)} rows ({en_rows[0][0]} to {en_rows[-1][0]}) | latest={en_rows[-1]}", flush=True)

# ------------------------------------------------------------------
# MODULE 1: Voter Turnout & Electorate Growth (1949-2026, CEC Official)
# ------------------------------------------------------------------
print("=== Module 1: Voter Turnout & Electorate (1949-2026) ===", flush=True)
# (Knesset, Label EN, Label HE, Eligible Voters, Valid Votes, Turnout %, Threshold %)
# K16: the committee's history page prints 68.9, but its own counts (3,200,773 of 4,720,074)
# give 67.8, which is also the CBS (Table 27.2) and IDI figure.
TURNOUT = [
    (1,  'K1 (1949)',      'כנסת 1 (1949)',      506567,  434684, 86.9, 0.83),
    (2,  'K2 (1951)',      'כנסת 2 (1951)',      924885,  687492, 75.1, 1.0),
    (3,  'K3 (1955)',      'כנסת 3 (1955)',     1057795,  853219, 82.8, 1.0),
    (4,  'K4 (1959)',      'כנסת 4 (1959)',     1218483,  969337, 81.6, 1.0),
    (5,  'K5 (1961)',      'כנסת 5 (1961)',     1271285, 1006964, 81.6, 1.0),
    (6,  'K6 (1965)',      'כנסת 6 (1965)',     1499709, 1206728, 83.0, 1.0),
    (7,  'K7 (1969)',      'כנסת 7 (1969)',     1748710, 1367743, 81.7, 1.0),
    (8,  'K8 (1973)',      'כנסת 8 (1973)',     2037478, 1566855, 78.6, 1.0),
    (9,  'K9 (1977)',      'כנסת 9 (1977)',     2236293, 1747820, 79.2, 1.0),
    (10, 'K10 (1981)',     'כנסת 10 (1981)',    2490014, 1937366, 78.5, 1.0),
    (11, 'K11 (1984)',     'כנסת 11 (1984)',    2654613, 2073321, 78.8, 1.0),
    (12, 'K12 (1988)',     'כנסת 12 (1988)',    2894267, 2283123, 79.7, 1.0),
    (13, 'K13 (1992)',     'כנסת 13 (1992)',    3409015, 2616841, 77.4, 1.5),
    (14, 'K14 (1996)',     'כנסת 14 (1996)',    3933250, 3052130, 79.3, 1.5),
    (15, 'K15 (1999)',     'כנסת 15 (1999)',    4285428, 3309416, 78.7, 1.5),
    (16, 'K16 (2003)',     'כנסת 16 (2003)',    4720074, 3148364, 67.8, 1.5),
    (17, 'K17 (2006)',     'כנסת 17 (2006)',    5014622, 3137064, 63.5, 2.0),
    (18, 'K18 (2009)',     'כנסת 18 (2009)',    5278985, 3373490, 64.7, 2.0),
    (19, 'K19 (2013)',     'כנסת 19 (2013)',    5656705, 3792742, 67.8, 2.0),
    (20, 'K20 (2015)',     'כנסת 20 (2015)',    5881696, 4210884, 72.3, 3.25),
    (21, 'K21 (Apr 2019)', 'כנסת 21 (אפר׳ 2019)', 6339729, 4309270, 68.5, 3.25),
    (22, 'K22 (Sep 2019)', 'כנסת 22 (ספט׳ 2019)', 6394030, 4436806, 69.8, 3.25),
    (23, 'K23 (2020)',     'כנסת 23 (2020)',    6453255, 4590062, 71.5, 3.25),
    (24, 'K24 (2021)',     'כנסת 24 (2021)',    6578084, 4410052, 67.4, 3.25),
    (25, 'K25 (2022)',     'כנסת 25 (2022)',    6788804, 4764742, 70.6, 3.25),
    (26, 'K26 (2026)',     'כנסת 26 (2026)',    7331981, 5691426, 78.0, 3.25),
]
t_en = [[r[1], r[5], round(r[3]/1e6, 2), round(r[4]/1e6, 2), r[6]] for r in TURNOUT]
t_he = [[r[2], r[5], round(r[3]/1e6, 2), round(r[4]/1e6, 2), r[6]] for r in TURNOUT]
write_bilingual(
    'voter_turnout',
    ['Knesset', 'Voter Turnout (%)', 'Eligible Voters (Millions)', 'Valid Votes (Millions)', 'Electoral Threshold (%)'],
    ['כנסת', 'אחוז ההצבעה (%)', 'בעלי זכות בחירה (מיליונים)', 'קולות כשרים (מיליונים)', 'אחוז החסימה (%)'],
    t_en, t_he
)

# ------------------------------------------------------------------
# MODULE 2: 26th Knesset Election Returns (Oct 27, 2026 — Official CEC)
# ------------------------------------------------------------------
print("\n=== Module 2: 26th Knesset Election Returns (Oct 2026) ===", flush=True)
K26 = [
    ('Likud',                      'הליכוד',               27, 20.51, 1.17),
    ('Yashar!',                    'ישר!',                 21, 16.05, 0.91),
    ("Be'Yahad (Together)",        'ביחד',                 12,  9.35, 0.53),
    ('Joint List',                 'הרשימה המשותפת',       11,  8.80, 0.50),
    ('The Democrats',              'הדמוקרטים',             8,  6.44, 0.37),
    ("United Arab List (Ra'am)",   'רע"ם',                  8,  5.93, 0.34),
    ('Yisrael Beiteinu',           'ישראל ביתנו',           7,  5.93, 0.34),
    ('Otzma Yehudit',              'עוצמה יהודית',          7,  5.74, 0.33),
    ('United Torah Judaism',       'יהדות התורה',           7,  5.49, 0.31),
    ('Shas',                       'ש"ס',                   6,  5.26, 0.30),
    ('Religious Zionism & Zehut',  'הציונות הדתית וזהות',   6,  5.11, 0.29),
]
assert sum(r[2] for r in K26) == 120
write_bilingual(
    'knesset26_results',
    ['List', 'Seats (of 120)', 'Vote Share (%)', 'Valid Votes (Millions)'],
    ['רשימה', 'מנדטים (מתוך 120)', 'שיעור הקולות (%)', 'קולות כשרים (מיליונים)'],
    [[r[0], r[2], r[3], r[4]] for r in K26],
    [[r[1], r[2], r[3], r[4]] for r in K26],
)

# ------------------------------------------------------------------
# MODULE 4: Electoral Threshold & Wasted Votes (1988-2026, IDI/CEC)
# ------------------------------------------------------------------
print("\n=== Module 4: Electoral Threshold & Wasted Votes (1988-2026) ===", flush=True)
WASTED = [
    ('K12 (1988)',      'כנסת 12 (1988)',       27, 1.00, 2.4, 0.06),
    ('K13 (1992)',      'כנסת 13 (1992)',       25, 1.50, 5.0, 0.13),
    ('K14 (1996)',      'כנסת 14 (1996)',       20, 1.50, 2.6, 0.08),
    ('K15 (1999)',      'כנסת 15 (1999)',       31, 1.50, 6.0, 0.20),
    ('K16 (2003)',      'כנסת 16 (2003)',       27, 1.50, 4.2, 0.13),
    ('K17 (2006)',      'כנסת 17 (2006)',       31, 2.00, 5.8, 0.18),
    ('K18 (2009)',      'כנסת 18 (2009)',       33, 2.00, 3.1, 0.10),
    ('K19 (2013)',      'כנסת 19 (2013)',       32, 2.00, 7.1, 0.27),
    ('K20 (2015)',      'כנסת 20 (2015)',       25, 3.25, 4.5, 0.19),
    ('K21 (Apr 2019)',  'כנסת 21 (אפר׳ 2019)',  40, 3.25, 8.5, 0.37),
    ('K22 (Sep 2019)',  'כנסת 22 (ספט׳ 2019)',  29, 3.25, 2.9, 0.13),
    ('K23 (2020)',      'כנסת 23 (2020)',       29, 3.25, 0.8, 0.04),
    ('K24 (2021)',      'כנסת 24 (2021)',       38, 3.25, 1.5, 0.06),
    ('K25 (2022)',      'כנסת 25 (2022)',       40, 3.25, 8.8, 0.42),
    ('K26 (2026)',      'כנסת 26 (2026)',       36, 3.25, 5.3, 0.31),
]
if (DATA / 'knesset_threshold_summary_1949_2026.csv').exists():
    import subprocess, sys as _sys
    subprocess.run([_sys.executable, str(Path(__file__).resolve().parent / 'sync_knesset_all_lists_catalog.py')], check=True)
else:
    write_bilingual(
        'wasted_votes_threshold',
        ['Knesset', 'Competing Lists', 'Wasted Votes Share (%)', 'Electoral Threshold (%)', 'Wasted Votes (Millions)'],
        ['כנסת', 'רשימות מתמודדות', 'שיעור הקולות האבודים (%)', 'אחוז החסימה (%)', 'קולות אבודים (מיליונים)'],
        [[r[0], r[2], r[4], r[3], r[5]] for r in WASTED],
        [[r[1], r[2], r[4], r[3], r[5]] for r in WASTED],
    )

# ------------------------------------------------------------------
# MODULES 3 & 6: Live Knesset OData (Fragmentation / ENPP + Term Longevity)
# ------------------------------------------------------------------
print("\n=== Modules 3 & 6: Fetching All 26 Knessets from Knesset OData (PositionID 54) ===", flush=True)
fac_rows = fetch_odata_all(
    f"{KNESSET_BASE}/KNS_PersonToPosition?$format=json"
    f"&$filter=PositionID%20eq%2054&$select=PersonID,FactionID,KnessetNum,StartDate,FinishDate"
)
print(f"  Fetched {len(fac_rows)} faction-membership records", flush=True)

min_start = {}
by_k_fac = defaultdict(lambda: defaultdict(set))
for r in fac_rows:
    k = r.get('KnessetNum')
    sd = (r.get('StartDate') or '')[:10]
    if k and sd and (k not in min_start or sd < min_start[k]):
        min_start[k] = sd

for r in fac_rows:
    k = r.get('KnessetNum')
    sd = (r.get('StartDate') or '')[:10]
    fid = r.get('FactionID')
    pid = r.get('PersonID')
    if k and fid and pid and sd == min_start.get(k):
        by_k_fac[k][fid].add(pid)

frag_en, frag_he = [], []
anomalies = []
for k in range(1, 27):
    yr = '1973' if k == 8 else min_start.get(k, '')[:4]  # label by election year, as in every other table
    counts = sorted([len(v) for v in by_k_fac[k].values()], reverse=True)
    tot = sum(counts)
    if tot != 120:
        anomalies.append((k, tot, counts))
    enpp = round(1.0 / sum((c / tot) ** 2 for c in counts), 2) if tot else 0.0
    largest = counts[0] if counts else 0
    largest_pct = round(100.0 * largest / tot, 1) if tot else 0.0
    lbl_en = f"K{k} ({yr})" if k not in (21, 22) else ('K21 (Apr 2019)' if k == 21 else 'K22 (Sep 2019)')
    lbl_he = f"כנסת {k} ({yr})" if k not in (21, 22) else ('כנסת 21 (אפר׳ 2019)' if k == 21 else 'כנסת 22 (ספט׳ 2019)')
    frag_en.append([lbl_en, len(counts), enpp, largest, largest_pct])
    frag_he.append([lbl_he, len(counts), enpp, largest, largest_pct])

if anomalies:
    print("  NOTE: Knessets with opening-day sum != 120:", anomalies, flush=True)
else:
    print("  VERIFIED: All 26 Knessets sum to exactly 120 seats on opening day!", flush=True)

write_bilingual(
    'knesset_fragmentation',
    ['Knesset', 'Factions Seated', 'Effective Parties (ENPP)', 'Largest Party Seats', 'Largest Party Share (%)'],
    ['כנסת', 'סיעות בכנסת', 'מספר מפלגות אפקטיבי (ENPP)', 'מנדטים למפלגה הגדולה', 'שיעור המפלגה הגדולה (%)'],
    frag_en, frag_he
)

# Module 6: Knesset Term Longevity (1st-25th Knesset, opening day k to opening day k+1)
long_en, long_he = [], []
for k in range(1, 26):
    d1 = date.fromisoformat(min_start[k])
    d2 = date.fromisoformat(min_start[k + 1])
    days = (d2 - d1).days
    months = round(days / 30.4375, 1)
    years = round(days / 365.25, 2)
    pct_mandate = round(100.0 * days / 1461.0, 1)
    ly = 1973 if k == 8 else d1.year
    lbl_en = f"K{k} ({ly})" if k not in (21, 22) else ('K21 (Apr 2019)' if k == 21 else 'K22 (Sep 2019)')
    lbl_he = f"כנסת {k} ({ly})" if k not in (21, 22) else ('כנסת 21 (אפר׳ 2019)' if k == 21 else 'כנסת 22 (ספט׳ 2019)')
    long_en.append([lbl_en, months, pct_mandate, years])
    long_he.append([lbl_he, months, pct_mandate, years])

write_bilingual(
    'knesset_longevity',
    ['Knesset', 'Term Length (Months)', 'Share of 4-Year Mandate (%)', 'Term Length (Years)'],
    ['כנסת', 'אורך הכהונה (חודשים)', 'שיעור מכהונה מלאה של 4 שנים (%)', 'אורך הכהונה (שנים)'],
    long_en, long_he
)

# ------------------------------------------------------------------
# INSPECT SOURCES FOR REMAINING MODULES 5 (GOVERNMENTS) & 9 (MOF BUDGET XLSX)
# ------------------------------------------------------------------
print("\n=== Probe A: Knesset OData Government Records (for Module 5) ===", flush=True)
try:
    gov_sample = fetch_json(
        f"{KNESSET_BASE}/KNS_PersonToPosition?$format=json"
        f"&$filter=GovernmentNum%20ge%2035&$top=3&$select=PersonID,GovernmentNum,KnessetNum,PositionID,StartDate,FinishDate,GovMinistryName"
    )
    for row in gov_sample.get('value', []):
        print(" ", row, flush=True)
except Exception as e:
    print("  Gov sample error:", e, flush=True)

print("\n=== Probe B: MOF 30-09-2026 XLSX Sheet Structure (for Module 9) ===", flush=True)
try:
    xlsx_url = "https://e.data.gov.il/dataset/4253e917-ceab-498c-bf66-6b4aec2ad558/resource/818d4f42-4a28-479e-932a-49a67cecd5b4/download/-30-09-2026-.xlsx"
    raw = fetch_bytes(xlsx_url)
    print(f"  Downloaded XLSX ({len(raw):,} bytes)", flush=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        wb = ET.fromstring(z.read('xl/workbook.xml'))
        ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        sheets = [s.attrib.get('name') for s in wb.findall('.//m:sheet', ns)]
        print("  Sheets:", sheets, flush=True)
        # Read shared strings + first 12 rows of sheet1
        sst = []
        if 'xl/sharedStrings.xml' in z.namelist():
            sst_root = ET.fromstring(z.read('xl/sharedStrings.xml'))
            for si in sst_root.findall('.//m:si', ns):
                sst.append(''.join(t.text or '' for t in si.findall('.//m:t', ns)))
        s1 = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        for row in s1.findall('.//m:sheetData/m:row', ns)[:10]:
            vals = []
            for c in row.findall('m:c', ns)[:10]:
                t = c.attrib.get('t')
                v = c.find('m:v', ns)
                if v is None or v.text is None:
                    vals.append('')
                elif t == 's':
                    vals.append(sst[int(v.text)][:35])
                else:
                    vals.append(v.text[:20])
            if any(vals):
                print(f"  R{row.attrib.get('r')}: {vals}", flush=True)
except Exception as e:
    print("  MOF XLSX error:", e, flush=True)
