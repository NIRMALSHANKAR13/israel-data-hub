#!/usr/bin/env python3
"""
Build the table of every contesting list, and the threshold summary, for the
20th-26th Knesset elections (2015-2026).

Sources:
  - 20th-21st Knesset (2015-2019 Apr): data.gov.il CKAN Datastore JSON API
  - 22nd-26th Knesset (2019 Sep-2026): CEC media{22..26} expc.csv & votes{21..26}
  - English names: this project's own, from the committee's Hebrew names

Results before 2015 are not included: the only complete source used for them, the
Israel Democracy Institute, has not given permission to republish its tables.
The file names still say 1949_2026 so that existing links keep working.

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
from official_overrides import ELECTION_META

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
    )
}
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# (knesset, election_date, year, threshold_pct)
ELECTIONS = [
    (20, "2015-03-17", 2015, 3.25),
    (21, "2019-04-09", 2019, 3.25),
    (22, "2019-09-17", 2019, 3.25),
    (23, "2020-03-02", 2020, 3.25),
    (24, "2021-03-23", 2021, 3.25),
    (25, "2022-11-01", 2022, 3.25),
    (26, "2026-10-27", 2026, 3.25),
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
    # Lists that won no seats, translated or transliterated from the committee's Hebrew names
    (20, "ע"): "The Arab List",
    (20, "רק"): "The Greens",
    (20, "ףץ"): "Kulanu Haverim (We Are All Friends)",
    (20, "נז"): "U'Bizchutan - Haredi Women Making Change",
    (20, "יץ"): "Hope for Change",
    (20, "ף"): "Pirate Party of Israel",
    (20, "נץ"): "Perah (Flower)",
    (20, "זץ"): "The People's Team (Temporary)",
    (20, "ני"): "Or (Light)",
    (20, "י"): "Renting with Dignity",
    (20, "ז"): "Economy Party",
    (20, "זך"): "Democratura Party",
    (20, "יז"): "Social Leadership",
    (21, "ן"): "Betach - Social Security",
    (21, "ר"): "The Arab List",
    (21, "צק"): "Social Justice",
    (21, "נץ"): "Magen (Gal Hirsch)",
    (21, "ק"): "Justice for All",
    (21, "זץ"): "Tzomet (Oren Hazan)",
    (21, "י"): "Yashar - True Democracy",
    (21, "נז"): "Our Rights in Our Voice",
    (21, "זי"): "Senior Citizens Party",
    (21, "קף"): "All Israel Are Brothers - Action for Israel",
    (21, "ףז"): "Pirate Party of Israel",
    (21, "ףי"): "Simply Love",
    (21, "קי"): "Our Land of Israel",
    (21, "ףץ"): "Na Nach - National List",
    (21, "קן"): "From the Beginning (Mehatchala)",
    (21, "ךק"): "Hope for Change",
    (21, "ץ"): "Green Economy - One State",
    (21, "ףך"): "Education",
    (21, "יץ"): "Responsibility to the Founders",
    (21, "ןך"): "Human Dignity",
    (21, "ףנ"): "Equals (Shavim)",
    (21, "ןנ"): "Social Leadership",
    (21, "ץי"): "Ani VeAta - Israeli People's Party",
    (21, "יז"): "The Bible Bloc (Gush HaTanachi)",
    (21, "ין"): "Union of the Sons of the Covenant",
    (21, "זך"): "Brit Olam (Eternal Covenant)",
    (22, "זץ"): "Tzomet",
    (22, "כי"): "Popular Unity (Al-Wahda al-Sha'abiya)",
    (22, "יז"): "Red and White",
    (22, "צ"): "Justice (Avi Yalou)",
    (22, "רק"): "The Secular Right (Ron Kobi)",
    (22, "נך"): "Dignity and Equality",
    (22, "ק"): "Our Rights in Our Voice",
    (22, "ףז"): "Pirate Party of Israel",
    (22, "ז"): "Economic Power",
    (22, "נ"): "Mitkademet (Progressing)",
    (22, "קץ"): "Kama - Advancing the Status of the Individual",
    (22, "קך"): "New Order (Constitution & Personal Elections)",
    (22, "זכ"): "Democratura Party",
    (22, "צן"): "Tzafon (North)",
    (22, "ינ"): "Christian Liberal Movement",
    (22, "ץ"): "Da'am - Green Economy, One State",
    (22, "יף"): "Human Dignity",
    (22, "יק"): "The Bible Bloc (Gush HaTanachi)",
    (22, "י"): "Social Leadership",
    (23, "ז"): "Liberal-Economic Power",
    (23, "נ"): "Voice of Women (Kol HaNashim)",
    (23, "ףז"): "Pirate Party of Israel",
    (23, "קץ"): "Just Law (Mishpat Tzedek)",
    (23, "ק"): "Israelist - Our Rights in Our Voice",
    (23, "כן"): "Ani VeAta - Israeli People's Party",
    (23, "ינ"): "Union of the Covenant and Partnership",
    (23, "קך"): "New Order (Constitution & Personal Elections)",
    (23, "נז"): "Power to Influence",
    (23, "נק"): "Mitkademet (Progressing)",
    (23, "ץ"): "Da'am - Green Economy, One State",
    (23, "כ"): "The Jewish Heart",
    (23, "קי"): "Shema",
    (23, "יק"): "The Bible Bloc (Gush HaTanachi)",
    (23, "ני"): "Kama - Advancing the Status of the Individual",
    (23, "יז"): "Red and White",
    (23, "י"): "The Vision (HaHazon)",
    (23, "יר"): "Social Leadership",
    (23, "יף"): "Human Dignity",
    (23, "זך"): "Action for Israel",
    (24, "ר"): "Rapeh - Only Health (Aryeh Avni)",
    (24, "ףז"): "Pirate Party of Israel",
    (24, "כך"): "Ani VeAta - Israeli People's Party",
    (24, "רנ"): "Hope for Change",
    (24, "י"): "HaMapatz HaHevrati - Pensioners",
    (24, "קץ"): "Just Law (Mishpat Tzedek)",
    (24, "זץ"): "Tzomet",
    (24, "רף"): "Am Shalem",
    (24, "קך"): "New Order (Constitution & Personal Elections)",
    (24, "נ"): "Kama - Advancing the Status of the Individual",
    (24, "ק"): "The Impossible Is Possible",
    (24, "כ"): "The Jewish Heart",
    (24, "צי"): "Atzmenu - Independents and Liberals",
    (24, "יק"): "The Bible Bloc (Gush HaTanachi)",
    (24, "ני"): "New World (Yoram Edri)",
    (24, "ינ"): "Partnership Covenant for National Unity",
    (24, "ז"): "The Israelis",
    (24, "קי"): "Shema",
    (24, "ץ"): "Da'am - Green Economy, One State",
    (24, "יר"): "Social Leadership",
    (24, "צכ"): "Ma'an (Together) - For a New Era",
    (24, "צף"): "Hetz (Arrow)",
    (24, "נר"): "Anachnu (We)",
    (24, "יף"): "Human Dignity",
    (25, "קץ"): "With Courage for You",
    (25, "צ"): "Burning Youth (Tze'irim Bo'arim)",
    (25, "ף"): "Pirate Party of Israel",
    (25, "ק"): "Voice of the Environment and Animals",
    (25, "ת"): "Knowledge of Good and Evil & Covenant of Abraham's Tribe - Ale Yarok",
    (25, "ני"): "Nativ - We Will Always Live Together with Dignity",
    (25, "קנ"): "Every Vote Counts",
    (25, "נק"): "Yesh Kivun (There Is a Direction)",
    (25, "י"): "Free Democratic Israel",
    (25, "קך"): "New Order for Senior Citizens",
    (25, "נץ"): "The New Independents",
    (25, "ץ"): "Social Leadership",
    (25, "רז"): "Thirty-Forty List",
    (25, "ך"): "Ani VeAta - Israeli People's Party",
    (25, "ז"): "Shachar - Social Power",
    (25, "קי"): "The Jewish Heart",
    (25, "יק"): "The Bible Bloc (Gush HaTanachi)",
    (25, "נז"): "Human Dignity",
    (25, "נר"): "Anachnu (We)",
    (25, "זץ"): "Tzomet",
    (25, "יץ"): "Tzav HaSha'a (Order of the Hour)",
    (25, "נף"): "Shema",
    (25, "ינ"): "Union of the Sons of the Covenant",
    (25, "זך"): "Kama - Advancing the Status of the Individual",
    (25, "זנ"): "Power to Influence",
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


def parse_page(url):
    html = fetch_bytes(url).decode("utf-8", errors="ignore")
    p = PageParser()
    p.feed(html)
    return p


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
    p = parse_page(f"https://votes{knesset}.bechirot.gov.il/")
    by_code = {}
    for row in p.rows:
        if len(row) >= 5 and "%" in row[3]:
            name_he, code, seats, votes = row[0].strip(), row[1].strip(), to_int(row[2]), to_int(row[4])
            if code and code not in by_code and (votes > 0 or seats > 0):
                by_code[code] = {"code": code, "name_he": name_he, "seats": seats, "votes": votes}
    if not by_code:
        raise ValueError(f"No party rows parsed for Knesset {knesset}")
    return by_code


def parse_cec(knesset, hebrew_names):
    if knesset in DATAGOV_RESOURCE_IDS:
        loc_data = parse_datagov_datastore(DATAGOV_RESOURCE_IDS[knesset])
    else:
        loc_data = parse_locality_csv(fetch_bytes(f"https://media{knesset}.bechirot.gov.il/files/expc.csv"))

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
            name_en = EN_NAMES_BY_KNESSET.get((knesset, code), item["name_he"])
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
            name_he = HE_NAMES_20.get(code) or hebrew_names.get((knesset, code)) or f"רשימה [{code}]"
            name_en = EN_NAMES_BY_KNESSET.get((knesset, code), name_he)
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


def published_hebrew_names():
    """The 2015 file has ballot codes only, so the names of its small lists are kept from the published table."""
    path = os.path.join(DATA_DIR, "knesset_all_lists_1949_2026.csv")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {(int(r["knesset"]), r["ballot_code"]): r["list_name_he"] for r in csv.DictReader(f)}


def build_all():
    os.makedirs(DATA_DIR, exist_ok=True)
    hebrew_names = published_hebrew_names()
    all_list_rows = []
    summary_rows = []

    print(
        f"{'Kn':<3} {'Date':<10} {'Thr%':>5} {'Seats':>5} {'Lists':>5} {'Pass':>4} {'Below':>5} "
        f"{'Valid':>10} {'Wasted%':>8} {'ENP(v)':>7} {'ENP(s)':>7} {'LSq':>6} {'EN%':>5}  Source"
    )
    print("-" * 106)

    for k, edate, year, threshold_pct in ELECTIONS:
        rec = parse_cec(k, hebrew_names)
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
    print(f"Wrote {len(all_list_rows)} list rows ({len(summary_rows)} elections) -> {out_lists}")
    print(f"Wrote {len(summary_rows)} election summary rows -> {out_summary}")


if __name__ == "__main__":
    build_all()
