"""Births, deaths, natural increase, marriages and divorces (CBS series API, path 2,2,1,1).

Known upstream errors are replaced from the printed Statistical Abstract (official_overrides.py).
"""
from pathlib import Path
import csv, json, sys, time, urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
from official_overrides import BIRTHS_TOTAL, MARRIAGES, DIVORCES

OUT = Path('data')
HEADERS = {'User-Agent': 'IsraelDataHub/1.0 (https://github.com/NIRMALSHANKAR13/israel-data-hub)'}
IDS = {'births': 3714, 'deaths': 3727, 'marriages': 3739, 'divorces': 3745}
EN = ['Year', 'Live Births', 'Deaths', 'Natural Increase', 'Marriages', 'Divorces']
HE = 'data/vital_statistics_he.csv'


def fetch(sid):
    url = f'https://apis.cbs.gov.il/series/data/list?id={sid}&format=json&download=false&lang=en&pageSize=1000'
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
                d = json.loads(r.read().decode('utf-8'))
            obs = d['DataSet']['Series'][0]['obs']
            return {o['TimePeriod'][:4]: int(round(o['Value'])) for o in obs if o.get('Value') is not None}
        except Exception:
            if attempt == 3:
                raise
            time.sleep(1.5 * (attempt + 1))


def build(series):
    births = {**series['births'], **BIRTHS_TOTAL}
    marriages = {**series['marriages'], **{y: v[0] for y, v in MARRIAGES.items()}}
    divorces = {**series['divorces'], **{y: v[0] for y, v in DIVORCES.items()}}
    deaths = series['deaths']
    rows = []
    for y in sorted(set(births) | set(deaths) | set(marriages) | set(divorces)):
        if y < '1955':
            continue
        b, d = births.get(y, ''), deaths.get(y, '')
        rows.append([y, b, d, b - d if b != '' and d != '' else '', marriages.get(y, ''), divorces.get(y, '')])
    return rows


if __name__ == '__main__':
    rows = build({k: fetch(v) for k, v in IDS.items()})
    he_header = next(csv.reader(open(HE, encoding='utf-8-sig')))
    for suffix, header in (('en', EN), ('he', he_header)):
        with open(OUT / f'vital_statistics_{suffix}.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f); w.writerow(header); w.writerows(rows)
    print(f'OK vital_statistics: {len(rows)} rows ({rows[0][0]}-{rows[-1][0]})')
