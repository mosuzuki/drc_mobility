#!/usr/bin/env python3
"""Append officially reported cumulative case/death counts and direct 24h notifications."""
import csv
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from import_province_report import extract_provinces, province_key, require
from import_national_report import parse_date
from validate_public import ROOT, read

FIELDS = ('confirmed_cases', 'confirmed_deaths')
CASES = 'cases_by_hz.csv'
DAILY = 'sitrep_daily_notifications.csv'
DETAILED = 'report_summary.csv'

def extract_zones(path):
    header = extract_provinces(path)
    txt = subprocess.check_output(['pdftotext', '-f','2','-l','5','-layout',str(path),'-'], text=True)
    block = re.search(r'Tableau\s+2\.\s+Répartition des cas et décès confirmés par province et zone au\s+'
                      r'(\d+(?:er)?\s+\w+\s+\d{4})\s*\.?([^∅]+?)(?=\s*\*Il s.agit)', txt)
    require(block, 'Unrecognised Table 2 caption or end')
    require(parse_date(block[1]).isoformat() == header['reporting_date'], 'Table 2 date mismatch')
    t = block[2]
    for a,b in (('Boma','Mangbetu'),('Makiso-','Kisangani'),('Wanie-','Rukula')):
        p = rf'^\s*{a}\s*\n( +\d[^\n]*)\n\s*{b}\s*$'
        t = re.sub(p, lambda m: re.sub(r'^ +', a + ('' if a.endswith('-') else ' ') + b + '  ', m[1]), t, flags=re.M)
    n = r'(\d+(?:[ \u00a0\u202f]\d{3})*)'
    pattern = re.compile(r'^([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ’\x27 .-]*?)\s+' + n + r'\s+' + n +
                         r'\s+(?:\d+,\d+%|NA)\s+(\d+(?:\s+\d+){0,3})$')
    byprovince = {province_key(r['province']):r for r in header['provinces']}
    encountered = set()
    province = None
    zones, subtotals, total = [], {}, None
    for l in t.splitlines():
        line = l.strip()
        if '24h)' in line or not line or not any(x.isdigit() for x in line) or line.isdigit():
            continue
        m = pattern.fullmatch(line)
        require(m, f'Unparsed numeric row in Table 2: {line}')
        label = m[1].strip()
        key = province_key(label)
        c,d = (int(re.sub(r'\s','',m[i])) for i in (2,3))
        counts = tuple(int(x) for x in m[4].split())
        require(len(counts) in (1,4), 'Incomplete daily columns')
        if len(counts) == 4:
            require(counts[-1] == sum(counts[1:3]), 'Daily deaths components do not sum')
        if key == 'total':
            require(total is None and len(counts)==4, 'Missing or duplicated Table 2 total')
            total = (c,d,counts[0],counts[-1])
            continue
        if key in byprovince and key not in subtotals:
            row = byprovince[key]
            require(len(counts)==4 and (c,d,counts[0])==(row['confirmed'],row['deaths'],row['new_confirmed']),
                    f'Province subtotal disagrees with Table 1: {label}')
            province = key
            subtotals[key] = (c,d,counts[0],counts[-1])
            continue
        require(province and (province,key) not in encountered, f'Duplicate or unscoped zone: {label}')
        require(c >= 0 and d >= 0 and (d <= c or key == 'aventiler'), 'Invalid case and death counts')
        encountered.add((province,key))
        zones.append(dict(province=byprovince[province]['province'], health_zone=label,
                          confirmed_cases=c, confirmed_deaths=d,
                          new_confirmed_cases=counts[0] if len(counts)==4 else '',
                          new_confirmed_deaths=counts[-1]))
    require(total is not None and set(subtotals)==set(byprovince), 'Missing totals')
    require(tuple(sum(v[i] for v in subtotals.values()) for i in range(4)) == total, 'Provincial and national Table 2 totals disagree')
    basin = defaultdict(lambda: [0,0,0,0])
    for z in zones:
        out = basin[province_key(z['province'])]
        for i,k in enumerate((*FIELDS,'new_confirmed_cases','new_confirmed_deaths')):
            if z[k] != '':
                out[i] += z[k]
    mismatches = [k for k,v in subtotals.items() if tuple(basin[k])!=v]
    require(not mismatches, f'Table 2 health-zone components disagree with province subtotal(s): {mismatches}')
    return header,zones,subtotals,total

