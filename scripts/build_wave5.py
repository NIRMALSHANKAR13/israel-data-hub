#!/usr/bin/env python3
"""Wave 5 Data Expansion for Israel Data Hub:
1. wb_governance_wgi      (YEAR, polity)  - World Bank Data360 WGI (6 governance estimates)
2. wb_arms_security_trade (YEAR, defense) - World Bank / SIPRI Arms Transfers & Armed Forces
3. wb_water_land_climate  (YEAR, climate) - World Bank Water Stress, PM2.5, Land & Forest
4. lab_cities_income_age  (CITY, economy) - 20 Major Cities Income, Median Age & Population (CBS Pub. 1955)
5. lab_cities_education   (CITY, society) - 20 Major Cities Academic Degrees & Schooling (CBS Pub. 1955)
"""

import csv
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_LAB = ROOT / "data" / "lab"
CATALOG_PATH = ROOT / "data" / "catalog.json"
RAW_BASE = "https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab"
HEADERS = {"User-Agent": "IsraelDataHubBot/1.0 (+https://github.com/NIRMALSHANKAR13/israel-data-hub)"}


def fetch_json(url, timeout=30, retries=3):
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def fetch_wb_series(code):
    url = f"https://api.worldbank.org/v2/country/ISR/indicator/{code}?format=json&per_page=100"
    payload = fetch_json(url)
    rows = payload[1] if isinstance(payload, list) and len(payload) > 1 and payload[1] else []
    out = {}
    for r in rows:
        yr = str(r.get("date", "")).strip()
        val = r.get("value")
        if yr.isdigit() and val is not None:
            out[int(yr)] = float(val)
    return out


def fetch_wgi_data360():
    url = "https://data360api.worldbank.org/data360/data?DATABASE_ID=WB_WGI&REF_AREA=ISR"
    payload = fetch_json(url, timeout=35)
    rows = payload.get("value", []) if isinstance(payload, dict) else []
    if not rows:
        raise RuntimeError("WB Data360 returned 0 rows for WB_WGI")

    breakdowns = sorted({str(r.get("COMP_BREAKDOWN_1", "")) for r in rows})
    est_tag = next((b for b in breakdowns if "EST" in b.upper()), None)
    print(f"WGI Data360 breakdowns={breakdowns} -> using '{est_tag}'")

    by_ind = {}
    for r in rows:
        ind = str(r.get("INDICATOR", "")).strip()
        yr_s = str(r.get("TIME_PERIOD", "")).strip()
        val_s = r.get("OBS_VALUE")
        cb1 = str(r.get("COMP_BREAKDOWN_1", ""))
        if not yr_s.isdigit() or val_s in (None, ""):
            continue
        if est_tag and cb1 != est_tag:
            continue
        try:
            v = float(val_s)
        except ValueError:
            continue
        if not est_tag and abs(v) > 3.0:
            continue
        by_ind.setdefault(ind, {})[int(yr_s)] = round(v, 3)

    all_vals = [v for d in by_ind.values() for v in d.values()]
    if not all_vals or max(abs(v) for v in all_vals) > 3.0:
        raise RuntimeError(f"WGI estimate filter sanity check failed (max abs={max(abs(v) for v in all_vals) if all_vals else 'none'})")
    return by_ind


def write_bilingual_csv(stem, en_headers, he_headers, rows_en, rows_he):
    DATA_LAB.mkdir(parents=True, exist_ok=True)
    for suffix, headers, rows in [("en", en_headers, rows_en), ("he", he_headers, rows_he)]:
        out_path = DATA_LAB / f"{stem}_{suffix}.csv"
        with out_path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(headers)
            w.writerows(rows)
    return f"{RAW_BASE}/{stem}_en.csv", f"{RAW_BASE}/{stem}_he.csv"


def fmt_val(v, digits=2):
    if v is None:
        return ""
    if digits == 0:
        return str(int(round(v)))
    return f"{v:.{digits}f}".rstrip("0").rstrip(".")


