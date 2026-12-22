from pathlib import Path
from datetime import datetime, timezone
import argparse, csv, io, json, os, re, subprocess, sys

ROOT = Path('.').resolve()
DATA = ROOT / 'data'
CATALOG_FILES = {DATA / 'catalog.json', DATA / 'explore_catalog.json'}

SCOPES = {
    'demography': [
        ('fetch_demography.py', 180),
        ('scripts/build_aliyah_waves.py', 180),
    ],
    'worldbank_oecd': [
        ('scripts/build_lab_waves_1_2.py', 240),
        ('scripts/build_oecd_benchmarks.py', 240),
        ('scripts/build_wave5.py', 240),
    ],
    'trade': [
        ('scripts/build_explore_datasets.py', 300),
        ('scripts/build_bilateral_matrix.py', 360),
        ('scripts/build_hs_hierarchy.py', 300),
        ('scripts/build_hs_tree.py', 120),
    ],
    'cbs_macro': [
        ('scripts/build_gdp_labor.py', 240),
        ('scripts/build_prices_monetary.py', 240),
        ('scripts/build_econ_extra.py', 240),
        ('scripts/build_society_cbs.py', 240),
        ('scripts/build_society_cbs_batch2.py', 240),
        ('scripts/patch_society_cbs.py', 180),
        ('scripts/build_wave3a.py', 240),
        ('scripts/build_macro_monitor.py', 120),
    ],
    'polity': [
        ('scripts/build_polity_api.py', 240),
        ('scripts/build_polity_core.py', 240),
        ('scripts/build_polity_gov.py', 240),
        ('scripts/build_wave3b.py', 240),
        ('scripts/build_wave6_vdem.py', 240),
    ],
}

def count_csv_rows(raw_bytes):
    text = raw_bytes.decode('utf-8-sig', errors='strict').strip()
    if not text:
        return 0
    return sum(1 for row in csv.reader(io.StringIO(text)) if any(c.strip() for c in row))

def snapshot_data():
    snap = {}
    for p in DATA.rglob('*'):
        if p.is_file() and p.suffix.lower() in ('.csv', '.json'):
            if p.stat().st_size <= 15 * 1024 * 1024:
                snap[p] = p.read_bytes()
    return snap

def year_span_tuple(span_str):
    years = [int(y) for y in re.findall(r'\b(?:19|20)\d{2}\b', str(span_str or ''))]
    return (min(years), max(years)) if years else None

def merge_catalog(before_bytes, after_bytes):
    before = json.loads(before_bytes.decode('utf-8'))
    after = json.loads(after_bytes.decode('utf-8'))
    if not isinstance(before, dict) or not isinstance(after, dict):
        return before_bytes
    if 'datasets' not in before or not isinstance(after.get('datasets'), list):
        return before_bytes

    after_by_id = {d['id']: d for d in after['datasets'] if isinstance(d, dict) and d.get('id')}
    merged_list = []
    seen = set()

    for b_ds in before['datasets']:
        ds_id = b_ds.get('id')
        seen.add(ds_id)
        a_ds = after_by_id.get(ds_id)
        if not a_ds:
            merged_list.append(b_ds)
            continue
        merged = dict(b_ds)
        for k, v in a_ds.items():
            if k not in merged and v is not None:
                merged[k] = v
        # Update span only if both are year ranges and the new range doesn't shrink
        b_yr = year_span_tuple(b_ds.get('span'))
        a_yr = year_span_tuple(a_ds.get('span'))
        if b_yr and a_yr and a_yr[1] >= b_yr[1] and (a_yr[1] - a_yr[0]) >= (b_yr[1] - b_yr[0]):
            merged['span'] = a_ds['span']
        merged_list.append(merged)

    for a_ds in after['datasets']:
        if isinstance(a_ds, dict) and a_ds.get('id') and a_ds['id'] not in seen:
            merged_list.append(a_ds)

    out = dict(before)
    for k, v in after.items():
        if k != 'datasets' and k not in out:
            out[k] = v
    out['datasets'] = merged_list
    return (json.dumps(out, ensure_ascii=False, indent=2) + '\n').encode('utf-8')

def restore_diff(before_snap):
    current_files = {p for p in DATA.rglob('*') if p.is_file() and p.suffix.lower() in ('.csv', '.json')}
    for p in current_files - set(before_snap.keys()):
        p.unlink(missing_ok=True)
    for p, raw in before_snap.items():
        if not p.exists() or p.read_bytes() != raw:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)

