from pathlib import Path
from datetime import date
from collections import defaultdict
import csv, json, re, time, urllib.request

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_BASE = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'
HEADERS = {'User-Agent': 'IsraelDataHub/1.0 (https://github.com/NIRMALSHANKAR13/israel-data-hub)'}

NEW_DOMAINS = {
    'defense':    {'en': 'Defense & Security',           'he': 'ביטחון והגנה'},
    'innovation': {'en': 'Innovation & Digital',         'he': 'חדשנות ודיגיטל'},
    'climate':    {'en': 'Energy, Climate & Resources',  'he': 'אנרגיה, אקלים ומשאבים'},
}

# Wave 1: (src_stem, out_id, agg, min_obs, domain, title_en, title_he, src_en, src_he)
WAVE1_SPECS = [
    ('boi_rate_fx',               'lab_boi_rate_fx_annual',         'mean', 12,  'economy', 'BOI Policy Rate & USD/ILS (Annual Avg.)',          'ריבית בנק ישראל ושער הדולר (ממוצע שנתי)',      'Bank of Israel (BOI)',  'בנק ישראל'),
    ('cpi_inflation',             'lab_cpi_inflation_annual',       'mean', 12,  'economy', 'CPI Inflation (Annual Avg. YoY %)',                'אינפלציה ומדד המחירים (ממוצע שנתי %)',         'Israel CBS',            'למ"ס'),
    ('budget_execution_monthly',  'lab_budget_execution_annual',    'sum',  12, 'economy', 'State Budget Execution (Annual Total)',            'ביצוע תקציב המדינה (סיכום שנתי)',              'Ministry of Finance',   'משרד האוצר'),
    ('hightech_jobs',             'lab_hightech_jobs_annual',       'mean', 12,  'economy', 'High-Tech Employee Jobs (Annual Avg.)',            'משרות שכיר בהיי-טק (ממוצע שנתי)',              'Israel CBS',            'למ"ס'),
    ('wages_hightech',            'lab_wages_hightech_annual',      'mean', 12,  'economy', 'Average Wages: High-Tech vs. Economy (Annual)',    'שכר ממוצע: היי-טק מול המשק (שנתי)',            'Israel CBS',            'למ"ס'),
    ('job_vacancies',             'lab_job_vacancies_annual',       'mean', 12,  'economy', 'Job Vacancies & Unemployment (Annual Avg.)',       'משרות פנויות ואבטלה (ממוצע שנתי)',             'Israel CBS',            'למ"ס'),
    ('trade_balance',             'lab_trade_balance_annual',       'sum',  12, 'economy', 'Foreign Trade Balance — Goods (Annual Total)',     'מאזן סחר חוץ — סחורות (סיכום שנתי)',           'Israel CBS',            'למ"ס'),
    ('private_debt',              'lab_private_debt_annual',        'mean', 4,  'economy', 'Business & Household Debt (Annual Avg.)',          'חוב המגזר העסקי ומשקי הבית (ממוצע שנתי)',      'Bank of Israel (BOI)',  'בנק ישראל'),
    ('housing_prices',            'lab_housing_prices_annual',      'mean', 12,  'culture', 'Housing Prices & Rent YoY (Annual Avg.)',          'מחירי דירות ושכירות (ממוצע שנתי %)',           'Israel CBS',            'למ"ס'),
    ('dwellings_stage_index',     'lab_dwellings_stage_annual',     'mean', 12,  'culture', 'Dwellings Pipeline Index (Annual Avg.)',           'מדד שלבי בנייה (ממוצע שנתי)',                  'Israel CBS',            'למ"ס'),
    ('inbound_tourism_monthly',   'lab_inbound_tourism_annual',     'sum',  12, 'culture', 'Inbound Tourism Visitors (Annual Total)',          'תיירות נכנסת (סיכום שנתי)',                    'Israel CBS',            'למ"ס'),
    ('israeli_departures_monthly','lab_israeli_departures_annual',  'sum',  12, 'culture', 'Israeli Departures Abroad (Annual Total)',         'יציאות ישראלים לחו"ל (סיכום שנתי)',            'Israel CBS',            'למ"ס'),
]