def build_annual_wb_dataset(ds_id, domain, title_en, title_he, source_en, source_he, specs, data_by_code):
    all_years = sorted({yr for code, *_ in specs for yr in data_by_code.get(code, {})})
    if len(all_years) < 10:
        raise RuntimeError(f"Too few years for {ds_id}: {len(all_years)}")

    en_headers = ["Year"] + [s[1] for s in specs]
    he_headers = ["שנה"] + [s[2] for s in specs]
    rows = []
    for yr in all_years:
        vals = []
        for code, _en, _he, scale, digits in specs:
            raw = data_by_code.get(code, {}).get(yr)
            vals.append(fmt_val(raw * scale, digits) if raw is not None else "")
        if any(v != "" for v in vals):
            rows.append([str(yr)] + vals)

    en_url, he_url = write_bilingual_csv(ds_id, en_headers, he_headers, rows, rows)
    span = f"{rows[0][0]}\u2013{rows[-1][0]}"
    return {
        "id": ds_id,
        "axis": "YEAR",
        "domain": domain,
        "span": span,
        "en_url": en_url,
        "he_url": he_url,
        "title_en": title_en,
        "title_he": title_he,
        "source_en": source_en,
        "source_he": source_he,
        "series": [
            {"col": i + 1, "en": s[1], "he": s[2]}
            for i, s in enumerate(specs)
        ],
    }, rows


def norm_city_en(s):
    low = re.sub(r"['\"״׳\-–—]", " ", str(s or "").lower())
    low = re.sub(r"\s+", " ", low).strip()
    aliases = {
        "tel aviv": "tel aviv yafo",
        "kefar sava": "kfar saba",
        "petah tiqwa": "petah tikva",
        "petah tiqva": "petah tikva",
        "be er sheva": "beer sheva",
        "beersheba": "beer sheva",
        "rishon leziyyon": "rishon lezion",
        "bene beraq": "bnei brak",
        "modi in makkabbim re ut": "modiin maccabim reut",
        "modi in maccabim re ut": "modiin maccabim reut",
        "modiin maccabim reut": "modiin maccabim reut",
        "modi in": "modiin maccabim reut",
        "bet shemesh": "beit shemesh",
        "herzliyya": "herzliya",
        "ashqelon": "ashkelon",
        "nahariyya": "nahariya",
        "ra anana": "raanana",
    }
    return aliases.get(low, low)


def norm_city_he(s):
    low = re.sub(r"['\"״׳\-–—]", " ", str(s or ""))
    low = re.sub(r"\s+", " ", low).strip()
    aliases = {
        "תל אביב": "תל אביב יפו",
        "הרצלייה": "הרצליה",
        "נהרייה": "נהריה",
    }
    return aliases.get(low, low)


