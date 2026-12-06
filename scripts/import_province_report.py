#!/usr/bin/env python3
"""Store verified INSP Table 1 province observations; never infer daily counts."""
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

from import_national_report import extract, parse_date
from validate_public import ROOT, read

DEST = ROOT / 'data/public_province_reports.json'

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def province_key(s):
    return re.sub('[^a-z]', '', unicodedata.normalize('NFKD', s).lower())

def extract_provinces(path):
    national = extract(path)
    text = subprocess.check_output(
        ['pdftotext', '-f', '1', '-l', '3', '-layout', str(path), '-'], text=True)
    m = re.search(
        r'Tableau\s+1\.\s+Répartition des cas et décès confirmés par province touchée,\s+au\s+'
        r'(\d+(?:er)?\s+\w+\s+\d{4})\s*\.(.*?)(?=Tableau\s+2\.)', text, re.I | re.S)
    require(m is not None, 'Unsupported province table layout')
    require(parse_date(m[1]).isoformat() == national['reporting_date'], 'Province table date mismatch')
    count = r'(\d+(?:[ \u00a0\u202f]\d{3})*)'
    line = re.compile(r'^\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ -]*?)\s{2,}' +
                      r'\s{2,}'.join([count]*3) + r'\s{2,}\d+(?:,\d+)?\s*%', re.M)
    rows, keys, total = [], set(), None
    for name, daily, cases, deaths in line.findall(m[2]):
        values = tuple(int(re.sub(r'\s', '', x)) for x in (daily, cases, deaths))
        if name.casefold() == 'total':
            require(total is None, 'Multiple total rows')
            total = values
            continue
        key = province_key(name)
        require(key and key not in keys, f'Duplicate province {name}')
        require(values[0] <= values[1] and values[2] <= values[1], f'Invalid province counts: {name}')
        keys.add(key)
        rows.append(dict(province=name, new_confirmed=values[0], confirmed=values[1], deaths=values[2]))
    require(rows and total is not None, 'Missing province totals')
    require(tuple(sum(r[k] for r in rows) for k in ('new_confirmed','confirmed','deaths')) == total,
            'Province rows do not sum to the table totals')
    require(total[1:] == (int(national['drc_confirmed_cases']), int(national['drc_confirmed_deaths'])),
            'Table and nationwide numbers disagree')
    return {**national, 'new_confirmed': total[0], 'provinces': rows}

def main(args):
    require(args, 'Usage: import_province_report.py FILE.pdf [FILE.pdf ...]')
    published = {r['report_no']:r for r in read('public_report_summary.csv')}
    prior = json.loads(DEST.read_text()) if DEST.exists() else []
    snapshots = {r['report_no']:r for r in prior}
    for arg in args:
        path = Path(arg)
        with path.open('rb') as pdf:
            require(pdf.read(5) == b'%PDF-', 'Input is not a PDF')
        row = extract_provinces(path)
        matches = published.get(row['report_no'])
        require(matches and all(matches[k] == row[k] for k in (
                'reporting_date','publication_date','drc_confirmed_cases','drc_confirmed_deaths')),
                f'{row["report_no"]} does not match the verified national archive')
        require(matches['source'] == row['source'], f'{row["report_no"]} PDF edition differs from national archive')
        require(row['report_no'] not in snapshots or snapshots[row['report_no']] == row,
                f'{row["report_no"]} changed; review the PDF edition before revising')
        snapshots[row['report_no']] = row
    result = sorted(snapshots.values(), key=lambda r: r['reporting_date'])
    if result != prior:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=DEST.parent, delete=False) as f:
            p = Path(f.name)
            json.dump(result, f, ensure_ascii=False, indent=2)
            f.write('\n')
        p.replace(DEST)
    print(f'Province snapshots: {len(result)}; latest {result[-1]["report_no"]} ({result[-1]["reporting_date"]})')

if __name__ == '__main__':
    main(sys.argv[1:])
