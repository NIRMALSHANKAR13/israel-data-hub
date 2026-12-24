import io
import json
import os
import time
from datetime import datetime, timezone

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

os.makedirs("data", exist_ok=True)

session = requests.Session()
session.headers.update({
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
})
session.mount(
    "https://",
    HTTPAdapter(max_retries=Retry(total=4, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])),
)

CBS_DATA_PATH = "https://apis.cbs.gov.il/series/data/path"
CKAN_BASE = "https://data.gov.il/api/3/action"

# Standardized English translations for Ministry of Aliyah Hebrew origin names
COUNTRY_HE_TO_EN = {
    "רוסיה": "Russia",
    "אוקראינה": "Ukraine",
    'ארה"ב': "United States",
    "ארצות הברית": "United States",
    "צרפת": "France",
    "בלארוס": "Belarus",
    "בלרוס": "Belarus",
    "אתיופיה": "Ethiopia",
    "ארגנטינה": "Argentina",
    "בריטניה": "United Kingdom",
    "אנגליה": "United Kingdom",
    "ברזיל": "Brazil",
    "קנדה": "Canada",
    'דרא"פ': "South Africa",
    "דרום אפריקה": "South Africa",
    "גרמניה": "Germany",
    "מקסיקו": "Mexico",
    "אוזבקיסטן": "Uzbekistan",
    "קזחסטן": "Kazakhstan",
    "מולדובה": "Moldova",
    "גאורגיה": "Georgia",
    "גרוזיה": "Georgia",
    "אזרבייג'ן": "Azerbaijan",
    "הודו": "India",
    "איטליה": "Italy",
    "בלגיה": "Belgium",
    "הולנד": "Netherlands",
    "ספרד": "Spain",
    "שוויץ": "Switzerland",
    "אוסטרליה": "Australia",
    "אוקיאניה": "Oceania",
    "ונצואלה": "Venezuela",
    "צ'ילה": "Chile",
    "אורוגוואי": "Uruguay",
    "קולומביה": "Colombia",
    "פרו": "Peru",
    "הונגריה": "Hungary",
    "רומניה": "Romania",
    "פולין": "Poland",
    "טורקיה": "Turkey",
    "תורכיה": "Turkey",
    "פנמה": "Panama",
    "פינלנד": "Finland",
    "שוודיה": "Sweden",
    "אוסטריה": "Austria",
    "לטביה": "Latvia",
    "ליטא": "Lithuania",
    "אסטוניה": "Estonia",
    "קירגיזסטן": "Kyrgyzstan",
    "ארמניה": "Armenia",
}

COL_NORMALIZE = {
    "year_aliya": "year",
    "שנת עלייה": "year",
    "שנת עליה": "year",
    "month_aliya": "month",
    "חודש עלייה": "month",
    "חודש עליה": "month",
    "erez_moza": "origin",
    "ארץ מוצא": "origin",
    "subcont": "subcont",
    "תת יבשת": "subcont",
}

def get_json(url, params=None):
    time.sleep(0.8)
    r = session.get(url, params=params, timeout=(20, 60))
    r.raise_for_status()
    return json.loads(r.content.decode("utf-8-sig", errors="replace").strip())

def fetch_cbs_series(path_id, lang="en"):
    params = {
        "id": path_id,
        "data_hide": "false",
        "format": "json",
        "download": "false",
        "pagesize": 100,
    }
    if lang == "en":
        params["lang"] = "en"
    data = get_json(CBS_DATA_PATH, params)
    series_list = data.get("DataSet", {}).get("Series", [])
    return [series_list] if isinstance(series_list, dict) else series_list

def clean_cbs_label(series_obj, lang="en"):
    path = series_obj.get("path") or {}
    raw = (path.get("name_id") or {}).get("name", "").strip() or (path.get("level4") or {}).get("name", "").strip()
    if lang == "en":
        # Fix CBS API typo and shorten overly long legend labels
        if "Jews and Others" in raw:
            return "Jews and Others"
        raw = raw.replace("Cristians", "Christians").replace("Forigners", "Foreigners")
    return raw or f"Series_{series_obj.get('id')}"

