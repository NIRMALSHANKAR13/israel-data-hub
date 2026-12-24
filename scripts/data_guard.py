"""Checks that a refreshed table is not worse than the one it replaces.

compare_csv(old, new) returns a list of problems; an empty list means the update is acceptable.
Run `python3 scripts/data_guard.py OLD.csv NEW.csv` to compare two files by hand.
"""
import csv
import io
import json
import sys

MAX_ROW_LOSS = 0.05       # share of rows a refresh may lose
MAX_VALUE_LOSS = 0.05     # share of filled cells one column may lose
MAX_CATEGORIES = 60       # columns with at most this many distinct texts count as categories
BIG_REVISION = 0.50       # a value that moves by more than this is a big revision
MAX_BIG_REVISIONS = 0.10  # share of a column's old values that may move that much


def parse(raw):
    rows = list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))
    return [r for r in rows if any(c.strip() for c in r)]


def number(cell):
    try:
        return float(cell.replace(',', ''))
    except ValueError:
        return None


def compare_csv(old_raw, new_raw):
    new = parse(new_raw)
    if len(new) < 2:
        return ['no data rows']
    width = len(new[0])
    ragged = sum(1 for r in new if len(r) != width)
    if ragged:
        return [f'{ragged} rows do not have {width} cells']
    if old_raw is None:
        return []
    old = parse(old_raw)
    if len(old) < 2:
        return []

    problems = []
    if [h.strip() for h in old[0]] != [h.strip() for h in new[0]]:
        return [f'column headings changed: {old[0]} -> {new[0]}']
    o, n = old[1:], new[1:]
    if len(n) < len(o) * (1 - MAX_ROW_LOSS):
        problems.append(f'rows fell from {len(o)} to {len(n)}')

    text_cols = []
    for i, name in enumerate(new[0]):
        ov = [r[i].strip() for r in o if i < len(r) and r[i].strip()]
        nv = [r[i].strip() for r in n if r[i].strip()]
        lost = len(ov) - len(nv)
        if lost > max(1, len(ov) * MAX_VALUE_LOSS):
            problems.append(f'"{name}" lost {lost} of {len(ov)} values')
        if ov and sum(number(v) is None for v in ov) > len(ov) / 2:
            text_cols.append(i)
            gone = set(ov) - set(nv)
            if i > 0 and gone and len(set(ov)) <= MAX_CATEGORIES:
                problems.append(f'"{name}" no longer contains {sorted(gone)[:5]}')

    key_cols = sorted({0, *text_cols})
    index = {tuple(r[i] for i in key_cols): r for r in o}
    for i, name in enumerate(new[0]):
        if i in key_cols:
            continue
        seen = big = 0
        for r in n:
            prev = index.get(tuple(r[j] for j in key_cols))
            if prev is None or i >= len(prev):
                continue
            a, b = number(prev[i]), number(r[i])
            if a is None or b is None or abs(a) < 1:
                continue
            seen += 1
            big += abs(b - a) > BIG_REVISION * abs(a)
        if big > max(2, seen * MAX_BIG_REVISIONS):
            problems.append(f'"{name}": {big} of {seen} existing values moved by more than 50%')
    return problems


def compare_json(old_raw, new_raw):
    if not json.loads(new_raw.decode('utf-8')):
        return ['empty JSON']
    if old_raw is not None and len(new_raw) < len(old_raw) * 0.8:
        return [f'file shrank from {len(old_raw)} to {len(new_raw)} bytes']
    return []


if __name__ == '__main__':
    found = compare_csv(open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read())
    print('\n'.join(found) or 'OK')
    sys.exit(bool(found))
