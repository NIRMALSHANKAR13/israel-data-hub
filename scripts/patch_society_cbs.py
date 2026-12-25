"""Trust in the judiciary by religiosity, and divorces by religion."""
from pathlib import Path
import csv
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cbs_series import fetch_series_map
from official_overrides import DIVORCES, apply_triplet

OUT = Path('data')

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}", flush=True)

# 1. Trust_judiciary_religiosity
jud_ids = [653204, 653207, 653208, 653212, 653213, 653215, 653216]
m_jud = fetch_series_map(jud_ids, 'trust_judiciary_religiosity')
years = sorted(set().union(*(m_jud[i].keys() for i in jud_ids)))
rows_jud = [[y] + [m_jud[i].get(y, '') for i in jud_ids] for y in years]
write_bilingual(
    'trust_judiciary_religiosity',
    ['Year', 'Total (%)', 'Jews (%)', 'Arabs (%)', 'Secular Jews (%)', 'Traditional Jews (%)', 'Religious Jews (%)', 'Ultra-Orthodox (%)'],
    ['שנה', 'סה"כ (%)', 'יהודים (%)', 'ערבים (%)', 'יהודים חילונים (%)', 'יהודים מסורתיים (%)', 'יהודים דתיים (%)', 'חרדים (%)'],
    rows_jud
)

# 2. divorces_by_religion (3810 = Christian raw count, not rate 3806)
div_ids = [3745, 3746, 3748, 3810, 3807]
m_div = fetch_series_map(div_ids, 'divorces_by_religion', start_year=1995, replaced=DIVORCES)
d_years = sorted(set().union(*(m_div[i].keys() for i in div_ids)))
rows_div = [[y] + [int(round(m_div[i][y])) if y in m_div[i] else '' for i in div_ids] for y in d_years]
apply_triplet(rows_div, DIVORCES)
write_bilingual(
    'divorces_by_religion',
    ['Year', 'Total Divorces', 'Jewish (Rabbinical Courts)', 'Muslim (Sharia Courts)', 'Christian (Church Courts)', 'Druze (Druze Courts)'],
    ['שנה', 'סה"כ גירושין', 'יהודים (בתי דין רבניים)', 'מוסלמים (בתי דין שרעיים)', 'נוצרים (בתי דין כנסייתיים)', 'דרוזים (בתי דין דרוזיים)'],
    rows_div
)