def extract_obs(series_obj):
    obs = series_obj.get("obs") or []
    if isinstance(obs, dict):
        obs = [obs]
    rows = []
    for o in obs:
        lower = {k.lower(): v for k, v in o.items()}
        period = lower.get("timeperiod") or lower.get("time_period") or lower.get("period")
        val = lower.get("value")
        if period is not None and val not in (None, ""):
            rows.append((str(period).strip(), val))
    return rows

def build_cbs_pair(series_en, series_he, selected_ids, prefix):
    en_map = {s["id"]: s for s in series_en}
    he_map = {s["id"]: s for s in series_he}
    df_en, df_he = None, None
    meta = []

    for sid in selected_ids:
        s_en = en_map.get(sid)
        s_he = he_map.get(sid)
        if not s_en:
            continue

        col_en = clean_cbs_label(s_en, "en")
        col_he = clean_cbs_label(s_he, "he") if s_he else col_en
        obs = extract_obs(s_en)
        if not obs:
            continue

        is_annual = (s_en.get("time") or {}).get("value") == 1
        clean_obs = [((p[:4] if is_annual and len(p) >= 4 else p), v) for p, v in obs]
        if prefix == "population_by_group":
            # CBS returns 0.0 for years in which a population group was not published
            clean_obs = [(p, v) for p, v in clean_obs if float(v) != 0.0]

        part_en = pd.DataFrame(clean_obs, columns=["Year", col_en])
        part_he = pd.DataFrame(clean_obs, columns=["שנה", col_he])

        df_en = part_en if df_en is None else pd.merge(df_en, part_en, on="Year", how="outer")
        df_he = part_he if df_he is None else pd.merge(df_he, part_he, on="שנה", how="outer")

        meta.append({
            "series_id": sid,
            "label_en": col_en,
            "label_he": col_he,
            "unit_en": (s_en.get("unit") or {}).get("name", ""),
            "unit_he": (s_he.get("unit") or {}).get("name", "") if s_he else "",
            "last_updated": s_en.get("update", ""),
        })

    df_en = df_en.sort_values("Year").reset_index(drop=True)
    df_he = df_he.sort_values("שנה").reset_index(drop=True)
    df_en.to_csv(f"data/{prefix}_en.csv", index=False, encoding="utf-8-sig")
    df_he.to_csv(f"data/{prefix}_he.csv", index=False, encoding="utf-8-sig")
    return df_en, meta

def download_ckan_csv(resource):
    """Download full CKAN resource via direct CSV URL, with DataStore pagination fallback."""
    url = resource.get("url")
    if url:
        try:
            r = session.get(url, timeout=(20, 90))
            r.raise_for_status()
            for enc in ("utf-8-sig", "cp1255", "iso-8859-8"):
                try:
                    return pd.read_csv(io.BytesIO(r.content), encoding=enc, low_memory=False)
                except Exception:
                    continue
        except Exception as e:
            print(f"    Direct CSV failed ({e}); falling back to DataStore API...")

    # Fallback: paginate through CKAN DataStore API
    rid = resource["id"]
    records = []
    offset = 0
    limit = 32000
    while True:
        res = get_json(f"{CKAN_BASE}/datastore_search", {"resource_id": rid, "limit": limit, "offset": offset})
        batch = res.get("result", {}).get("records", [])
        if not batch:
            break
        records.extend(batch)
        if len(batch) < limit:
            break
        offset += limit
    return pd.DataFrame(records)

metadata = {
    "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "datasets": {},
}

# ==========================================================
# 1. CBS POPULATION BY POPULATION GROUP (Path 2,1,1)
# ==========================================================
print("1/4 Fetching CBS Population by Population Group (2,1,1)...")
pop_en = fetch_cbs_series("2,1,1", "en")
pop_he = fetch_cbs_series("2,1,1", "he")
pop_ids = [
    s["id"] for s in pop_en
    if (s.get("time") or {}).get("value") == 1
    and ((s.get("path") or {}).get("level4") or {}).get("value") == 1
    and (s.get("calc") or {}).get("value") == 0
    and (s.get("data") or {}).get("value") == 1
]
pop_df, pop_meta = build_cbs_pair(pop_en, pop_he, pop_ids, "population_by_group")
metadata["datasets"]["population_by_group"] = {"source": "Israel CBS", "path": "2,1,1", "series": pop_meta}
print(f"    Saved population_by_group_en/he.csv ({len(pop_df)} rows, up to {pop_df['Year'].max()})")

