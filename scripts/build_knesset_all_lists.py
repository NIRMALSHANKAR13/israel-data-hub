#!/usr/bin/env python3
"""
Build complete contesting-list and threshold-impact datasets across all
26 Knesset elections (1949-2026) and all electoral threshold regimes
(0.83% natural -> 1.0% -> 1.5% -> 2.0% -> 3.25%).

Sources:
  - 1st-19th Knesset (1949-2013): Israel Democracy Institute (HE authoritative
    for votes/seats/Hebrew names; EN for English names & election metadata)
  - 20th-21st Knesset (2015-2019 Apr): data.gov.il CKAN Datastore JSON API
  - 22nd-26th Knesset (2019 Sep-2026): CEC media{22..26} expc.csv & votes{21..26}
  - Minor-list English/Hebrew name enrichment (20th-25th): IDI vote-count match

Outputs:
  - data/knesset_all_lists_1949_2026.csv
  - data/knesset_threshold_summary_1949_2026.csv
"""

import csv
import io
import json
import math
import os
import re
import urllib.request
from html.parser import HTMLParser

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from official_overrides import ELECTION_META, ELECTION_VOTES, check_valid_votes

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
    )
}
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# (knesset, election_date, year, threshold_pct, idi_slug)
ELECTIONS = [
    (1,  "1949-01-25", 1949, 0.83, "1949"),
    (2,  "1951-07-30", 1951, 1.00, "1951"),
    (3,  "1955-07-26", 1955, 1.00, "1955"),
    (4,  "1959-11-03", 1959, 1.00, "1959"),
    (5,  "1961-08-15", 1961, 1.00, "1961"),
    (6,  "1965-11-02", 1965, 1.00, "1965"),
    (7,  "1969-10-28", 1969, 1.00, "1969"),
    (8,  "1973-12-31", 1973, 1.00, "1973"),
    (9,  "1977-05-17", 1977, 1.00, "1977"),
    (10, "1981-06-30", 1981, 1.00, "1981"),
    (11, "1984-07-23", 1984, 1.00, "1984"),
    (12, "1988-11-01", 1988, 1.00, "1988"),
    (13, "1992-06-23", 1992, 1.50, "1992"),
    (14, "1996-05-29", 1996, 1.50, "1996"),
    (15, "1999-05-17", 1999, 1.50, "1999"),
    (16, "2003-01-28", 2003, 1.50, "2003"),
    (17, "2006-03-28", 2006, 2.00, "2006"),
    (18, "2009-02-10", 2009, 2.00, "2009"),
    (19, "2013-01-22", 2013, 2.00, "2013"),
    (20, "2015-03-17", 2015, 3.25, "2015"),
    (21, "2019-04-09", 2019, 3.25, "2019-1"),
    (22, "2019-09-17", 2019, 3.25, "2019-september"),
    (23, "2020-03-02", 2020, 3.25, "2020-1"),
    (24, "2021-03-23", 2021, 3.25, "2021"),
    (25, "2022-11-01", 2022, 3.25, "2022"),
    (26, "2026-10-27", 2026, 3.25, "2026"),
]

DATAGOV_RESOURCE_IDS = {
    20: "929b50c6-f455-4be2-b438-ec6af01421f2",
    21: "1a1c7b2b-e819-4ba9-b159-d68e3566c58b",
}

OFFICIAL_SEATS_20 = {
    "מחל": 30, "אמת": 24, "ודעם": 13, "פה": 11, "כ": 10,
    "טב": 8, "שס": 7, "ל": 6, "ג": 6, "מרצ": 5,
}

