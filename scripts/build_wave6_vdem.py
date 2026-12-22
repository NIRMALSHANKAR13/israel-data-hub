#!/usr/bin/env python3
"""Wave 6A: V-Dem Democracy & Executive Constraints Indices for Israel (1948-2025)
Fetches official V-Dem v16 series mirrored by Our World in Data (full CSVs) and
registers `vdem_democracy_israel` (YEAR, polity) in data/catalog.json.
"""

import csv
import io
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_LAB = ROOT / "data" / "lab"
CATALOG_PATH = ROOT / "data" / "catalog.json"
RAW_BASE = "https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data/lab"
HEADERS = {"User-Agent": "IsraelDataHubBot/1.0 (+https://github.com/NIRMALSHANKAR13/israel-data-hub)"}

VDEM_SPECS = [
    ("electoral-democracy-index", "Electoral Democracy Index (0–1)", "מדד הדמוקרטיה האלקטורלית (0–1)"),
    ("liberal-democracy-index", "Liberal Democracy Index (0–1)", "מדד הדמוקרטיה הליברלית (0–1)"),
    ("participatory-democracy-index", "Participatory Democracy Index (0–1)", "מדד הדמוקרטיה ההשתתפותית (0–1)"),
    ("deliberative-democracy-index-vdem", "Deliberative Democracy Index (0–1)", "מדד הדמוקרטיה הדיונית (0–1)"),
    ("egalitarian-democracy-index-vdem", "Egalitarian Democracy Index (0–1)", "מדד הדמוקרטיה השוויונית (0–1)"),
    ("judicial-constraints-on-the-executive-index", "Judicial Constraints on Executive (0–1)", "מגבלות שיפוטיות על הרשות המבצעת (0–1)"),
]


def fetch_owid_israel(slug, timeout=30, retries=3):
    url = f"https://ourworldindata.org/grapher/{slug}.csv?v=1&csvType=full&useColumnShortNames=true"
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                text = resp.read().decode("utf-8-sig")
            out = {}
            reader = csv.reader(io.StringIO(text))
            header = next(reader, None)
            if not header or len(header) < 4:
                raise ValueError(f"Unexpected header for {slug}: {header}")
            for row in reader:
                if len(row) < 4 or row[1].strip().upper() != "ISR":
                    continue
                yr_s, val_s = row[2].strip(), row[3].strip()
                if yr_s.isdigit() and val_s:
                    yr = int(yr_s)
                    if yr >= 1948:
                        out[yr] = round(float(val_s), 3)
            if len(out) < 50:
                raise ValueError(f"Too few Israel rows for {slug}: {len(out)}")
            return out
        except Exception as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed fetching OWID V-Dem '{slug}': {last_err}")


def main():
    series_data = {}
    for slug, en_lbl, _he_lbl in VDEM_SPECS:
        series_data[slug] = fetch_owid_israel(slug)
        yrs = sorted(series_data[slug])
        print(f"  Fetched {en_lbl:40s} | n={len(yrs)} ({yrs[0]}-{yrs[-1]})")

    all_years = sorted({yr for d in series_data.values() for yr in d})
    en_headers = ["Year"] + [s[1] for s in VDEM_SPECS]
    he_headers = ["שנה"] + [s[2] for s in VDEM_SPECS]
    rows = []
    for yr in all_years:
        vals = [f"{series_data[slug][yr]:.3f}" if yr in series_data[slug] else "" for slug, _, _ in VDEM_SPECS]
        if any(vals):
            rows.append([str(yr)] + vals)

    DATA_LAB.mkdir(parents=True, exist_ok=True)
    for suffix, headers in [("en", en_headers), ("he", he_headers)]:
        out_path = DATA_LAB / f"vdem_democracy_israel_{suffix}.csv"
        with out_path.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(headers)
            w.writerows(rows)

    span = f"{rows[0][0]}\u2013{rows[-1][0]}"
    entry = {
        "id": "vdem_democracy_israel",
        "axis": "YEAR",
        "domain": "polity",
        "span": span,
        "en_url": f"{RAW_BASE}/vdem_democracy_israel_en.csv",
        "he_url": f"{RAW_BASE}/vdem_democracy_israel_he.csv",
        "title_en": "Varieties of Democracy Indices (V-Dem)",
        "title_he": "מדדי דמוקרטיה ואיזון מוסדי (V-Dem)",
        "source_en": "V-Dem Institute (Dataset v16, via Our World in Data)",
        "source_he": "מכון V-Dem (מערך v16, באמצעות Our World in Data)",
        "series": [{"col": i + 1, "en": s[1], "he": s[2]} for i, s in enumerate(VDEM_SPECS)],
    }

    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    ds_list = cat.get("datasets", [])
    idx = next((i for i, d in enumerate(ds_list) if d.get("id") == "vdem_democracy_israel"), None)
    if idx is not None:
        ds_list[idx] = entry
    else:
        ds_list.append(entry)

    for d in ds_list:
        if d.get("id") == "large_cities_wellbeing":
            d["span"] = "18 cities"
            d["title_en"] = "18 Major Cities Quality of Life & Housing"
            d["title_he"] = "איכות חיים ודיור — 18 הערים הגדולות"

    cat["datasets"] = ds_list
    CATALOG_PATH.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tot_ind = sum(len(d.get("series", [])) for d in ds_list)
    print(f"Built vdem_democracy_israel: {len(rows)} years ({span}) | latest={rows[-1]}")
    print(f"Updated large_cities_wellbeing -> 18 cities. Catalog now: {len(ds_list)} datasets, {tot_ind} indicators.")


if __name__ == "__main__":
    main()
