from pathlib import Path
from html.parser import HTMLParser
import csv, re, time, urllib.parse, urllib.request
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from official_overrides import ELECTION_VOTES

DATA = Path('data')
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36',
    'Accept-Language': 'en-US,en;q=0.9,he;q=0.8'
}

LABELS = {
    25: ('25th Knesset (Nov 2022)', 'הכנסת ה-25 (נוב׳ 2022)'),
    24: ('24th Knesset (Mar 2021)', 'הכנסת ה-24 (מרץ 2021)'),
    23: ('23rd Knesset (Mar 2020)', 'הכנסת ה-23 (מרץ 2020)'),
    22: ('22nd Knesset (Sep 2019)', 'הכנסת ה-22 (ספט׳ 2019)'),
    21: ('21st Knesset (Apr 2019)', 'הכנסת ה-21 (אפר׳ 2019)'),
    20: ('20th Knesset (Mar 2015)', 'הכנסת ה-20 (מרץ 2015)'),
    19: ('19th Knesset (Jan 2013)', 'הכנסת ה-19 (ינו׳ 2013)'),
    18: ('18th Knesset (Feb 2009)', 'הכנסת ה-18 (פבר׳ 2009)'),
    17: ('17th Knesset (Mar 2006)', 'הכנסת ה-17 (מרץ 2006)'),
    16: ('16th Knesset (Jan 2003)', 'הכנסת ה-16 (ינו׳ 2003)'),
    15: ('15th Knesset (May 1999)', 'הכנסת ה-15 (מאי 1999)'),
    14: ('14th Knesset (May 1996)', 'הכנסת ה-14 (מאי 1996)'),
    13: ('13th Knesset (Jun 1992)', 'הכנסת ה-13 (יוני 1992)'),
    12: ('12th Knesset (Nov 1988)', 'הכנסת ה-12 (נוב׳ 1988)'),
    11: ('11th Knesset (Jul 1984)', 'הכנסת ה-11 (יולי 1984)'),
    10: ('10th Knesset (Jun 1981)', 'הכנסת ה-10 (יוני 1981)'),
    9:  ('9th Knesset (May 1977)',  'הכנסת ה-9 (מאי 1977)'),
    8:  ('8th Knesset (Dec 1973)',  'הכנסת ה-8 (דצמ׳ 1973)'),
    7:  ('7th Knesset (Oct 1969)',  'הכנסת ה-7 (אוק׳ 1969)'),
    6:  ('6th Knesset (Nov 1965)',  'הכנסת ה-6 (נוב׳ 1965)'),
    5:  ('5th Knesset (Aug 1961)',  'הכנסת ה-5 (אוג׳ 1961)'),
    4:  ('4th Knesset (Nov 1959)',  'הכנסת ה-4 (נוב׳ 1959)'),
    3:  ('3rd Knesset (Jul 1955)',  'הכנסת ה-3 (יולי 1955)'),
    2:  ('2nd Knesset (Jul 1951)',  'הכנסת ה-2 (יולי 1951)'),
    1:  ('1st Knesset (Jan 1949)',  'הכנסת ה-1 (ינו׳ 1949)'),
}

YEAR_TO_K = {
    1949: 1, 1951: 2, 1955: 3, 1959: 4, 1961: 5, 1965: 6, 1969: 7,
    1973: 8, 1977: 9, 1981: 10, 1984: 11, 1988: 12, 1992: 13, 1996: 14,
    1999: 15, 2003: 16, 2006: 17, 2009: 18, 2013: 19, 2015: 20,
    2020: 23, 2021: 24, 2022: 25
}

def fetch_html(url, retries=3):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode('utf-8', errors='replace')
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(1.0 * (attempt + 1))

class IDIParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.links = []
        self.title = ''
        self._in_title = False
        self._title_buf = []
        self._in_table = 0
        self._rows = None
        self._row = None
        self._cell = None
        self._link_href = None
        self._link_txt = None

    def handle_starttag(self, tag, attrs):
        ad = dict(attrs)
        if tag == 'title':
            self._in_title = True
            self._title_buf = []
        if tag in ('a', 'option'):
            href = ad.get('href') if tag == 'a' else ad.get('value')
            if href:
                self._link_href = href
                self._link_txt = []
        if tag == 'table':
            self._in_table += 1
            if self._in_table == 1:
                self._rows = []
        elif self._in_table == 1:
            if tag == 'tr':
                self._row = []
            elif tag in ('td', 'th') and self._row is not None:
                self._cell = []

    def handle_endtag(self, tag):
        if tag == 'title' and self._in_title:
            self.title = ' '.join(''.join(self._title_buf).split()).strip()
            self._in_title = False
        if tag in ('a', 'option') and self._link_href is not None:
            self.links.append((self._link_href, ' '.join(''.join(self._link_txt).split()).strip()))
            self._link_href = None
            self._link_txt = None
        if self._in_table == 1:
            if tag in ('td', 'th') and self._cell is not None:
                self._row.append(' '.join(''.join(self._cell).split()).strip())
                self._cell = None
            elif tag == 'tr' and self._row is not None:
                if any(self._row):
                    self._rows.append(self._row)
                self._row = None
        if tag == 'table' and self._in_table > 0:
            if self._in_table == 1 and self._rows:
                self.tables.append(self._rows)
                self._rows = None
            self._in_table -= 1

    def handle_data(self, data):
        if self._in_title:
            self._title_buf.append(data)
        if self._link_txt is not None:
            self._link_txt.append(data)
        if self._in_table == 1 and self._cell is not None:
            self._cell.append(data)

