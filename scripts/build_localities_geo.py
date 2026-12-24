from pathlib import Path
import csv, json, re, time, urllib.parse, urllib.request

DATA = Path('data')
LAB_DIR = DATA / 'lab'
RAW_LAB = 'https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab'
HEADERS = {'User-Agent': 'IsraelDataHub/1.0 (https://github.com/NIRMALSHANKAR13/israel-data-hub)'}

EN_CSV = LAB_DIR / 'explore_localities_255_en.csv'
HE_CSV = LAB_DIR / 'explore_localities_255_he.csv'

def in_israel(lat, lon):
    return (29.40 <= lat <= 33.42) and (34.15 <= lon <= 35.95)

def norm_key(s):
    s = str(s or '').strip().lower()
    s = s.replace('–', '-').replace('—', '-').replace('’', "'").replace('`', "'").replace('"', '').replace('״', '').replace('׳', '')
    s = re.sub(r'\s*-\s*', '-', s)
    s = re.sub(r'\s+', ' ', s)
    return s

def fetch_json(url, timeout=25):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))

def wiki_batch_coords(lang, titles):
    """Return {original_title: (lon, lat)} for a list of titles using MediaWiki prop=coordinates."""
    out = {}
    unique_titles = list(dict.fromkeys(t for t in titles if t))
    for i in range(0, 40 * ((len(unique_titles) + 39) // 40), 40):
        chunk = unique_titles[i:i+40]
        if not chunk:
            continue
        params = urllib.parse.urlencode({
            'action': 'query',
            'prop': 'coordinates',
            'redirects': '1',
            'format': 'json',
            'titles': '|'.join(chunk)
        })
        try:
            data = fetch_json(f'https://{lang}.wikipedia.org/w/api.php?{params}')
        except Exception as e:
            print(f"  WARN wiki-{lang} batch failed: {e}", flush=True)
            continue
        q = data.get('query', {})
        norm_map = {n['from']: n['to'] for n in q.get('normalized', [])}
        redir_map = {r['from']: r['to'] for r in q.get('redirects', [])}
        page_coords = {}
        for p in q.get('pages', {}).values():
            coords = p.get('coordinates') or []
            if coords:
                lat, lon = float(coords[0]['lat']), float(coords[0]['lon'])
                if in_israel(lat, lon):
                    page_coords[p.get('title', '')] = (round(lon, 4), round(lat, 4))
        for orig in chunk:
            cur = norm_map.get(orig, orig)
            seen = set()
            while cur in redir_map and cur not in seen:
                seen.add(cur)
                cur = redir_map[cur]
            if cur in page_coords:
                out[orig] = page_coords[cur]
        time.sleep(0.25)
    return out

# 1. Read unique (en_name, he_name, is_regional) pairs from existing 255 localities CSVs
rows_en = list(csv.reader(open(EN_CSV, encoding='utf-8-sig')))
rows_he = list(csv.reader(open(HE_CSV, encoding='utf-8-sig')))
localities = {}  # en_name -> {'he': he_name, 'regional': bool}

for re_row, rh_row in zip(rows_en[1:], rows_he[1:]):
    if len(re_row) < 3 or len(rh_row) < 3:
        continue
    en_name = re_row[2].strip()
    he_name = rh_row[2].strip()
    mtype = re_row[1].strip().lower()
    if not en_name:
        continue
    is_reg = ('regional' in mtype) or ('אזורית' in rh_row[1])
    if en_name not in localities:
        localities[en_name] = {'he': he_name, 'regional': is_reg}
    elif is_reg:
        localities[en_name]['regional'] = True

print(f"Unique localities in CSV: {len(localities)}", flush=True)
resolved = {}  # en_name -> (lon, lat)

# 2. Pass 1: Hebrew Wikipedia (exact + regional council prefix + hyphen-tightened)
he_queries = []
he_candidates = {}
for en, info in localities.items():
    he = info['he']
    cands = []
    if info['regional']:
        cands.append(f"מועצה אזורית {he}")
    cands.append(he)
    tight = re.sub(r'\s*[-–—]\s*', '-', he)
    if tight != he:
        cands.append(tight)
        if info['regional']:
            cands.append(f"מועצה אזורית {tight}")
    if not info['regional']:
        cands.append(f"מועצה אזורית {he}")
    he_candidates[en] = cands
    he_queries.extend(cands)

he_wiki = wiki_batch_coords('he', he_queries)
for en, cands in he_candidates.items():
    for c in cands:
        if c in he_wiki:
            resolved[en] = he_wiki[c]
            break
print(f"After Pass 1 (he.wikipedia): {len(resolved)}/{len(localities)}", flush=True)

# 3. Pass 2: English Wikipedia for remaining
rem = [en for en in localities if en not in resolved]
if rem:
    en_queries, en_cands = [], {}
    for en in rem:
        clean = re.sub(r'\s*[–—]\s*', '-', en)
        cands = [en, clean, f"{en}, Israel"]
        if localities[en]['regional']:
            cands = [f"{en} Regional Council", f"{clean} Regional Council"] + cands
        en_cands[en] = cands
        en_queries.extend(cands)
    en_wiki = wiki_batch_coords('en', en_queries)
    for en, cands in en_cands.items():
        for c in cands:
            if c in en_wiki:
                resolved[en] = en_wiki[c]
                break
print(f"After Pass 2 (en.wikipedia): {len(resolved)}/{len(localities)}", flush=True)

# 4. Pass 3: yuvadm/geolocations-il cities.csv fallback
rem = [en for en in localities if en not in resolved]
if rem:
    try:
        req = urllib.request.Request(
            'https://raw.githubusercontent.com/yuvadm/geolocations-il/master/cities.csv',
            headers=HEADERS
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            text = r.read().decode('utf-8-sig', errors='ignore')
        geo_lookup = {}
        for row in csv.DictReader(text.splitlines()):
            lat_s = row.get('lat') or row.get('latitude') or row.get('LAT')
            lon_s = row.get('lon') or row.get('lng') or row.get('longitude') or row.get('LON')
            if not (lat_s and lon_s):
                continue
            try:
                lat, lon = float(lat_s), float(lon_s)
            except ValueError:
                continue
            if not in_israel(lat, lon):
                continue
            for k in ('name', 'hebrew_name', 'english_name', 'city', 'heb_name', 'eng_name'):
                if row.get(k):
                    geo_lookup[norm_key(row[k])] = (round(lon, 4), round(lat, 4))
        for en in rem:
            k_en = norm_key(en)
            k_he = norm_key(localities[en]['he'])
            if k_he in geo_lookup:
                resolved[en] = geo_lookup[k_he]
            elif k_en in geo_lookup:
                resolved[en] = geo_lookup[k_en]
    except Exception as e:
        print(f"  WARN geolocations-il skipped: {e}", flush=True)
print(f"After Pass 3 (geolocations-il): {len(resolved)}/{len(localities)}", flush=True)

# 5. Pass 4: OpenStreetMap Nominatim for any final unmatched localities
rem = [en for en in localities if en not in resolved]
if rem:
    print(f"Querying Nominatim for {len(rem)} remaining localities...", flush=True)
    for en in rem:
        he = localities[en]['he']
        is_reg = localities[en]['regional']
        q_list = ([f"מועצה אזורית {he}, ישראל", f"{en} Regional Council, Israel"] if is_reg else []) + [f"{he}, ישראל", f"{en}, Israel"]
        for q_str in q_list:
            params = urllib.parse.urlencode({
                'q': q_str, 'format': 'json', 'limit': 1, 'countrycodes': 'il,ps'
            })
            try:
                hits = fetch_json(f"https://nominatim.openstreetmap.org/search?{params}", timeout=15)
                if hits:
                    lat, lon = float(hits[0]['lat']), float(hits[0]['lon'])
                    if in_israel(lat, lon):
                        resolved[en] = (round(lon, 4), round(lat, 4))
                        break
            except Exception:
                pass
            time.sleep(1.1)

unmatched = [f"{en} ({localities[en]['he']})" for en in sorted(localities) if en not in resolved]
print(f"FINAL MATCHED: {len(resolved)}/{len(localities)}", flush=True)
if unmatched:
    print(f"Unmatched ({len(unmatched)}):", unmatched)

from official_overrides import COORDINATES  # noqa: E402  (same folder)
resolved.update({k: v for k, v in COORDINATES.items() if k in localities})

# 6. Write compact bilingual coordinates JSON keyed by both EN and HE exact CSV names
coords_out = {}
for en, (lon, lat) in sorted(resolved.items()):
    coords_out[en] = [lon, lat]
    he = localities[en]['he']
    if he:
        coords_out[he] = [lon, lat]

out_path = LAB_DIR / 'localities_coords.json'
out_path.write_text(json.dumps(coords_out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print(f"Saved {out_path} ({out_path.stat().st_size // 1024} KB)")

# 7. Wire map overlay metadata into explore_localities_255 in data/explore_catalog.json
ecat_p = DATA / 'explore_catalog.json'
ecat = json.loads(ecat_p.read_text(encoding='utf-8'))
for d in ecat['datasets']:
    if d['id'] == 'explore_localities_255':
        d['map_url'] = f'{RAW_LAB}/israel_districts.geojson'
        d['map_name'] = 'israel_districts'
        d['map_mode'] = 'scatter'
        d['coords_url'] = f'{RAW_LAB}/localities_coords.json'
        d['size_col'] = 3
        d['default_view'] = 'map'
        d['no_trend'] = True
ecat_p.write_text(json.dumps(ecat, ensure_ascii=False, indent=2), encoding='utf-8')
print("Updated explore_localities_255 in data/explore_catalog.json")