HE_NAMES_20 = {
    "מחל": "הליכוד בהנהגת בנימין נתניהו לראשות הממשלה",
    "אמת": "המחנה הציוני בראשות יצחק הרצוג וציפי לבני",
    "ודעם": 'הרשימה המשותפת (חד"ש, רע"ם, תע"ל, בל"ד)',
    "פה": "יש עתיד בראשות יאיר לפיד",
    "כ": "כולנו בראשות משה כחלון",
    "טב": "הבית היהודי בראשות נפתלי בנט",
    "שס": "התאחדות הספרדים שומרי תורה - שס",
    "ל": "ישראל ביתנו בראשות אביגדור ליברמן",
    "ג": "יהדות התורה והשבת אגודת ישראל - דגל התורה",
    "מרצ": "מרצ - השמאל של ישראל",
    "קץ": "יחד - העם איתנו בראשות אלי ישי",
    "קנ": "עלה ירוק - הרשימה הליברלית",
}

EN_NAMES_BY_KNESSET = {
    (20, "מחל"): "Likud", (20, "אמת"): "Zionist Union", (20, "ודעם"): "Joint List",
    (20, "פה"): "Yesh Atid", (20, "כ"): "Kulanu", (20, "טב"): "The Jewish Home",
    (20, "שס"): "Shas", (20, "ל"): "Yisrael Beiteinu", (20, "ג"): "United Torah Judaism",
    (20, "מרצ"): "Meretz", (20, "קץ"): "Yachad (Eli Yishai)", (20, "קנ"): "Ale Yarok (Green Leaf)",
    (21, "מחל"): "Likud", (21, "פה"): "Blue and White", (21, "שס"): "Shas",
    (21, "ג"): "United Torah Judaism", (21, "ום"): "Hadash - Ta'al", (21, "אמת"): "Labor",
    (21, "ל"): "Yisrael Beiteinu", (21, "טב"): "Union of Right-Wing Parties", (21, "מרצ"): "Meretz",
    (21, "כ"): "Kulanu", (21, "דעם"): "Ra'am - Balad", (21, "נ"): "New Right",
    (21, "ז"): "Zehut", (21, "נר"): "Gesher",
    (22, "פה"): "Blue and White", (22, "מחל"): "Likud", (22, "ודעם"): "Joint List",
    (22, "שס"): "Shas", (22, "ל"): "Yisrael Beiteinu", (22, "ג"): "United Torah Judaism",
    (22, "טב"): "Yamina", (22, "אמת"): "Labor - Gesher", (22, "מרצ"): "Democratic Union",
    (22, "כף"): "Otzma Yehudit",
    (23, "מחל"): "Likud", (23, "פה"): "Blue and White", (23, "ודעם"): "Joint List",
    (23, "שס"): "Shas", (23, "ג"): "United Torah Judaism", (23, "אמת"): "Labor - Gesher - Meretz",
    (23, "ל"): "Yisrael Beiteinu", (23, "טב"): "Yamina", (23, "נץ"): "Otzma Yehudit",
    (24, "מחל"): "Likud", (24, "פה"): "Yesh Atid", (24, "שס"): "Shas",
    (24, "כן"): "Blue and White", (24, "ב"): "Yamina", (24, "אמת"): "Labor",
    (24, "ג"): "United Torah Judaism", (24, "ל"): "Yisrael Beiteinu", (24, "ט"): "Religious Zionism",
    (24, "ודעם"): "Joint List", (24, "ת"): "New Hope", (24, "מרצ"): "Meretz",
    (24, "עם"): "Ra'am (United Arab List)", (24, "יז"): "New Economic Party",
    (25, "מחל"): "Likud", (25, "פה"): "Yesh Atid", (25, "ט"): "Religious Zionism - Otzma Yehudit",
    (25, "כן"): "National Unity", (25, "שס"): "Shas", (25, "ג"): "United Torah Judaism",
    (25, "ל"): "Yisrael Beiteinu", (25, "עם"): "Ra'am (United Arab List)", (25, "ום"): "Hadash - Ta'al",
    (25, "אמת"): "Labor", (25, "מרצ"): "Meretz", (25, "ד"): "Balad",
    (25, "ב"): "The Jewish Home", (25, "יז"): "New Economic Party", (25, "אצ"): "Burning Youth (Tze'irim Bo'arim)",
    (26, "מחל"): "Likud", (26, "דרך"): "Yashar! (Gadi Eisenkot)", (26, "רק"): "Beyachad / Together (Naftali Bennett)",
    (26, "ודם"): "Joint List", (26, "אמת"): "The Democrats", (26, "עם"): "Ra'am (United Arab List)",
    (26, "ל"): "Yisrael Beiteinu", (26, "ב"): "Otzma Yehudit", (26, "ג"): "United Torah Judaism",
    (26, "שס"): "Shas", (26, "ט"): "Religious Zionism - Zehut", (26, "די"): "The Reservists & New Economic Party",
    (26, "ך"): "Amcha Yisrael (Ofer Winter)", (26, "נר"): "The Color Black - Shield of the Torah World",
    (26, "זך"): "The Haredi Public", (26, "ני"): "Noam", (26, "בי"): "Tzomet - Beit Yisrael",
    (26, "ד"): "Partnership for All", (26, "צדק"): "Sharshar for Love and Unity of the People",
    (26, "בד"): "Together We Will Succeed (Arab-Jewish List)", (26, "צף"): "Pirate Party of Israel",
    (26, "י"): "Israel First (Sharren Haskel)", (26, "קך"): "New Order (Constitution & Personal Elections)",
    (26, "פה"): "Ani VeAta - Israeli People's Party", (26, "קץ"): "Just Law (Mishpat Tzedek)",
    (26, "נקי"): "Fixing the Electoral and Governing System", (26, "בקר"): "Dawn's Light (Orot HaShachar)",
    (26, "קה"): "Voice of Women (Kol HaNashim)", (26, "רץ"): "HaKahal - Pan-Haredi Party",
    (26, "ק"): "Tkuma (Redemption)", (26, "נף"): "Shema", (26, "ז"): "Betach - Social Security",
    (26, "נץ"): "Personal Security (Bitachon Ishi)", (26, "יק"): "The Bible Bloc (Gush HaTanachi)",
    (26, "ה"): "Garden of Eden (Gan Eden)", (26, "זץ"): "Brit Olam (Eternal Covenant)",
}


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_td = False
        self.in_ignore = False
        self.cur_cell, self.cur_row, self.rows, self.text = [], [], [], []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.in_ignore = True
        if tag in ("td", "th"):
            self.in_td = True
            self.cur_cell = []
        elif tag == "tr":
            self.cur_row = []

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.in_ignore = False
        if tag in ("td", "th") and self.in_td:
            self.in_td = False
            self.cur_row.append(" ".join("".join(self.cur_cell).split()))
        elif tag == "tr" and self.cur_row:
            self.rows.append(self.cur_row)
            self.cur_row = []

    def handle_data(self, data):
        if self.in_td:
            self.cur_cell.append(data)
        if not self.in_ignore:
            s = data.strip()
            if s:
                self.text.append(s)


