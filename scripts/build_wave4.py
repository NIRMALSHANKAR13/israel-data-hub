from pathlib import Path
from collections import defaultdict
import csv

LAB_DIR = Path('data/lab')

def add_trade_balance(stem):
    en_p = LAB_DIR / f'{stem}_en.csv'
    he_p = LAB_DIR / f'{stem}_he.csv'
    en_rows = [r for r in csv.reader(open(en_p, encoding='utf-8-sig')) if any(c.strip() for c in r)]
    he_rows = [r for r in csv.reader(open(he_p, encoding='utf-8-sig')) if any(c.strip() for c in r)]

    en_hdr, he_hdr = en_rows[0], he_rows[0]
    # Keep only Exports & Imports (idempotent if re-run)
    base_en, base_he = [], []
    # Map (year, en_cat) -> {'X': val, 'M': val, 'he': he_cat}
    by_pair = defaultdict(lambda: {'X': 0.0, 'M': 0.0, 'he': ''})

    for re_row, rh_row in zip(en_rows[1:], he_rows[1:]):
        yr, flow_en, cat_en, val_s = re_row[0].strip(), re_row[1].strip(), re_row[2].strip(), re_row[3].strip()
        flow_he, cat_he = rh_row[1].strip(), rh_row[2].strip()
        if flow_en not in ('Exports', 'Imports'):
            continue
        val = float(val_s)
        base_en.append([yr, flow_en, cat_en, round(val, 2)])
        base_he.append([yr, flow_he, cat_he, round(val, 2)])
        rec = by_pair[(yr, cat_en)]
        rec['he'] = cat_he
        if flow_en == 'Exports':
            rec['X'] += val
        else:
            rec['M'] += val

    bal_en, bal_he = [], []
    years = sorted({yr for (yr, _) in by_pair.keys()}, reverse=True)
    for yr in years:
        items = []
        for (y, cat_en), rec in by_pair.items():
            if y != yr:
                continue
            net = round(rec['X'] - rec['M'], 2)
            if net != 0:
                items.append((cat_en, rec['he'], net))
        # Sort by largest absolute balance (biggest surpluses & deficits first)
        items.sort(key=lambda x: -abs(x[2]))
        for cat_en, cat_he, net in items:
            bal_en.append([yr, 'Trade Balance', cat_en, net])
            bal_he.append([yr, 'מאזן סחר', cat_he, net])

    with open(en_p, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(en_hdr); w.writerows(base_en + bal_en)
    with open(he_p, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(he_hdr); w.writerows(base_he + bal_he)

    print(f"OK {stem}: +{len(bal_en)} Trade Balance rows ({len(years)} years)")

add_trade_balance('explore_trade_partners')
add_trade_balance('explore_trade_sectors')
