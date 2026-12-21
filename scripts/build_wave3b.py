from pathlib import Path
from collections import defaultdict
import csv, io, json, re, time, urllib.parse, urllib.request

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_LAB = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'
HEADERS = {'User-Agent': 'IsraelDataHub/1.0 (https://github.com/NIRMALSHANKAR13/israel-data-hub)'}

def fetch_text(url, timeout=30):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', errors='replace')

def to_float(v):
    try:
        return float(str(v).strip())
    except Exception:
        return None

new_entries = []

# ==============================================================================
# 1. BOI SDMX: MONTHLY MAJOR EXCHANGE RATES (USD, EUR, GBP vs. ILS, 2000-2026)
# ==============================================================================
print("=== 1. Building BOI Monthly Major Exchange Rates (USD / EUR / GBP) ===", flush=True)
exr_url = (
    "https://edge.boi.gov.il/FusionEdgeServer/sdmx/v2/data/dataflow/"
    "BOI.STATISTICS/EXR/1.0/RER_USD_ILS,RER_EUR_ILS,RER_GBP_ILS"
    "?startperiod=2000-01-01&format=csv&normalisefreq=M;mean"
)
exr_raw = fetch_text(exr_url)
exr_reader = csv.reader(io.StringIO(exr_raw))
exr_hdr = next(exr_reader, [])

# Find series_code, period (YYYY-MM), and numeric value columns robustly
by_month = defaultdict(dict)
for r in exr_reader:
    if len(r) < 12:
        continue
    code = r[0].strip()
    # Locate YYYY-MM token and the float right after it
    ym, val = None, None
    for idx, cell in enumerate(r):
        if re.fullmatch(r'(19|20)\d{2}-(0[1-9]|1[0-2])', cell.strip()):
            ym = cell.strip()
            if idx + 1 < len(r):
                val = to_float(r[idx + 1])
            break
    if ym and val is not None:
        by_month[ym][code] = round(val, 4)

fx_rows = []
for ym in sorted(by_month.keys()):
    d = by_month[ym]
    if any(k in d for k in ('RER_USD_ILS', 'RER_EUR_ILS', 'RER_GBP_ILS')):
        fx_rows.append([
            ym,
            d.get('RER_USD_ILS', ''),
            d.get('RER_EUR_ILS', ''),
            d.get('RER_GBP_ILS', '')
        ])

