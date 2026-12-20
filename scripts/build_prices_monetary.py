from pathlib import Path
import csv, io, json, time, urllib.request
from collections import defaultdict

OUT = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}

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

def fetch_cbs_yoy(index_id, start='01-2000', end='12-2026'):
    series = {}
    page = 1
    while True:
        url = (f'https://api.cbs.gov.il/index/data/price?id={index_id}'
               f'&format=json&download=false&startPeriod={start}&endPeriod={end}'
               f'&pageSize=1000&page={page}')
        data = json.loads(fetch_text(url))
        months_wrap = data.get('month') or []
        if not months_wrap:
            break
        dates = months_wrap[0].get('date') or []
        for m in dates:
            val = m.get('percentYear')
            if val is not None and val != '':
                ym = f"{int(m['year'])}-{int(m['month']):02d}"
                series[ym] = round(float(val), 2)
        last_page = (data.get('paging') or {}).get('last_page', 1)
        if page >= last_page or not dates:
            break
        page += 1
    return series

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]})")

# 1. Fetch CBS Price Indices (YoY %)
print("Fetching CBS price indices...")
cpi_all   = fetch_cbs_yoy(120010)
cpi_food  = fetch_cbs_yoy(120050)
cpi_house = fetch_cbs_yoy(120450)
cpi_rent  = fetch_cbs_yoy(120460)
dwellings = fetch_cbs_yoy(40010)

# Module 2: CPI Inflation (YoY %)
months_cpi = sorted(cpi_all.keys())
rows_cpi = [
    [ym, cpi_all.get(ym, ''), cpi_food.get(ym, ''), cpi_house.get(ym, ''), cpi_rent.get(ym, '')]
    for ym in months_cpi
]
write_bilingual(
    'cpi_inflation',
    ['Month', 'Headline CPI (YoY %)', 'Food (YoY %)', 'Housing (YoY %)', 'Rent (YoY %)'],
    ['חודש', 'מדד המחירים לצרכן - כללי (% שנתי)', 'מזון (% שנתי)', 'דיור (% שנתי)', 'שכר דירה (% שנתי)'],
    rows_cpi
)

# Module 3: Dwelling Prices vs. Rent & General CPI (YoY %)
months_house = sorted(dwellings.keys())
rows_house = [
    [ym, dwellings.get(ym, ''), cpi_rent.get(ym, ''), cpi_all.get(ym, '')]
    for ym in months_house
]
write_bilingual(
    'housing_prices',
    ['Month', 'Dwelling Prices (YoY %)', 'Rent (YoY %)', 'Headline CPI (YoY %)'],
    ['חודש', 'מחירי דירות (% שנתי)', 'שכר דירה (% שנתי)', 'מדד המחירים לצרכן - כללי (% שנתי)'],
    rows_house
)

# 2. Fetch Bank of Israel Policy Rate (MNT_RIB_BOI_D) & USD/ILS (RER_USD_ILS)
print("Fetching Bank of Israel SDMX feeds...")
br_csv = fetch_text('https://edge.boi.gov.il/FusionEdgeServer/sdmx/v2/data/dataflow/BOI.STATISTICS/BR/1.0/MNT_RIB_BOI_D?format=csv&startperiod=2000-01-01')
fx_csv = fetch_text('https://edge.boi.gov.il/FusionEdgeServer/sdmx/v2/data/dataflow/BOI.STATISTICS/EXR/1.0/RER_USD_ILS?format=csv&startperiod=2000-01-01')

# Policy rate: month-end value (preserves exact official rate steps)
br_by_ym = {}
for row in csv.DictReader(io.StringIO(br_csv)):
    tp, val = row.get('TIME_PERIOD', ''), row.get('OBS_VALUE', '')
    if len(tp) >= 7 and val:
        ym = tp[:7]
        if ym not in br_by_ym or tp > br_by_ym[ym][0]:
            br_by_ym[ym] = (tp, round(float(val), 2))

# USD/ILS: monthly average
fx_buckets = defaultdict(list)
for row in csv.DictReader(io.StringIO(fx_csv)):
    tp, val = row.get('TIME_PERIOD', ''), row.get('OBS_VALUE', '')
    if len(tp) >= 7 and val:
        fx_buckets[tp[:7]].append(float(val))
fx_by_ym = {ym: round(sum(v) / len(v), 3) for ym, v in fx_buckets.items()}

months_mon = sorted(set(br_by_ym.keys()) & set(fx_by_ym.keys()))
rows_mon = [[ym, br_by_ym[ym][1], fx_by_ym[ym]] for ym in months_mon]
write_bilingual(
    'boi_rate_fx',
    ['Month', 'BOI Policy Rate (%)', 'USD/ILS Exchange Rate'],
    ['חודש', 'ריבית בנק ישראל (%)', 'שער חליפין דולר/שקל'],
    rows_mon
)