def fetch_bytes(url, timeout=30):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def to_int(val):
    if val is None:
        return 0
    if isinstance(val, (int, float)):
        return int(val)
    digits = re.sub(r"[^\d]", "", str(val))
    return int(digits) if digits else 0


def to_float(val):
    m = re.search(r"(\d+(?:\.\d+)?)", str(val))
    return float(m.group(1)) if m else 0.0


def parse_idi_page(url):
    html = fetch_bytes(url).decode("utf-8", errors="ignore")
    p = PageParser()
    p.feed(html)
    return p


def parse_idi_historical(knesset, slug):
    """Parse 1st-19th Knesset using IDI HE (authoritative numbers) + IDI EN (English names & metadata)."""
    ph = parse_idi_page(f"https://www.idi.org.il/policy/parties-and-elections/elections/{slug}/")
    pe = parse_idi_page(f"https://en.idi.org.il/israeli-elections-and-parties/elections/{slug}/")

    he_rows = [r for r in ph.rows[1:] if len(r) >= 4 and to_int(r[1]) > 0]
    en_rows = [r for r in pe.rows[1:] if len(r) >= 4 and r[0].strip()]

    # Patch known IDI EN omission in 1955 (Likud - Popular Economic Movement, 3,044 votes)
    if knesset == 3 and len(he_rows) == len(en_rows) + 1:
        idx_3044 = next((i for i, r in enumerate(he_rows) if to_int(r[1]) == 3044), None)
        if idx_3044 is not None:
            en_rows.insert(idx_3044, ["Likud - Popular Economic Movement", "3,044", "-", "0.4"])

    if len(he_rows) != len(en_rows):
        raise AssertionError(f"Knesset {knesset}: HE rows ({len(he_rows)}) != EN rows ({len(en_rows)})")

    eligible = 0
    turnout_pct = 0.0
    for i, tok in enumerate(pe.text):
        if "Number Eligible Voters" in tok and i + 1 < len(pe.text):
            eligible = to_int(pe.text[i + 1])
        elif "Voter Turnout" in tok and i + 1 < len(pe.text):
            turnout_pct = to_float(pe.text[i + 1])

    parties = []
    for hr, er in zip(he_rows, en_rows):
        parties.append({
            "code": "",
            "name_en": {(8, 4433): "Brotherhood Movement", (11, 12329): "Organization of the Disabled"}.get((knesset, to_int(hr[1])), er[0].strip()),
            "name_he": hr[0].strip(),
            "votes": ELECTION_VOTES.get((knesset, to_int(hr[1]), to_int(hr[2]) or 0), to_int(hr[1])),
            "seats": to_int(hr[2]),
        })

    valid_votes = sum(p["votes"] for p in parties)
    return {
        "eligible": eligible,
        "total_cast": None,
        "invalid_votes": None,
        "valid_votes": valid_votes,
        "turnout_pct": turnout_pct,
        "parties": parties,
        "source": "IDI",
    }


