from pathlib import Path
import csv, openpyxl

RAW = Path('raw')
OUT = Path('data')
OUT.mkdir(exist_ok=True)

def load_ws(filename):
    matches = [p for p in RAW.rglob(filename) if not p.name.startswith('._') and '__MACOSX' not in p.parts]
    if not matches:
        raise FileNotFoundError(f"Could not find {filename} inside {RAW.resolve()}")
    wb = openpyxl.load_workbook(matches[0], data_only=True)
    return wb[wb.sheetnames[0]]

def write_bilingual(stem, en_header, he_header, rows):
    for suffix, header in [('en', en_header), ('he', he_header)]:
        path = OUT / f'{stem}_{suffix}.csv'
        with open(path, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
    print(f"OK {stem}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]})")

# 1. Annual Emigration & Returns (2010–2025) — t2.xlsx + CBS Release 404/2026
ws2 = load_ws('t2.xlsx')
annual = []
for r in ws2.iter_rows(min_row=5, values_only=True):
    if r[0] is None:
        continue
    yr, dep, ret = str(int(r[0])), int(round(r[1])), int(round(r[4]))
    annual.append([yr, dep, ret, ret - dep])
annual.append(['2025', 69489, 18798, 18798 - 69489])
write_bilingual(
    'emigration',
    ['Year', 'Departing Israelis', 'Returning Israelis', 'Net Israeli Balance'],
    ['שנה', 'ישראלים יוצאים', 'ישראלים חוזרים', 'מאזן הגירה (חוזרים פחות יוצאים)'],
    annual
)

# 2. Monthly Emigration & Returns (Jan 2010 – Sep 2025) — t11.xlsx
ws11 = load_ws('t11.xlsx')
dep_m, ret_m = {}, {}
for r in ws11.iter_rows(min_row=7, max_row=22, values_only=True):
    if r[0] is None:
        continue
    yr = int(r[0])
    for m in range(1, 13):
        if r[m] is not None:
            dep_m[f'{yr}-{m:02d}'] = int(round(r[m]))
for r in ws11.iter_rows(min_row=28, max_row=43, values_only=True):
    if r[0] is None:
        continue
    yr = int(r[0])
    for m in range(1, 13):
        if r[m] is not None:
            ret_m[f'{yr}-{m:02d}'] = int(round(r[m]))
monthly = []
for ym in sorted(dep_m.keys()):
    d, rt = dep_m[ym], ret_m.get(ym, '')
    net = (rt - d) if isinstance(rt, int) else ''
    monthly.append([ym, d, rt, net])
write_bilingual(
    'emigration_monthly',
    ['Month', 'Departing Israelis', 'Returning Israelis', 'Net Monthly Balance'],
    ['חודש', 'ישראלים יוצאים', 'ישראלים חוזרים', 'מאזן חודשי'],
    monthly
)

# 3. Emigration by Country of Birth (2010–2024, Jews & Others) — t8.xlsx
ws8 = load_ws('t8.xlsx')
years8 = [str(int(c)) for c in list(ws8.iter_rows(min_row=5, max_row=5, values_only=True))[0][1:16]]
s8 = {}
for r in ws8.iter_rows(min_row=8, max_row=13, values_only=True):
    s8[str(r[0]).strip()] = [int(round(c)) for c in r[1:16]]
origin = [
    [yr, s8['ישראל'][i], s8['בריה"מ לשעבר*'][i], s8['רוסיה'][i], s8['אוקראינה'][i], s8['ארצות הברית'][i], s8['צרפת'][i]]
    for i, yr in enumerate(years8)
]
write_bilingual(
    'emigration_origin',
    ['Year', 'Israel-Born', 'Former USSR (Total)', 'Russia', 'Ukraine', 'United States', 'France'],
    ['שנה', 'ילידי ישראל', 'בריה"מ לשעבר (סה"כ)', 'רוסיה', 'אוקראינה', 'ארצות הברית', 'צרפת'],
    origin
)

# 4. Recent Olim Re-Emigration vs. Israel-Born (2010–2024, Jews & Others) — t7.xlsx + t9.xlsx
ws7 = load_ws('t7.xlsx')
ws9 = load_ws('t9.xlsx')
retention = []
for i in range(15):
    r7 = list(ws7.iter_rows(min_row=5 + i, max_row=5 + i, values_only=True))[0]
    r9 = list(ws9.iter_rows(min_row=7 + i, max_row=7 + i, values_only=True))[0]
    yr = str(int(r7[0]))
    il_born = int(round(r7[2]))
    fb_total = int(round(r7[3]))
    recent_5y = int(round(r9[2]))
    retention.append([yr, il_born, fb_total - recent_5y, recent_5y])
write_bilingual(
    'emigration_retention',
    ['Year', 'Israel-Born', 'Veteran Foreign-Born (5+ Yrs)', 'Recent Olim (Arrived <5 Yrs)'],
    ['שנה', 'ילידי ישראל', 'ילידי חו"ל ותיקים (5+ שנים)', 'עולים חדשים (עלו ב-5 השנים האחרונות)'],
    retention
)

# 5. Education & "Brain Drain" (2010–2023, Ages 25–64, %) — t10.xlsx
ws10 = load_ws('t10.xlsx')
education = []
for r in ws10.iter_rows(min_row=6, max_row=19, values_only=True):
    yr = str(int(r[0]))
    dep_acad = round((r[1] + r[2] + r[3]) * 100, 1)
    ret_acad = round((r[5] + r[6] + r[7]) * 100, 1)
    education.append([yr, dep_acad, ret_acad, round(r[3] * 100, 1), round(r[2] * 100, 1), round(r[1] * 100, 1)])
write_bilingual(
    'emigration_education',
    ['Year', 'Departing: Academic Degree (%)', 'Returning: Academic Degree (%)', 'Departing: Bachelor (%)', 'Departing: Master (%)', 'Departing: PhD (%)'],
    ['שנה', 'יוצאים: תואר אקדמי (%)', 'חוזרים: תואר אקדמי (%)', 'יוצאים: תואר ראשון (%)', 'יוצאים: תואר שני (%)', 'יוצאים: תואר שלישי (%)'],
    education
)

# 6. Top Cities Share of Departures (2010–2024, %) — t6.xlsx
ws6 = load_ws('t6.xlsx')
years6 = [str(int(c)) for c in list(ws6.iter_rows(min_row=5, max_row=5, values_only=True))[0][1:16]]
s6 = {str(r[0]).strip(): [round(c * 100, 2) for c in r[1:16]] for r in ws6.iter_rows(min_row=7, max_row=18, values_only=True)}
cities = [
    [yr, s6['תל אביב-יפו'][i], s6['ירושלים'][i], s6['חיפה'][i], s6['נתניה'][i], s6['בת ים'][i], s6['אשדוד'][i]]
    for i, yr in enumerate(years6)
]
write_bilingual(
    'emigration_cities',
    ['Year', 'Tel Aviv-Yafo (%)', 'Jerusalem (%)', 'Haifa (%)', 'Netanya (%)', 'Bat Yam (%)', 'Ashdod (%)'],
    ['שנה', 'תל אביב-יפו (%)', 'ירושלים (%)', 'חיפה (%)', 'נתניה (%)', 'בת ים (%)', 'אשדוד (%)'],
    cities
)
