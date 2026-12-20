from pathlib import Path
import csv, io, json, time, urllib.request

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

def fetch_cbs_series(series_id, key_len=7):
    data_map = {}
    page = 1
    while True:
        url = (f'https://apis.cbs.gov.il/series/data/list?id={series_id}'
               f'&format=json&download=false&lang=en&pageSize=1000&page={page}')
        d = json.loads(fetch_text(url))
        series_list = (d.get('DataSet') or {}).get('Series') or []
        if not series_list:
            break
        obs = series_list[0].get('obs') or []
        for o in obs:
            tp, val = o.get('TimePeriod'), o.get('Value')
            if tp and val is not None and val != '':
                data_map[str(tp)[:key_len]] = float(val)
        last_page = (d.get('DataSet') or {}).get('paging', {}).get('last_page') or (d.get('paging') or {}).get('last_page', 1)
        if page >= last_page or not obs:
            break
        page += 1
    return data_map

def fetch_boi_series(dataflow, series_code, start='2005-01-01'):
    url = f'https://edge.boi.gov.il/FusionEdgeServer/sdmx/v2/data/dataflow/BOI.STATISTICS/{dataflow}/1.0/{series_code}?format=csv&startperiod={start}'
    txt = fetch_text(url)
    out = {}
    for row in csv.DictReader(io.StringIO(txt)):
        tp, val = row.get('TIME_PERIOD', ''), row.get('OBS_VALUE', '')
        if tp and val:
            try:
                out[tp] = round(float(val), 1)
            except ValueError:
                pass
    return out

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}")

# Module 8: National Expenditure on Civilian R&D by Operating Sector (NIS millions, annual)
print("Fetching Module 8 (Civilian R&D)...", flush=True)
rd_tot  = fetch_cbs_series(621300, key_len=4)
rd_biz  = fetch_cbs_series(621301, key_len=4)
rd_acad = fetch_cbs_series(621303, key_len=4)
rd_gov  = fetch_cbs_series(621302, key_len=4)
years_rd = sorted(set(rd_tot) | set(rd_biz) | set(rd_acad) | set(rd_gov))
rows_rd = [
    [
        y,
        round(rd_tot[y], 1) if y in rd_tot else '',
        round(rd_biz[y], 1) if y in rd_biz else '',
        round(rd_acad[y], 1) if y in rd_acad else '',
        round(rd_gov[y], 1) if y in rd_gov else '',
    ]
    for y in years_rd
]
write_bilingual(
    'rd_spending',
    ['Year', 'Total Civilian R&D (NIS M)', 'Business Sector (NIS M)', 'Higher Education (NIS M)', 'General Government (NIS M)'],
    ['שנה', 'מו"פ אזרחי כולל (מיליוני ש"ח)', 'מגזר עסקי (מיליוני ש"ח)', 'השכלה גבוהה (מיליוני ש"ח)', 'ממשלה (מיליוני ש"ח)'],
    rows_rd
)

# Module 9: High-Tech Sector Employee Jobs (thousands, monthly)
print("Fetching Module 9 (High-Tech Jobs)...", flush=True)
ht_jobs = fetch_cbs_series(617853, key_len=7)
months_ht = sorted(ym for ym in ht_jobs if ym >= '2012-01')
rows_ht = [[ym, round(ht_jobs[ym], 1)] for ym in months_ht]
write_bilingual(
    'hightech_jobs',
    ['Month', 'High-Tech Employee Jobs (Thousands)'],
    ['חודש', 'משרות שכיר בהייטק (אלפים)'],
    rows_ht
)

# Module 10: Merchandise Foreign Trade — Imports, Exports & Deficit (US$ millions, monthly)
print("Fetching Module 10 (Foreign Trade)...", flush=True)
tr_imp = fetch_cbs_series(80, key_len=7)
tr_exp = fetch_cbs_series(19, key_len=7)
tr_def = fetch_cbs_series(5, key_len=7)
months_tr = sorted(ym for ym in (set(tr_imp) | set(tr_exp) | set(tr_def)) if ym >= '1995-01')
rows_tr = [
    [
        ym,
        round(tr_imp[ym], 1) if ym in tr_imp else '',
        round(tr_exp[ym], 1) if ym in tr_exp else '',
        round(tr_def[ym], 1) if ym in tr_def else '',
    ]
    for ym in months_tr
]
write_bilingual(
    'trade_balance',
    ['Month', 'Goods Imports ($M)', 'Goods Exports ($M)', 'Trade Deficit ($M)'],
    ['חודש', 'יבוא סחורות (מיליוני $)', 'יצוא סחורות (מיליוני $)', 'גירעון סחר (מיליוני $)'],
    rows_tr
)

# Module 11: Bank of Israel Private-Sector Debt Aggregates (NIS billions, quarterly)
print("Fetching Module 11 (BOI Private-Sector Debt)...", flush=True)
d_biz   = fetch_boi_series('DEBT_AGG', 'CRA_OUT_0186')
d_hh    = fetch_boi_series('DEBT_AGG', 'CRA_OUT_0204')
d_house = fetch_boi_series('DEBT_AGG', 'CRA_OUT_0209')
d_nonh  = fetch_boi_series('DEBT_AGG', 'CRA_OUT_0208')
periods = sorted(set(d_biz) | set(d_hh) | set(d_house) | set(d_nonh))
rows_debt = [
    [p, d_biz.get(p, ''), d_hh.get(p, ''), d_house.get(p, ''), d_nonh.get(p, '')]
    for p in periods
]
write_bilingual(
    'private_debt',
    ['Quarter', 'Business Sector Debt (NIS B)', 'Household Debt Total (NIS B)', 'Household Housing Debt (NIS B)', 'Household Non-Housing Debt (NIS B)'],
    ['רבעון', 'חוב המגזר העסקי (מיליארדי ש"ח)', 'חוב משקי הבית - סה"כ (מיליארדי ש"ח)', 'חוב משקי הבית לדיור (מיליארדי ש"ח)', 'חוב משקי הבית שלא לדיור (מיליארדי ש"ח)'],
    rows_debt
)
