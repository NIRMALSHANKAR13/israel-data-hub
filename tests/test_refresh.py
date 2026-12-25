"""The refresh scripts must not accept a partial CBS answer or lose the sector names. Run: python3 tests/test_refresh.py"""
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import cbs_series  # noqa: E402

cbs_series.PAUSE = 0
FULL = {'2021': 7.5, '2022': 7.2, '2023': 7.6}


def service(*answers):
    """A stand-in for the CBS service: one answer per request, the last one repeated."""
    calls = []

    def urlopen(request, timeout=0):
        calls.append(request.full_url)
        answer = answers[min(len(calls), len(answers)) - 1]
        if isinstance(answer, Exception):
            raise answer
        obs = [{'TimePeriod': f'{y}-01', 'Value': v} for y, v in answer.items()] + [{'TimePeriod': '2020-01', 'Value': None}]
        body = {'DataSet': {'Series': [{'id': 1, 'obs': obs}], 'paging': {'total_items': len(answer)}}}
        return io.BytesIO(json.dumps(body).encode())

    cbs_series.urllib.request.urlopen = urlopen
    return calls


calls = service(FULL)
assert cbs_series.fetch_series(1, FULL) == FULL and len(calls) == 1, 'a complete answer is taken at once'
calls = service(OSError('timed out'), {'2023': 7.6}, FULL)
assert cbs_series.fetch_series(1, FULL) == FULL and len(calls) == 3, 'a partial answer is requested again'
calls = service({'2023': 7.6})
assert cbs_series.fetch_series(1, FULL) == {'2023': 7.6} and len(calls) == cbs_series.TRIES, 'it gives up in the end'
service({})
try:
    cbs_series.fetch_series(1, FULL)
except SystemExit:
    pass
else:
    raise AssertionError('no values at all must stop the script')

# The sector names written by the script must be the published ones.
source = (ROOT / 'scripts' / 'build_explore_datasets.py').read_text(encoding='utf-8')
names = {}
exec(source[source.index('def hs2_to_sector'):source.index('def fetch_comtrade')], names)
made = [names['hs2_to_sector'](str(code)) for code in range(1, 100)]
for column, lang in enumerate(('en', 'he')):
    with open(ROOT / 'data' / 'lab' / f'explore_trade_sectors_{lang}.csv', encoding='utf-8-sig', newline='') as f:
        published = {r[2] for r in list(csv.reader(f))[1:]}
    assert {m[column] for m in made if m} == published, f'sector names differ ({lang})'
print('Refresh script tests: OK')
