#!/usr/bin/env python3
"""Append comparable national operational summary values from INSP SitReps."""
from __future__ import annotations

import argparse
import csv
import io
import os
import re
import subprocess
import tempfile
from pathlib import Path

from import_national_report import extract, parse_date

ROOT = Path(__file__).resolve().parents[1]
COUNT = r'(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)'
PCT = r'\d+(?:[,.]\d+)?'
FRENCH_DATE = r'\d{1,2}(?:er)?\s+\w+\s+\d{4}'


def need(predicate, message):
    if not predicate:
        raise ValueError(message)


def integer(s):
    return int(re.sub(r'\s+', '', s))


def published_ratio(percent, numerator, denominator, category):
    need(0 <= numerator <= denominator, f'Invalid {category} counts')
    rate = float(percent.replace(',', '.'))
    need(0 <= rate <= 100, f'Invalid {category} percentage')
    if denominator == 0:
        need(rate == 0, f'Undefined {category} ratio with positive reported percentage')
        return ''
    ndigits = len(re.split('[,.]', percent)[1]) if re.search('[,.]', percent) else 0
    need(abs(numerator / denominator * 100 - rate) <= 0.5 * 10**-ndigits + 0.000001,
         f'{category} counts and percentage disagree')
    return f'{numerator/denominator:.6f}'


def get_one(matches, message):
    rows = list(matches)
    need(len(rows) == 1, message)
    return rows[0]


def extract_alerts(pages, report_date):
    page = next((p for p in pages if re.search(r'Tableau\s+3\.\s+Situation des alertes notifiées', p, re.I)), None)
    if page is None:
        return {}
    heading = get_one(re.finditer(
        rf'Tableau\s+3\.\s+Situation des alertes notifiées par province pour la journée du ({FRENCH_DATE})\b',
        page, re.I), 'Cannot verify Table 3 title and reporting date')
    need(parse_date(heading[1]).isoformat() == report_date, 'Table 3 reporting date differs from cover')
    table, sep, summary = page[heading.end():].partition('En date du')
    need(sep, 'Table 3 summary not available for cross-check')
    total = get_one(re.finditer(r'^\s*Total\s+(' + COUNT + ')' + (r'[^\S\n]{2,}(' + COUNT + ')')*8
                                + r'[^\S\n]*$', table, re.M | re.I), 'Cannot verify the nine Table 3 total columns')
    alive, dead, alerts, confirmed_alive, confirmed_dead, invalid_alive, invalid_dead, suspected_investigated, transferred = map(integer, total.groups())
    paragraph = get_one(re.finditer(
        rf'^\s*({FRENCH_DATE}),\s*({COUNT}) alertes ont été notifiées\b.*?;\s*'
        rf'({COUNT}) ont été vérifiées\s*\(({PCT})\s*%\)\.\s*'
        rf'Parmi elles, ({COUNT})\s*\({PCT}\s*%\) ont été validées comme cas suspects et ({COUNT})',
        summary, re.S | re.I), 'Cannot corroborate Table 3 notified/verified values from the official narrative')
    need(parse_date(paragraph[1]).isoformat() == report_date, 'Alert narrative reporting date differs from cover')
    alerts_text, verified, suspects, invalid = map(integer, (paragraph[2], paragraph[3], paragraph[5], paragraph[6]))
    need(alerts == alerts_text == alive + dead and verified == suspects + invalid
         and suspects == confirmed_alive + confirmed_dead and invalid == invalid_alive + invalid_dead
         and 0 <= transferred <= suspected_investigated <= suspects,
         'Table 3 counts and narrative disagree')
    return dict(alerts_reported=str(alerts),
                alert_investigation_rate=published_ratio(paragraph[4], verified, alerts, 'Alert verification'))


def extract_contacts(pages, report_date):
    page = next((p for p in pages if re.search(r'Tableau\s+4\.\s+Situation du suivi des contacts', p, re.I)), None)
    if page is None:
        return {}
    heading = get_one(re.finditer(
        rf'Tableau\s+4\.\s+Situation du suivi des contacts par province,\s+au\s+({FRENCH_DATE})\b',
        page, re.I), 'Cannot verify Table 4 title and reporting date')
    need(parse_date(heading[1]).isoformat() == report_date, 'Table 4 reporting date differs from cover')
    header = get_one(re.finditer(r'Contacts sous suivi[^\n]*Contacts vus[^\n]*Taux de suivi', page, re.I),
                     'Cannot verify Table 4 column headers')
    table, sep, summary = page[header.end():].partition('Le taux de suivi des contacts')
    need(sep, 'Table 4 narrative rate is absent')
    table = re.sub(r'Tableau\s+4\.\s+Situation du suivi des contacts[^\n]+', '', table, flags=re.I)
    rows = re.findall(rf'^([^\n\d]+?)[^\S\n]{{2,}}({COUNT})[^\S\n]{{2,}}({COUNT})[^\S\n]{{2,}}({PCT})\s*%',
                      table, re.M)
    denom_sum, seen_sum, total = 0, 0, None
    province_names = set()
    for name, denominator, numerator, percent in rows:
        n, d = integer(numerator), integer(denominator)
        rate = published_ratio(percent, n, d, 'Contact follow-up')
        name = name.strip().casefold()
        if name == 'total':
            need(total is None, 'Duplicate contact total')
            total = (d, n, rate, percent)
        else:
            need(name and name not in province_names, 'Duplicate contact province')
            province_names.add(name)
            denom_sum += d
            seen_sum += n
    need(total is not None and province_names and total[:2] == (denom_sum, seen_sum),
         'Contact table and sum do not agree')
    narrative = re.match(rf'\s+s[’\']établit à ({PCT})\s*%', summary, re.I)
    need(narrative and total[3].replace(',', '.') == narrative[1].replace(',', '.'),
         'Table and contact narrative percentage disagree')
    cover = re.search(r'^\s*\d[\d ]*[^\S\n]{2,}\d[\d ]*[^\S\n]{2,}\d+,\d+%[^\S\n]{2,}'
                      rf'\d[\d ]*[^\S\n]{{2,}}\d[\d ]*[^\S\n]{{2,}}({PCT})\s*%', pages[0], re.M)
    need(cover and total[3].replace(',', '.') == cover[1].replace(',', '.'),
         'Table and contact cover percentage disagree')
    return dict(contacts_under_followup=str(total[0]), contacts_seen=str(total[1]), contact_followup_rate=total[2])