def build_city_datasets():
    ref_en_p = ROOT / "data" / "major_cities_socioeconomic_en.csv"
    ref_he_p = ROOT / "data" / "major_cities_socioeconomic_he.csv"
    loc_en_p = DATA_LAB / "explore_localities_255_en.csv"
    loc_he_p = DATA_LAB / "explore_localities_255_he.csv"

    for p in (ref_en_p, ref_he_p, loc_en_p, loc_he_p):
        if not p.exists():
            raise RuntimeError(f"Missing required source file: {p}")

    with ref_en_p.open(encoding="utf-8-sig") as f:
        ref_en_cities = [r[0].strip() for r in list(csv.reader(f))[1:] if r and r[0].strip()]
    with ref_he_p.open(encoding="utf-8-sig") as f:
        ref_he_cities = [r[0].strip() for r in list(csv.reader(f))[1:] if r and r[0].strip()]

    loc_en_map = {}
    with loc_en_p.open(encoding="utf-8-sig") as f:
        for r in list(csv.reader(f))[1:]:
            if len(r) >= 8 and r[0].strip() == "All 255 Localities" and r[1].strip() == "All Municipal Types":
                loc_en_map[norm_city_en(r[2])] = r

    loc_he_map = {}
    with loc_he_p.open(encoding="utf-8-sig") as f:
        for r in list(csv.reader(f))[1:]:
            if len(r) >= 8 and r[0].strip() == "כל 255 הרשויות" and r[1].strip() == "כל סוגי הרשויות":
                loc_he_map[norm_city_he(r[2])] = r

    inc_en, inc_he, edu_en, edu_he = [], [], [], []
    missing_en, missing_he = [], []

    for i, city_en in enumerate(ref_en_cities):
        city_he = ref_he_cities[i] if i < len(ref_he_cities) else city_en
        row_en = loc_en_map.get(norm_city_en(city_en))
        row_he = loc_he_map.get(norm_city_he(city_he))
        if not row_en and row_he:
            row_en = row_he
        elif not row_he and row_en:
            row_he = row_en
        if not row_en:
            missing_en.append(city_en)
            continue

        inc_en.append([city_en, row_en[4].strip(), row_en[7].strip(), row_en[3].strip()])
        inc_he.append([city_he, row_he[4].strip(), row_he[7].strip(), row_he[3].strip()])
        edu_en.append([city_en, row_en[5].strip(), row_en[6].strip()])
        edu_he.append([city_he, row_he[5].strip(), row_he[6].strip()])

    if len(inc_en) < 18:
        raise RuntimeError(f"Only matched {len(inc_en)}/{len(ref_en_cities)} cities (missing EN: {missing_en})")

    span_en = f"{len(inc_en)} cities"
    inc_en_url, inc_he_url = write_bilingual_csv(
        "lab_cities_income_age",
        ["City", "Avg. Monthly Income Per Capita (NIS)", "Median Age (Years)", "Population"],
        ["עיר", 'הכנסה חודשית ממוצעת לנפש (ש"ח)', "גיל חציוני (שנים)", "אוכלוסייה"],
        inc_en,
        inc_he,
    )
    edu_en_url, edu_he_url = write_bilingual_csv(
        "lab_cities_education",
        ["City", "Academic Degree Holders (%)", "Avg. Years of Schooling"],
        ["עיר", "בעלי תואר אקדמי (%)", "שנות לימוד ממוצעות"],
        edu_en,
        edu_he,
    )

    ds_inc = {
        "id": "lab_cities_income_age",
        "axis": "CITY",
        "domain": "economy",
        "span": span_en,
        "en_url": inc_en_url,
        "he_url": inc_he_url,
        "title_en": f"Top {len(inc_en)} Cities Income & Age Profile",
        "title_he": f"הכנסה וגיל חציוני — {len(inc_en)} הערים הגדולות",
        "source_en": "Israel Central Bureau of Statistics (CBS Pub. 1955)",
        "source_he": 'הלשכה המרכזית לסטטיסטיקה (למ"ס, פרסום 1955)',
        "series": [
            {"col": 1, "en": "Avg. Monthly Income Per Capita (NIS)", "he": 'הכנסה חודשית ממוצעת לנפש (ש"ח)'},
            {"col": 2, "en": "Median Age (Years)", "he": "גיל חציוני (שנים)"},
            {"col": 3, "en": "Population", "he": "אוכלוסייה"},
        ],
    }
    ds_edu = {
        "id": "lab_cities_education",
        "axis": "CITY",
        "domain": "society",
        "span": span_en,
        "en_url": edu_en_url,
        "he_url": edu_he_url,
        "title_en": f"Top {len(inc_en)} Cities Educational Attainment",
        "title_he": f"השכלה אקדמית ושנות לימוד — {len(inc_en)} הערים הגדולות",
        "source_en": "Israel Central Bureau of Statistics (CBS Pub. 1955)",
        "source_he": 'הלשכה המרכזית לסטטיסטיקה (למ"ס, פרסום 1955)',
        "series": [
            {"col": 1, "en": "Academic Degree Holders (%)", "he": "בעלי תואר אקדמי (%)"},
            {"col": 2, "en": "Avg. Years of Schooling", "he": "שנות לימוד ממוצעות"},
        ],
    }
    return [ds_inc, ds_edu], missing_en, missing_he


