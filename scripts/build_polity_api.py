from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv, io, json, time, urllib.parse, urllib.request

OUT = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
KNESSET_BASE = 'https://knesset.gov.il/Odata/ParliamentInfo.svc'

def fetch_text(url, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode('utf-8')
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))

def fetch_json(url):
    return json.loads(fetch_text(url))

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

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}", flush=True)

# ------------------------------------------------------------------
# MODULE 7: Skip if already built on disk
# ------------------------------------------------------------------
if (OUT / 'knesset_legislation_en.csv').exists() and (OUT / 'knesset_legislation_he.csv').exists():
    print("=== Module 7: knesset_legislation CSVs already built, skipping ===", flush=True)
else:
    print("=== Module 7: Knesset Legislative Activity (KNS_Bill) ===", flush=True)
    def count_bills(filt):
        q = urllib.parse.quote(filt, safe='')
        return int(fetch_text(f"{KNESSET_BASE}/KNS_Bill/$count?$filter={q}").strip())
    def fetch_knesset_bills(k):
        tot = count_bills(f"KnessetNum eq {k}")
        if tot == 0:
            return None
        gov  = count_bills(f"KnessetNum eq {k} and SubTypeID eq 53")
        priv = count_bills(f"KnessetNum eq {k} and SubTypeID eq 54")
        comm = count_bills(f"KnessetNum eq {k} and SubTypeID eq 55")
        laws = count_bills(f"KnessetNum eq {k} and StatusID eq 118")
        return [f"Knesset {k}", f"כנסת {k}", tot, gov, priv, comm, laws]
    with ThreadPoolExecutor(max_workers=4) as ex:
        results = [r for r in ex.map(fetch_knesset_bills, range(1, 26)) if r]
    leg_en = [[r[0], r[2], r[3], r[4], r[5], r[6]] for r in results if r[2] >= 50]
    leg_he = [[r[1], r[2], r[3], r[4], r[5], r[6]] for r in results if r[2] >= 50]
    for suffix, header, rows in [
        ('en', ['Knesset', 'Total Bills', 'Government Bills', 'Private Bills', 'Committee Bills', 'Laws Enacted (3rd Reading)'], leg_en),
        ('he', ['כנסת', 'סה"כ הצעות חוק', 'הצעות ממשלתיות', 'הצעות פרטיות', 'הצעות ועדה', 'חוקים שאושרו (קריאה שלישית)'], leg_he),
    ]:
        with open(OUT / f'knesset_legislation_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK knesset_legislation: {len(leg_en)} terms | latest={leg_en[-1]}", flush=True)

# ------------------------------------------------------------------
# MODULE 8: Women's Representation in the Knesset (1st-26th)
# ------------------------------------------------------------------
print("\n=== Module 8: Women's Representation (KNS_PersonToPosition) ===", flush=True)
positions = fetch_odata_all(f"{KNESSET_BASE}/KNS_Position?$format=json")
mk_pos_ids = []
for p in positions:
    pid = p.get('PositionID')
    desc = str(p.get('Description') or '').strip()
    if pid in (43, 54) or (('חבר' in desc or 'חברת' in desc or 'ח"כ' in desc) and 'כנסת' in desc and 'ועדה' not in desc and 'סגן' not in desc and 'יו"ר' not in desc):
        print(f"  PositionID={pid} | GenderID={p.get('GenderID')} | Desc={desc}", flush=True)
        if 'כנסת' in desc or 'ח"כ' in desc or pid in (43, 54):
            if pid not in mk_pos_ids:
                mk_pos_ids.append(pid)

# Keep strictly the true MK PositionID(s)
if not mk_pos_ids:
    mk_pos_ids = [43, 54]

pos_filter = urllib.parse.quote(' or '.join(f'PositionID eq {pid}' for pid in mk_pos_ids), safe='')
mk_rows = fetch_odata_all(
    f"{KNESSET_BASE}/KNS_PersonToPosition?$format=json"
    f"&$filter={pos_filter}&$select=PersonID,PositionID,KnessetNum,StartDate"
)
print(f"  Fetched {len(mk_rows)} MK service records across PositionIDs {mk_pos_ids}", flush=True)

female_ids = {
    p['PersonID'] for p in fetch_odata_all(
        f"{KNESSET_BASE}/KNS_Person?$format=json&$filter=GenderID%20eq%20250&$select=PersonID"
    )
}
print(f"  Fetched {len(female_ids)} female PersonIDs from KNS_Person", flush=True)

by_k_all = defaultdict(set)
by_k_fem = defaultdict(set)
by_k_min_date = {}
for r in mk_rows:
    k = r.get('KnessetNum')
    pid = r.get('PersonID')
    sd = (r.get('StartDate') or '')[:10]
    if k and pid:
        by_k_all[k].add(pid)
        if pid in female_ids:
            by_k_fem[k].add(pid)
        if sd and (k not in by_k_min_date or sd < by_k_min_date[k]):
            by_k_min_date[k] = sd

by_k_open_all = defaultdict(set)
by_k_open_fem = defaultdict(set)
for r in mk_rows:
    k = r.get('KnessetNum')
    pid = r.get('PersonID')
    sd = (r.get('StartDate') or '')[:10]
    if k and pid and sd == by_k_min_date.get(k):
        by_k_open_all[k].add(pid)
        if pid in female_ids:
            by_k_open_fem[k].add(pid)

print(f"  Sanity check Knesset 25: opening total={len(by_k_open_all[25])}, opening women={len(by_k_open_fem[25])}, term women={len(by_k_fem[25])}", flush=True)
print(f"  Sanity check Knesset 26: opening total={len(by_k_open_all[26])}, opening women={len(by_k_open_fem[26])}, term women={len(by_k_fem[26])}", flush=True)

w_en, w_he = [], []
for k in sorted(by_k_all):
    if 1 <= k <= 26:
        yr = '1973' if k == 8 else by_k_min_date.get(k, '')[:4]  # label by election year
        tot_served = len(by_k_all[k])
        fem_served = len(by_k_fem[k])
        fem_open = len(by_k_open_fem[k])
        pct_open = round(100.0 * fem_open / 120.0, 1)
        pct_served = round(100.0 * fem_served / tot_served, 1) if tot_served else 0.0
        w_en.append([f"K{k} ({yr})", fem_open, fem_served, pct_open, pct_served])
        w_he.append([f"כנסת {k} ({yr})", fem_open, fem_served, pct_open, pct_served])

for suffix, header, rows in [
    ('en', ['Knesset', 'Women Elected (Opening Day)', 'Total Women Served in Term', 'Women Share at Opening (%)', 'Women Share of All Term MKs (%)'], w_en),
    ('he', ['כנסת', 'נשים שנבחרו (יום ההשבעה)', 'סה"כ נשים שכיהנו בכהונה', 'שיעור נשים בהשבעה (%)', 'שיעור נשים מכלל הח"כים (%)'], w_he),
]:
    with open(OUT / f'knesset_women_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
print(f"OK knesset_women: {len(w_en)} terms ({w_en[0][0]} to {w_en[-1][0]}) | latest={w_en[-1]}", flush=True)

# ------------------------------------------------------------------
# MODULE 10: Monthly State Budget Execution (BOI / MOF SDMX)
# ------------------------------------------------------------------
print("\n=== Module 10: Monthly Central Gov Budget Execution (BOI PS) ===", flush=True)
ps_csv = fetch_text(
    'https://edge.boi.gov.il/FusionEdgeServer/sdmx/v2/data/dataflow/BOI.STATISTICS/PS/1.0/'
    '?format=csv&startperiod=2015-01-01'
)
want = ('MOF_ID_NO_CREDIT_M_N', 'MOF_ED_NO_CREDIT_M_N', 'MOF_DEFD_NO_CREDIT_M_N', 'I_TAX_TOT_M')
b = defaultdict(dict)
for row in csv.DictReader(io.StringIO(ps_csv)):
    c, tp, val = row.get('SERIES_CODE', ''), row.get('TIME_PERIOD', ''), row.get('OBS_VALUE', '')
    if c in want and tp and val:
        b[c][tp[:7]] = round(float(val), 1)

months = sorted(set().union(*(b[c].keys() for c in want)))
rows_bud = [
    [m, b['MOF_ID_NO_CREDIT_M_N'].get(m, ''), b['MOF_ED_NO_CREDIT_M_N'].get(m, ''), b['MOF_DEFD_NO_CREDIT_M_N'].get(m, ''), b['I_TAX_TOT_M'].get(m, '')]
    for m in months
]
write_bilingual(
    'budget_execution_monthly',
    ['Month', 'Domestic Receipts (NIS M)', 'Domestic Expenditure (NIS M)', 'Domestic Balance (NIS M)', 'Tax Revenue (NIS M)'],
    ['חודש', 'הכנסות מקומיות (מיליוני ש"ח)', 'הוצאות מקומיות (מיליוני ש"ח)', 'מאזן תקציבי מקומי (מיליוני ש"ח)', 'הכנסות ממסים (מיליוני ש"ח)'],
    rows_bud
)

# ------------------------------------------------------------------
# QUICK CHECK FOR MODULE 9 (CBS [40] + recent data.gov.il budget)
# ------------------------------------------------------------------
print("\n=== Module 9 Source Check: CBS [40] National Expenditure ===", flush=True)
try:
    d = fetch_json('https://apis.cbs.gov.il/series/catalog/level?id=2&subject=40&format=json&download=false&lang=en&pageSize=30')
    for x in (d.get('catalogs') or {}).get('catalog') or []:
        print(f"  {x.get('path')} | {x.get('name')}")
except Exception as e:
    print("  CBS [40] error:", e)

print("\n=== Module 9 Source Check: data.gov.il recent budget (2023-2026) ===", flush=True)
try:
    q = urllib.parse.quote('ביצוע תקציב')
    d = fetch_json(f'https://data.gov.il/api/3/action/package_search?q={q}&rows=6')
    for pkg in d['result']['results']:
        print(f"  PKG: {pkg['name']} | {pkg['title']}")
except Exception as e:
    print("  data.gov.il error:", e)
