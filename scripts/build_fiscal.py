from pathlib import Path
import csv, io, time, urllib.request
from collections import defaultdict

OUT = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
TARGETS = ('E_TOTAL_R_GDP_A', 'TAX_TOT_R_GDP_A', 'DEF_TOTAL_R_GDP_A')

def fetch_text(url, retries=3):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode('utf-8')
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))

def fetch_ps_series():
    buckets = defaultdict(dict)
    base = 'https://edge.boi.gov.il/FusionEdgeServer/sdmx/v2/data/dataflow/BOI.STATISTICS/PS/1.0'
    urls = [f'{base}/{c}?format=csv&startperiod=1990-01-01' for c in TARGETS]
    try:
        for u in urls:
            for row in csv.DictReader(io.StringIO(fetch_text(u))):
                c, tp, val = row.get('SERIES_CODE', ''), row.get('TIME_PERIOD', ''), row.get('OBS_VALUE', '')
                if c in TARGETS and tp and val:
                    buckets[c][tp[:4]] = round(float(val), 1)
    except Exception:
        buckets.clear()

    if not all(buckets[c] for c in TARGETS):
        txt = fetch_text(f'{base}/?format=csv&startperiod=1990-01-01')
        for row in csv.DictReader(io.StringIO(txt)):
            c, tp, val = row.get('SERIES_CODE', ''), row.get('TIME_PERIOD', ''), row.get('OBS_VALUE', '')
            if c in TARGETS and tp and val:
                buckets[c][tp[:4]] = round(float(val), 1)
    return buckets

print("Fetching Module 12 (BOI Public Sector Fiscal Balance)...", flush=True)
b = fetch_ps_series()
years = sorted(set().union(*(b[c].keys() for c in TARGETS)))
rows = [[y, b['E_TOTAL_R_GDP_A'].get(y, ''), b['TAX_TOT_R_GDP_A'].get(y, ''), b['DEF_TOTAL_R_GDP_A'].get(y, '')] for y in years]

for suffix, header in [
    ('en', ['Year', 'Gov. Expenditure (% of GDP)', 'Tax Revenue (% of GDP)', 'Fiscal Balance (% of GDP)']),
    ('he', ['שנה', 'הוצאות הממשלה (% מהתמ"ג)', 'הכנסות ממסים (% מהתמ"ג)', 'מאזן תקציבי (% מהתמ"ג)']),
]:
    with open(OUT / f'fiscal_balance_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

print(f"OK fiscal_balance: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}")
