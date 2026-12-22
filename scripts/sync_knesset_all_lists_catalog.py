#!/usr/bin/env python3
"""
Export bilingual catalog CSVs from the certified 1949-2026 Knesset datasets
and register/sync them into explore_catalog.json and catalog.json.

Safe & idempotent for monthly CI runs (reads local certified CSVs; no network).
"""

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LAB = DATA / "lab"
RAW_BASE = "https://raw.githubusercontent.com/NIRMALSHANKAR13/israel-data-hub/main/data"

MONTH_EN = {
    "01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr", "05": "May", "06": "Jun",
    "07": "Jul", "08": "Aug", "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec",
}
MONTH_HE = {
    "01": "ינו׳", "02": "פבר׳", "03": "מרץ", "04": "אפר׳", "05": "מאי", "06": "יוני",
    "07": "יולי", "08": "אוג׳", "09": "ספט׳", "10": "אוק׳", "11": "נוב׳", "12": "דצמ׳",
}
STATUS_EN = {
    "Seated": "Passed Threshold",
    "Near Miss": "Near Miss",
    "Minor List": "Minor List",
}
STATUS_HE = {
    "Seated": "עברה את אחוז החסימה",
    "Near Miss": "קרובה לאחוז החסימה",
    "Minor List": "רשימה קטנה",
}

EXPLORE_ENTRY = {
    "id": "explore_knesset_all_lists",
    "title_en": "All Contesting Knesset Lists & Below-Threshold Parties (1949–2026)",
    "title_he": "כל הרשימות המתמודדות לכנסת ומפלגות מתחת לאחוז החסימה (1949–2026)",
    "subtitle_en": "Every competing slate across all 26 Knessets (690 lists), filterable by Passed Threshold, Near Miss, or Minor List.",
    "subtitle_he": "כל 690 הרשימות שהתמודדו ב-26 מערכות הבחירות לכנסת, כולל סינון לפי עברה אחוז חסימה, קרובה לחסימה או רשימה קטנה.",
    "span": "1949–2026",
    "source_en": "Central Elections Committee (CEC), data.gov.il & Israel Democracy Institute (IDI)",
    "source_he": "ועדת הבחירות המרכזית, data.gov.il והמכון הישראלי לדמוקרטיה",
    "en_url": f"{RAW_BASE}/lab/explore_knesset_all_lists_en.csv",
    "he_url": f"{RAW_BASE}/lab/explore_knesset_all_lists_he.csv",
    "time_col": 0,
    "filter_col": 1,
    "category_col": 2,
    "value_cols": [3, 4, 5],
    "unit_prefix_en": "",
    "unit_en": "",
    "unit_prefix_he": "",
    "unit_he": "",
    "default_top_n": 15,
    "chronological_asc": False,
}


def ordinal(n: int) -> str:
    if 11 <= (n % 100) <= 13:
        return f"{n}th"
    return f"{n}{['th', 'st', 'nd', 'rd', 'th'][min(n % 10, 4)]}"


def load_knesset_axis_labels():
    """Read canonical K1..K26 axis labels from knesset_fragmentation_{en,he}.csv for 1:1 alignment."""
    en_map, he_map = {}, {}
    en_path = DATA / "knesset_fragmentation_en.csv"
    he_path = DATA / "knesset_fragmentation_he.csv"
    if en_path.exists():
        with en_path.open(encoding="utf-8-sig", newline="") as f:
            for row in list(csv.reader(f))[1:]:
                if row:
                    m = re.search(r"\d+", row[0])
                    if m:
                        en_map[int(m.group())] = row[0].strip()
    if he_path.exists():
        with he_path.open(encoding="utf-8-sig", newline="") as f:
            for row in list(csv.reader(f))[1:]:
                if row:
                    m = re.search(r"\d+", row[0])
                    if m:
                        he_map[int(m.group())] = row[0].strip()
    return en_map, he_map


def export_explore_all_lists():
    LAB.mkdir(parents=True, exist_ok=True)
    src = DATA / "knesset_all_lists_1949_2026.csv"
    with src.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    # Match explore_knesset_elections order: newest Knesset first, rank ascending
    rows.sort(key=lambda r: (-int(r["knesset"]), int(r["rank"])))

    en_out, he_out = [], []
    seen_en, seen_he = set(), set()

    for r in rows:
        k = int(r["knesset"])
        yyyy, mm, _ = r["election_date"].split("-")
        elec_en = f"{ordinal(k)} Knesset ({MONTH_EN[mm]} {yyyy})"
        elec_he = f"הכנסת ה-{k} ({MONTH_HE[mm]} {yyyy})"

        status_en = STATUS_EN.get(r["status_band"], r["status_band"])
        status_he = STATUS_HE.get(r["status_band"], r["status_band"])

        name_en = r["list_name_en"].strip()
        name_he = r["list_name_he"].strip()
        if (k, name_en) in seen_en:
            name_en = f"{name_en} (#{r['rank']})"
        if (k, name_he) in seen_he:
            name_he = f"{name_he} (#{r['rank']})"
        seen_en.add((k, name_en))
        seen_he.add((k, name_he))

        votes = int(r["votes"])
        share = round(float(r["vote_share_valid_pct"]), 2)
        seats = int(r["seats"])

        en_out.append([elec_en, status_en, name_en, votes, share, seats])
        he_out.append([elec_he, status_he, name_he, votes, share, seats])

    en_path = LAB / "explore_knesset_all_lists_en.csv"
    he_path = LAB / "explore_knesset_all_lists_he.csv"

    with en_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Election", "Status", "List", "Votes", "Vote Share (%)", "Seats (of 120)"])
        w.writerows(en_out)

    with he_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["בחירות", "סטטוס", "רשימה", "קולות", "שיעור הקולות (%)", "מנדטים (מתוך 120)"])
        w.writerows(he_out)

    print(f"Exported {len(en_out)} rows -> {en_path.name} & {he_path.name}")


