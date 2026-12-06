#!/usr/bin/env python3
"""Refresh the existing national forecasts from a validated INSP reporting origin.

Requires the source PDF and independently verified national/zone report inputs.
It does not compute individual-area forecasts or modify observed inputs.
"""
import argparse
import datetime as dt
import re
import subprocess
import unicodedata
from pathlib import Path

from import_national_report import extract, parse_date
from update_to_n201 import national_rows, read_csv, write_predictions


def key(v):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', v).lower())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_contact_rate(pdf, as_of):
    s = subprocess.check_output(
        ['pdftotext', '-f', '1', '-l', '7', '-layout', str(pdf), '-'], text=True)
    pattern = re.compile(
        r'Tableau\s+4\s*\.\s*Situation du suivi des contacts par province,\s+au\s+'
        r'(\d+(?:er)?\s+\w+\s+\d{4})\s*\.?(?=\s|$)', re.I)
    headings = list(pattern.finditer(s))
    require(len(headings) == 1 and parse_date(headings[0][1]) == as_of,
            'Official Table 4 date not unique or does not match forecast origin')
    header = list(re.finditer(r'Contacts sous suivi.*?Contacts vus.*?Taux de suivi', s[:headings[0].start()]))
    # The PDF layout can place the heading midway through the table.
    following = re.search(r'(?:Le taux de suivi des contacts|2\.2\.)', s[headings[0].end():], re.I)
    require(bool(header and following), 'Cannot bound the national contact follow-up table')
    table = s[header[-1].end():headings[0].end() + following.start()]
    cols = r'(\d+(?:[ \u00a0\u202f]\d{3})*)'
    entries = re.findall(r'^\s*([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ -]*?)\s{2,}'+cols+
                         r'\s{2,}'+cols+r'\s{2,}(\d+(?:,\d+)?)\s*%', table, re.M)
    rows = {}
    total = None
    for name, under, seen, published in entries:
        den, num = (int(re.sub(r'\s', '', x)) for x in (under, seen))
        rate = float(published.replace(',', '.'))
        require(den > 0 and 0 <= num <= den, 'Invalid Table 4 counts')
        require(abs(num / den * 100 - rate) <= 0.051, 'Table 4 count and rate disagree')
        if key(name) == 'total':
            require(total is None, 'More than one Table 4 total')
            total = (den, num)
        else:
            require(key(name) not in rows, 'Duplicate Table 4 province')
            rows[key(name)] = (den, num)
    require(total and rows and tuple(map(sum, zip(*rows.values()))) == total,
            'Province Table 4 counts do not sum to its national total')
    feature = total[1] / total[0]
    cover = s.split('\f', 1)[0]
    require(re.search(r'\b' + re.escape(f'{feature * 100:.1f}'.replace('.', ',')) + r'\s*%', cover),
            'Table 4 total does not match percentage on report cover')
    return feature


def read_active_zones(as_of, origin):
    rows = read_csv('sitrep_daily_notifications.csv')
    recent = {}
    date0 = dt.date(2026, 11, 11)
    for r in rows:
        if date0.isoformat() <= r['date'] <= as_of.isoformat() and r['admin_level'] == 'health_zone':
            unique = (key(r['province']), key(r['health_zone']))
            recent.setdefault(r['date'], {})
            previous = recent[r['date']].get(unique)
            val = int(float(r['new_confirmed_cases'] or 0))
            require(val >= 0 and (previous is None or previous == val), f"Ambiguous health-zone row for {r['date']}")
            recent[r['date']][unique] = val
    required_count = (as_of - date0).days + 1
    require(required_count > 0, 'Report predates the original active-zone window')
    explicit_national = {}
    for row in rows:
        if row['admin_level'] == 'national' and date0.isoformat() <= row['date'] <= as_of.isoformat():
            explicit_national.setdefault(row['date'], []).append(row)
    for offset in range(required_count):
        day = (date0 + dt.timedelta(days=offset)).isoformat()
        if day in recent:
            continue
        official = explicit_national.get(day, [])
        require(len(official) == 1 and official[0]['new_confirmed_cases'] == '0'
                and 'explicit 24h notifications' in official[0]['source'],
                f'Incomplete health-zone archive for active-zone count: {day}')
        # A verified national zero implies no positive area that day. This permits
        # a bulletin without individual zone rows without inventing zone counts.
        recent[day] = {}
    national = explicit_national.get(as_of.isoformat(), [])
    require(len(national) == 1 and national[0]['report_no'] == origin,
            'Latest national 24-hour observations are missing or duplicated')
    latest = recent[as_of.isoformat()]
    require(sum(latest.values()) == int(national[0]['new_confirmed_cases']),
            'Latest health-zone new-case counts do not match national notifications')
    return len({name for day in recent.values() for name, count in day.items() if count > 0})


def run(pdf):
    with pdf.open('rb') as doc:
        require(doc.read(5) == b'%PDF-', 'Input is not a PDF')
    observed = extract(pdf)
    rows = national_rows()
    require(all(rows[-1][k] == observed[k] for k in (
        'reporting_date','publication_date','report_no','drc_confirmed_cases','drc_confirmed_deaths','source')),
        'Official PDF does not match the latest verified national row and edition')
    as_of = dt.date.fromisoformat(observed['reporting_date'])
    require(len(rows) >= 22 and [r['reporting_date'] for r in rows[-22:]]
            == [(as_of - dt.timedelta(days=i)).isoformat() for i in range(21, -1, -1)],
            'Original national model requires 21 complete daily cumulative increments')
    rate = read_contact_rate(pdf, as_of)
    n_active = read_active_zones(as_of, observed['report_no'])
    print(f'{observed["report_no"]}: {as_of}; {observed["drc_confirmed_cases"]} confirmed, '
          f'national follow-up {rate:.4%}, {n_active} distinct reporting zones')
    write_predictions(observed['report_no'], as_of=as_of, contact_rate=rate,
                      active_zones=n_active, source_pdf=pdf.name)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('pdf', type=Path)
    run(cli.parse_args().pdf)
