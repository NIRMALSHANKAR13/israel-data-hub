from pathlib import Path
from collections import defaultdict
import csv, json, time, urllib.request

OUT = Path('data')
OUT.mkdir(exist_ok=True)
HEADERS = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}

def fetch_json(url, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))

def txt(v):
    if isinstance(v, dict):
        return str(v.get('name') or v.get('desc') or v.get('value') or '')
    return str(v or '')

def path_leaves(s):
    p = s.get('path')
    if isinstance(p, dict):
        return [txt(v).strip() for _, v in sorted(p.items()) if txt(v).strip()]
    if isinstance(p, list):
        return [txt(x).strip() for x in p if txt(x).strip()]
    return []

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        with open(OUT / f'{stem}_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) | latest={rows[-1]}", flush=True)

def fetch_series_map(ids, start_year=None):
    id_str = ','.join(str(i) for i in ids)
    url = f"https://apis.cbs.gov.il/series/data/list?id={id_str}&format=json&download=false&lang=en&pageSize=100"
    d = fetch_json(url)
    out = defaultdict(dict)
    for s in (d.get('DataSet') or {}).get('Series') or []:
        sid = int(s['id'])
        for o in s.get('obs') or []:
            tp = str(o.get('TimePeriod') or '')
            val = o.get('Value')
            if not tp or val is None or val == '':
                continue
            yr = tp[:4]
            if start_year and int(yr) < start_year:
                continue
            out[sid][yr] = round(float(val), 2)
    return out

def build_from_ids(stem, id_list, en_cols, he_cols, start_year=None, as_int=False):
    m = fetch_series_map(id_list, start_year=start_year)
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

def build_religiosity_from_path(path_id, stem, title):
    print(f"=== {title} (CBS [{path_id}]) ===", flush=True)
    d = fetch_json(f"https://apis.cbs.gov.il/series/data/path?id={path_id}&format=json&download=false&lang=en&pageSize=100")
    series = (d.get('DataSet') or {}).get('Series') or []
    wanted = [
        ('total',       'Total (%)',            'סה"כ (%)'),
        ('jews',        'Jews (%)',             'יהודים (%)'),
        ('arabs',       'Arabs (%)',            'ערבים (%)'),
        ('secular',     'Secular Jews (%)',     'יהודים חילונים (%)'),
        ('traditional', 'Traditional Jews (%)', 'יהודים מסורתיים (%)'),
        ('religious',   'Religious Jews (%)',   'יהודים דתיים (%)'),
        ('haredi',      'Ultra-Orthodox (%)',   'חרדים (%)'),
    ]
    matched = {}
    for s in series:
        leaves = path_leaves(s)
        leaf = leaves[-1].lower() if leaves else ''
        if leaf == 'total':
            key = 'total'
        elif leaf == 'jews':
            key = 'jews'
        elif leaf == 'arabs':
            key = 'arabs'
        elif 'secular' in leaf and 'arab' not in leaf:
            key = 'secular'
        elif 'traditional' in leaf and 'arab' not in leaf:
            key = 'traditional'
        elif 'religious' in leaf and 'very' not in leaf and 'arab' not in leaf and 'ultra' not in leaf:
            key = 'religious'
        elif 'ultra-orthodox' in leaf and 'arab' not in leaf:
            key = 'haredi'
        else:
            continue
        obs_map = {}
        for o in s.get('obs') or []:
            tp, val = str(o.get('TimePeriod') or ''), o.get('Value')
            if tp and val is not None and val != '':
                obs_map[tp[:4]] = round(float(val), 2)
        if obs_map:
            matched[key] = (s.get('id'), obs_map)

    print("  Matched IDs:", {k: v[0] for k, v in matched.items()}, flush=True)
    active = [(k, en, he) for k, en, he in wanted if k in matched]
    years = sorted(set().union(*(matched[k][1].keys() for k, _, _ in active)))
    rows = [[y] + [matched[k][1].get(y, '') for k, _, _ in active] for y in years]
    write_bilingual(stem, ['Year'] + [x[1] for x in active], ['שנה'] + [x[2] for x in active], rows)

# 6 & 7. Institutional Trust: Government & Judicial System by Religiosity
build_religiosity_from_path('45,2,6,2', 'trust_government_religiosity', '6. Trust in Government by Religiosity')
build_religiosity_from_path('45,2,6,4', 'trust_judiciary_religiosity',  '7. Trust in Judicial System by Religiosity')

# 8. Religious Court Divorces by Community (CBS [2,2,1], annual series only)
print("=== 8. Religious Court Divorces by Community (CBS [2,2,1]) ===", flush=True)
d_vit = fetch_json("https://apis.cbs.gov.il/series/data/path?id=2,2,1&format=json&download=false&lang=en&pageSize=100")
div_matched = {}
for s in (d_vit.get('DataSet') or {}).get('Series') or []:
    leaves = path_leaves(s)
    if not leaves or leaves[-1].lower() != 'divorces':
        continue
    obs = [o for o in (s.get('obs') or []) if o.get('TimePeriod') and o.get('Value') not in (None, '')]
    if not obs:
        continue
    # Keep annual series only (all observations end with -01 and cover recent years)
    if not all(str(o['TimePeriod']).endswith('-01') for o in obs):
        continue
    group = leaves[-2].lower() if len(leaves) >= 2 else ''
    for key in ('total', 'jews', 'moslems', 'christians', 'druze'):
        if group == key:
            obs_map = {str(o['TimePeriod'])[:4]: int(round(float(o['Value']))) for o in obs if int(str(o['TimePeriod'])[:4]) >= 1995}
            if key not in div_matched or max(obs_map) > max(div_matched[key][1]):
                div_matched[key] = (s.get('id'), obs_map)

print("  Matched Divorce IDs:", {k: v[0] for k, v in div_matched.items()}, flush=True)
div_order = [
    ('total',      'Total Divorces',              'סה"כ גירושין'),
    ('jews',       'Jewish (Rabbinical Courts)',  'יהודים (בתי דין רבניים)'),
    ('moslems',    'Muslim (Sharia Courts)',      'מוסלמים (בתי דין שרעיים)'),
    ('christians', 'Christian (Church Courts)',   'נוצרים (בתי דין כנסייתיים)'),
    ('druze',      'Druze (Druze Courts)',        'דרוזים (בתי דין דרוזיים)'),
]
div_active = [(k, en, he) for k, en, he in div_order if k in div_matched]
div_years = sorted(set().union(*(div_matched[k][1].keys() for k, _, _ in div_active)))
div_rows = [[y] + [div_matched[k][1].get(y, '') for k, _, _ in div_active] for y in div_years]
write_bilingual('divorces_by_religion', ['Year'] + [x[1] for x in div_active], ['שנה'] + [x[2] for x in div_active], div_rows)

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