def fetch_idi_vote_name_maps(slug):
    """Fetch {votes: name} lookup dicts from IDI EN & HE to enrich minor lists in 20th-25th Knesset."""
    en_by_votes, he_by_votes = {}, {}
    try:
        pe = parse_idi_page(f"https://en.idi.org.il/israeli-elections-and-parties/elections/{slug}/")
        for r in pe.rows[1:]:
            if len(r) >= 4 and r[0].strip():
                v = to_int(r[1])
                if v > 0 and v not in en_by_votes:
                    en_by_votes[v] = r[0].strip()
    except Exception:
        pass
    try:
        ph = parse_idi_page(f"https://www.idi.org.il/policy/parties-and-elections/elections/{slug}/")
        for r in ph.rows[1:]:
            if len(r) >= 4 and r[0].strip():
                v = to_int(r[1])
                if v > 0 and v not in he_by_votes:
                    he_by_votes[v] = r[0].strip()
    except Exception:
        pass
    return en_by_votes, he_by_votes


def parse_datagov_datastore(resource_id):
    limit, offset = 1000, 0
    fields, all_records = None, []
    while True:
        url = (
            f"https://data.gov.il/api/3/action/datastore_search"
            f"?resource_id={resource_id}&limit={limit}&offset={offset}"
        )
        payload = json.loads(fetch_bytes(url).decode("utf-8"))
        res = payload["result"]
        if fields is None:
            fields = [f["id"] for f in res["fields"]]
        batch = res.get("records", [])
        if not batch:
            break
        all_records.extend(batch)
        offset += len(batch)
        if offset >= res.get("total", 0):
            break

    def find_field(target):
        for f in fields:
            if f.strip() == target or target in f:
                return f
        raise ValueError(f"Missing field '{target}'")

    col_name = next((f for f in fields if "ישוב" in f and "שם" in f), fields[1])
    col_elig, col_tot, col_inv, col_val = (
        find_field("בזב"), find_field("מצביעים"), find_field("פסולים"), find_field("כשרים")
    )
    idx_val = fields.index(col_val)
    party_fields = [
        f for f in fields[idx_val + 1 :]
        if f.strip() and not f.startswith("_") and not f.lower().startswith("unnamed")
    ]

    eligible = total_cast = invalid_votes = valid_votes = 0
    sums = {f.strip(): 0 for f in party_fields}
    for rec in all_records:
        if any(tok in str(rec.get(col_name, "") or "") for tok in ('סה"כ', "סך הכל", "סהכ")):
            continue
        elig_v, tot_v, inv_v, val_v = (
            to_int(rec.get(col_elig)), to_int(rec.get(col_tot)),
            to_int(rec.get(col_inv)), to_int(rec.get(col_val)),
        )
        if elig_v == 0 and tot_v == 0 and val_v == 0:
            continue
        eligible += elig_v
        total_cast += tot_v
        invalid_votes += inv_v
        valid_votes += val_v
        for f in party_fields:
            sums[f.strip()] += to_int(rec.get(f))

    return {
        "eligible": eligible,
        "total_cast": total_cast,
        "invalid_votes": invalid_votes,
        "valid_votes": valid_votes,
        "party_votes": {code: v for code, v in sums.items() if v > 0},
    }