def upsert_catalog(new_entries):
    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    ds_list = cat.get("datasets", [])
    idx_by_id = {d["id"]: i for i, d in enumerate(ds_list) if isinstance(d, dict) and d.get("id")}
    for entry in new_entries:
        did = entry["id"]
        if did in idx_by_id:
            ds_list[idx_by_id[did]] = entry
        else:
            ds_list.append(entry)
            idx_by_id[did] = len(ds_list) - 1
    cat["datasets"] = ds_list
    CATALOG_PATH.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    entries = []

    # 1. WGI Annual Governance (Data360)
    wgi_data = fetch_wgi_data360()
    wgi_specs = [
        ("GOV_WGI_RL", "Rule of Law (Estimate, -2.5 to +2.5)", "שלטון החוק (אומדן, 2.5− עד 2.5+)", 1.0, 3),
        ("GOV_WGI_PV", "Political Stability & Absence of Violence", "יציבות פוליטית והיעדר אלימות", 1.0, 3),
        ("GOV_WGI_GE", "Government Effectiveness", "אפקטיביות הממשל", 1.0, 3),
        ("GOV_WGI_VA", "Voice & Accountability", "חופש ביטוי ואחריותיות", 1.0, 3),
        ("GOV_WGI_RQ", "Regulatory Quality", "איכות הרגולציה", 1.0, 3),
        ("GOV_WGI_CC", "Control of Corruption", "שליטה בשחיתות", 1.0, 3),
    ]
    wgi_entry, wgi_rows = build_annual_wb_dataset(
        "wb_governance_wgi", "polity",
        "Governance & Institutional Quality (WGI)", "איכות ממשל ומוסדות (מדדי WGI)",
        "World Bank Worldwide Governance Indicators (WGI)", "הבנק העולמי — מדדי ממשל עולמיים (WGI)",
        wgi_specs, wgi_data,
    )
    entries.append(wgi_entry)
    print(f"Built wb_governance_wgi: {len(wgi_rows)} years ({wgi_entry['span']}) | latest={wgi_rows[-1]}")

    # 2. Defense: SIPRI Arms Transfers & Armed Forces
    def_codes = ["MS.MIL.MPRT.KD", "MS.MIL.XPRT.KD", "MS.MIL.TOTL.P1"]
    def_data = {c: fetch_wb_series(c) for c in def_codes}
    def_specs = [
        ("MS.MIL.MPRT.KD", "Arms Imports (SIPRI TIV, Millions)", "יבוא נשק (מדד SIPRI TIV, מיליונים)", 1e-6, 1),
        ("MS.MIL.XPRT.KD", "Arms Exports (SIPRI TIV, Millions)", "יצוא נשק (מדד SIPRI TIV, מיליונים)", 1e-6, 1),
        ("MS.MIL.TOTL.P1", "Armed Forces Personnel (Total)", "כוחות מזוינים (סה״כ)", 1.0, 0),
    ]
    def_entry, def_rows = build_annual_wb_dataset(
        "wb_arms_security_trade", "defense",
        "Arms Transfers & Armed Forces Personnel", "סחר בנשק וכוח אדם צבאי (SIPRI)",
        "World Bank / SIPRI", "הבנק העולמי / SIPRI",
        def_specs, def_data,
    )
    entries.append(def_entry)
    print(f"Built wb_arms_security_trade: {len(def_rows)} years ({def_entry['span']}) | latest={def_rows[-1]}")

    # 3. Climate: Water Stress, Air Pollution, Land & Forest
    clim_codes = ["ER.H2O.FWST.ZS", "EN.ATM.PM25.MC.M3", "AG.LND.AGRI.ZS", "AG.LND.FRST.ZS"]
    clim_data = {c: fetch_wb_series(c) for c in clim_codes}
    clim_specs = [
        ("ER.H2O.FWST.ZS", "Freshwater Stress (% Available Resources)", "עומס מים מתוקים (% מהמשאבים)", 1.0, 1),
        ("EN.ATM.PM25.MC.M3", "PM2.5 Air Pollution (µg/m³)", "זיהום אוויר PM2.5 (מק״ג/מ״ק)", 1.0, 2),
        ("AG.LND.AGRI.ZS", "Agricultural Land (% of Land Area)", "שטח חקלאי (% משטח המדינה)", 1.0, 2),
        ("AG.LND.FRST.ZS", "Forest Area (% of Land Area)", "שטח יערות (% משטח המדינה)", 1.0, 2),
    ]
    clim_entry, clim_rows = build_annual_wb_dataset(
        "wb_water_land_climate", "climate",
        "Water Stress, Air Quality & Land Use", "עומס מים, איכות אוויר ושימושי קרקע",
        "World Bank / FAO / WHO", "הבנק העולמי / FAO / ארגון הבריאות העולמי",
        clim_specs, clim_data,
    )
    entries.append(clim_entry)
    print(f"Built wb_water_land_climate: {len(clim_rows)} years ({clim_entry['span']}) | latest={clim_rows[-1]}")

    # 4 & 5. Major Cities (CITY axis) derived from CBS Pub. 1955 localities table
    city_entries, miss_en, miss_he = build_city_datasets()
    entries.extend(city_entries)
    print(f"Built {len(city_entries)} CITY datasets ({city_entries[0]['span']}); unmatched EN={miss_en}, HE={miss_he}")

    upsert_catalog(entries)
    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    tot_ind = sum(len(d.get("series", [])) for d in cat.get("datasets", []))
    print(f"Catalog updated -> {len(cat['datasets'])} datasets, {tot_ind} indicators total.")


if __name__ == "__main__":
    main()
