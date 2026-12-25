"""Annual series from the CBS API, fetched one at a time and checked for completeness.

The CBS service sometimes answers a request with part of a series missing. That emptied the
real-wage column on 24 December 2026 and most of the marriage totals in the test run of
25 December 2026. So each series is requested on its own, and requested again while years that
the published table already has are missing from the answer.
"""
import csv
import json
import time
import urllib.request
from pathlib import Path

HEADERS = {'User-Agent': 'IsraelDataHub/1.0 (https://github.com/NIRMALSHANKAR13/israel-data-hub)'}
TRIES = 5
PAUSE = 2.0  # seconds; grows with every try


def fetch_series(sid, need=()):
    """Return {year: value}. `need` lists the years that must be there."""
    url = f'https://apis.cbs.gov.il/series/data/list?id={sid}&format=json&download=false&lang=en&pageSize=1000'
    got, error = {}, None
    for attempt in range(TRIES):
        if attempt:
            time.sleep(PAUSE * attempt)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
                data = json.loads(r.read().decode('utf-8')).get('DataSet') or {}
        except Exception as exc:
            error = exc
            continue
        obs = [o for s in data.get('Series') or [] if int(s['id']) == int(sid) for o in s.get('obs') or []]
        filled = [o for o in obs if o.get('TimePeriod') and o.get('Value') not in (None, '')]
        for o in filled:
            got[str(o['TimePeriod'])[:4]] = round(float(o['Value']), 2)
        expected = (data.get('paging') or {}).get('total_items') or 0  # counts the filled years only
        if got and len(filled) >= expected and not set(need) - set(got):
            return got
    if not got:
        raise SystemExit(f'CBS returned no values for series {sid} ({error or "empty answer"})')
    gaps = sorted(set(need) - set(got))
    print(f'  WARNING series {sid}: still without {", ".join(gaps[:8]) or "some periods"} after {TRIES} tries', flush=True)
    return got


def published_years(stem, columns, data=Path('data')):
    """For each value column of data/<stem>_en.csv, the years that already have a figure."""
    path = data / f'{stem}_en.csv'
    if not path.exists():
        return [set()] * columns
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))[1:]
    return [{r[0] for r in rows if len(r) > i and r[i].strip()} for i in range(1, columns + 1)]


def fetch_series_map(ids, stem, start_year=None, replaced=()):
    """Return {id: {year: value}} for the columns of `stem`, in order.

    `replaced` lists years whose figures come from official_overrides.py, not from the API.
    """
    out = {}
    for sid, years in zip(ids, published_years(stem, len(ids))):
        values = fetch_series(sid, years - set(replaced))
        out[sid] = {y: v for y, v in values.items() if not start_year or int(y) >= start_year}
    return out
