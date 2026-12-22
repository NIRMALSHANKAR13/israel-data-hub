from pathlib import Path
import csv, json, re

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_LAB = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'

def read_month_map(path):
    out = {}
    if not path.exists():
        return out
    rows = list(csv.reader(open(path, encoding='utf-8-sig')))
    hdr = rows[0] if rows else []
    for r in rows[1:]:
        if not r:
            continue
        m = re.match(r'^(\d{4}-\d{2})', r[0].strip())
        if not m:
            continue
        ym = m.group(1)
        rec = {}
        for i in range(1, min(len(hdr), len(r))):
            s = r[i].strip().replace(',', '')
            if s and s not in ('..', '-', 'na', 'NA'):
                try:
                    rec[i] = float(s)
                except ValueError:
                    pass
        out[ym] = rec
    return out

boi = read_month_map(DATA / 'boi_rate_fx_en.csv')
cpi = read_month_map(DATA / 'cpi_inflation_en.csv')
hsg = read_month_map(DATA / 'housing_prices_en.csv')
fx  = read_month_map(LAB_DIR / 'lab_boi_fx_major_monthly_en.csv')

all_months = sorted(set(boi) | set(cpi) | set(hsg) | set(fx))
if not all_months:
    raise SystemExit("No monthly macro source CSVs found.")

span = f"{all_months[0][:4]}–{all_months[-1][:4]}"

# 1. Explore & Slice: Monthly Macro & Monetary Monitor (newest -> oldest)
GRP_RATES = ('Rates & Inflation (%)', 'ריבית ואינפלציה (%)')
GRP_FX    = ('Exchange Rates (NIS)',  'שערי חליפין (ש"ח)')

exp_en, exp_he = [], []
for ym in reversed(all_months):
    b_rate = boi.get(ym, {}).get(1)
    h_cpi  = cpi.get(ym, {}).get(1)
    f_cpi  = cpi.get(ym, {}).get(2)
    ho_cpi = cpi.get(ym, {}).get(3)
    r_cpi  = cpi.get(ym, {}).get(4)
    dw_yoy = hsg.get(ym, {}).get(1)
    real_r = round(b_rate - h_cpi, 2) if (b_rate is not None and h_cpi is not None) else None

    rate_items = [
        ('BOI Policy Rate (%)',      'ריבית בנק ישראל (%)',         b_rate),
        ('Headline CPI (YoY %)',     'מדד המחירים לצרכן (שנתי %)',   h_cpi),
        ('Real Policy Rate (%)',     'ריבית ריאלית (%)',             real_r),
        ('Food CPI (YoY %)',         'מדד המזון (שנתי %)',           f_cpi),
        ('Housing CPI (YoY %)',      'מדד הדיור (שנתי %)',           ho_cpi),
        ('Rent CPI (YoY %)',         'מדד שכר הדירה (שנתי %)',       r_cpi),
        ('Dwelling Prices (YoY %)',  'מדד מחירי הדירות (שנתי %)',    dw_yoy),
    ]
    for en_lbl, he_lbl, val in rate_items:
        if val is not None:
            exp_en.append([ym, GRP_RATES[0], en_lbl, round(val, 2)])
            exp_he.append([ym, GRP_RATES[1], he_lbl, round(val, 2)])

    usd = fx.get(ym, {}).get(1, boi.get(ym, {}).get(2))
    eur = fx.get(ym, {}).get(2)
    gbp = fx.get(ym, {}).get(3)
    fx_items = [
        ('USD / ILS', 'דולר / ש"ח', usd),
        ('EUR / ILS', 'אירו / ש"ח', eur),
        ('GBP / ILS', 'ליש"ט / ש"ח', gbp),
    ]
    for en_lbl, he_lbl, val in fx_items:
        if val is not None:
            exp_en.append([ym, GRP_FX[0], en_lbl, round(val, 3)])
            exp_he.append([ym, GRP_FX[1], he_lbl, round(val, 3)])