def write_new(name, previous, new):
    if new:
        with (ROOT/'data'/name).open('a', encoding='utf-8', newline='') as f:
            csv.DictWriter(f, fieldnames=list(previous[0])).writerows(new)

def main(args):
    require(args, 'Usage: import_health_zone_report.py FILE.pdf [FILE.pdf ...]')
    national = {r['report_no']:r for r in read('public_report_summary.csv')}
    cs, ns, ds = (read(x) for x in (CASES,DAILY,DETAILED))
    by_day = {r['reporting_date'] for r in ds}
    by_no = {r['report_no'] for r in ds}
    coords = {}
    geo_keys = defaultdict(set)
    for r in read('destinations.csv'):
        geo_keys[(province_key(r['province']),province_key(r['zone_name']))].add(r['zone_id'])
    for r in sorted(cs,key=lambda r:r['date']):
        k = (province_key(r['province']),province_key(r['health_zone']))
        if r['zone_id'] and r['lat'] and r['lon'] and r['zone_id'] in geo_keys[k]:
            coords[k] = r
    lookup = {(province_key(r['province']),province_key(r['zone_name'])):r for r in read('destinations.csv')
              if len(geo_keys[(province_key(r['province']),province_key(r['zone_name']))])==1}
    case_rows, note_rows, detailed_rows = [], [], []
    for path in sorted(args):
        header,zones,subtotals,total = extract_zones(Path(path))
        no,day,source = (header[k] for k in ('report_no','reporting_date','source'))
        existing = national.get(no)
        require(existing and all(existing[k]==header[k] for k in (
                'reporting_date','publication_date','drc_confirmed_cases','drc_confirmed_deaths','source')),
                f'{no} does not match official national result/edition')
        require(no not in by_no and day not in by_day, f'{no} appears in existing detailed data; do not overwrite')
        require(day > max(by_day), f'{no} is not an append to current region archive')
        by_day.add(day)
        by_no.add(no)
        def daily(level, province, health_zone, c, d):
            return dict(date=day, report_no=no, admin_level=level, province=province, health_zone=health_zone,
                        new_confirmed_cases=c,new_confirmed_deaths=d,source=source+' Table 2: explicit 24h notifications')
        note_rows.append(daily('national','','',total[2],total[3]))
        for r in header['provinces']:
            key = province_key(r['province'])
            note_rows.append(daily('province',r['province'],'',*subtotals[key][2:]))
        for z in zones:
            k = (province_key(z['province']),province_key(z['health_zone']))
            if k[1]=='aventiler':
                z['health_zone']='Unventilated'
            m = coords.get(k) or lookup.get(k,{})
            if len(geo_keys[k]) != 1:
                m = {}
            case_rows.append(dict(date=day,month=day[:7],province=z['province'],health_zone=z['health_zone'],
                zone_id=m.get('zone_id',''),lat=m.get('lat',''),lon=m.get('lon',''),source=source,
                source_date=day,notes='Official INSP Table 2 cumulative values; no inferred locations.',
                **{key:z[key] for key in FIELDS}))
            if z['new_confirmed_cases'] != '' or z['new_confirmed_deaths']>0:
                note_rows.append(daily('health_zone',z['province'],z['health_zone'],
                    z['new_confirmed_cases'],z['new_confirmed_deaths']))
        detailed_rows.append(dict(**existing,uganda_confirmed_cases='',uganda_confirmed_deaths='',
                                notes='Official national total and Table 2 observations; no inferred international values.'))
        print(f'{no}: {len(zones)} health-zone and unallocated rows; checked Table 1, Table 2, and national totals')
    for name,prev,new in ((CASES,cs,case_rows),(DAILY,ns,note_rows),(DETAILED,ds,detailed_rows)):
        write_new(name,prev,new)

if __name__=='__main__':
    main(sys.argv[1:])
