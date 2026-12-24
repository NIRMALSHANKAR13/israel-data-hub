#!/usr/bin/env python3
"""Wave 6B: 25th Knesset Voting Blocs & Turnout Across 20 Major Cities
Fetches the official Central Elections Committee (CEC) 25th Knesset locality-level CSV
from data.gov.il, computes turnout and ideological bloc shares for the 20 major cities,
and registers `lab_cities_knesset25` (CITY, polity) in data/catalog.json.
"""

import csv
import io
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_LAB = ROOT / "data" / "lab"
CATALOG_PATH = ROOT / "data" / "catalog.json"
RAW_BASE = "https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab"
CEC_K25_URL = "https://data.gov.il/dataset/26f9fa06-fcd7-4173-8df5-65797b63e857/resource/b392b8ee-ba45-4ea0-bfed-f03a1a36e99c/download/-25-.csv"
RESOURCE_ID = "b392b8ee-ba45-4ea0-bfed-f03a1a36e99c"
DATASTORE_URL = f"https://data.gov.il/api/3/action/datastore_search?resource_id={RESOURCE_ID}&limit=2000"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/csv, */*",
    "Referer": "https://data.gov.il/",
}


def _clean_he(s):
    s = re.sub(r"['\"״׳\-–—]", " ", str(s or ""))
    return re.sub(r"\s+", " ", s).strip()

def norm_he(s):
    raw = str(s or "")
    candidates = [_clean_he(raw)]
    if any("\u0590" <= ch <= "\u05ff" for ch in raw):
        candidates.append(_clean_he(raw[::-1]))
    aliases = {
        "תל אביב": "תל אביב יפו",
        "תל אביב - יפו": "תל אביב יפו",
        "הרצלייה": "הרצליה",
        "נהרייה": "נהריה",
        "פתח תקווה": "פתח תקוה",
        "מודיעין מכבים רעות": "מודיעין מכבים רעות",
    }
    for cand in candidates:
        if cand in aliases:
            return aliases[cand]
    return candidates[0]


def decode_cec_bytes(raw):
    for enc in ("utf-8-sig", "windows-1255", "iso-8859-8"):
        try:
            text = raw.decode(enc)
            if "ישוב" in text[:400] or "כשרים" in text[:400]:
                return text, enc
        except UnicodeDecodeError:
            continue
    return raw.decode("windows-1255", errors="replace"), "windows-1255-fallback"


def to_int(val):
    s = str(val or "").strip().replace(",", "")
    try:
        return int(float(s)) if s else 0
    except ValueError:
        return 0


def main():
    rows = None
    try:
        req = urllib.request.Request(DATASTORE_URL, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        recs = payload.get("result", {}).get("records", [])
        if recs:
            hdrs = [k for k in recs[0].keys() if k != "_id"]
            rows = [hdrs] + [[str(rec.get(h, "") or "") for h in hdrs] for rec in recs]
            print(f"Loaded {len(recs):,} locality rows from data.gov.il Datastore API")
    except Exception as exc:
        print(f"Datastore API fallback ({exc}); trying direct CSV download...")

    if not rows:
        req = urllib.request.Request(CEC_K25_URL, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
        text, enc = decode_cec_bytes(raw)
        print(f"Downloaded CEC K25 CSV ({len(raw):,} bytes, encoding={enc})")
        rows = list(csv.reader(io.StringIO(text)))
    headers = [h.strip() for h in rows[0]]
    col_idx = {h: i for i, h in enumerate(headers)}

    name_col = next((i for i, h in enumerate(headers) if "שם ישוב" in h or "שם יישוב" in h), 0)
    bzb_col = next((i for i, h in enumerate(headers) if "בזב" in h), None)
    voters_col = next((i for i, h in enumerate(headers) if "מצביעים" in h), None)
    valid_col = next((i for i, h in enumerate(headers) if "כשרים" in h), None)
    if None in (bzb_col, voters_col, valid_col):
        raise RuntimeError(f"Could not locate core CEC columns in headers: {headers[:12]}")

    def sum_cols(row, codes):
        return sum(to_int(row[col_idx[c]]) for c in codes if c in col_idx and col_idx[c] < len(row))

    present_codes = [c for c in ["מחל", "ט", "שס", "ג", "פה", "כן", "ל", "אמת", "מרצ", "עם", "ום", "ד"] if c in col_idx]
    print(f"Matched party ballot columns ({len(present_codes)}/12): {present_codes}")
    if len(present_codes) < 10:
        raise RuntimeError(f"Missing expected K25 party codes. Headers: {headers}")

    cec_by_city = {}
    for r in rows[1:]:
        if len(r) <= valid_col:
            continue
        city_name = norm_he(r[name_col])
        if city_name:
            cec_by_city[city_name] = r

    ref_en_p = ROOT / "data" / "major_cities_socioeconomic_en.csv"
    ref_he_p = ROOT / "data" / "major_cities_socioeconomic_he.csv"
    with ref_en_p.open(encoding="utf-8-sig") as f:
        ref_en_cities = [r[0].strip() for r in list(csv.reader(f))[1:] if r and r[0].strip()]
    with ref_he_p.open(encoding="utf-8-sig") as f:
        ref_he_cities = [r[0].strip() for r in list(csv.reader(f))[1:] if r and r[0].strip()]

    out_en, out_he, missing = [], [], []
    for i, city_en in enumerate(ref_en_cities):
        city_he = ref_he_cities[i] if i < len(ref_he_cities) else city_en
        r = cec_by_city.get(norm_he(city_he))
        if not r and "מודיעין" in city_he:
            r = next((v for k, v in cec_by_city.items() if ("מודיעין" in k and "רעות" in k) or ("ןיעידומ" in k and "תוער" in k)), None)
        if not r:
            missing.append(city_he)
            continue
        bzb = to_int(r[bzb_col])
        voters = to_int(r[voters_col])
        valid = to_int(r[valid_col])
        if bzb <= 0 or valid <= 0:
            missing.append(city_he)
            continue

        turnout = round(voters / bzb * 100, 2)
        coalition_pct = round(sum_cols(r, ["מחל", "ט", "שס", "ג"]) / valid * 100, 2)
        center_left_pct = round(sum_cols(r, ["פה", "כן", "ל", "אמת", "מרצ"]) / valid * 100, 2)
        arab_pct = round(sum_cols(r, ["עם", "ום", "ד"]) / valid * 100, 2)
        likud_pct = round(sum_cols(r, ["מחל"]) / valid * 100, 2)
        yesh_atid_pct = round(sum_cols(r, ["פה"]) / valid * 100, 2)
        haredi_pct = round(sum_cols(r, ["שס", "ג"]) / valid * 100, 2)

        vals = [f"{x:.2f}" for x in (turnout, coalition_pct, center_left_pct, arab_pct, likud_pct, yesh_atid_pct, haredi_pct)]
        out_en.append([city_en] + vals)
        out_he.append([city_he] + vals)

    if len(out_en) < 18:
        raise RuntimeError(f"Only matched {len(out_en)}/20 cities; missing={missing}")

    en_headers = [
        "City",
        "Voter Turnout (%)",
        "Netanyahu Bloc: Likud, RZP, Shas, UTJ (%)",
        "Anti-Netanyahu Bloc incl. Yisrael Beiteinu (%)",
        "Arab Parties Bloc (%)",
        "Likud Share (%)",
        "Yesh Atid Share (%)",
        "Haredi Parties Share (%)",
    ]
    he_headers = [
        "עיר",
        "שיעור הצבעה (%)",
        "גוש נתניהו: הליכוד, הציונות הדתית, ש״ס, יהדות התורה (%)",
        "גוש המתנגדים לנתניהו, כולל ישראל ביתנו (%)",
        "מפלגות ערביות (%)",
        "הליכוד (%)",
        "יש עתיד (%)",
        "מפלגות חרדיות (%)",
    ]

    DATA_LAB.mkdir(parents=True, exist_ok=True)
    for suffix, hdrs, data_rows in [("en", en_headers, out_en), ("he", he_headers, out_he)]:
        out_p = DATA_LAB / f"lab_cities_knesset25_{suffix}.csv"
        with out_p.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(hdrs)
            w.writerows(data_rows)

    entry = {
        "id": "lab_cities_knesset25",
        "axis": "CITY",
        "domain": "polity",
        "span": f"{len(out_en)} cities",
        "en_url": f"{RAW_BASE}/lab_cities_knesset25_en.csv",
        "he_url": f"{RAW_BASE}/lab_cities_knesset25_he.csv",
        "title_en": f"Top {len(out_en)} Cities Knesset 25 Voting Blocs & Turnout",
        "title_he": f"תוצאות הבחירות לכנסת ה-25 לפי גושים — {len(out_en)} הערים הגדולות",
        "source_en": "Central Elections Committee (25th Knesset, via data.gov.il)",
        "source_he": "ועדת הבחירות המרכזית (הכנסת ה-25, via data.gov.il)",
        "series": [{"col": i, "en": en_headers[i], "he": he_headers[i]} for i in range(1, len(en_headers))],
    }

    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    ds_list = cat.get("datasets", [])
    idx = next((i for i, d in enumerate(ds_list) if d.get("id") == "lab_cities_knesset25"), None)
    if idx is not None:
        ds_list[idx] = entry
    else:
        ds_list.append(entry)
    cat["datasets"] = ds_list
    CATALOG_PATH.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    tot_ind = sum(len(d.get("series", [])) for d in ds_list)
    print(f"Built lab_cities_knesset25 ({len(out_en)} cities, missing={missing})")
    print("Sample (first 3):", out_en[:3])
    print(f"Catalog now: {len(ds_list)} datasets, {tot_ind} indicators.")


if __name__ == "__main__":
    main()
