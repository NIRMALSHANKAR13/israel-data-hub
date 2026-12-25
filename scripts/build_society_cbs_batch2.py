from pathlib import Path
import csv
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cbs_series import fetch_series_map

OUT = Path('data')
OUT.mkdir(exist_ok=True)

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}", flush=True)

def build_from_ids(stem, id_list, en_cols, he_cols, start_year=None, as_int=False):
    m = fetch_series_map(id_list, stem, start_year=start_year)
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
    write_bilingual(stem, ['Year'] + en_cols, ['שנה'] + he_cols, rows)

# 6. Trust in Government by Religiosity.
# Trust in the judiciary and divorces by religion are built by patch_society_cbs.py.
print("=== 6. Trust in Government by Religiosity (CBS [45,2,6,2]) ===", flush=True)
build_from_ids(
    'trust_government_religiosity',
    [653184, 653187, 653188, 653192, 653193, 653194, 653195],
    ['Total (%)', 'Jews (%)', 'Arabs (%)', 'Secular Jews (%)', 'Traditional Jews (%)', 'Religious Jews (%)', 'Ultra-Orthodox (%)'],
    ['סה"כ (%)', 'יהודים (%)', 'ערבים (%)', 'יהודים חילונים (%)', 'יהודים מסורתיים (%)', 'יהודים דתיים (%)', 'חרדים (%)'],
)

# 9. Perceived Discrimination by Religiosity & Population Group (CBS [45,2,8,6])
print("=== 9. Perceived Discrimination by Religiosity & Group ===", flush=True)
build_from_ids(
    'perceived_discrimination',
    [653331, 653322, 653323, 653327, 653328, 653329, 653330],
    ['Total (%)', 'Jews (%)', 'Arabs (%)', 'Secular Jews (%)', 'Traditional Jews (%)', 'Religious Jews (%)', 'Ultra-Orthodox (%)'],
    ['סה"כ (%)', 'יהודים (%)', 'ערבים (%)', 'יהודים חילונים (%)', 'יהודים מסורתיים (%)', 'יהודים דתיים (%)', 'חרדים (%)'],
)

# 10. Higher Education Attainment (Age 30+) by Religiosity & Group (CBS [45,2,5,2])
print("=== 10. Post-Secondary & Higher Education (Age 30+) ===", flush=True)
build_from_ids(
    'education_higher_religiosity',
    [653088, 653091, 653094, 653097, 653098, 653099, 653101],
    ['Total (%)', 'Jews (%)', 'Arabs (%)', 'Secular Jews (%)', 'Traditional Jews (%)', 'Religious Jews (%)', 'Ultra-Orthodox (%)'],
    ['סה"כ (%)', 'יהודים (%)', 'ערבים (%)', 'יהודים חילונים (%)', 'יהודים מסורתיים (%)', 'יהודים דתיים (%)', 'חרדים (%)'],
)

# 11. Matriculation (Bagrut) & University Entrance Eligibility at Age 26 (CBS [45,2,5,4..5])
print("=== 11. Matriculation (Bagrut) & University Entrance (Age 26) ===", flush=True)
build_from_ids(
    'matriculation_bagrut',
    [653115, 653118, 653119, 653121, 653124, 653125],
    ['Bagrut Eligible: Total (%)', 'Bagrut Eligible: Jews (%)', 'Bagrut Eligible: Arabs (%)',
     'Univ. Entrance Met: Total (%)', 'Univ. Entrance Met: Jews (%)', 'Univ. Entrance Met: Arabs (%)'],
    ['זכאות לבגרות: סה"כ (%)', 'זכאות לבגרות: יהודים (%)', 'זכאות לבגרות: ערבים (%)',
     'עמידה בסף אוניברסיטה: סה"כ (%)', 'עמידה בסף אוניברסיטה: יהודים (%)', 'עמידה בסף אוניברסיטה: ערבים (%)'],
)

# 12. Personal Economic Satisfaction by Religiosity & Group (CBS [45,2,9,11])
print("=== 12. Personal Economic Satisfaction by Religiosity & Group ===", flush=True)
build_from_ids(
    'economic_satisfaction_religiosity',
    [653354, 653358, 653359, 653363, 653364, 653365, 653366],
    ['Total (%)', 'Jews (%)', 'Arabs (%)', 'Secular Jews (%)', 'Traditional Jews (%)', 'Religious Jews (%)', 'Ultra-Orthodox (%)'],
    ['סה"כ (%)', 'יהודים (%)', 'ערבים (%)', 'יהודים חילונים (%)', 'יהודים מסורתיים (%)', 'יהודים דתיים (%)', 'חרדים (%)'],
)

# 13. Personal Security & Healthcare System Trust (CBS [45,2,2,3] & [45,2,3,14])
print("=== 13. Personal Security & Healthcare System Trust ===", flush=True)
build_from_ids(
    'security_healthcare_trust',
    [652797, 652800, 652801, 652977, 652980, 652981],
    ['Feel Safe After Dark: Total (%)', 'Feel Safe After Dark: Jews (%)', 'Feel Safe After Dark: Arabs (%)',
     'Trust Healthcare: Total (%)', 'Trust Healthcare: Jews (%)', 'Trust Healthcare: Arabs (%)'],
    ['תחושת ביטחון בחשיכה: סה"כ (%)', 'תחושת ביטחון בחשיכה: יהודים (%)', 'תחושת ביטחון בחשיכה: ערבים (%)',
     'אמון במערכת הבריאות: סה"כ (%)', 'אמון במערכת הבריאות: יהודים (%)', 'אמון במערכת הבריאות: ערבים (%)'],
)