def parse_locality_csv(raw_bytes):
    text = None
    for enc in ("utf-8-sig", "cp1255", "windows-1255", "iso-8859-8"):
        try:
            candidate = raw_bytes.decode(enc)
            if "כשרים" in candidate[:4000]:
                text = candidate
                break
        except UnicodeDecodeError:
            continue
    if not text:
        raise ValueError("Could not decode locality CSV")

    reader = csv.reader(io.StringIO(text))
    header = [h.strip().strip('"').strip() for h in next(reader)]

    def find_col(target):
        for idx, col in enumerate(header):
            if col == target or target in col:
                return idx
        raise ValueError(f"Missing column '{target}'")

    idx_elig, idx_tot, idx_inv, idx_val = (
        find_col("בזב"), find_col("מצביעים"), find_col("פסולים"), find_col("כשרים")
    )
    party_cols = [
        (i, header[i]) for i in range(idx_val + 1, len(header))
        if header[i] and not header[i].lower().startswith("unnamed")
    ]

    eligible = total_cast = invalid_votes = valid_votes = 0
    sums = {code: 0 for _, code in party_cols}
    for row in reader:
        if not row or len(row) <= idx_val:
            continue
        if any(tok in " ".join(row[:2]) for tok in ('סה"כ', "סך הכל", "סהכ")):
            continue
        elig_v, tot_v, inv_v, val_v = (
            to_int(row[idx_elig]), to_int(row[idx_tot]),
            to_int(row[idx_inv]), to_int(row[idx_val]),
        )
        if elig_v == 0 and tot_v == 0 and val_v == 0:
            continue
        eligible += elig_v
        total_cast += tot_v
        invalid_votes += inv_v
        valid_votes += val_v
        for i, code in party_cols:
            if i < len(row):
                sums[code] += to_int(row[i])

    return {
        "eligible": eligible,
        "total_cast": total_cast,
        "invalid_votes": invalid_votes,
        "valid_votes": valid_votes,
        "party_votes": {code: v for code, v in sums.items() if v > 0},
    }


def parse_cec_html_portal(knesset):
    p = parse_idi_page(f"https://votes{knesset}.bechirot.gov.il/")
    by_code = {}
    for row in p.rows:
        if len(row) >= 5 and "%" in row[3]:
            name_he, code, seats, votes = row[0].strip(), row[1].strip(), to_int(row[2]), to_int(row[4])
            if code and code not in by_code and (votes > 0 or seats > 0):
                by_code[code] = {"code": code, "name_he": name_he, "seats": seats, "votes": votes}
    if not by_code:
        raise ValueError(f"No party rows parsed for Knesset {knesset}")
    return by_code