# Wave 2: World Bank Open API bundles for Israel (ISR)
# Each indicator: (wb_code, scale_divisor, decimals, en_label, he_label)
WAVE2_BUNDLES = [
    {
        'id': 'wb_defense_security', 'domain': 'defense',
        'title_en': 'Defense Expenditure & Armed Forces', 'title_he': 'הוצאות ביטחון וכוחות מזוינים',
        'source_en': 'World Bank / SIPRI', 'source_he': 'הבנק העולמי / SIPRI',
        'indicators': [
            ('MS.MIL.XPND.GD.ZS',  1.0, 2, 'Military Expenditure (% of GDP)',         'הוצאות ביטחון (% תמ"ג)'),
            ('MS.MIL.XPND.CD',     1e9, 2, 'Military Expenditure (USD Billions)',     'הוצאות ביטחון (מיליארדי $)'),
            ('MS.MIL.XPND.ZS',     1.0, 2, 'Military Share of Gov. Spending (%)',     'חלק הביטחון מהוצאות הממשלה (%)'),
            ('MS.MIL.TOTL.TF.ZS',  1.0, 2, 'Armed Forces (% of Labor Force)',         'כוחות מזוינים (% מכוח העבודה)'),
        ]
    },
    {
        'id': 'wb_macro_gdp', 'domain': 'economy',
        'title_en': 'Macroeconomic Output & GDP Per Capita', 'title_he': 'תוצר מאקרו-כלכלי ותמ"ג לנפש',
        'source_en': 'World Bank / IMF', 'source_he': 'הבנק העולמי / קרן המטבע',
        'indicators': [
            ('NY.GDP.MKTP.CD',     1e9, 2, 'Nominal GDP (USD Billions)',              'תמ"ג נומינלי (מיליארדי $)'),
            ('NY.GDP.PCAP.CD',     1.0, 0, 'GDP Per Capita (Current USD)',            'תמ"ג לנפש (דולר שוטף)'),
            ('NY.GDP.PCAP.PP.CD',  1.0, 0, 'GDP Per Capita (PPP USD)',                'תמ"ג לנפש (שווי כוח קנייה $)'),
            ('NE.GDI.TOTL.ZS',     1.0, 2, 'Gross Capital Formation (% of GDP)',      'השקעה גולמית (% תמ"ג)'),
        ]
    },
    {
        'id': 'wb_trade_fdi', 'domain': 'economy',
        'title_en': 'Trade Openness & Foreign Direct Investment', 'title_he': 'פתיחות סחר והשקעות זרות ישירות',
        'source_en': 'World Bank / IMF', 'source_he': 'הבנק העולמי / קרן המטבע',
        'indicators': [
            ('NE.TRD.GNFS.ZS',       1.0, 2, 'Trade Openness (% of GDP)',             'פתיחות סחר (% תמ"ג)'),
            ('NE.EXP.GNFS.ZS',       1.0, 2, 'Exports of Goods & Services (% GDP)',   'יצוא סחורות ושירותים (% תמ"ג)'),
            ('NE.IMP.GNFS.ZS',       1.0, 2, 'Imports of Goods & Services (% GDP)',   'יבוא סחורות ושירותים (% תמ"ג)'),
            ('BX.KLT.DINV.WD.GD.ZS', 1.0, 2, 'FDI Net Inflows (% of GDP)',            'השקעות זרות נכנסות (% תמ"ג)'),
        ]
    },
    {
        'id': 'wb_reserves_current_account', 'domain': 'economy',
        'title_en': 'FX Reserves & Current Account Balance', 'title_he': 'יתרות מט"ח והחשבון השוטף',
        'source_en': 'World Bank / IMF', 'source_he': 'הבנק העולמי / קרן המטבע',
        'indicators': [
            ('FI.RES.TOTL.CD',     1e9, 2, 'Total Reserves incl. Gold (USD B)',       'יתרות מט"ח כולל זהב (מיליארדי $)'),
            ('BN.CAB.XOKA.GD.ZS',  1.0, 2, 'Current Account Balance (% of GDP)',      'מאזן החשבון השוטף (% תמ"ג)'),
            ('GC.DOD.TOTL.GD.ZS',  1.0, 2, 'Central Gov. Debt (% of GDP)',            'חוב ממשלתי (% תמ"ג)'),
        ]
    },
    {
        'id': 'wb_labor_gender', 'domain': 'economy',
        'title_en': 'Unemployment & Labor Participation (ILO)', 'title_he': 'אבטלה והשתתפות בכוח העבודה (ILO)',
        'source_en': 'World Bank / ILO', 'source_he': 'הבנק העולמי / ILO',
        'indicators': [
            ('SL.UEM.TOTL.ZS',     1.0, 2, 'Total Unemployment Rate (%)',             'שיעור אבטלה כולל (%)'),
            ('SL.UEM.1524.ZS',     1.0, 2, 'Youth Unemployment (Ages 15–24, %)',      'אבטלת צעירים (גילאי 15–24, %)'),
            ('SL.TLF.CACT.FE.ZS',  1.0, 2, 'Female Labor Participation (%)',          'השתתפות נשים בכוח העבודה (%)'),
            ('SL.TLF.CACT.MA.ZS',  1.0, 2, 'Male Labor Participation (%)',            'השתתפות גברים בכוח העבודה (%)'),
        ]
    },
    {
        'id': 'wb_innovation_patents', 'domain': 'innovation',
        'title_en': 'R&D Intensity, High-Tech Exports & Patents', 'title_he': 'מו"פ, יצוא היי-טק, מאמרים ופטנטים',
        'source_en': 'World Bank / UNESCO / WIPO', 'source_he': 'הבנק העולמי / אונסק"ו / WIPO',
        'indicators': [
            ('GB.XPD.RSDV.GD.ZS',  1.0, 2, 'R&D Expenditure (% of GDP)',              'הוצאה למו"פ (% תמ"ג)'),
            ('TX.VAL.TECH.MF.ZS',  1.0, 2, 'High-Tech Share of Mfg. Exports (%)',     'חלק ההיי-טק ביצוא התעשייתי (%)'),
            ('IP.JRN.ARTC.SC',     1.0, 0, 'Scientific & Technical Articles',         'מאמרים מדעיים וטכנולוגיים'),
            ('IP.PAT.RESD',        1.0, 0, 'Resident Patent Applications',            'בקשות פטנט (תושבים)'),
        ]
    },
    {
        'id': 'wb_digital_connectivity', 'domain': 'innovation',
        'title_en': 'Internet, Broadband & Mobile Adoption', 'title_he': 'אינטרנט, פס רחב וסלולר',
        'source_en': 'World Bank / ITU', 'source_he': 'הבנק העולמי / ITU',
        'indicators': [
            ('IT.NET.USER.ZS',     1.0, 1, 'Internet Users (% of Population)',        'משתמשי אינטרנט (% מהאוכלוסייה)'),
            ('IT.NET.BBND.P2',     1.0, 1, 'Fixed Broadband (per 100 People)',        'פס רחב קווי (ל-100 תושבים)'),
            ('IT.CEL.SETS.P2',     1.0, 1, 'Mobile Subscriptions (per 100 People)',   'מנויי סלולר (ל-100 תושבים)'),
        ]
    },
    {
        'id': 'wb_education_human_capital', 'domain': 'society',
        'title_en': 'Education Spending & Tertiary Enrollment', 'title_he': 'הוצאה לחינוך והרשמה להשכלה גבוהה',
        'source_en': 'World Bank / UNESCO', 'source_he': 'הבנק העולמי / אונסק"ו',
        'indicators': [
            ('SE.XPD.TOTL.GD.ZS',  1.0, 2, 'Gov. Education Spending (% of GDP)',      'הוצאה ציבורית לחינוך (% תמ"ג)'),
            ('SE.TER.ENRR',        1.0, 1, 'Tertiary Enrollment (Gross %)',           'שיעור הרשמה להשכלה גבוהה (%)'),
            ('SP.POP.SCIE.RD.P6',  1.0, 0, 'R&D Researchers (per Million People)',    'חוקרים במו"פ (למיליון תושבים)'),
        ]
    },
    {
        'id': 'wb_health_capacity', 'domain': 'society',
        'title_en': 'Healthcare Spending, Physicians & Beds', 'title_he': 'הוצאה לבריאות, רופאים ומיטות אשפוז',
        'source_en': 'World Bank / WHO', 'source_he': 'הבנק העולמי / ארגון הבריאות העולמי',
        'indicators': [
            ('SH.XPD.CHEX.PC.CD',  1.0, 0, 'Health Expenditure Per Capita (USD)',     'הוצאה לבריאות לנפש (דולר)'),
            ('SH.MED.PHYS.ZS',     1.0, 2, 'Physicians (per 1,000 People)',           'רופאים (ל-1,000 תושבים)'),
            ('SH.MED.BEDS.ZS',     1.0, 2, 'Hospital Beds (per 1,000 People)',        'מיטות אשפוז (ל-1,000 תושבים)'),
            ('SH.DYN.MORT',        1.0, 1, 'Under-5 Mortality (per 1,000 Births)',    'תמותת ילדים מתחת לגיל 5 (ל-1,000)'),
        ]
    },
    {
        'id': 'wb_inequality_income', 'domain': 'society',
        'title_en': 'Income Inequality & Distribution (Gini)', 'title_he': 'אי-שוויון בהכנסות ומדד ג׳יני',
        'source_en': 'World Bank (PIP / LIS)', 'source_he': 'הבנק העולמי (PIP / LIS)',
        'indicators': [
            ('SI.POV.GINI',        1.0, 1, 'Gini Index (0–100)',                      'מדד ג׳יני (0–100)'),
            ('SI.DST.10TH.10',     1.0, 1, 'Income Share: Top 10% (%)',               'חלק העשירון העליון בהכנסה (%)'),
            ('SI.DST.FRST.10',     1.0, 1, 'Income Share: Bottom 10% (%)',            'חלק העשירון התחתון בהכנסה (%)'),
        ]
    },
    {
        'id': 'wb_energy_climate', 'domain': 'climate',
        'title_en': 'CO₂ Emissions, Electricity & Renewables', 'title_he': 'פליטות פחמן, חשמל ואנרגיה מתחדשת',
        'source_en': 'World Bank / IEA / EDGAR', 'source_he': 'הבנק העולמי / IEA / EDGAR',
        'indicators': [
            ('EN.GHG.CO2.PC.CE.AR5', 1.0, 2, 'CO₂ Emissions Per Capita (Metric Tons)', 'פליטות CO₂ לנפש (טון)'),
            ('EG.FEC.RNEW.ZS',       1.0, 2, 'Renewable Energy (% Total Consumption)', 'אנרגיה מתחדשת (% מהצריכה)'),
            ('EG.USE.ELEC.KH.PC',    1.0, 0, 'Electricity Consumption (kWh/Capita)',   'צריכת חשמל לנפש (קוט"ש)'),
            ('EG.USE.PCAP.KG.OE',    1.0, 0, 'Energy Use (kg Oil Equiv./Capita)',      'צריכת אנרגיה לנפש (ק"ג שווה-ערך נפט)'),
        ]
    },
    {
        'id': 'wb_demographics_structure', 'domain': 'demographics',
        'title_en': 'Urbanization & Age Structure (1960–2024)', 'title_he': 'עיור ומבנה גילאים (1960–2024)',
        'source_en': 'World Bank / UN Population Division', 'source_he': 'הבנק העולמי / האו"ם',
        'indicators': [
            ('SP.URB.TOTL.IN.ZS',  1.0, 2, 'Urban Population (% of Total)',           'אוכלוסייה עירונית (%)'),
            ('SP.POP.DPND',        1.0, 1, 'Age Dependency Ratio (%)',                'יחס תלות גילאית (%)'),
            ('SP.POP.65UP.TO.ZS',  1.0, 2, 'Population Ages 65+ (%)',                 'אוכלוסייה בגיל 65+ (%)'),
            ('SP.POP.0014.TO.ZS',  1.0, 2, 'Population Ages 0–14 (%)',                'אוכלוסייה בגיל 0–14 (%)'),
        ]
    },
    {
        'id': 'wb_aviation_tourism', 'domain': 'culture',
        'title_en': 'Air Transport & Tourism Receipts', 'title_he': 'תובלה אווירית והכנסות מתיירות',
        'source_en': 'World Bank / ICAO / UNWTO', 'source_he': 'הבנק העולמי / ICAO / UNWTO',
        'indicators': [
            ('IS.AIR.PSGR',        1e6, 2, 'Air Transport Passengers (Millions)',     'נוסעים בתובלה אווירית (מיליונים)'),
            ('IS.AIR.DPRT',        1e3, 1, 'Carrier Departures (Thousands)',          'המראות טיסות סדירות (אלפים)'),
            ('ST.INT.RCPT.CD',     1e9, 2, 'Tourism Receipts (USD Billions)',         'הכנסות מתיירות נכנסת (מיליארדי $)'),
        ]
    },
]

