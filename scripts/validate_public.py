#!/usr/bin/env python3
"""Validate public reported totals independently of the archived analysis inputs."""
from pathlib import Path
import csv, datetime, decimal, sys

ROOT = Path(__file__).resolve().parents[1]
def read(name):
    with (ROOT / 'data' / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))
def count(value):
    v=decimal.Decimal(value)
    if not v.is_finite() or v<0 or v!=v.to_integral_value():
        raise ValueError(f'Invalid count: {value}')
    return int(v)
def date(value):
    return datetime.date.fromisoformat(value)
def validate():
    rows=read('public_report_summary.csv')
    assert rows, 'No national reports'
    seen_dates=set(); seen_reports=set()
    for r in rows:
        d=date(r['reporting_date'])
        assert d not in seen_dates and r['report_no'] not in seen_reports, 'Duplicate national row'
        seen_dates.add(d);seen_reports.add(r['report_no'])
        if r['publication_date']: assert date(r['publication_date'])>=d
        c=count(r['drc_confirmed_cases'])
        if r['drc_confirmed_deaths']: assert count(r['drc_confirmed_deaths'])<=c
        assert r['source'], 'Missing source'
    for r in read('public_country_totals.csv'):
        c,d,rec=map(count,(r['confirmed_cases'],r['confirmed_deaths'],r['recovered']))
        assert d+rec<=c
        date(r['counts_as_of']);date(r['status_as_of'])
        assert r['source'].startswith('https://') and r['status_source'].startswith('https://')
        assert r['ja'] and r['en']
    countries=read('public_country_totals.csv')
    assert len(countries)==4 and {x['country'] for x in countries}=={'Uganda','Kenya','Nigeria','France'}
    latest=max(rows,key=lambda r:r['reporting_date'])
    assert latest['drc_confirmed_deaths']!='', 'Latest report must have a reported death count'
    print(f"National: {len(rows)} records, latest {latest['report_no']} ({latest['reporting_date']}); countries: {len(countries)}")
if __name__=='__main__':
    validate()
