from pathlib import Path
from collections import defaultdict
import csv, json, re

DATA = Path('data')
LAB_DIR = DATA / 'lab'
LAB_DIR.mkdir(exist_ok=True)
RAW_LAB = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'

SRC_EN = DATA / 'knesset_all_elections_en.csv'
SRC_HE = DATA / 'knesset_all_elections_he.csv'

BLOCS = [
    ('right',  'Right & National-Religious', 'ימין וציונות דתית'),
    ('center', 'Center',                     'מרכז'),
    ('left',   'Left & Labor',               'שמאל ועבודה'),
    ('haredi', 'Haredi (Ultra-Orthodox)',    'חרדים'),
    ('arab',   'Arab & Non-Zionist Lists',   'רשימות ערביות ולא-ציוניות'),
]
BLOC_EN = {k: en for k, en, _ in BLOCS}
BLOC_HE = {k: he for k, _, he in BLOCS}

def norm_party(name):
    s = str(name or '').strip().lower()
    s = s.replace('–', '-').replace('—', '-').replace('’', "'").replace('`', "'")
    s = re.sub(r'\s+', ' ', s)
    return s

# Every list that won seats, 2015-2026
PARTY_TO_BLOC = {
    # Right & National-Religious
    'likud': 'right',
    'the jewish home': 'right',
    'union of right-wing parties': 'right',
    'yamina': 'right',
    'religious zionism': 'right',
    'religious zionism & otzma yehudit': 'right',
    'religious zionism & zehut': 'right',
    'otzma yehudit': 'right',
    'new hope': 'right',
    'yisrael beiteinu': 'right',
    # Center
    'yesh atid': 'center',
    'kulanu': 'center',
    'blue and white': 'center',
    'national unity': 'center',
    'yashar!': 'center',
    "be'yahad (together)": 'center',
    # Left & Labor
    'zionist union': 'left',
    'labor': 'left',
    'labor - gesher': 'left',
    'labor - gesher - meretz': 'left',
    'meretz': 'left',
    'democratic union': 'left',
    'the democrats': 'left',
    # Haredi (Ultra-Orthodox)
    'united torah judaism': 'haredi',
    'shas': 'haredi',
    # Arab & Non-Zionist Lists
    'joint list': 'arab',
    "hadash - ta'al": 'arab',
    "ra'am - balad": 'arab',
    "united arab list (ra'am)": 'arab',
}

# Inaugural government coalition seat counts at swearing-in (None if no govt formed)
INAUGURAL_COALITION = {
    20: 61, 21: None, 22: None, 23: 73, 24: 61, 25: 64,
    # K26: Yashar 27 (21 + 6 who left Bennett's faction), Yesh Atid 5, Democrats 8, Yisrael Beiteinu 7, UTJ 7.
    # The confidence vote was 58-50; votes in favour are not coalition seats.
    26: 54
}

rows_en = list(csv.reader(open(SRC_EN, encoding='utf-8-sig')))
rows_he = list(csv.reader(open(SRC_HE, encoding='utf-8-sig')))

# Preserve election order (newest -> oldest) and map EN election label -> HE election label
elec_order = []
elec_he_map = {}
unmapped = set()

# (elec_en, bloc_key) -> [seats, vote_share]
agg = defaultdict(lambda: [0, 0.0])

for re_row, rh_row in zip(rows_en[1:], rows_he[1:]):
    if len(re_row) < 4:
        continue
    elec_en = re_row[0].strip()
    elec_he = rh_row[0].strip() if rh_row else elec_en
    party = re_row[1].strip()
    seats = int(round(float(re_row[2].strip())))
    vote_pct = float(re_row[3].strip()) if re_row[3].strip() else 0.0

    if elec_en not in elec_he_map:
        elec_order.append(elec_en)
        elec_he_map[elec_en] = elec_he

    bk = PARTY_TO_BLOC.get(norm_party(party))
    if not bk:
        unmapped.add(party)
        continue
    agg[(elec_en, bk)][0] += seats
    agg[(elec_en, bk)][1] += vote_pct

if unmapped:
    raise SystemExit(f"ERROR: Unmapped parties found ({len(unmapped)}): {sorted(unmapped)}")

# Verify every Knesset sums to 120 seats
for elec_en in elec_order:
    tot = sum(agg[(elec_en, k)][0] for k, _, _ in BLOCS)
    if tot != 120:
        print(f"  WARN: {elec_en} sums to {tot} seats (expected 120)")

# 1. Write Explore & Slice CSVs (explore_knesset_blocs_en/he.csv)
exp_en_rows, exp_he_rows = [], []
for elec_en in elec_order:
    elec_he = elec_he_map[elec_en]
    for bk, en_lbl, he_lbl in BLOCS:
        seats, vpct = agg[(elec_en, bk)]
        exp_en_rows.append([elec_en, en_lbl, seats, round(vpct, 1)])
        exp_he_rows.append([elec_he, he_lbl, seats, round(vpct, 1)])

