"""The refresh guard must stop the kinds of damage seen in December 2026. Run: python3 tests/test_guard.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from data_guard import compare_csv


def make(rows, header='Year,Flow,Value,Real'):
    return ('\ufeff' + header + '\n' + '\n'.join(','.join(map(str, r)) for r in rows)).encode('utf-8')


base = [(y, f, 100 + y - 2000, 50 + y - 2000) for y in range(2000, 2026) for f in ('Exports', 'Imports', 'Trade Balance')]
old = make(base)

assert compare_csv(old, old) == []
assert compare_csv(old, make(base + [(2026, 'Exports', 130, 80)])) == [], 'new rows are welcome'
assert compare_csv(old, make([(y, f, round(v * 1.01, 2), r) for y, f, v, r in base])) == [], 'small revisions are welcome'
assert compare_csv(old, make([(y, f, v, '') for y, f, v, r in base])), 'an emptied column must be rejected'
assert compare_csv(old, make([b for b in base if b[1] != 'Trade Balance'])), 'a lost category must be rejected'
assert compare_csv(old, make(base, 'Year,Flow,Value,Reel')), 'a changed heading must be rejected'
assert compare_csv(old, make([(y, f, v * 1000, r) for y, f, v, r in base])), 'a changed unit must be rejected'
assert compare_csv(old, make(base[:40])), 'lost history must be rejected'
assert compare_csv(old, make([])), 'an empty file must be rejected'
print('Refresh guard tests: OK')