if fx_rows:
    hdr_en = ['Month', 'USD/ILS Rate', 'EUR/ILS Rate', 'GBP/ILS Rate']
    hdr_he = ['חודש', 'שער דולר/שקל (USD)', 'שער אירו/שקל (EUR)', 'שער ליש"ט/שקל (GBP)']
    with open(LAB_DIR / 'lab_boi_fx_major_monthly_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(hdr_en); w.writerows(fx_rows)
    with open(LAB_DIR / 'lab_boi_fx_major_monthly_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(hdr_he); w.writerows(fx_rows)
    span = f"{fx_rows[0][0]}–{fx_rows[-1][0]}"
    new_entries.append({
        'id': 'lab_boi_fx_major_monthly', 'axis': 'MONTH', 'domain': 'economy', 'span': span,
        'en_url': f'{RAW_LAB}/lab_boi_fx_major_monthly_en.csv',
        'he_url': f'{RAW_LAB}/lab_boi_fx_major_monthly_he.csv',
        'title_en': 'Major Exchange Rates vs. Shekel (USD, EUR, GBP)',
        'title_he': 'שערי חליפין מרכזיים מול השקל (דולר, אירו, ליש"ט)',
        'source_en': 'Bank of Israel (BOI SDMX)', 'source_he': 'בנק ישראל (BOI)',
        'series': [{'col': i, 'en': hdr_en[i], 'he': hdr_he[i]} for i in range(1, 4)]
    })
    print(f"  OK lab_boi_fx_major_monthly: {len(fx_rows)} months | {span}", flush=True)

# ==============================================================================
# 2. BOI SDMX: MONTHLY MONETARY AGGREGATES (MAG, 2000-2026)
# ==============================================================================
print("\n=== 2. Building BOI Monthly Monetary Aggregates (MAG) ===", flush=True)
try:
    mag_url = (
        "https://edge.boi.gov.il/FusionEdgeServer/sdmx/v2/data/dataflow/"
        "BOI.STATISTICS/MAG/1.0/?startperiod=2000-01&format=csv"
    )
    mag_raw = fetch_text(mag_url, timeout=45)
    mag_reader = csv.reader(io.StringIO(mag_raw))
    _ = next(mag_reader, [])
    mag_by_code = defaultdict(dict)
    for r in mag_reader:
        if len(r) < 5:
            continue
        code = r[0].strip()
        ym, val = None, None
        for idx, cell in enumerate(r):
            if re.fullmatch(r'(19|20)\d{2}-(0[1-9]|1[0-2])', cell.strip()):
                ym = cell.strip()
                if idx + 1 < len(r):
                    val = to_float(r[idx + 1])
                break
        if ym and val is not None:
            mag_by_code[code][ym] = val

    # Pick up to 3 longest-running monthly series (preferring M1 / M2 / M3 codes if present)
    ranked_codes = sorted(mag_by_code.keys(), key=lambda c: (-len(mag_by_code[c]), c))
    picked = [c for c in ranked_codes if len(mag_by_code[c]) >= 60][:3]
    if picked:
        all_months = sorted({m for c in picked for m in mag_by_code[c].keys()})
        mag_rows = []
        for ym in all_months:
            row = [ym] + [round(mag_by_code[c][ym], 2) if ym in mag_by_code[c] else '' for c in picked]
            mag_rows.append(row)
        hdr_en = ['Month'] + [f"Monetary Aggregate ({c})" for c in picked]
        hdr_he = ['חודש'] + [f"מצרף מוניטרי ({c})" for c in picked]
        with open(LAB_DIR / 'lab_boi_monetary_monthly_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f); w.writerow(hdr_en); w.writerows(mag_rows)
        with open(LAB_DIR / 'lab_boi_monetary_monthly_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f); w.writerow(hdr_he); w.writerows(mag_rows)
        span = f"{mag_rows[0][0]}–{mag_rows[-1][0]}"
        new_entries.append({
            'id': 'lab_boi_monetary_monthly', 'axis': 'MONTH', 'domain': 'economy', 'span': span,
            'en_url': f'{RAW_LAB}/lab_boi_monetary_monthly_en.csv',
            'he_url': f'{RAW_LAB}/lab_boi_monetary_monthly_he.csv',
            'title_en': 'Monetary Aggregates & Money Supply (Monthly)',
            'title_he': 'מצרפים מוניטריים והיצע הכסף (חודשי)',
            'source_en': 'Bank of Israel (BOI SDMX)', 'source_he': 'בנק ישראל (BOI)',
            'series': [{'col': i, 'en': hdr_en[i], 'he': hdr_he[i]} for i in range(1, len(hdr_en))]
        })
        print(f"  OK lab_boi_monetary_monthly: {len(mag_rows)} months | {span} | codes={picked}", flush=True)
    else:
        print("  SKIP MAG: no monthly series with >=60 obs")
except Exception as e:
    print("  SKIP MAG ERROR:", e)

# ==============================================================================
# 3. KNESSET ODATA v4: BILL VOLUME & CONTINUATION BILLS BY KNESSET (K1-K25)
# ==============================================================================
print("\n=== 3. Building Knesset OData v4 Bill Activity (K1-K25) ===", flush=True)
def knesset_count(filter_expr):
    url = f"https://knesset.gov.il/OdataV4/ParliamentInfo/KNS_Bill?$top=0&$count=true&$filter={urllib.parse.quote(filter_expr)}"
    data = json.loads(fetch_text(url, timeout=25))
    return int(data.get('@odata.count', 0))

kn_rows_en, kn_rows_he = [], []
for k in range(1, 26):
    try:
        total = knesset_count(f"KnessetNum eq {k}")
        cont = knesset_count(f"KnessetNum eq {k} and IsContinuationBill eq true")
        if total > 0:
            kn_rows_en.append([f"K{k}", total, cont, round((cont / total) * 100, 1)])
            kn_rows_he.append([f"כנסת {k}", total, cont, round((cont / total) * 100, 1)])
        time.sleep(0.15)
    except Exception as e:
        print(f"  [K{k}] err: {e}", flush=True)

if len(kn_rows_en) >= 10:
    hdr_en = ['Knesset Term', 'Total Bills Tabled', 'Continuation Bills', 'Continuation Share (%)']
    hdr_he = ['כנסת', 'סה"כ הצעות חוק שהוגשו', 'הצעות חוק ברציפות', 'שיעור רציפות (%)']
    with open(LAB_DIR / 'lab_knesset_bills_odata_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(hdr_en); w.writerows(kn_rows_en)
    with open(LAB_DIR / 'lab_knesset_bills_odata_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(hdr_he); w.writerows(kn_rows_he)
    span = f"K1–K25 ({len(kn_rows_en)} terms)"
    new_entries.append({
        'id': 'lab_knesset_bills_odata', 'axis': 'KNESSET', 'domain': 'polity', 'span': span,
        'en_url': f'{RAW_LAB}/lab_knesset_bills_odata_en.csv',
        'he_url': f'{RAW_LAB}/lab_knesset_bills_odata_he.csv',
        'title_en': 'Bills Tabled & Legislative Continuity (OData)',
        'title_he': 'הצעות חוק ורציפות חקיקתית (OData)',
        'source_en': 'The Knesset (OData v4 API)', 'source_he': 'הכנסת (ממשק OData)',
        'series': [{'col': i, 'en': hdr_en[i], 'he': hdr_he[i]} for i in range(1, 4)]
    })
    print(f"  OK lab_knesset_bills_odata: {len(kn_rows_en)} terms", flush=True)

# ==============================================================================
# 4. MERGE INTO data/catalog.json
# ==============================================================================
cat_path = DATA / 'catalog.json'
cat = json.loads(cat_path.read_text(encoding='utf-8'))
wave3b_ids = {e['id'] for e in new_entries}
cat['datasets'] = [d for d in cat['datasets'] if d['id'] not in wave3b_ids] + new_entries
cat['version'] = '1.3'
cat_path.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding='utf-8')

by_ax = defaultdict(int)
for d in cat['datasets']:
    by_ax[d['axis']] += 1
total_ind = sum(len(d['series']) for d in cat['datasets'])
print(f"\n=== WAVE 3B COMPLETE ===")
print(f"Total datasets: {len(cat['datasets'])} | Total indicators: {total_ind}")
print(f"By axis: {dict(by_ax)}")
