from pathlib import Path
from collections import defaultdict
import csv, json, re

DATA = Path('data')
LAB_DIR = DATA / 'lab'
SRC_EN = DATA / 'knesset_all_elections_en.csv'
SRC_HE = DATA / 'knesset_all_elections_he.csv'

# Reuse the exact mapping already verified in build_knesset_blocs.py
ns = {}
exec(Path('scripts/build_knesset_blocs.py').read_text(encoding='utf-8').split('rows_en = list(')[0], ns)
BLOCS = ns['BLOCS']
PARTY_TO_BLOC = ns['PARTY_TO_BLOC']
norm_party = ns['norm_party']

rows_en = list(csv.reader(open(SRC_EN, encoding='utf-8-sig')))
rows_he = list(csv.reader(open(SRC_HE, encoding='utf-8-sig')))

elec_order = []
elec_he_map = {}
agg = defaultdict(lambda: [0, 0.0, []])  # [seats, vote_share, [(seats, en, he)]]

for re_row, rh_row in zip(rows_en[1:], rows_he[1:]):
    if len(re_row) < 4:
        continue
    elec_en = re_row[0].strip()
    elec_he = rh_row[0].strip() if rh_row else elec_en
    p_en = re_row[1].strip()
    p_he = rh_row[1].strip() if len(rh_row) > 1 else p_en
    seats = int(round(float(re_row[2].strip())))
    vpct = float(re_row[3].strip()) if re_row[3].strip() else 0.0

    if elec_en not in elec_he_map:
        elec_order.append(elec_en)
        elec_he_map[elec_en] = elec_he

    bk = PARTY_TO_BLOC.get(norm_party(p_en))
    if not bk:
        raise SystemExit(f"Unmapped party: {p_en}")
    agg[(elec_en, bk)][0] += seats
    agg[(elec_en, bk)][1] += vpct
    agg[(elec_en, bk)][2].append((seats, p_en, p_he))

out_en, out_he = [], []
for elec_en in elec_order:
    elec_he = elec_he_map[elec_en]
    for bk, en_lbl, he_lbl in BLOCS:
        seats, vpct, plist = agg[(elec_en, bk)]
        plist_sorted = sorted(plist, key=lambda x: (-x[0], x[1]))
        det_en = ', '.join(f"{pe} ({s})" for s, pe, _ in plist_sorted) if plist_sorted else '—'
        det_he = ', '.join(f"{ph} ({s})" for s, _, ph in plist_sorted) if plist_sorted else '—'
        out_en.append([elec_en, en_lbl, seats, round(vpct, 1), det_en])
        out_he.append([elec_he, he_lbl, seats, round(vpct, 1), det_he])

with open(LAB_DIR / 'explore_knesset_blocs_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['Election', 'Ideological Bloc', 'Seats (of 120)', 'Vote Share (%)', 'Constituent Parties'])
    w.writerows(out_en)

with open(LAB_DIR / 'explore_knesset_blocs_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['בחירות', 'גוש אידיאולוגי', 'מנדטים (מתוך 120)', 'אחוז קולות (%)', 'רשימות מרכיבות'])
    w.writerows(out_he)

ecat_p = DATA / 'explore_catalog.json'
ecat = json.loads(ecat_p.read_text(encoding='utf-8'))
for d in ecat['datasets']:
    if d['id'] == 'explore_knesset_blocs':
        d['detail_col'] = 4
ecat_p.write_text(json.dumps(ecat, ensure_ascii=False, indent=2), encoding='utf-8')

print("Sample K26 EN breakdown:")
for r in out_en[:5]:
    print(f"  {r[1]:28s} ({r[2]:2d}): {r[4]}")