def extract_lab(cover):
    row = re.search(
        rf'Un total de ({COUNT}) nouveaux\s+échantillons (?:a|ont) été analysé(?:s)? dans les laboratoires ayant transmis leurs données\s*;\s*'
        rf'({COUNT}) de ces\s+échantillons se sont révélés positifs au virus Bundibugyo, soit ({PCT})\s*% de positivité',
        cover, re.I)
    if not row:
        return {}
    tested, positive = map(integer, row.groups()[:2])
    published_ratio(row[3], positive, tested, 'Laboratory positivity')
    return dict(samples_analysed=str(tested), positive_samples=str(positive))


def extract_row(pdf, archive):
    with pdf.open('rb') as f:
        need(f.read(5) == b'%PDF-', 'Not a PDF')
    national = extract(pdf)
    old = archive.get(national['report_no'])
    need(old is not None and all(old[k] == national[k] for k in (
        'reporting_date', 'publication_date', 'drc_confirmed_cases', 'drc_confirmed_deaths', 'source')),
        'Official edition does not match the verified national CSV')
    pages = subprocess.check_output(
        ['pdftotext', '-f', '1', '-l', '7', '-layout', str(pdf), '-'], text=True).split('\f')
    day = national['reporting_date']
    alerts = extract_alerts(pages, day)
    contacts = extract_contacts(pages, day)
    lab = extract_lab(pages[0])
    need(alerts or contacts or lab, 'No comparable national response observations in this PDF')
    sources = '; '.join(part for values, part in ((alerts, 'Table 3 and narrative'),
                         (contacts, 'Table 4 and cover'), (lab, '24h cover laboratory summary')) if values)
    notes_parts = []
    if alerts:
        notes_parts.append('Alert coverage is verified alerts divided by reported alerts; it is not suspected cases investigated.')
    if lab:
        notes_parts.append('Laboratory counts cover reporting laboratories, not confirmed patients.')
    notes_parts.append('Unverified or non-comparable PoE/PoC coverage and screened-traveller values are blank.')
    return {'reporting_date': day, 'report_no': national['report_no'],
            'admin_level': 'national', 'source': f'{national["source"]}: {sources}',
            'notes': ' '.join(notes_parts), **alerts, **contacts, **lab}


def run(pdfs):
    dest = ROOT / 'data' / 'response_indicators.csv'
    with (ROOT / 'data' / 'public_report_summary.csv').open(encoding='utf-8', newline='') as f:
        archive = {r['report_no']: r for r in csv.DictReader(f)}
    base = dest.read_bytes()
    with io.StringIO(base.decode('utf-8'), newline='') as stream:
        parser = csv.DictReader(stream)
        filed = {r['reporting_date']: r for r in parser if r['admin_level'] == 'national'}
        columns = parser.fieldnames
    to_add = []
    for pdf in pdfs:
        candidate = extract_row(pdf, archive)
        row = {k: candidate.get(k, '') for k in columns}
        date = row['reporting_date']
        existing = filed.get(date)
        if existing is not None:
            need(existing == row, f'Existing national response row for {date} conflicts; no overwrite')
            continue
        to_add.append(row)
        filed[date] = row
    if not to_add:
        print('No new national response rows.')
        return
    need(base.endswith(b'\n'), 'Existing CSV must end in a newline')
    with io.StringIO(newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writerows(sorted(to_add, key=lambda r: r['reporting_date']))
        data = base + stream.getvalue().encode('utf-8')
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
        try:
            f.write(data)
            f.flush()
            os.replace(f.name, dest)
        finally:
            if os.path.exists(f.name):
                os.unlink(f.name)
    print('Added national response rows:', ', '.join(r['report_no'] for r in to_add))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('pdfs', type=Path, nargs='+')
    run(cli.parse_args().pdfs)