def run_script(rel_path, timeout_sec):
    script_path = ROOT / rel_path
    if not script_path.exists():
        return ('SKIPPED', 0, 'File not found')

    before = snapshot_data()
    try:
        proc = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
    except subprocess.TimeoutExpired:
        restore_diff(before)
        return ('TIMEOUT', 0, f'Exceeded {timeout_sec}s (rolled back)')

    if proc.returncode != 0:
        restore_diff(before)
        tail = (proc.stderr or proc.stdout or '').strip().splitlines()
        msg = tail[-1][:140] if tail else f'Exit code {proc.returncode}'
        return ('FAILED', 0, f'{msg} (rolled back)')

    after = snapshot_data()
    changed = 0
    reverted = []

    for p, new_bytes in after.items():
        old_bytes = before.get(p)
        if old_bytes == new_bytes:
            continue

        # Protect catalog JSON files against schema loss or dropped datasets
        if p in CATALOG_FILES and old_bytes is not None:
            try:
                merged = merge_catalog(old_bytes, new_bytes)
                p.write_bytes(merged)
                if merged != old_bytes:
                    changed += 1
            except Exception:
                p.write_bytes(old_bytes)
                reverted.append(p.name)
            continue

        # Validate regular JSON files
        if p.suffix.lower() == '.json':
            try:
                obj = json.loads(new_bytes.decode('utf-8'))
                if not obj:
                    raise ValueError('Empty JSON')
                changed += 1
            except Exception:
                if old_bytes is not None:
                    p.write_bytes(old_bytes)
                else:
                    p.unlink(missing_ok=True)
                reverted.append(p.name)
            continue

        # Validate CSV files (must have header + data and no >40% row collapse)
        if p.suffix.lower() == '.csv':
            try:
                new_rows = count_csv_rows(new_bytes)
                old_rows = count_csv_rows(old_bytes) if old_bytes is not None else 0
                if new_rows < 2 or (old_rows >= 5 and new_rows < int(old_rows * 0.6)):
                    raise ValueError(f'Row drop {old_rows} -> {new_rows}')
                changed += 1
            except Exception:
                if old_bytes is not None:
                    p.write_bytes(old_bytes)
                else:
                    p.unlink(missing_ok=True)
                reverted.append(p.name)

    # Ensure no previously existing data files were accidentally deleted
    for p in set(before.keys()) - set(after.keys()):
        p.write_bytes(before[p])
        reverted.append(p.name)

    note = f'Reverted invalid: {", ".join(reverted)}' if reverted else 'OK'
    status = 'WARN' if reverted else 'OK'
    return (status, changed, note)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scope', default='all', choices=['all', *SCOPES.keys()])
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    selected = list(SCOPES.keys()) if args.scope == 'all' else [args.scope]
    initial_snap = snapshot_data() if args.dry_run else None
    results = []
    total_changed = 0

    for grp in selected:
        for rel_path, timeout_sec in SCOPES[grp]:
            print(f'==> [{grp}] Running {rel_path}...', flush=True)
            status, changed, note = run_script(rel_path, timeout_sec)
            total_changed += changed
            results.append((grp, rel_path, status, changed, note))
            print(f'    {status:7s} | changed={changed} | {note}', flush=True)

    if args.dry_run and initial_snap is not None:
        restore_diff(initial_snap)
        print('\nDry run complete — all local changes reverted.', flush=True)
    elif total_changed > 0:
        status_file = DATA / 'lab' / 'refresh_status.json'
        status_file.parent.mkdir(parents=True, exist_ok=True)
        status_file.write_text(json.dumps({
            'last_refresh_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'scope': args.scope,
            'files_updated': total_changed,
            'runs': [
                {'scope': g, 'script': s, 'status': st, 'changed': c, 'note': n}
                for g, s, st, c, n in results
            ]
        }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    md_lines = [
        f'### Israel Data Hub Refresh (`scope={args.scope}`, `dry_run={args.dry_run}`)',
        '',
        '| Scope | Script | Status | Files Updated | Note |',
        '|---|---|---|---:|---|',
        *[f'| `{g}` | `{s}` | **{st}** | {c} | {n} |' for g, s, st, c, n in results],
        '',
        f'**Total dataset files updated:** {total_changed}'
    ]
    summary_md = '\n'.join(md_lines) + '\n'
    print('\n' + summary_md, flush=True)

    gh_summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if gh_summary:
        with open(gh_summary, 'a', encoding='utf-8') as f:
            f.write(summary_md)

if __name__ == '__main__':
    main()
