from pathlib import Path
import csv, json, re

DATA = Path('data')

MONTH_PATTERNS = [
    r'^(19|20)\d{2}[-/](0?[1-9]|1[0-2])$',
    r'^(0?[1-9]|1[0-2])[-/](19|20)\d{2}$',
    r'^(19|20)\d{2}M(0?[1-9]|1[0-2])$',
]

KNESSET_STEMS = {
    'knesset_fragmentation', 'knesset_legislation', 'knesset_longevity',
    'knesset_women', 'voter_turnout', 'wasted_votes_threshold'
}

DOMAINS = {
    'demographics': ('Demographics & Migration', 'דמוגרפיה והגירה'),
    'economy':      ('Economy & Labor', 'כלכלה ותעסוקה'),
    'polity':       ('Polity & Elections', 'פוליטיקה ובחירות'),
    'society':      ('Society & Institutions', 'חברה ומוסדות'),
    'culture':      ('Culture, Housing & Localities', 'תרבות, דיור ויישובים'),
}

CBS_EN, CBS_HE = 'Israel Central Bureau of Statistics (CBS)', 'הלשכה המרכזית לסטטיסטיקה (למ"ס)'
MOAI_EN, MOAI_HE = 'Ministry of Aliyah and Integration (data.gov.il)', 'משרד העלייה והקליטה (data.gov.il)'
CBS_SS_EN, CBS_SS_HE = 'CBS Social Survey', 'הסקר החברתי (למ"ס)'