def parse_modern_cec(knesset, slug):
    if knesset in DATAGOV_RESOURCE_IDS:
        loc_data = parse_datagov_datastore(DATAGOV_RESOURCE_IDS[knesset])
    else:
        loc_data = parse_locality_csv(fetch_bytes(f"https://media{knesset}.bechirot.gov.il/files/expc.csv"))

    en_by_votes, he_by_votes = fetch_idi_vote_name_maps(slug) if knesset <= 25 else ({}, {})
    eligible = loc_data["eligible"]
    total_cast = loc_data["total_cast"]
    invalid_votes = loc_data["invalid_votes"]

    parties = []
    if knesset >= 21:
        html_map = parse_cec_html_portal(knesset)
        valid_votes = sum(x["votes"] for x in html_map.values())
        if valid_votes != loc_data["valid_votes"]:
            total_cast = valid_votes + invalid_votes
        for code, item in html_map.items():
            name_en = (
                EN_NAMES_BY_KNESSET.get((knesset, code))
                or en_by_votes.get(item["votes"])
                or item["name_he"]
            )
            parties.append({
                "code": code,
                "name_en": name_en,
                "name_he": item["name_he"],
                "votes": item["votes"],
                "seats": item["seats"],
            })
    else:
        valid_votes = sum(loc_data["party_votes"].values())
        for code, votes in loc_data["party_votes"].items():
            name_he = HE_NAMES_20.get(code) or he_by_votes.get(votes) or f"רשימה [{code}]"
            name_en = (
                EN_NAMES_BY_KNESSET.get((knesset, code))
                or en_by_votes.get(votes)
                or name_he
            )
            parties.append({
                "code": code,
                "name_en": name_en,
                "name_he": name_he,
                "votes": votes,
                "seats": OFFICIAL_SEATS_20.get(code, 0),
            })

    turnout_pct = (total_cast / eligible * 100.0) if eligible else 0.0
    return {
        "eligible": eligible,
        "total_cast": total_cast,
        "invalid_votes": invalid_votes,
        "valid_votes": valid_votes,
        "turnout_pct": turnout_pct,
        "parties": parties,
        "source": "CEC/data.gov.il",
    }


def has_latin(text):
    return bool(re.search(r"[A-Za-z]", str(text)))