with open(LAB_DIR / 'explore_knesset_blocs_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['Election', 'Ideological Bloc', 'Seats (of 120)', 'Vote Share (%)'])
    w.writerows(exp_en_rows)

with open(LAB_DIR / 'explore_knesset_blocs_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['בחירות', 'גוש אידיאולוגי', 'מנדטים (מתוך 120)', 'אחוז קולות (%)'])
    w.writerows(exp_he_rows)

# 2. Write Compare Indicators CSVs (lab_knesset_blocs_coalition_en/he.csv, chronological)
cmp_en_rows, cmp_he_rows = [], []
for elec_en in reversed(elec_order):
    m = re.search(r'(\d+)', elec_en)
    knum = int(m.group(1)) if m else 0
    coal = INAUGURAL_COALITION.get(knum)
    margin = (coal - 61) if coal is not None else ''
    coal_val = coal if coal is not None else ''
    bloc_seats = [agg[(elec_en, bk)][0] for bk, _, _ in BLOCS]
    cmp_en_rows.append([f'K{knum}', *bloc_seats, coal_val, margin])
    cmp_he_rows.append([f'כנסת {knum}', *bloc_seats, coal_val, margin])

hdr_cmp_en = [
    'Knesset Term',
    'Right & National-Religious Seats',
    'Center Seats',
    'Left & Labor Seats',
    'Haredi Seats',
    'Arab & Non-Zionist Seats',
    'Inaugural Coalition Seats',
    'Coalition Margin (vs. 61)'
]
hdr_cmp_he = [
    'כנסת',
    'מנדטים: ימין וציונות דתית',
    'מנדטים: מרכז',
    'מנדטים: שמאל ועבודה',
    'מנדטים: חרדים',
    'מנדטים: רשימות ערביות ולא-ציוניות',
    'מנדטי קואליציה בהשבעה',
    'מרווח רוב קואליציוני (מול 61)'
]

with open(LAB_DIR / 'lab_knesset_blocs_coalition_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(hdr_cmp_en); w.writerows(cmp_en_rows)
with open(LAB_DIR / 'lab_knesset_blocs_coalition_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(hdr_cmp_he); w.writerows(cmp_he_rows)

# 3. Register in data/explore_catalog.json
ecat_p = DATA / 'explore_catalog.json'
ecat = json.loads(ecat_p.read_text(encoding='utf-8'))
ecat['datasets'] = [d for d in ecat['datasets'] if d['id'] != 'explore_knesset_blocs']
ecat['datasets'].append({
    'id': 'explore_knesset_blocs',
    'title_en': 'Knesset Ideological Blocs (2015–2026)',
    'title_he': 'גושים אידיאולוגיים בכנסת (2015–2026)',
    'subtitle_en': 'Seats and vote shares grouped into 5 ideological blocs across the seven elections since 2015.',
    'subtitle_he': 'מנדטים ואחוזי קולות מקובצים ל-5 גושים אידיאולוגיים בשבע מערכות הבחירות מאז 2015.',
    'span': '2015–2026',
    'source_en': 'Central Elections Committee (CEC) & data.gov.il',
    'source_he': 'ועדת הבחירות המרכזית ו-data.gov.il',
    'en_url': f'{RAW_LAB}/explore_knesset_blocs_en.csv',
    'he_url': f'{RAW_LAB}/explore_knesset_blocs_he.csv',
    'time_col': 0,
    'filter_col': None,
    'category_col': 1,
    'value_cols': [2, 3],
    'unit_prefix_en': '',
    'unit_en': '',
    'unit_prefix_he': '',
    'unit_he': '',
    'default_top_n': 5,
    'chronological_asc': False
})
ecat_p.write_text(json.dumps(ecat, ensure_ascii=False, indent=2), encoding='utf-8')

# 4. Register in data/catalog.json (KNESSET axis)
cat_p = DATA / 'catalog.json'
cat = json.loads(cat_p.read_text(encoding='utf-8'))
cat['datasets'] = [d for d in cat['datasets'] if d['id'] != 'lab_knesset_blocs_coalition']
cat['datasets'].append({
    'id': 'lab_knesset_blocs_coalition',
    'axis': 'KNESSET',
    'domain': 'polity',
    'span': f'{cmp_en_rows[0][0]}–{cmp_en_rows[-1][0]} ({len(cmp_en_rows)} terms)',
    'en_url': f'{RAW_LAB}/lab_knesset_blocs_coalition_en.csv',
    'he_url': f'{RAW_LAB}/lab_knesset_blocs_coalition_he.csv',
    'title_en': 'Ideological Blocs & Inaugural Coalition Margins',
    'title_he': 'גושים אידיאולוגיים ומרווח קואליציוני בהשבעה',
    'source_en': 'Knesset & CEC',
    'source_he': 'הכנסת וועדת הבחירות המרכזית',
    'series': [{'col': i, 'en': hdr_cmp_en[i], 'he': hdr_cmp_he[i]} for i in range(1, len(hdr_cmp_en))]
})
cat_p.write_text(json.dumps(cat, ensure_ascii=False, indent=2), encoding='utf-8')

print(f"OK Item 3: {len(elec_order)} Knessets mapped (0 unmapped parties)")
print(f"  Explore modules: {len(ecat['datasets'])} | Compare datasets: {len(cat['datasets'])}")