# stem: (domain, title_en, title_he, source_en, source_he)
META = {
    # YEAR (31)
    'aliyah_annual': ('demographics', 'Annual Immigration (Aliyah)', 'עלייה לישראל (שנתי)', MOAI_EN, MOAI_HE),
    'aliyah_by_origin': ('demographics', 'Aliyah by Country of Origin', 'עלייה לפי ארץ מוצא', MOAI_EN, MOAI_HE),
    'emigration': ('demographics', 'Israeli Emigration & Return Balance', 'הגירה של ישראלים (יוצאים וחוזרים)', CBS_EN, CBS_HE),
    'emigration_cities': ('demographics', 'Emigration Share by Major City', 'שיעור יוצאים לפי עיר מגורים', CBS_EN, CBS_HE),
    'emigration_education': ('demographics', 'Emigration by Academic Degree', 'הגירה לפי השכלה אקדמית', CBS_EN, CBS_HE),
    'emigration_origin': ('demographics', 'Emigration by Country of Origin: Jews and Others', 'הגירה לפי ארץ לידה ומוצא: יהודים ואחרים', CBS_EN, CBS_HE),
    'emigration_retention': ('demographics', 'Emigration by Tenure in Israel: Jews and Others', 'הגירה לפי ותק בישראל: יהודים ואחרים', CBS_EN, CBS_HE),
    'fertility_rates': ('demographics', 'Total Fertility Rates by Group', 'שיעור פריון כולל לפי קבוצת אוכלוסייה', CBS_EN, CBS_HE),
    'population_by_group': ('demographics', 'Population by Group (1949–2025)', 'אוכלוסייה לפי קבוצה (1949–2025)', CBS_EN, CBS_HE),
    'vital_statistics': ('demographics', 'Vital Statistics (Births & Deaths)', 'תנועה טבעית (לידות ופטירות)', CBS_EN, CBS_HE),
    'fiscal_balance': ('economy', 'Fiscal Balance, Spending & Revenue (% GDP)', 'מאזן פיסקאלי, הוצאה והכנסות (% תמ"ג)', 'CBS & Ministry of Finance', 'למ"ס ומשרד האוצר'),
    'gdp_growth': ('economy', 'Real GDP & Per Capita Growth', 'צמיחת התמ"ג הריאלי ותמ"ג לנפש', CBS_EN, CBS_HE),
    'rd_spending': ('economy', 'Civilian R&D Expenditure', 'הוצאה לאומית למו"פ אזרחי', CBS_EN, CBS_HE),
    'divorces_by_religion': ('society', 'Divorces by Religious Court', 'גירושין לפי דת ובית דין', CBS_EN, CBS_HE),
    'economic_satisfaction_religiosity': ('society', 'Economic Satisfaction by Religiosity', 'שביעות רצון כלכלית לפי דתיות', CBS_SS_EN, CBS_SS_HE),
    'education_higher_religiosity': ('society', 'Higher Education Attainment by Religiosity', 'השכלה גבוהה לפי דתיות', CBS_SS_EN, CBS_SS_HE),
    'health_expenditure': ('society', 'National Health Expenditure (% GDP)', 'הוצאה לאומית לבריאות (% תמ"ג)', CBS_EN, CBS_HE),
    'life_expectancy': ('society', 'Life Expectancy by Sex & Group', 'תוחלת חיים לפי מין וקבוצת אוכלוסייה', CBS_EN, CBS_HE),
    'life_satisfaction_religiosity': ('society', 'Life Satisfaction by Religiosity', 'שביעות רצון מהחיים לפי דתיות', CBS_SS_EN, CBS_SS_HE),
    'marriages_by_religion': ('society', 'Marriages by Religious Authority', 'נישואין לפי דת', CBS_EN, CBS_HE),
    'matriculation_bagrut': ('society', 'Bagrut Matriculation Eligibility', 'זכאות לבגרות', 'CBS & Ministry of Education', 'למ"ס ומשרד החינוך'),
    'perceived_discrimination': ('society', 'Perceived Discrimination', 'תחושת אפליה', CBS_SS_EN, CBS_SS_HE),
    'public_transit_satisfaction': ('society', 'Public Transit Satisfaction', 'שביעות רצון מתחבורה ציבורית', CBS_SS_EN, CBS_SS_HE),
    'security_healthcare_trust': ('society', 'Personal Safety & Healthcare Trust', 'תחושת ביטחון אישי ואמון במערכת הבריאות', CBS_SS_EN, CBS_SS_HE),
    'social_trust': ('society', 'Interpersonal Social Trust', 'אמון חברתי בין-אישי', CBS_SS_EN, CBS_SS_HE),
    'trust_government_religiosity': ('society', 'Trust in Government by Religiosity', 'אמון בממשלה לפי דתיות', CBS_SS_EN, CBS_SS_HE),
    'trust_judiciary_religiosity': ('society', 'Trust in Judiciary by Religiosity', 'אמון במערכת המשפט לפי דתיות', CBS_SS_EN, CBS_SS_HE),
    'cinema_tickets_by_district': ('culture', 'Cinema Tickets Sold by District', 'מכירת כרטיסי קולנוע לפי מחוז', CBS_EN, CBS_HE),
    'construction_area_annual': ('culture', 'Construction Area Begun & Completed', 'שטחי בנייה (התחלות וגמר)', CBS_EN, CBS_HE),
    'culture_expenditure_financing': ('culture', 'National Culture Expenditure', 'הוצאה לאומית לתרבות, בידור וספורט', CBS_EN, CBS_HE),
    'housing_cost_burden': ('culture', 'Housing Cost Burden by Income Decile', 'נטל הוצאות דיור לפי עשירון הכנסה', CBS_EN, CBS_HE),

    # MONTH (14)
    'aliyah_monthly': ('demographics', 'Monthly Immigration (Aliyah)', 'עלייה לישראל (חודשי)', MOAI_EN, MOAI_HE),
    'emigration_monthly': ('demographics', 'Monthly Emigration & Returns', 'הגירה חודשית (יוצאים וחוזרים)', CBS_EN, CBS_HE),
    'boi_rate_fx': ('economy', 'BOI Policy Rate & USD/ILS Exchange Rate', 'ריבית בנק ישראל ושער הדולר', 'Bank of Israel (BOI)', 'בנק ישראל'),
    'budget_execution_monthly': ('economy', 'Monthly State Budget Execution', 'ביצוע תקציב המדינה (חודשי)', 'Ministry of Finance', 'משרד האוצר'),
    'cpi_inflation': ('economy', 'CPI Inflation (YoY %)', 'מדד המחירים לצרכן ואינפלציה (שנתי %)', CBS_EN, CBS_HE),
    'hightech_jobs': ('economy', 'High-Tech Employee Jobs', 'משרות שכיר בהיי-טק', CBS_EN, CBS_HE),
    'job_vacancies': ('economy', 'Job Vacancies & Unemployment Rate', 'משרות פנויות ושיעור אבטלה', CBS_EN, CBS_HE),
    'labor_force': ('economy', 'Labor Force Participation & Employment', 'השתתפות בכוח העבודה ותעסוקה', CBS_EN, CBS_HE),
    'trade_balance': ('economy', 'Foreign Trade Balance (Goods)', 'מאזן סחר החוץ (סחורות)', CBS_EN, CBS_HE),
    'wages_hightech': ('economy', 'Average Wages: High-Tech vs. Economy', 'שכר ממוצע: היי-טק מול כלל המשק', CBS_EN, CBS_HE),
    'dwellings_stage_index': ('culture', 'Dwellings Pipeline Index (Permits/Starts/Completions)', 'מדד שלבי בנייה (היתרים, התחלות וגמר)', CBS_EN, CBS_HE),
    'housing_prices': ('culture', 'Housing Prices, Rent & CPI (YoY %)', 'מחירי דירות, שכירות ומדד המחירים', CBS_EN, CBS_HE),
    'inbound_tourism_monthly': ('culture', 'Inbound Tourism (Monthly Visitors)', 'תיירות נכנסת (חודשי)', CBS_EN, CBS_HE),
    'israeli_departures_monthly': ('culture', 'Israeli Departures Abroad (Monthly)', 'יציאות ישראלים לחו"ל (חודשי)', CBS_EN, CBS_HE),

    # KNESSET (6)
    'voter_turnout': ('polity', 'Knesset Voter Turnout (K1–K26)', 'שיעור ההצבעה לכנסת (כ-1–כ-26)', 'Central Elections Committee (CEC)', 'ועדת הבחירות המרכזית'),
    'knesset_fragmentation': ('polity', 'Parliamentary Fragmentation (ENPP)', 'פיצול פרלמנטרי ומספר מפלגות אפקטיבי', 'The Knesset (open data)', 'הכנסת (נתונים פתוחים)'),
    'wasted_votes_threshold': ('polity', 'Wasted Votes & Electoral Threshold', 'קולות אבודים ואחוז החסימה', 'Central Elections Committee (CEC)', 'ועדת הבחירות המרכזית'),
    'knesset_women': ('polity', 'Women Representation in the Knesset', 'ייצוג נשים בכנסת', 'The Knesset', 'הכנסת'),
    'knesset_longevity': ('polity', 'Knesset Term Longevity', 'אורך כהונת הכנסת', 'The Knesset', 'הכנסת'),
    'knesset_legislation': ('polity', 'Knesset Legislative Output (Bills)', 'תפוקת חקיקה בכנסת (הצעות חוק)', 'The Knesset', 'הכנסת'),

    # CITY (2)
    'major_cities_socioeconomic': ('culture', 'Top 20 Cities Socio-Economic Index', 'מדד חברתי-כלכלי – 20 הערים הגדולות', CBS_EN, CBS_HE),
    'large_cities_wellbeing': ('culture', '19 Major Cities Quality of Life & Housing', 'איכות חיים ודיור – 19 ערים גדולות', CBS_EN, CBS_HE),
}