def parse_int(s):
    s = re.sub(r'[^\d]', '', s or '')
    return int(s) if s else None

def parse_float(s):
    m = re.search(r'\d+(?:\.\d+)?', (s or '').replace(',', ''))
    return float(m.group(0)) if m else None

def discover_election_urls(seed_url, path_prefix, extra_urls):
    html = fetch_html(seed_url)
    p = IDIParser()
    p.feed(html)
    found = {u: '' for u in extra_urls}
    for href, txt in p.links:
        full = urllib.parse.urljoin(seed_url, href).split('?')[0].split('#')[0]
        if path_prefix in full and re.search(r'/elections/\d{4}(?:-[a-z0-9]+)?/?$', full, re.I):
            if not full.endswith('/'):
                full += '/'
            if full not in found or (txt and not found[full]):
                found[full] = txt
    return found

def resolve_knum(url, title, lang):
    slug = url.rstrip('/').split('/')[-1].lower()
    ym = re.match(r'(\d{4})', slug)
    year = int(ym.group(1)) if ym else 0
    if year == 2026:
        return 26, year
    if year in YEAR_TO_K:
        return YEAR_TO_K[year], year
    if year == 2019:
        if lang == 'en':
            if slug == '2019-1' or 'april' in title.lower() or '21st' in title.lower():
                return 21, year
            return 22, year
        else:
            if 'september' in slug or 'ספטמבר' in title or '22' in title:
                return 22, year
            return 21, year
    return None, year

def parse_idi_page(url, lang, strict_120=True):
    html = fetch_html(url)
    p = IDIParser()
    p.feed(html)
    knum, year = resolve_knum(url, p.title, lang)
    best = []
    for tbl in p.tables:
        if len(tbl) < 3:
            continue
        parsed = []
        for r in tbl[1:]:
            if len(r) < 3:
                continue
            name = r[0].strip()
            votes = parse_int(r[1])
            seats = parse_int(r[2])
            pct = parse_float(r[3]) if len(r) > 3 else None
            if not name or seats is None or seats <= 0:
                continue
            if strict_120 and (votes is None or pct is None):
                continue
            votes = ELECTION_VOTES.get((knum, votes, seats), votes)
            parsed.append({
                'name': name,
                'votes_raw': votes or 0,
                'votes_k': round((votes or 0) / 1000.0, 2),
                'seats': seats,
                'pct': round(pct, 2) if pct is not None else None
            })
        if parsed and sum(x['seats'] for x in parsed) == 120:
            parsed.sort(key=lambda x: (-x['seats'], -x['votes_raw']))
            return knum, year, parsed
        if len(parsed) > len(best):
            best = parsed
    if not strict_120 and best:
        best.sort(key=lambda x: (-x['seats'], -x['votes_raw']))
        return knum, year, best
    return knum, year, []

print("=== 1. Discovering IDI Election URLs (HE primary + EN names) ===", flush=True)
he_urls = discover_election_urls(
    'https://www.idi.org.il/policy/parties-and-elections/elections/1949/',
    '/policy/parties-and-elections/elections/',
    [
        'https://www.idi.org.il/policy/parties-and-elections/elections/2019-2/',
        'https://www.idi.org.il/policy/parties-and-elections/elections/2019-september/',
    ]
)
en_urls = discover_election_urls(
    'https://en.idi.org.il/israeli-elections-and-parties/elections/1949/',
    '/israeli-elections-and-parties/elections/',
    [
        'https://en.idi.org.il/israeli-elections-and-parties/elections/2019-1/',
        'https://en.idi.org.il/israeli-elections-and-parties/elections/2019/',
    ]
)
print(f"Discovered {len(he_urls)} HE URLs | {len(en_urls)} EN URLs", flush=True)

he_by_k, en_by_k = {}, {}
for url in sorted(he_urls, reverse=True):
    k, yr, rows = parse_idi_page(url, 'he', strict_120=True)
    if k == 26:
        continue
    if k and rows:
        he_by_k[k] = rows
        print(f"  HE K{k:02d} ({yr}): {len(rows):2d} lists | seats={sum(x['seats'] for x in rows)} | top_votes={rows[0]['votes_raw']:,}", flush=True)
    else:
        print(f"  WARN HE skipped {url} (k={k}, rows={len(rows)})", flush=True)
    time.sleep(0.12)

