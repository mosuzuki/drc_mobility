#!/usr/bin/env python3
"""Append verified nationwide reported totals from local INSP PDF documents."""
import csv, datetime, pathlib, re, subprocess, sys, tempfile
from validate_public import ROOT, read, validate
MONTHS=dict(zip('janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(),range(1,13)))
def parse_date(value):
    m=re.fullmatch(r'(\d+)(?:er)?\s+(\w+)\s+(\d{4})',value.strip(),re.I)
    if not m: raise ValueError(f'Unsupported date: {value}')
    return datetime.date(int(m[3]),MONTHS[m[2].lower()],int(m[1]))
def extract(path):
    t=subprocess.check_output(['pdftotext','-f','1','-l','1','-layout',str(path),'-'],text=True)
    n=re.search(r'SitRep\s+N[°º]\s*(\d+)\s*/',t,re.I)
    q=re.search(r'Date de rapportage\s*:\s*(\d+(?:er)?\s+\w+\s+\d{4})\s+Date de publication\s*:\s*(\d+(?:er)?\s+\w+\s+\d{4})',t,re.I)
    v=re.search(r'Depuis le début de l.épidémie, la RDC a enregistré\s+([\d ]+)\s+cas confirmés, dont\s+([\d ]+)\s+décès',t,re.I)
    h=re.search(r'^\s*([\d ]+?)\s{2,}([\d ]+?)\s{2,}(\d+,\d+)%\s{2,}',t,re.M)
    if not all((n,q,v,h)): raise ValueError(f'Unrecognised report layout: {path.name}')
    d,pub=map(parse_date,q.groups())
    c,k=(int(x.replace(' ','')) for x in v.groups())
    if (c,k)!=tuple(int(x.replace(' ','')) for x in h.groups()[:2]) or not 0<=k<=c or pub<d:
        raise ValueError(f'Inconsistent report: {path.name}')
    return dict(report_no=f'N{int(n[1])}',reporting_date=str(d),publication_date=str(pub),drc_confirmed_cases=str(c),drc_confirmed_deaths=str(k),source='INSP '+path.name)
def main(args):
    if not args: raise SystemExit('Usage: python3 scripts/import_national_report.py FILE.pdf [FILE.pdf ...]')
    rows=read('public_report_summary.csv')
    by_no={r['report_no']:r for r in rows}
    by_day={r['reporting_date']:r for r in rows}
    updates=0
    for a in args:
        row=extract(pathlib.Path(a))
        prior=by_no.get(row['report_no']) or by_day.get(row['reporting_date'])
        if prior:
            keys=('report_no','reporting_date','publication_date','drc_confirmed_cases','drc_confirmed_deaths')
            if any(prior[k]!=row[k] for k in keys): raise ValueError(f'Conflicting existing report: {row["report_no"]}')
            continue
        by_no[row['report_no']]=by_day[row['reporting_date']]=row;updates+=1
    dest=ROOT/'data/public_report_summary.csv'
    if updates:
        with tempfile.NamedTemporaryFile('w',encoding='utf-8',newline='',dir=dest.parent,delete=False) as f:
            tmp=pathlib.Path(f.name)
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader();writer.writerows(sorted(by_no.values(),key=lambda r:r['reporting_date']))
        tmp.replace(dest)
    validate()
    print(f'Added {updates} report(s); archived analysis data unchanged.')
if __name__=='__main__': main(sys.argv[1:])