with open(LAB_DIR / 'explore_macro_monthly_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['Month', 'Indicator Group', 'Indicator', 'Value'])
    w.writerows(exp_en)

with open(LAB_DIR / 'explore_macro_monthly_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['חודש', 'קבוצת מדדים', 'מדד', 'ערך'])
    w.writerows(exp_he)

# 2. Compare Indicators (MONTH axis): Real Policy Rate & Housing-CPI Spread (chronological)
cmp_hdr_en = [
    'Month',
    'BOI Policy Rate (%)',
    'Headline CPI (YoY %)',
    'Real Policy Rate (%)',
    'Dwelling Prices vs. CPI Spread (pp)'
]
cmp_hdr_he = [
    'חודש',
    'ריבית בנק ישראל (%)',
    'אינפלציה שנתית (%)',
    'ריבית ריאלית (%)',
    'פער מחירי דירות מול אינפלציה (נ"א)'
]
cmp_rows = []
for ym in all_months:
    b_rate = boi.get(ym, {}).get(1)
    h_cpi  = cpi.get(ym, {}).get(1)
    dw_yoy = hsg.get(ym, {}).get(1)
    real_r = round(b_rate - h_cpi, 2) if (b_rate is not None and h_cpi is not None) else ''
    spread = round(dw_yoy - h_cpi, 2) if (dw_yoy is not None and h_cpi is not None) else ''
    if b_rate is None and h_cpi is None:
        continue
    cmp_rows.append([
        ym,
        '' if b_rate is None else round(b_rate, 2),
        '' if h_cpi is None else round(h_cpi, 2),
        real_r,
        spread
    ])

with open(LAB_DIR / 'lab_macro_real_rate_monthly_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(cmp_hdr_en); w.writerows(cmp_rows)
with open(LAB_DIR / 'lab_macro_real_rate_monthly_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(cmp_hdr_he); w.writerows(cmp_rows)

# 3. Register in data/explore_catalog.json
ecat_p = DATA / 'explore_catalog.json'
ecat = json.loads(ecat_p.read_text(encoding='utf-8'))
ecat['datasets'] = [d for d in ecat['datasets'] if d['id'] != 'explore_macro_monthly']
ecat['datasets'].append({
    'id': 'explore_macro_monthly',
    'title_en': 'Monthly Macro & Monetary Monitor',
    'title_he': 'מוניטור מקרו ומוניטרי חודשי',
    'subtitle_en': 'Track Bank of Israel policy rates, real interest rates, CPI inflation components, dwelling prices, and major ILS exchange rates month by month.',
    'subtitle_he': 'מעקב חודשי אחר ריבית בנק ישראל, ריבית ריאלית, רכיבי האינפלציה, מחירי הדירות ושערי החליפין המרכזיים.',
    'span': span,
    'source_en': 'Bank of Israel (SDMX) & Central Bureau of Statistics (CBS)',
    'source_he': 'בנק ישראל (SDMX) והלשכה המרכזית לסטטיסטיקה (למ"ס)',
    'en_url': f'{RAW_LAB}/explore_macro_monthly_en.csv',
    'he_url': f'{RAW_LAB}/explore_macro_monthly_he.csv',
    'time_col': 0,
    'filter_col': 1,
    'category_col': 2,
    'value_cols': [3],
    'unit_prefix_en': '',
    'unit_en': '',
    'unit_prefix_he': '',
    'unit_he': '',
    'default_top_n': 0,
    'chronological_asc': False
})
ecat_p.write_text(json.dumps(ecat, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

# 4. Register in data/catalog.json (MONTH axis)
cat_p = DATA / 'catalog.json'
cat = json.loads(cat_p.read_text(encoding='utf-8'))
cat['datasets'] = [d for d in cat['datasets'] if d['id'] != 'lab_macro_real_rate_monthly']
cat['datasets'].append({
    'id': 'lab_macro_real_rate_monthly',
    'axis': 'MONTH',
    'domain': 'economy',
    'span': f'{cmp_rows[0][0]}–{cmp_rows[-1][0]}',
    'en_url': f'{RAW_LAB}/lab_macro_real_rate_monthly_en.csv',
    'he_url': f'{RAW_LAB}/lab_macro_real_rate_monthly_he.csv',
    'title_en': 'Real Policy Rate & Housing-CPI Spread (Monthly)',
    'title_he': 'ריבית ריאלית ופער מחירי דירות מול אינפלציה (חודשי)',
    'source_en': 'Bank of Israel & CBS',
    'source_he': 'בנק ישראל והלמ"ס',
    'series': [{'col': i, 'en': cmp_hdr_en[i], 'he': cmp_hdr_he[i]} for i in range(1, len(cmp_hdr_en))]
})
cat_p.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

print(f"OK Item 8B: {len(all_months)} months ({all_months[0]} -> {all_months[-1]}) | explore rows={len(exp_en)}")
