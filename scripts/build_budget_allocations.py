from pathlib import Path
import csv

OUT = Path('data')
OUT.mkdir(exist_ok=True)

# Official Knesset / Knesset Finance Committee figures (NIS Billions)
# 2022 & 2024: Knesset "The State Budget in Numbers" (original budget)
# 2026: Knesset Finance Committee approved 2026 State Budget (March 2026)
ROWS_EN = [
    ['Ministry of Defense',        59.7, 64.4, 144.0],
    ['Ministry of Education',      67.8, 82.9,  97.0],
    ['Interest & Debt Service',    42.5, 44.6,  64.5],
    ['National Insurance (NII)',   50.0, 61.4,  64.0],
    ['Ministry of Health',         44.0, 50.5,  63.0],
]

ROWS_HE = [
    ['משרד הביטחון',              59.7, 64.4, 144.0],
    ['משרד החינוך',               67.8, 82.9,  97.0],
    ['תשלומי ריבית ועמלות',       42.5, 44.6,  64.5],
    ['הקצבות לביטוח הלאומי',      50.0, 61.4,  64.0],
    ['משרד הבריאות',              44.0, 50.5,  63.0],
]

for suffix, header, rows in [
    ('en', ['Budget Pillar', '2022 Budget (NIS B)', '2024 Original (NIS B)', '2026 Approved (NIS B)'], ROWS_EN),
    ('he', ['סעיף תקציבי', 'תקציב 2022 (מיליארדי ש"ח)', 'מקורי 2024 (מיליארדי ש"ח)', 'מאושר 2026 (מיליארדי ש"ח)'], ROWS_HE),
]:
    with open(OUT / f'state_budget_allocations_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

print(f"OK state_budget_allocations: {len(ROWS_EN)} pillars (2022 vs 2024 vs 2026)")
