from pathlib import Path
from collections import defaultdict
import csv, json, re

DATA = Path('data')
LAB = DATA / 'lab'

def parse_rows(path):
    if not path.exists():
        return []
    with open(path, encoding='utf-8-sig') as f:
        r = csv.reader(f)
        hdr = next(r, None)
        return [row for row in r if len(row) >= 4]

def extract_hs(label):
    m = re.search(r'\[?HS\s*([0-9]{2,4})\]?', label, re.I)
    return m.group(1) if m else ''

def base_flow(flow_str):
    s = flow_str.lower()
    if 'export' in s or 'יצוא' in s:
        return 'X'
    if 'import' in s or 'יבוא' in s:
        return 'M'
    if 'balance' in s or 'מאזן' in s:
        return 'B'
    return 'X'

def build_lang(lang):
    flow_labels = {
        'en': {'X': 'Exports', 'M': 'Imports', 'B': 'Trade Balance'},
        'he': {'X': 'יצוא', 'M': 'יבוא', 'B': 'מאזן סחר'},
    }[lang]

    # 1. Sectors (from explore_trade_sectors)
    sec_rows = parse_rows(LAB / f'explore_trade_sectors_{lang}.csv')
    sectors = defaultdict(lambda: defaultdict(list)) # flow -> year -> [{code, name, value}]
    for yr, fl, name, val_s in sec_rows:
        f = base_flow(fl)
        try:
            v = float(val_s)
        except ValueError:
            continue
        code = extract_hs(name) or 'ALL'
        sectors[f][yr.strip()].append({'code': code, 'name': name.strip(), 'value': v})

    # 2. HS-2 chapters (from explore_trade_hs2)
    hs2_rows = parse_rows(LAB / f'explore_trade_hs2_{lang}.csv')
    hs2 = defaultdict(lambda: defaultdict(list))
    hs2_catalog = {} # code -> name
    for yr, fl, name, val_s in hs2_rows:
        f = base_flow(fl)
        try:
            v = float(val_s)
        except ValueError:
            continue
        code = extract_hs(name)
        if len(code) != 2:
            continue
        hs2_catalog[code] = name.strip()
        hs2[f][yr.strip()].append({'code': code, 'name': name.strip(), 'value': v})

    # 3. HS-4 products (from explore_trade_hs4)
    hs4_rows = parse_rows(LAB / f'explore_trade_hs4_{lang}.csv')
    hs4 = defaultdict(lambda: defaultdict(list))
    hs4_catalog = {} # code -> {name, parent_hs2}
    for yr, fl, name, val_s in hs4_rows:
        f = base_flow(fl)
        try:
            v = float(val_s)
        except ValueError:
            continue
        code = extract_hs(name)
        if len(code) != 4:
            continue
        p2 = code[:2]
        hs4_catalog[code] = {'name': name.strip(), 'parent_hs2': p2}
        hs4[f][yr.strip()].append({'code': code, 'name': name.strip(), 'parent_hs2': p2, 'value': v})

    # Compute Trade Balance for HS-2 and HS-4 if missing
    for tree, cat_map, is_hs4 in ((hs2, {k: {'name': v} for k, v in hs2_catalog.items()}, False),
                                   (hs4, hs4_catalog, True)):
        years = sorted(set(tree['X'].keys()) | set(tree['M'].keys()), reverse=True)
        for yr in years:
            xm = {item['code']: item['value'] for item in tree['X'].get(yr, [])}
            mm = {item['code']: item['value'] for item in tree['M'].get(yr, [])}
            codes = set(xm.keys()) | set(mm.keys())
            bal_list = []
            for c in codes:
                net = round(xm.get(c, 0.0) - mm.get(c, 0.0), 2)
                if net == 0:
                    continue
                meta = cat_map.get(c, {'name': f'[HS {c}]'})
                entry = {'code': c, 'name': meta['name'], 'value': net}
                if is_hs4:
                    entry['parent_hs2'] = meta.get('parent_hs2', c[:2])
                bal_list.append(entry)
            bal_list.sort(key=lambda x: -abs(x['value']))
            if bal_list:
                tree['B'][yr] = bal_list

    years_all = sorted(
        set().union(*(d.keys() for tree in (sectors, hs2, hs4) for d in tree.values())),
        reverse=True
    )

    # Keep an empty list for every year when HS-4 is withdrawn, so the front end has something to read
    if not hs4_rows:
        hs4 = {f: {yr: [] for yr in years_all} for f in ('X', 'M', 'B')}

    return {
        'flows': flow_labels,
        'years': years_all,
        'sectors': {f: dict(yrs) for f, yrs in sectors.items()},
        'hs2': {f: dict(yrs) for f, yrs in hs2.items()},
        'hs4': {f: dict(yrs) for f, yrs in hs4.items()},
        'hs2_list': sorted([{'code': k, 'name': v} for k, v in hs2_catalog.items()], key=lambda x: x['code']),
        'hs4_list': sorted([{'code': k, 'name': v['name'], 'parent_hs2': v['parent_hs2']} for k, v in hs4_catalog.items()], key=lambda x: x['code']),
    }

tree_payload = {
    'version': '1.0',
    'en': build_lang('en'),
    'he': build_lang('he'),
}
out_p = LAB / 'explore_trade_hs_tree.json'
out_p.write_text(json.dumps(tree_payload, ensure_ascii=False), encoding='utf-8')
print(f"Wrote {out_p} ({out_p.stat().st_size // 1024} KB)")

# The HS-4 table is withdrawn (see CORRECTIONS.md); keep it out of the catalogue
ecat_p = DATA / 'explore_catalog.json'
if ecat_p.exists():
    ecat = json.loads(ecat_p.read_text(encoding='utf-8'))
    before = len(ecat['datasets'])
    ecat['datasets'] = [d for d in ecat['datasets'] if d['id'] != 'explore_trade_hs4']
    for d in ecat['datasets']:
        if d['id'] == 'explore_trade_sectors':
            d['hs_tree_url'] = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab/explore_trade_hs_tree.json'
            d['title_en'] = 'Foreign Trade by Product Sector & HS Hierarchy'
            d['title_he'] = 'סחר חוץ לפי ענף והיררכיית HS'
    ecat_p.write_text(json.dumps(ecat, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"Cleaned explore_catalog.json: {before} -> {len(ecat['datasets'])} datasets")