def export_wasted_votes_26():
    src = DATA / "knesset_threshold_summary_1949_2026.csv"
    with src.open(encoding="utf-8-sig", newline="") as f:
        rows = sorted(csv.DictReader(f), key=lambda r: int(r["knesset"]))

    axis_en, axis_he = load_knesset_axis_labels()
    en_out, he_out = [], []

    for r in rows:
        k = int(r["knesset"])
        year = r["year"]
        lbl_en = axis_en.get(k, f"K{k} ({year})")
        lbl_he = axis_he.get(k, f"כנסת {k} ({year})")
        lists_n = int(r["lists_competing"])
        wasted_pct = round(float(r["wasted_share_pct"]), 2)
        thr_pct = round(float(r["threshold_pct"]), 2)
        wasted_m = round(int(r["wasted_votes"]) / 1_000_000, 3)
        enp_v = round(float(r["enp_votes"]), 2)
        lsq = round(float(r["gallagher_lsq"]), 2)

        en_out.append([lbl_en, lists_n, wasted_pct, thr_pct, wasted_m, enp_v, lsq])
        he_out.append([lbl_he, lists_n, wasted_pct, thr_pct, wasted_m, enp_v, lsq])

    en_path = DATA / "wasted_votes_threshold_en.csv"
    he_path = DATA / "wasted_votes_threshold_he.csv"

    with en_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "Knesset", "Competing Lists", "Wasted Votes Share (%)",
            "Electoral Threshold (%)", "Wasted Votes (Millions)",
            "Effective Parties - Votes (ENPV)", "Gallagher Disproportionality (LSq)",
        ])
        w.writerows(en_out)

    with he_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "כנסת", "רשימות מתמודדות", "שיעור הקולות האבודים (%)",
            "אחוז החסימה (%)", "קולות אבודים (מיליונים)",
            "מספר מפלגות אפקטיבי - קולות (ENPV)", "מדד אי-יחסיות גלאגר (LSq)",
        ])
        w.writerows(he_out)

    print(f"Upgraded {en_path.name} & {he_path.name} -> {len(en_out)} terms (K1–K26)")


def sync_explore_catalog():
    p = DATA / "explore_catalog.json"
    cat = json.loads(p.read_text(encoding="utf-8"))
    ds = cat.get("datasets", [])
    idx = next((i for i, d in enumerate(ds) if d.get("id") == EXPLORE_ENTRY["id"]), None)
    if idx is not None:
        ds[idx] = EXPLORE_ENTRY
    else:
        # Insert right after explore_knesset_elections if present
        anchor = next((i for i, d in enumerate(ds) if d.get("id") == "explore_knesset_elections"), len(ds) - 1)
        ds.insert(anchor + 1, EXPLORE_ENTRY)
    cat["datasets"] = ds
    p.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Synced {EXPLORE_ENTRY['id']} into {p.name} (total datasets: {len(ds)})")


def sync_main_catalog():
    p = DATA / "catalog.json"
    cat = json.loads(p.read_text(encoding="utf-8"))
    for d in cat.get("datasets", []):
        if d.get("id") == "wasted_votes_threshold":
            d["span"] = "K1–K26 (26 terms)"
            d["source_en"] = "Central Elections Committee (CEC), data.gov.il & IDI"
            d["source_he"] = "ועדת הבחירות המרכזית, data.gov.il והמכון הישראלי לדמוקרטיה"
            d["series"] = [
                {"col": 1, "en": "Competing Lists", "he": "רשימות מתמודדות"},
                {"col": 2, "en": "Wasted Votes Share (%)", "he": "שיעור הקולות האבודים (%)"},
                {"col": 3, "en": "Electoral Threshold (%)", "he": "אחוז החסימה (%)"},
                {"col": 4, "en": "Wasted Votes (Millions)", "he": "קולות אבודים (מיליונים)"},
                {"col": 5, "en": "Effective Parties - Votes (ENPV)", "he": "מספר מפלגות אפקטיבי - קולות (ENPV)"},
                {"col": 6, "en": "Gallagher Disproportionality (LSq)", "he": "מדד אי-יחסיות גלאגר (LSq)"},
            ]
            break
    p.write_text(json.dumps(cat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Synced wasted_votes_threshold (26 terms, 6 series) into {p.name}")


def main():
    export_explore_all_lists()
    export_wasted_votes_26()
    sync_explore_catalog()
    sync_main_catalog()


if __name__ == "__main__":
    main()
