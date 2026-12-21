from pathlib import Path
from collections import defaultdict
from datetime import date
import csv, json, time, urllib.parse, urllib.request

OUT = Path('data')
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

print("=== Module 5: Governments Stability & Cabinet Size (Knesset OData) ===", flush=True)
pos_map = {p['PositionID']: str(p.get('Description') or '').strip()
           for p in fetch_odata_all(f"{KNESSET_BASE}/KNS_Position?$format=json")}

gov_rows = fetch_odata_all(
    f"{KNESSET_BASE}/KNS_PersonToPosition?$format=json"
    f"&$filter=GovernmentNum%20ge%201"
    f"&$select=PersonID,PositionID,GovernmentNum,KnessetNum,StartDate,FinishDate,GovMinistryID,GovMinistryName"
)
print(f"  Fetched {len(gov_rows)} government-appointment records", flush=True)

seen_pos = sorted({r['PositionID'] for r in gov_rows if r.get('PositionID')})
for pid in seen_pos:
    print(f"  PositionID={pid} | {pos_map.get(pid, '')}", flush=True)

# Exclude Deputy Ministers (סגן / סגנית) from full Cabinet Minister counts
cabinet_pids = {
    pid for pid in seen_pos
    if 'סגן' not in pos_map.get(pid, '') and 'סגנית' not in pos_map.get(pid, '')
}
print(f"  Full-cabinet PositionIDs kept: {sorted(cabinet_pids)}", flush=True)

gov_start = {}
gov_all_min = defaultdict(set)
gov_ministries = defaultdict(set)
for r in gov_rows:
    g = r.get('GovernmentNum')
    pid = r.get('PositionID')
    person = r.get('PersonID')
    sd = (r.get('StartDate') or '')[:10]
    if not g or not person or pid not in cabinet_pids:
        continue
    gov_all_min[g].add(person)
    if r.get('GovMinistryID'):
        gov_ministries[g].add(r['GovMinistryID'])
    if sd and (g not in gov_start or sd < gov_start[g]):
        gov_start[g] = sd

gov_open_min = defaultdict(set)
for r in gov_rows:
    g = r.get('GovernmentNum')
    pid = r.get('PositionID')
    person = r.get('PersonID')
    sd = (r.get('StartDate') or '')[:10]
    if g and person and pid in cabinet_pids and sd == gov_start.get(g):
        gov_open_min[g].add(person)

max_g = max(gov_start) if gov_start else 0
print(f"  Governments in OData: 1 to {max_g}", flush=True)
for check_g in [35, 36, 37, 38]:
    if check_g in gov_start:
        print(f"  Sanity Gov {check_g} ({gov_start[check_g]}): opening={len(gov_open_min[check_g])}, total_ministers={len(gov_all_min[check_g])}, ministries={len(gov_ministries[check_g])}", flush=True)

# Append 38th Government (sworn in Dec 10, 2026; 23 cabinet ministers) if OData stops at 37
if 38 not in gov_start:
    gov_start[38] = '2026-12-10'
    gov_open_min[38] = set(range(23))
    gov_all_min[38] = set(range(23))

en_rows, he_rows = [], []
for g in sorted(gov_start):
    d1 = date.fromisoformat(gov_start[g])
    if g + 1 in gov_start:
        d2 = date.fromisoformat(gov_start[g + 1])
        months = round((d2 - d1).days / 30.4375, 1)
    else:
        months = ''  # Incumbent government
    en_rows.append([f"Gov {g} ({d1.year})", months, len(gov_open_min[g]), len(gov_all_min[g])])
    he_rows.append([f"ממשלה {g} ({d1.year})", months, len(gov_open_min[g]), len(gov_all_min[g])])

for suffix, header, rows in [
    ('en', ['Government', 'Duration (Months)', 'Cabinet Ministers (Opening)', 'Total Ministers Served'], en_rows),
    ('he', ['ממשלה', 'משך כהונה (חודשים)', 'שרים בהשבעה', 'סה"כ שרים שכיהנו'], he_rows),
]:
    with open(OUT / f'governments_stability_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
print(f"OK governments_stability: {len(en_rows)} rows ({en_rows[0][0]} to {en_rows[-1][0]}) | last2={en_rows[-2:]}", flush=True)

print("\n=== Module 9 Probe: Inspecting MOF 30-09-2026 File Format ===", flush=True)
xlsx_url = "https://e.data.gov.il/dataset/4253e917-ceab-498c-bf66-6b4aec2ad558/resource/818d4f42-4a28-479e-932a-49a67cecd5b4/download/-30-09-2026-.xlsx"
raw = fetch_bytes(xlsx_url)
print("  Magic hex:", raw[:16].hex(), flush=True)
print("  Text preview:", repr(raw[:240].decode('utf-8', errors='replace')), flush=True)

for mod in ('openpyxl', 'xlrd', 'pandas', 'pyxlsb'):
    try:
        __import__(mod)
        print(f"  Python package available: {mod}", flush=True)
    except ImportError:
        pass