# ==========================================================
# 2. CBS TOTAL FERTILITY RATES (Path 2,24,1)
# ==========================================================
print("2/4 Fetching CBS Total Fertility Rates (2,24,1)...")
fert_en = fetch_cbs_series("2,24,1", "en")
fert_he = fetch_cbs_series("2,24,1", "he")
fert_ids = [s["id"] for s in fert_en]
fert_df, fert_meta = build_cbs_pair(fert_en, fert_he, fert_ids, "fertility_rates")
metadata["datasets"]["fertility_rates"] = {"source": "Israel CBS", "path": "2,24,1", "series": fert_meta}
print(f"    Saved fertility_rates_en/he.csv ({len(fert_df)} rows, up to {fert_df['Year'].max()})")

# ==========================================================
# 3. DATA.GOV.IL ALIYAH: MONTHLY HISTORICAL (1989–2023)
# ==========================================================
print("3/4 Fetching Ministry of Aliyah historical monthly totals (1989–2023)...")
pkg_month = get_json(f"{CKAN_BASE}/package_show", {"id": "new-olim-by-month"})["result"]
month_res = pkg_month["resources"][0]
hist_df = download_ckan_csv(month_res)
hist_df.columns = [c.strip().lstrip("\ufeff") for c in hist_df.columns]
hist_df["year"] = pd.to_numeric(hist_df["year"], errors="coerce")
hist_df["month"] = pd.to_numeric(hist_df["month"], errors="coerce")
hist_df["olim"] = pd.to_numeric(hist_df["olim"], errors="coerce")
hist_df = hist_df.dropna(subset=["year", "month", "olim"]).astype({"year": int, "month": int, "olim": int})
hist_max_year = int(hist_df["year"].max())
print(f"    Loaded historical monthly series: {hist_df['year'].min()}–{hist_max_year} ({len(hist_df)} months)")

# ==========================================================
# 4. DATA.GOV.IL ALIYAH: MICRODATA (2015–2025+)
# ==========================================================
print("4/4 Fetching Ministry of Aliyah annual microdata (2015–present)...")
pkg_years = get_json(f"{CKAN_BASE}/package_show", {"id": "new-olim-by-years"})["result"]

micro_frames = []
for res in pkg_years.get("resources", []):
    if (res.get("format") or "").upper() != "CSV":
        continue
    print(f"    Downloading: {res.get('name')} ({res.get('id')[:8]}...)")
    df = download_ckan_csv(res)
    df.columns = [c.strip().lstrip("\ufeff") for c in df.columns]
    df = df.rename(columns=COL_NORMALIZE)

    needed = [c for c in ("year", "month", "origin") if c in df.columns]
    if "year" not in needed or "origin" not in needed:
        print(f"    [WARN] Skipping unexpected columns: {list(df.columns)}")
        continue

    sub = df[needed].copy()
    sub["year"] = pd.to_numeric(sub["year"], errors="coerce")
    if "month" in sub.columns:
        sub["month"] = pd.to_numeric(sub["month"], errors="coerce")
    sub["origin"] = sub["origin"].astype(str).str.strip()
    sub = sub.dropna(subset=["year"])
    sub["year"] = sub["year"].astype(int)
    micro_frames.append(sub)

micro_all = pd.concat(micro_frames, ignore_index=True)

# 4A. Stitch 1989–2023 historical monthly + 2024+ microdata monthly
recent_monthly = (
    micro_all[micro_all["year"] > hist_max_year]
    .dropna(subset=["month"])
    .assign(month=lambda d: d["month"].astype(int))
    .groupby(["year", "month"], as_index=False)
    .size()
    .rename(columns={"size": "olim"})
)
monthly_full = pd.concat([hist_df[["year", "month", "olim"]], recent_monthly], ignore_index=True)
monthly_full = monthly_full.sort_values(["year", "month"]).reset_index(drop=True)
monthly_full["Date"] = monthly_full["year"].astype(str) + "-" + monthly_full["month"].astype(str).str.zfill(2)