def to_float(s):
    s = str(s or '').strip().replace(',', '')
    if not s or s in ('..', '-', 'na', 'NA', 'null'):
        return None
    try:
        return float(s)
    except ValueError:
        return None

def fetch_wb_indicator(code, retries=3):
    url = f"https://api.worldbank.org/v2/country/ISR/indicator/{code}?format=json&per_page=100"
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as r:
                payload = json.loads(r.read().decode('utf-8'))
            if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
                return {}
            out = {}
            for row in payload[1]:
                yr = str(row.get('date', '')).strip()
                val = row.get('value')
                if re.fullmatch(r'(19|20)\d{2}', yr) and val is not None:
                    out[yr] = float(val)
            return out
        except Exception:
            if attempt == retries - 1:
                return {}
            time.sleep(1.0 * (attempt + 1))

new_entries = []

print("=== WAVE 1: Annual Rollups of Verified CBS / BOI / MoF Series ===", flush=True)
for src_stem, out_id, agg, min_obs, domain, title_en, title_he, src_en, src_he in WAVE1_SPECS:
    en_p, he_p = DATA / f"{src_stem}_en.csv", DATA / f"{src_stem}_he.csv"
    if not en_p.exists() or not he_p.exists():
        print(f"  SKIP missing {src_stem}")
        continue
    en_rows = [r for r in csv.reader(open(en_p, encoding='utf-8-sig')) if any(c.strip() for c in r)]
    he_rows = [r for r in csv.reader(open(he_p, encoding='utf-8-sig')) if any(c.strip() for c in r)]
    ncols = min(len(en_rows[0]), len(he_rows[0]))

    by_yr = defaultdict(list)
    for r in en_rows[1:]:
        m = re.match(r'^((?:19|20)\d{2})(?:[-/M]\d{1,2}|-Q[1-4])$', r[0].strip(), re.I)
        if not m:
            continue
        yr = m.group(1)
        if int(yr) >= date.today().year:
            continue  # an unfinished year is not an annual figure
        by_yr[yr].append([to_float(r[i]) if i < len(r) else None for i in range(1, ncols)])

    out_rows = []
    for yr in sorted(by_yr.keys()):
        obs = by_yr[yr]
        row = [yr]
        has_any = False
        for ci in range(ncols - 1):
            vals = [o[ci] for o in obs if o[ci] is not None]
            if len(vals) < min_obs:
                row.append('')
            else:
                val = sum(vals) if agg == 'sum' else (sum(vals) / len(vals))
                row.append(round(val, 2))
                has_any = True
        if has_any:
            out_rows.append(row)

    if len(out_rows) < 3:
        print(f"  SKIP too few years: {out_id} ({len(out_rows)})")
        continue

    hdr_en = ['Year'] + [h.strip() for h in en_rows[0][1:ncols]]
    hdr_he = ['שנה']  + [h.strip() for h in he_rows[0][1:ncols]]
    with open(LAB_DIR / f"{out_id}_en.csv", 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(hdr_en); w.writerows(out_rows)
    with open(LAB_DIR / f"{out_id}_he.csv", 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(hdr_he); w.writerows(out_rows)

    span = f"{out_rows[0][0]}–{out_rows[-1][0]}"
    series = [{'col': i, 'en': hdr_en[i], 'he': hdr_he[i]} for i in range(1, ncols)]
    new_entries.append({
        'id': out_id, 'axis': 'YEAR', 'domain': domain, 'span': span,
        'en_url': f"{RAW_BASE}/{out_id}_en.csv", 'he_url': f"{RAW_BASE}/{out_id}_he.csv",
        'title_en': title_en, 'title_he': title_he,
        'source_en': src_en, 'source_he': src_he,
        'series': series
    })
    print(f"  OK {out_id:32s} | {span} ({len(out_rows):2d} yrs, {len(series)} cols)", flush=True)

print("\n=== WAVE 2: World Bank Open API Bundles (ISR) ===", flush=True)
for b in WAVE2_BUNDLES:
    kept = []
    all_years = set()
    for code, div, dec, en_lbl, he_lbl in b['indicators']:
        series_map = fetch_wb_indicator(code)
        if len(series_map) >= 5:
            kept.append((code, div, dec, en_lbl, he_lbl, series_map))
            all_years.update(series_map.keys())
        else:
            print(f"  [Drop <5 obs] {b['id']} -> {code} ({len(series_map)} obs)", flush=True)
        time.sleep(0.12)

    if not kept:
        print(f"  SKIP empty bundle: {b['id']}")
        continue

    years = sorted(all_years)
    out_rows = []
    for yr in years:
        row = [yr]
        for code, div, dec, en_lbl, he_lbl, smap in kept:
            if yr in smap:
                val = smap[yr] / div
                row.append(int(round(val)) if dec == 0 else round(val, dec))
            else:
                row.append('')
        out_rows.append(row)

    hdr_en = ['Year'] + [x[3] for x in kept]
    hdr_he = ['שנה']  + [x[4] for x in kept]
    with open(LAB_DIR / f"{b['id']}_en.csv", 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(hdr_en); w.writerows(out_rows)
    with open(LAB_DIR / f"{b['id']}_he.csv", 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(hdr_he); w.writerows(out_rows)

    span = f"{years[0]}–{years[-1]}"
    series = [{'col': i + 1, 'en': kept[i][3], 'he': kept[i][4]} for i in range(len(kept))]
    new_entries.append({
        'id': b['id'], 'axis': 'YEAR', 'domain': b['domain'], 'span': span,
        'en_url': f"{RAW_BASE}/{b['id']}_en.csv", 'he_url': f"{RAW_BASE}/{b['id']}_he.csv",
        'title_en': b['title_en'], 'title_he': b['title_he'],
        'source_en': b['source_en'], 'source_he': b['source_he'],
        'series': series
    })
    print(f"  OK {b['id']:32s} | {span} ({len(years):2d} yrs, {len(kept)}/{len(b['indicators'])} indicators)", flush=True)

# Merge idempotently into data/catalog.json
cat_path = DATA / 'catalog.json'
catalog = json.loads(cat_path.read_text(encoding='utf-8'))
catalog['domains'].update(NEW_DOMAINS)

core_datasets = [d for d in catalog['datasets'] if not d['id'].startswith(('lab_', 'wb_'))]
catalog['datasets'] = core_datasets + new_entries
catalog['version'] = '1.2'

# Add 2 cross-domain Wave 2 presets if their datasets exist (keeping existing 5 presets)
new_ids = {d['id'] for d in catalog['datasets']}
extra_presets = [
    {
        'id': 'defense-gdp',
        'en': 'Defense Spending vs. GDP Growth',
        'he': 'הוצאות ביטחון מול צמיחת התמ"ג',
        'axis': 'YEAR',
        'dsA': 'wb_defense_security', 'colA': 1,
        'dsB': 'gdp_growth',          'colB': 1,
        'view': 'dual'
    },
    {
        'id': 'rd-hightech-exports',
        'en': 'R&D (% GDP) vs. High-Tech Exports',
        'he': 'מו"פ (% תמ"ג) מול יצוא היי-טק',
        'axis': 'YEAR',
        'dsA': 'wb_innovation_patents', 'colA': 1,
        'dsB': 'wb_innovation_patents', 'colB': 2,
        'view': 'dual'
    }
]
existing_pids = {p['id'] for p in catalog['presets']}
for ep in extra_presets:
    if ep['id'] not in existing_pids and ep['dsA'] in new_ids and ep['dsB'] in new_ids:
        catalog['presets'].append(ep)

cat_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding='utf-8')

by_ax = defaultdict(int)
for d in catalog['datasets']:
    by_ax[d['axis']] += 1
total_series = sum(len(d['series']) for d in catalog['datasets'])
print(f"\n=== EXPANSION COMPLETE ===")
print(f"Total datasets: {len(catalog['datasets'])} | Total selectable indicators: {total_series}")
print(f"By axis: {dict(by_ax)}")
print(f"Domains ({len(catalog['domains'])}): {list(catalog['domains'].keys())}")
