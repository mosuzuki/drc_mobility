#!/usr/bin/env python3
"""Refresh the existing national Rt/CFR panels and observed health-zone status."""
import csv
import datetime as dt
import sys
import tempfile
from collections import Counter
from pathlib import Path

from import_national_report import extract
from import_province_report import province_key, require
from update_to_n201 import calculate_rt_cfr
from validate_public import ROOT, read

STATUS = 'health_zone_activity_status.csv'
CFR = 'cfr_estimates.csv'
RT = 'rt_estimates.csv'

def zone_key(row):
    key = (province_key(row['province']),province_key(row['health_zone']))
    # The N201 official Table 2 spells the archived Ituri Gety row “Gethy”
    # (the same 11 cases and 7 deaths on the same report date).
    return ('ituri','gety') if key == ('ituri','gethy') else key

def stage(name,prev,rows):
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='', dir=ROOT/'data', delete=False) as f:
        p = Path(f.name)
        w = csv.DictWriter(f, fieldnames=list(prev[0]))
        w.writeheader()
        w.writerows(rows)
    return p

def activity(existing, zones, notifications, national):
    ordered = sorted(national,key=lambda r:r['reporting_date'])
    reference = ordered[-1]
    cutoff = reference['reporting_date']
    asof = dt.date.fromisoformat(cutoff)
    prior = {r['reference_date'] for r in existing}
    require(len(prior)==1, 'Health-zone activity archive has mixed dates')
    last_reference = prior.pop()
    require(last_reference <= cutoff,'Health-zone activity archive newer than source')
    if last_reference == cutoff:
        require({r['reference_report_no'] for r in existing} == {reference['report_no']}, 'Archive origin differs')
        return existing
    last = {}
    for x in existing:
        key = zone_key(x)
        require(key not in last, 'Duplicate archived health zone')
        last[key] = x['last_increase_report_date']
    national_ids = {r['reporting_date']:r['report_no'] for r in ordered if last_reference < r['reporting_date'] <= cutoff}
    snapshots = {r['date'] for r in zones}
    require(all(d in snapshots for d in national_ids), 'Missing verified health-zone snapshot after archive date')
    official = [n for n in notifications if n['admin_level']=='national' and n['date'] in national_ids]
    require(Counter((n['date'],n['report_no']) for n in official)==
            Counter(national_ids.items()), 'Missing or duplicate national 24h report')
    counts = Counter()
    encountered = set()
    for n in notifications:
        day = n['date']
        val = n['new_confirmed_cases']
        if day not in national_ids or n['admin_level']!='health_zone' or val=='':
            continue
        key = zone_key(n)
        require((day,key) not in encountered and n['report_no']==national_ids[day], 'Duplicate or mismatched health-zone daily report')
        encountered.add((day,key))
        count = int(val)
        require(count >= 0, 'Negative direct 24h report')
        counts[day] += count
        if count and day>last.get(key,''):
            last[key] = day
    require(all(counts[n['date']]==int(n['new_confirmed_cases']) for n in official),
            'Health-zone daily reports disagree with national 24h totals')
    rows = [r for r in zones if r['date']==cutoff and int(r['confirmed_cases'])>0]
    require(len({zone_key(r) for r in rows})==len(rows),'Duplicate health zone on latest date')
    require(sum(int(r['confirmed_cases']) for r in rows)==int(reference['drc_confirmed_cases']),
            'Health-zone latest total disagrees with national confirmed count')
    values = {
        'active_0_21': ('継続警戒','Active vigilance','Vigilance active',1),
        'watch_22_41': ('監視','Watch','Surveillance',2),
        'cooldown_42_plus': ('42日以上','No new case for 42+ days','Aucun nouveau cas ≥42 j',3),
        'unknown': ('未確認','Not verified','Non vérifié',4),
    }
    out = []
    for r in rows:
        latest = last.get(zone_key(r),'')
        days = (asof-dt.date.fromisoformat(latest)).days if latest else None
        require(days is None or days>=0,'Future health-zone report date')
        code = ('unknown' if days is None else 'active_0_21' if days<=21 else 'watch_22_41' if days<=41 else 'cooldown_42_plus')
        ja,en,fr,order = values[code]
        out.append(dict(reference_report_no=reference['report_no'], reference_date=cutoff,
                        province=r['province'],health_zone=r['health_zone'],cumulative_confirmed=r['confirmed_cases'],
                        cumulative_deaths=r['confirmed_deaths'],last_increase_report_date=latest,
                        days_since_last_increase='' if days is None else days,activity_status=code,status_label_ja=ja,
                        status_label_en=en,status_label_fr=fr,status_sort=order,source=reference['source'],
                        notes='Archived reporting-date proxy through the previous baseline; explicit 24h reports used thereafter.'))
    return sorted(out,key=lambda r:(r['province'],r['health_zone']))

def main(argv):
    require(len(argv)==1, 'Usage: python3 scripts/refresh_dashboard_panels.py FILE.pdf')
    source=Path(argv[0])
    with source.open('rb') as f:
        require(f.read(5)==b'%PDF-', 'Input is not a PDF')
    summary=extract(source)
    national=sorted(read('public_report_summary.csv'),key=lambda r:r['reporting_date'])
    require(all(summary[k]==national[-1][k] for k in summary),'PDF does not match latest validated national report')
    rts,cfrs=calculate_rt_cfr(national)
    prior_status=read(STATUS)
    status=activity(prior_status,read('cases_by_hz.csv'),read('sitrep_daily_notifications.csv'),national)
    outputs={}
    for name,generated in ((RT,rts),(CFR,cfrs)):
        prior=read(name)
        latest=max(r['date'] for r in prior)
        new=[r for r in generated if r['date']>latest]
        if new:
            require(new[-1]['report_no']==summary['report_no'],'Latest estimate uses wrong issue')
            outputs[name]=(prior,prior+new)
    if status!=prior_status:
        outputs[STATUS]=(prior_status,status)
    staged={name:stage(name,prev,rows) for name,(prev,rows) in outputs.items()}
    for name,p in staged.items():
        p.replace(ROOT/'data'/name)
    print(f'{summary["report_no"]}: checked {len(status)} affected zones; refreshed {", ".join(staged) or "no files (up to date)"}')

if __name__=='__main__':
    main(sys.argv[1:])