# Save bilingual monthly Aliyah CSVs
monthly_full[["Date", "olim"]].rename(columns={"olim": "New Immigrants (Olim)"}).to_csv(
    "data/aliyah_monthly_en.csv", index=False, encoding="utf-8-sig"
)
monthly_full[["Date", "olim"]].rename(columns={"Date": "תאריך", "olim": "עולים חדשים"}).to_csv(
    "data/aliyah_monthly_he.csv", index=False, encoding="utf-8-sig"
)

# 4B. Build uninterrupted annual Aliyah CSVs (1989–2025+)
annual_full = monthly_full.groupby("year", as_index=False)["olim"].sum().sort_values("year")
annual_full.rename(columns={"year": "Year", "olim": "New Immigrants (Olim)"}).to_csv(
    "data/aliyah_annual_en.csv", index=False, encoding="utf-8-sig"
)
annual_full.rename(columns={"year": "שנה", "olim": "עולים חדשים"}).to_csv(
    "data/aliyah_annual_he.csv", index=False, encoding="utf-8-sig"
)
print(f"    Saved aliyah_annual_en/he.csv & aliyah_monthly_en/he.csv ({annual_full['year'].min()}–{annual_full['year'].max()})")

# 4C. Build Aliyah by Top 10 Countries of Origin (2015–2025+)
top10_he = micro_all["origin"].value_counts().head(10).index.tolist()
missing_trans = [c for c in top10_he if c not in COUNTRY_HE_TO_EN]
if missing_trans:
    print(f"    [NOTE] Add English translations for these top origins: {missing_trans}")

micro_all["origin_bucket_he"] = micro_all["origin"].where(micro_all["origin"].isin(top10_he), "ארצות אחרות")
origin_he_pivot = (
    micro_all.pivot_table(index="year", columns="origin_bucket_he", values="origin", aggfunc="count", fill_value=0)
)
ordered_cols_he = top10_he + (["ארצות אחרות"] if "ארצות אחרות" in origin_he_pivot.columns else [])
origin_he_pivot = origin_he_pivot[ordered_cols_he]
origin_he_pivot["סה\"כ"] = origin_he_pivot.sum(axis=1)

# Save Hebrew origin CSV
origin_he_out = origin_he_pivot.reset_index().rename(columns={"year": "שנה"})
origin_he_out.to_csv("data/aliyah_by_origin_he.csv", index=False, encoding="utf-8-sig")

# Save English origin CSV
en_col_rename = {c: COUNTRY_HE_TO_EN.get(c, c) for c in top10_he}
en_col_rename["ארצות אחרות"] = "Other Countries"
en_col_rename["סה\"כ"] = "Total"
origin_en_out = origin_he_pivot.rename(columns=en_col_rename).reset_index().rename(columns={"year": "Year"})
origin_en_out.to_csv("data/aliyah_by_origin_en.csv", index=False, encoding="utf-8-sig")

metadata["datasets"]["aliyah"] = {
    "source": "Ministry of Aliyah and Integration (data.gov.il)",
    "annual_range": f"{int(annual_full['year'].min())}–{int(annual_full['year'].max())}",
    "origin_range": f"{int(origin_en_out['Year'].min())}–{int(origin_en_out['Year'].max())}",
    "top_10_origins_en": [COUNTRY_HE_TO_EN.get(c, c) for c in top10_he],
}

with open("data/metadata.json", "w", encoding="utf-8") as f:
    json.dump(metadata, f, ensure_ascii=False, indent=2)

print("\n=== PREVIEW: ALIYAH ANNUAL (LAST 6 YEARS) ===")
print(annual_full.tail(6).to_string(index=False))

print("\n=== PREVIEW: ALIYAH BY TOP COUNTRIES (LAST 5 YEARS) ===")
print(origin_en_out.tail(5).to_string(index=False))
print("\nAll 10 bilingual CSVs + metadata.json saved in ./data/")