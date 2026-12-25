from pathlib import Path
import csv
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cbs_series import fetch_series_map
from official_overrides import MARRIAGES, apply_triplet

OUT = Path('data')
OUT.mkdir(exist_ok=True)

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}", flush=True)

def build_from_ids(stem, id_list, en_cols, he_cols, start_year=None, as_int=False, overrides=None):
    m = fetch_series_map(id_list, stem, start_year=start_year, replaced=overrides or ())
    years = sorted(set().union(*(m[i].keys() for i in id_list)))
    rows = []
    for y in years:
        vals = []
        for i in id_list:
            v = m[i].get(y, '')
            if v != '' and as_int:
                v = int(round(v))
            vals.append(v)
        if any(v != '' for v in vals):
            rows.append([y] + vals)
    if overrides:
        apply_triplet(rows, overrides)
    write_bilingual(stem, ['Year'] + en_cols, ['שנה'] + he_cols, rows)

# 1. Life Satisfaction by Religiosity & Population Group (CBS [45,2,8,1])
print("=== 1. Life Satisfaction by Religiosity & Group ===", flush=True)
build_from_ids(
    'life_satisfaction_religiosity',
    [653275, 653266, 653267, 653271, 653272, 653273, 653274],
    ['Total (%)', 'Jews (%)', 'Arabs (%)', 'Secular Jews (%)', 'Traditional Jews (%)', 'Religious Jews (%)', 'Ultra-Orthodox (%)'],
    ['סה"כ (%)', 'יהודים (%)', 'ערבים (%)', 'יהודים חילונים (%)', 'יהודים מסורתיים (%)', 'יהודים דתיים (%)', 'חרדים (%)'],
)

# 2. General Interpersonal Trust / Social Cohesion (CBS [45,2,8,7])
print("=== 2. Social Cohesion: General Interpersonal Trust ===", flush=True)
build_from_ids(
    'social_trust',
    [656656, 653334, 653335, 653332, 653333],
    ['Total (%)', 'Jews (%)', 'Arabs (%)', 'Men (%)', 'Women (%)'],
    ['סה"כ (%)', 'יהודים (%)', 'ערבים (%)', 'גברים (%)', 'נשים (%)'],
)

# 3. Life Expectancy by Sex & Population Group (CBS [4,3])
print("=== 3. Life Expectancy by Sex & Population Group ===", flush=True)
build_from_ids(
    'life_expectancy',
    [70059, 70060, 70061, 70062, 70031, 70032],
    ['All Men (Years)', 'All Women (Years)', 'Jewish Men (Years)', 'Jewish Women (Years)', 'Arab Men (Years)', 'Arab Women (Years)'],
    ['כלל הגברים (שנים)', 'כלל הנשים (שנים)', 'גברים יהודים (שנים)', 'נשים יהודיות (שנים)', 'גברים ערבים (שנים)', 'נשים ערביות (שנים)'],
    start_year=1996,
)

# 4. National Expenditure on Health (CBS [4,5,2])
print("=== 4. National Expenditure on Health (% GDP & Consumption) ===", flush=True)
build_from_ids(
    'health_expenditure',
    [621462, 621463, 621464],
    ['Health Expenditure (% of GDP)', 'Current Health Exp. (% of Consumption)', 'Health Capital Formation (% of Fixed Investment)'],
    ['הוצאה לאומית לבריאות (% מהתמ"ג)', 'הוצאה שוטפת (% מהצריכה האזרחית)', 'השקעה בנכסים קבועים בבריאות (%)'],
    start_year=1995,
)

# 5. Registered Domestic Marriages by Religion (CBS [2,2,1])
print("=== 5. Domestic Religious Marriages by Community ===", flush=True)
build_from_ids(
    'marriages_by_religion',
    [3739, 3740, 3742, 3743, 3744],
    ['Total Marriages', 'Jewish (Rabbinate)', 'Muslim (Sharia)', 'Christian (Church)', 'Druze'],
    ['סה"כ נישואין', 'יהודים (רבנות)', 'מוסלמים (שרעי)', 'נוצרים (כנסייה)', 'דרוזים'],
    start_year=1995,
    as_int=True,
    overrides=MARRIAGES,
)