print("\n=== 2. Fetching Official English Party Names from IDI (EN) ===", flush=True)
for url in sorted(en_urls, reverse=True):
    k, yr, rows = parse_idi_page(url, 'en', strict_120=False)
    if k == 26:
        continue
    if k and rows:
        en_by_k[k] = rows
        print(f"  EN K{k:02d} ({yr}): {len(rows):2d} lists | seats={sum(x['seats'] for x in rows)} | top={rows[0]['name']} ({rows[0]['seats']})", flush=True)
    else:
        print(f"  WARN EN skipped {url} (k={k}, rows={len(rows)})", flush=True)
    time.sleep(0.12)

# 3. Build Master Bilingual CSVs (K26 from local CEC + K25..K1 from HE IDI master + EN IDI names)
rows_en, rows_he = [], []
k26_en = list(csv.reader(open(DATA / 'knesset26_results_en.csv', encoding='utf-8-sig')))[1:]
k26_he = list(csv.reader(open(DATA / 'knesset26_results_he.csv', encoding='utf-8-sig')))[1:]
for r_en, r_he in zip(k26_en, k26_he):
    votes_k = round(float(r_en[3]) * 1000.0, 1)
    rows_en.append(['26th Knesset (Oct 2026)', r_en[0], int(r_en[1]), float(r_en[2]), votes_k])
    rows_he.append(['הכנסת ה-26 (אוק׳ 2026)', r_he[0], int(r_he[1]), float(r_he[2]), votes_k])

missing_k, vote_diffs, unmatched = [], [], []
for k in range(25, 0, -1):
    if k not in he_by_k or k not in en_by_k:
        missing_k.append((k, k in he_by_k, k in en_by_k))
        continue
    he_list = he_by_k[k]
    en_list = en_by_k[k]
    used_en = set()
    assigned = {}

    # Pass 1: exact (votes_raw, seats)
    en_by_vs = {}
    for i, e in enumerate(en_list):
        en_by_vs.setdefault((e['votes_raw'], e['seats']), []).append(i)
    for hi, h in enumerate(he_list):
        cands = [i for i in en_by_vs.get((h['votes_raw'], h['seats']), []) if i not in used_en]
        if cands:
            assigned[hi] = cands[0]
            used_en.add(cands[0])

    # Pass 2: match remaining by (pct, seats) then closest rank with same seats
    for hi, h in enumerate(he_list):
        if hi in assigned:
            continue
        cands = [i for i, e in enumerate(en_list) if i not in used_en and e['seats'] == h['seats'] and e['pct'] == h['pct']]
        if not cands:
            cands = sorted(
                [i for i, e in enumerate(en_list) if i not in used_en and e['seats'] == h['seats']],
                key=lambda i: abs(i - hi)
            )
        if cands:
            ei = cands[0]
            assigned[hi] = ei
            used_en.add(ei)
            if en_list[ei]['votes_raw'] != h['votes_raw']:
                vote_diffs.append((k, en_list[ei]['name'], h['votes_raw'], en_list[ei]['votes_raw']))
        else:
            unmatched.append((k, h['name'], h['votes_raw'], h['seats']))

    lbl_en, lbl_he = LABELS[k]
    for hi, h in enumerate(he_list):
        en_name = en_list[assigned[hi]]['name'] if hi in assigned else h['name']
        rows_en.append([lbl_en, en_name, h['seats'], h['pct'], h['votes_k']])
        rows_he.append([lbl_he, h['name'], h['seats'], h['pct'], h['votes_k']])

with open(DATA / 'knesset_all_elections_en.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['Election', 'List', 'Seats (of 120)', 'Vote Share (%)', 'Valid Votes (Thousands)'])
    w.writerows(rows_en)

with open(DATA / 'knesset_all_elections_he.csv', 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f)
    w.writerow(['בחירות', 'רשימה', 'מנדטים (מתוך 120)', 'שיעור הקולות (%)', 'קולות כשרים (אלפים)'])
    w.writerows(rows_he)

print("\n=== QA SUMMARY ===")
print(f"Elections built: {1 + len(set(he_by_k) & set(en_by_k))}/26 | Total rows: {len(rows_en)} EN / {len(rows_he)} HE")
print(f"Missing Knessets: {missing_k if missing_k else 'NONE'}")
print(f"Unmatched party rows: {unmatched if unmatched else 'NONE'}")
print(f"EN vs HE vote typos auto-corrected to HE CEC ({len(vote_diffs)}):")
for d in vote_diffs:
    print(f"  K{d[0]:02d} {d[1]}: used HE={d[2]:,} (EN page had {d[3]:,})")
