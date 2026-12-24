from pathlib import Path
import csv, json, time, urllib.request

OUT = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}

def fetch_json(url, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode('utf-8'))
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
        d = fetch_json(url)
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
    if not data_map:
        raise SystemExit(f'CBS returned no values for series {series_id}; existing files left unchanged')
    return data_map

def yoy_pct(annual_map):
    years = sorted(annual_map.keys())
    out = {}
    for i in range(1, len(years)):
        prev_y, cur_y = years[i - 1], years[i]
        if int(cur_y) == int(prev_y) + 1 and annual_map[prev_y] != 0:
            out[cur_y] = round(((annual_map[cur_y] / annual_map[prev_y]) - 1.0) * 100.0, 1)
    return out

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}")

# 1. Module 1: Annual Real GDP Growth (%)
print("Fetching Module 1 (GDP)...")
gdp_yoy = fetch_cbs_series(64092, key_len=4)
gdp_pc_yoy = yoy_pct(fetch_cbs_series(63421, key_len=4))
gdp_biz_yoy = yoy_pct(fetch_cbs_series(63461, key_len=4))
years_gdp = sorted(set(gdp_yoy) | set(gdp_pc_yoy) | set(gdp_biz_yoy))
rows_gdp = [
    [y, round(gdp_yoy[y], 1) if y in gdp_yoy else '', gdp_pc_yoy.get(y, ''), gdp_biz_yoy.get(y, '')]
    for y in years_gdp
]
write_bilingual(
    'gdp_growth',
    ['Year', 'Real GDP Growth (%)', 'Real GDP Per Capita Growth (%)', 'Business Sector GDP Growth (%)'],
    ['שנה', 'צמיחת תמ"ג ריאלית (%)', 'צמיחת תמ"ג לנפש (%)', 'צמיחת תוצר המגזר העסקי (%)'],
    rows_gdp
)

# 2. Module 5: Monthly Labour Force Survey (15+, Seasonally Adjusted %)
print("Fetching Module 5 (Labour Force)...")
lf_part = fetch_cbs_series(41093, key_len=7)
lf_unemp = fetch_cbs_series(41097, key_len=7)
months_lf = sorted(set(lf_part) & set(lf_unemp))
rows_lf = []
for ym in months_lf:
    p, u = round(lf_part[ym], 1), round(lf_unemp[ym], 1)
    emp = round(p * (1.0 - u / 100.0), 1)
    rows_lf.append([ym, p, emp, u])
write_bilingual(
    'labor_force',
    ['Month', 'Participation Rate (SA %)', 'Employment Rate (SA %)', 'Unemployment Rate (SA %)'],
    ['חודש', 'שיעור השתתפות בכוח העבודה (מנוכה עונתיות, %)', 'שיעור תעסוקה (מנוכה עונתיות, %)', 'שיעור אבטלה (מנוכה עונתיות, %)'],
    rows_lf
)

# 3. Module 6: Monthly Average Gross Wages — Total Economy vs. High-Tech (NIS)
print("Fetching Module 6 (Wages & High-Tech)...")
w_ht   = fetch_cbs_series(617870, key_len=7)
w_nom  = fetch_cbs_series(613346, key_len=7)
w_real = fetch_cbs_series(613384, key_len=7)
months_w = sorted(ym for ym in (set(w_ht) | set(w_nom)) if ym >= '2012-01')
rows_w = [
    [
        ym,
        int(round(w_ht[ym])) if ym in w_ht else '',
        int(round(w_nom[ym])) if ym in w_nom else '',
        int(round(w_real[ym])) if ym in w_real else ''
    ]
    for ym in months_w
]
write_bilingual(
    'wages_hightech',
    ['Month', 'High-Tech Sector (Nominal NIS)', 'Total Economy (Nominal NIS)', 'Total Economy (Real / Fixed Prices NIS)'],
    ['חודש', 'ענף ההייטק (שכר ממוצע נומינלי, ש"ח)', 'כלל המשק (שכר ממוצע נומינלי, ש"ח)', 'כלל המשק (שכר ממוצע ריאלי, ש"ח)'],
    rows_w
)

# 4. Module 7: Monthly Job Vacancy Rates vs. Unemployment (SA %)
print("Fetching Module 7 (Job Vacancies)...")
vac_all = fetch_cbs_series(91073, key_len=7)
vac_ht  = fetch_cbs_series(664801, key_len=7)
months_vac = sorted(set(vac_all) | set(vac_ht))
rows_vac = [
    [
        ym,
        round(vac_all[ym], 2) if ym in vac_all else '',
        round(vac_ht[ym], 2) if ym in vac_ht else '',
        round(lf_unemp[ym], 1) if ym in lf_unemp else ''
    ]
    for ym in months_vac
]
write_bilingual(
    'job_vacancies',
    ['Month', 'Whole Economy Vacancy Rate (SA %)', 'High-Tech Services Vacancy Rate (SA %)', 'Unemployment Rate (SA %)'],
    ['חודש', 'שיעור משרות פנויות - כלל המשק (%)', 'שיעור משרות פנויות - שירותי הייטק (%)', 'שיעור אבטלה (%)'],
    rows_vac
)