PRESETS = [
    {
        'id': 'inflation-boi',
        'en': 'Inflation vs. BOI Rate',
        'he': 'אינפלציה מול ריבית בנק ישראל',
        'axis': 'MONTH',
        'dsA': 'cpi_inflation', 'colA': 1,
        'dsB': 'boi_rate_fx',   'colB': 1,
        'view': 'dual'
    },
    {
        'id': 'aliyah-emigration',
        'en': 'Aliyah vs. Emigration',
        'he': 'עלייה מול ירידה (הגירה)',
        'axis': 'YEAR',
        'dsA': 'aliyah_annual', 'colA': 1,
        'dsB': 'emigration',    'colB': 1,
        'view': 'dual'
    },
    {
        'id': 'hightech-housing',
        'en': 'High-Tech Jobs vs. Housing Prices',
        'he': 'משרות היי-טק מול מחירי דירות',
        'axis': 'MONTH',
        'dsA': 'hightech_jobs',  'colA': 1,
        'dsB': 'housing_prices', 'colB': 1,
        'view': 'dual'
    },
    {
        'id': 'turnout-enpp',
        'en': 'Turnout vs. Fragmentation',
        'he': 'שיעור הצבעה מול פיצול (ENPP)',
        'axis': 'KNESSET',
        'dsA': 'voter_turnout',         'colA': 1,
        'dsB': 'knesset_fragmentation', 'colB': 2,
        'view': 'scatter'
    },
    {
        'id': 'city-wealth-housing',
        'en': 'City Wealth vs. Housing Burden',
        'he': 'מדד חברתי-כלכלי מול נטל דיור',
        'axis': 'CITY',
        'dsA': 'major_cities_socioeconomic', 'colA': 3,
        'dsB': 'large_cities_wellbeing',     'colB': 2,
        'view': 'scatter'
    }
]

def is_num(s):
    s = str(s or '').strip().replace(',', '')
    if not s or s in ('..', '-', 'na', 'NA', 'null'):
        return False
    try:
        float(s)
        return True
    except ValueError:
        return False

