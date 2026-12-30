"""Seats and votes of the lists that entered the Knesset, 2015-2026: data/knesset_all_elections_{en,he}.csv.

Reads data/knesset_all_lists_1949_2026.csv (Central Elections Committee and data.gov.il); no network.
Afterwards run build_knesset_blocs.py and add_bloc_breakdown.py.
"""
import csv
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
ELECTIONS = {
    20: ('20th Knesset (Mar 2015)', 'הכנסת ה-20 (מרץ 2015)'),
    21: ('21st Knesset (Apr 2019)', 'הכנסת ה-21 (אפר׳ 2019)'),
    22: ('22nd Knesset (Sep 2019)', 'הכנסת ה-22 (ספט׳ 2019)'),
    23: ('23rd Knesset (Mar 2020)', 'הכנסת ה-23 (מרץ 2020)'),
    24: ('24th Knesset (Mar 2021)', 'הכנסת ה-24 (מרץ 2021)'),
    25: ('25th Knesset (Nov 2022)', 'הכנסת ה-25 (נוב׳ 2022)'),
    26: ('26th Knesset (Oct 2026)', 'הכנסת ה-26 (אוק׳ 2026)'),
}
# Name in the full table: (short English name, short Hebrew name). One party keeps one name in every election.
NAMES = {
    'Likud': ('Likud', 'הליכוד'),
    'Zionist Union': ('Zionist Union', 'המחנה הציוני'),
    'Joint List': ('Joint List', 'הרשימה המשותפת'),
    'Yesh Atid': ('Yesh Atid', 'יש עתיד'),
    'Kulanu': ('Kulanu', 'כולנו'),
    'The Jewish Home': ('The Jewish Home', 'הבית היהודי'),
    'Shas': ('Shas', 'ש"ס'),
    'Yisrael Beiteinu': ('Yisrael Beiteinu', 'ישראל ביתנו'),
    'United Torah Judaism': ('United Torah Judaism', 'יהדות התורה'),
    'Meretz': ('Meretz', 'מרצ'),
    'Blue and White': ('Blue and White', 'כחול לבן'),
    "Hadash - Ta'al": ("Hadash - Ta'al", 'חד"ש-תע"ל'),
    'Labor': ('Labor', 'העבודה'),
    'Union of Right-Wing Parties': ('Union of Right-Wing Parties', 'איחוד מפלגות הימין'),
    "Ra'am - Balad": ("Ra'am - Balad", 'רע"ם-בל"ד'),
    'Yamina': ('Yamina', 'ימינה'),
    'Labor - Gesher': ('Labor - Gesher', 'העבודה-גשר'),
    'Democratic Union': ('Democratic Union', 'המחנה הדמוקרטי'),
    'Labor - Gesher - Meretz': ('Labor - Gesher - Meretz', 'העבודה-גשר-מרצ'),
    'Religious Zionism': ('Religious Zionism', 'הציונות הדתית'),
    'New Hope': ('New Hope', 'תקווה חדשה'),
    "Ra'am (United Arab List)": ("United Arab List (Ra'am)", 'רע"ם'),
    'Religious Zionism - Otzma Yehudit': ('Religious Zionism & Otzma Yehudit', 'הציונות הדתית ועוצמה יהודית'),
    'National Unity': ('National Unity', 'המחנה הממלכתי'),
    'Yashar! (Gadi Eisenkot)': ('Yashar!', 'ישר!'),
    'Beyachad / Together (Naftali Bennett)': ("Be'Yahad (Together)", 'ביחד'),
    'The Democrats': ('The Democrats', 'הדמוקרטים'),
    'Otzma Yehudit': ('Otzma Yehudit', 'עוצמה יהודית'),
    'Religious Zionism - Zehut': ('Religious Zionism & Zehut', 'הציונות הדתית וזהות'),
}


def main():
    with open(DATA / 'knesset_all_lists_1949_2026.csv', encoding='utf-8-sig', newline='') as f:
        lists = [r for r in csv.DictReader(f) if int(r['seats']) > 0]
    lists.sort(key=lambda r: (-int(r['knesset']), -int(r['seats']), -int(r['votes'])))
    en, he = [], []
    for r in lists:
        numbers = [int(r['seats']), round(float(r['vote_share_valid_pct']), 2), round(int(r['votes']) / 1000, 2)]
        election, name = ELECTIONS[int(r['knesset'])], NAMES[r['list_name_en']]
        en.append([election[0], name[0], *numbers])
        he.append([election[1], name[1], *numbers])
    for lang, header, rows in (
        ('en', ['Election', 'List', 'Seats (of 120)', 'Vote Share (%)', 'Valid Votes (Thousands)'], en),
        ('he', ['בחירות', 'רשימה', 'מנדטים (מתוך 120)', 'שיעור הקולות (%)', 'קולות כשרים (אלפים)'], he),
    ):
        with open(DATA / f'knesset_all_elections_{lang}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f'OK knesset_all_elections: {len(en)} rows, {len({r[0] for r in en})} elections')


if __name__ == '__main__':
    main()