def build_all():
    os.makedirs(DATA_DIR, exist_ok=True)
    all_list_rows = []
    summary_rows = []

    print(
        f"{'Kn':<3} {'Date':<10} {'Thr%':>5} {'Seats':>5} {'Lists':>5} {'Pass':>4} {'Below':>5} "
        f"{'Valid':>10} {'Wasted%':>8} {'ENP(v)':>7} {'ENP(s)':>7} {'LSq':>6} {'EN%':>5}  Source"
    )
    print("-" * 106)

    for k, edate, year, threshold_pct, slug in ELECTIONS:
        rec = parse_idi_historical(k, slug) if k <= 19 else parse_modern_cec(k, slug)
        parties = sorted(rec["parties"], key=lambda x: x["votes"], reverse=True)
        total_seats = sum(p["seats"] for p in parties)
        if total_seats != 120:
            raise AssertionError(f"Knesset {k}: expected 120 seats, got {total_seats}")

        valid_votes = rec["valid_votes"]
        total_cast = rec["total_cast"]
        invalid_votes = rec["invalid_votes"]
        eligible = rec["eligible"]
        turnout_pct = rec["turnout_pct"]
        eligible = ELECTION_META.get(k, {}).get("eligible", eligible)
        turnout_pct = ELECTION_META.get(k, {}).get("turnout_pct", turnout_pct)
        check_valid_votes(k, valid_votes)

        # Quantitative indices
        vote_shares = [p["votes"] / valid_votes for p in parties]
        seat_shares = [p["seats"] / 120.0 for p in parties if p["seats"] > 0]
        enp_votes = 1.0 / sum(v * v for v in vote_shares)
        enp_seats = 1.0 / sum(s * s for s in seat_shares)
        gallagher_lsq = math.sqrt(
            0.5 * sum(((p["votes"] / valid_votes * 100.0) - (p["seats"] / 120.0 * 100.0)) ** 2 for p in parties)
        )

        passed_lists = [p for p in parties if p["seats"] > 0]
        below_lists = [p for p in parties if p["seats"] == 0]
        wasted_votes = sum(p["votes"] for p in below_lists)
        wasted_pct = wasted_votes / valid_votes * 100.0
        invalid_pct = round(invalid_votes / total_cast * 100.0, 2) if (invalid_votes is not None and total_cast) else ""

        en_cov = sum(1 for p in parties if has_latin(p["name_en"])) / len(parties) * 100.0

        for rank, p in enumerate(parties, 1):
            pct_valid = p["votes"] / valid_votes * 100.0
            pct_cast = round(p["votes"] / total_cast * 100.0, 4) if total_cast else ""
            passed = p["seats"] > 0
            if passed:
                band = "Seated"
            elif pct_valid >= max(0.5, threshold_pct * 0.4):
                band = "Near Miss"
            else:
                band = "Minor List"

            all_list_rows.append({
                "knesset": k,
                "election_date": edate,
                "year": year,
                "rank": rank,
                "ballot_code": p["code"],
                "list_name_en": p["name_en"],
                "list_name_he": p["name_he"],
                "votes": p["votes"],
                "valid_votes_total": valid_votes,
                "total_votes_cast": total_cast if total_cast is not None else "",
                "vote_share_valid_pct": round(pct_valid, 4),
                "vote_share_cast_pct": pct_cast,
                "threshold_pct": threshold_pct,
                "passed_threshold": "Yes" if passed else "No",
                "seats": p["seats"],
                "status_band": band,
            })

        summary_rows.append({
            "knesset": k,
            "election_date": edate,
            "year": year,
            "threshold_pct": threshold_pct,
            "eligible_voters": eligible if eligible else "",
            "total_votes_cast": total_cast if total_cast is not None else "",
            "turnout_pct": round(turnout_pct, 2) if turnout_pct else "",
            "valid_votes": valid_votes,
            "invalid_votes": invalid_votes if invalid_votes is not None else "",
            "invalid_share_pct": invalid_pct,
            "lists_competing": len(parties),
            "lists_passed": len(passed_lists),
            "lists_below": len(below_lists),
            "wasted_votes": wasted_votes,
            "wasted_share_pct": round(wasted_pct, 2),
            "enp_votes": round(enp_votes, 2),
            "enp_seats": round(enp_seats, 2),
            "gallagher_lsq": round(gallagher_lsq, 2),
        })

        print(
            f"{k:<3} {edate:<10} {threshold_pct:>4.2f}% {total_seats:>5} {len(parties):>5} "
            f"{len(passed_lists):>4} {len(below_lists):>5} {valid_votes:>10,} {wasted_pct:>7.2f}% "
            f"{enp_votes:>7.2f} {enp_seats:>7.2f} {gallagher_lsq:>6.2f} {en_cov:>4.0f}%  {rec['source']}"
        )

    out_lists = os.path.join(DATA_DIR, "knesset_all_lists_1949_2026.csv")
    out_summary = os.path.join(DATA_DIR, "knesset_threshold_summary_1949_2026.csv")

    with open(out_lists, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_list_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_list_rows)

    with open(out_summary, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    print("-" * 106)
    print(f"Wrote {len(all_list_rows)} list rows (26 Knessets) -> {out_lists}")
    print(f"Wrote {len(summary_rows)} election summary rows -> {out_summary}")


if __name__ == "__main__":
    build_all()