def classify_axis(keys, col0_en, stem):
    if stem in KNESSET_STEMS:
        return 'KNESSET', f"K1–K26 ({len(keys)} terms)"
    vals = [str(v).strip() for v in keys if str(v).strip()]
    if not vals:
        return 'OTHER', ''
    yr_hits = [int(v) for v in vals if re.fullmatch(r'(19|20)\d{2}', v)]
    if len(yr_hits) / len(vals) >= 0.85:
        return 'YEAR', f"{min(yr_hits)}–{max(yr_hits)}"
    mo_hits = [v for v in vals if any(re.match(p, v, re.I) for p in MONTH_PATTERNS)]
    if len(mo_hits) / len(vals) >= 0.85:
        return 'MONTH', f"{mo_hits[0]}–{mo_hits[-1]}"
    if 'cities' in stem or any(k in col0_en.lower() for k in ('city', 'locality')):
        if len(vals) >= 10:
            return 'CITY', f"{len(vals)} cities"
    return 'OTHER', f"{len(vals)} rows"

def norm_city(s):
    s = re.sub(r'[\'\"״׳\-–—]', ' ', str(s or '').lower())
    s = re.sub(r'\s+', ' ', s).strip()
    aliases = {
        'tel aviv': 'tel aviv yafo',
        'kefar sava': 'kfar saba',
        'תל אביב': 'תל אביב יפו',
    }
    return aliases.get(s, s)

datasets = []
by_id = {}
city_norm_check = {}

for en_file in sorted(DATA.glob('*_en.csv')):
    stem = en_file.name[:-7]
    he_file = DATA / f"{stem}_he.csv"
    if not he_file.exists():
        continue
    with open(en_file, encoding='utf-8-sig') as f:
        en_rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    with open(he_file, encoding='utf-8-sig') as f:
        he_rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]

    en_h, en_body = en_rows[0], en_rows[1:]
    he_h, he_body = he_rows[0], he_rows[1:]
    keys_en = [r[0].strip() for r in en_body if r]
    keys_he = [r[0].strip() for r in he_body if r]

    axis, span = classify_axis(keys_en, en_h[0] if en_h else '', stem)
    if axis == 'OTHER':
        continue

    series = []
    for i in range(1, min(len(en_h), len(he_h))):
        if sum(1 for r in en_body if i < len(r) and is_num(r[i])) >= 2:
            series.append({'col': i, 'en': en_h[i].strip(), 'he': he_h[i].strip()})

    domain, title_en, title_he, src_en, src_he = META[stem]
    entry = {
        'id': stem,
        'axis': axis,
        'domain': domain,
        'span': span,
        'en_url': f"https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/{stem}_en.csv",
        'he_url': f"https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/{stem}_he.csv",
        'title_en': title_en,
        'title_he': title_he,
        'source_en': src_en,
        'source_he': src_he,
        'series': series
    }
    datasets.append(entry)
    by_id[stem] = entry

    if axis == 'CITY':
        city_norm_check[stem] = ({norm_city(k) for k in keys_en}, {norm_city(k) for k in keys_he})

# Validate every preset against actual dataset columns
print("=== PRESET VALIDATION ===")
for p in PRESETS:
    da, db = by_id[p['dsA']], by_id[p['dsB']]
    sa = next(s for s in da['series'] if s['col'] == p['colA'])
    sb = next(s for s in db['series'] if s['col'] == p['colB'])
    print(f"  OK [{p['axis']:7s}] {p['en']}: {da['title_en']} ({sa['en']}) vs. {db['title_en']} ({sb['en']})")

if len(city_norm_check) == 2:
    s1, s2 = list(city_norm_check.keys())
    en1, he1 = city_norm_check[s1]
    en2, he2 = city_norm_check[s2]
    print(f"\n=== NORMALIZED CITY OVERLAP ===")
    print(f"  EN shared: {len(en1 & en2)} | HE shared: {len(he1 & he2)}")
    print(f"  HE only A: {sorted(he1 - he2)}")
    print(f"  HE only B: {sorted(he2 - he1)}")

catalog = {
    'version': '1.0',
    'domains': {k: {'en': v[0], 'he': v[1]} for k, v in DOMAINS.items()},
    'presets': PRESETS,
    'datasets': datasets
}

with open(DATA / 'catalog.json', 'w', encoding='utf-8') as f:
    json.dump(catalog, f, ensure_ascii=False, indent=2)

counts = {}
for d in datasets:
    counts[d['axis']] = counts.get(d['axis'], 0) + 1
print(f"\nWrote data/catalog.json: {len(datasets)} datasets -> {counts}")
