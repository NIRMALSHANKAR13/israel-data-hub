"""Set the Locality Type column of explore_knesset_localities (English and Hebrew).

Each authority gets the first type that fits:
1. High Haredi Vote: Shas and United Torah Judaism together won at least 40% of valid votes in 2022.
2. Arab & Druze Localities: Arab, Druze, Bedouin and Circassian authorities (list kept from the table).
3. High-Immigration Towns: at least 15% of residents immigrated since 1990, from any country, in 2022
   (CBS, Local Authorities in Israel 2022, publication 1957). The list is kept from the table. It was compared
   with the CBS file for all authorities for 2021: only Tel Aviv-Yafo (14.4%) differs, and it passed 15% in 2022.
   The closest cases in the 2022 profiles are Dimona (15.1%, in) and Ma'ale Adummim (14.9%, out).
4. Everything else by official district. SUBDISTRICT holds the sub-district code of each authority in the
   government localities register: https://data.gov.il, resource 5c78e9fa-c2e2-4771-93ff-7f400a12f7ba,
   read on 25 December 2026. All 113 districts agree with the CBS file. A regional council with villages in several sub-districts gets the main one.

No vote, turnout or ballot figure is changed. Running the script again changes nothing.
"""
import csv
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent / 'data' / 'lab'
STEM = 'explore_knesset_localities'

LABELS = {
    'all': ('All Localities', 'כל הרשויות (251)'),
    'haredi': ('High Haredi Vote (≥40% in 2022)', 'הצבעה חרדית גבוהה (≥40% ב-2022)'),
    'arab': ('Arab & Druze Localities', 'רשויות ערביות ודרוזיות'),
    'immigrant': ('High-Immigration Towns (≥15% since 1990)', 'ערים עם שיעור עולים גבוה (≥15% מאז 1990)'),
    'centre': ('Other: Center, Jerusalem & Haifa', 'אחרות: מרכז, תל אביב, ירושלים וחיפה'),
    'north_south': ('Other: North & South', 'אחרות: צפון ודרום'),
    'judea_samaria': ('Other: Judea & Samaria', 'אחרות: יהודה ושומרון'),
}
# English names used before 25 December 2026
OLD = {'Haredi Localities': 'haredi', 'FSU Strongholds (≥15% 1990+ Imm.)': 'immigrant'}

SUBDISTRICT = {
    11: ["Matte Yehuda", "Mevasseret Ziyyon"],
    21: ["Zefat", "Qiryat Shemona", "Hagalil Haelyon", "Merom Hagalil", "Hazor Hagelilit", "Mevo'ot Hahermon",
         "Rosh Pinna", "Yesud Hama'ala", "Metula"],
    22: ["Tiberias", "Emeq Hayarden", "Hagalil Hatahton", "Kefar Tavor", "Migdal"],
    23: ["Emeq Yizre'el", "Hagilbo'a", "Bet She'an", "Emeq Hama'ayanot", "Megiddo", "Ramat Yishay"],
    24: ["Matte Asher", "Misgav", "Ma'ale Yosef", "Kefar Weradim"],
    29: ["Golan"],
    31: ["Qiryat Tiv'on", "Zevulun"],
    32: ["Pardes Hanna-Karkur", "Hof Hakarmel", "Zikhron Ya'aqov", "Menashe", "Binyamina-Giv'at Ada", "Allona"],
    41: ["Emeq Hefer", "Kefar Yona", "Lev Hasharon", "Qadima- Zoran", "Tel Mond", "Even Yehuda", "Hof Hasharon",
         "Pardesiyya", "Elyakhin"],
    42: ["Kefar Sava", "Rosh Haayin", "Hod Hasharon", "Derom Hasharon", "Yehud-Monoson", "Giv'at Shemu'el",
         "Ganne Tiqwa", "Kokhav Ya'ir", "Savyon"],
    43: ["Modi'in-Makkabbim-Re'ut", "Be'er Ya'aqov", "Gezer", "Hevel Modi'in", "Shoham", "Bet Dagan"],
    44: ["Yavne", "Nes Ziyyona", "Gedera", "Gan Yavne", "Qiryat Eqron", "Nahal Soreq", "Brenner", "Hevel Yavne",
         "Gan Rawe", "Gederot"],
    51: ["Herzliyya", "Ramat Hasharon", "Kefar Shemaryahu"],
    52: ["Ramat Gan", "Giv'atayim", "Qiryat Ono", "Or Yehuda"],
    53: ["Azor"],
    61: ["Qiryat Mal'akhi", "Be'er Toviyya", "Hof Ashqelon", "Lakhish", "Shafir", "Yo'av", "Sha'ar Hanegev"],
    62: ["Eshkol", "Merhavim", "Bene Shim'on", "Sedot Negev", "Yeroham", "Metar", "Ramat Negev", "Omer", "Lehavim",
         "Mizpe Ramon", "Hevel Elot", "Haarava Hatikhona", "Tamar"],
    73: ["Shomeron", "Qarne Shomeron", "Oranit", "Alfe Menashe", "Qedumim", "Elqana"],
    74: ["Matte Binyamin", "Bet El", "Bet Arye-Ofarim", "Har Adar"],
    75: ["Arvot Hayarden", "Megillot Dead Sea", "Ma'ale Efrayim"],
    76: ["Ma'ale Adummim", "Gush Ezyon"],
    77: ["Har Hevron"],
}
DISTRICT_TYPE = {1: 'centre', 2: 'north_south', 3: 'centre', 4: 'centre', 5: 'centre', 6: 'north_south', 7: 'judea_samaria'}


def read(lang):
    with open(LAB / f'{STEM}_{lang}.csv', encoding='utf-8-sig', newline='') as f:
        return list(csv.reader(f))


def assign(rows):
    """{authority: type key} from the English rows."""
    known = {en: key for key, (en, _) in LABELS.items()} | OLD
    district = {name: DISTRICT_TYPE[code // 10] for code, names in SUBDISTRICT.items() for name in names}
    haredi = {r[2]: float(r[8] or 0) for r in rows if r[0].startswith('K25')}
    current = {r[2]: known.get(r[1]) for r in rows if r[1] != LABELS['all'][0]}
    out = {}
    for name, key in current.items():
        if haredi[name] >= 40:
            out[name] = 'haredi'
        elif key in ('arab', 'immigrant'):
            out[name] = key
        elif name in district:
            out[name] = district[name]
        else:
            raise SystemExit(f'No type or district for {name}')
    return out


def main():
    en, he = read('en'), read('he')
    types = assign(en[1:])
    files = []
    for col, rows in enumerate((en, he)):
        body = []
        for r, e in zip(rows[1:], en[1:]):
            key = types[e[2]]
            r = list(r)
            r[1] = LABELS['all' if e[1] == LABELS['all'][0] else key][col]
            r[12] = r[12].rsplit(' | ', 1)[0] + ' | ' + LABELS[key][col]
            body.append(r)
        files.append([rows[0]] + body)
    # The two files list the same authorities in the same order; write only after both are ready
    for lang, rows in zip(('en', 'he'), files):
        with open(LAB / f'{STEM}_{lang}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            csv.writer(f).writerows(rows)
    counts = {LABELS[k][0]: list(types.values()).count(k) for k in LABELS if k != 'all'}
    print(f'OK {STEM}: {len(types)} authorities, {counts}')


if __name__ == '__main__':
    main()
