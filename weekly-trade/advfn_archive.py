"""Audit secondary month-end tables and parse legitimately obtained saved HTML.
Does not fetch ADVFN pages or promote any snapshot to the real-time tracker.
Python 3.11+ standard library.
"""
import argparse
import re
import datetime as dt
from collections import defaultdict
from pathlib import Path
import tracker as t

HISTORY=t.ROOT/"data"/"history"
FIELDS=["month","week","days_in_week","exports_usd_mn","exports_daily_usd_mn","imports_usd_mn","imports_daily_usd_mn","reported_month_days","reported_month_exports_usd_mn","reported_month_imports_usd_mn","snapshot_date","retrieved_date","source_type","source_url"]
COVERAGE=["month","weeks","reported_days","sum_days","reported_month_exports_usd_mn","reported_month_imports_usd_mn","export_sum_difference_usd_mn","import_sum_difference_usd_mn","daily_average_flags","status","source_url"]

def whole(s):
    s=s.strip().replace(" ","")
    if not re.fullmatch(r"\d+|\d{1,3}(?:[.,]\d{3})+",s):
        raise ValueError(f"Unsupported rounded integer: {s!r}")
    return int(s.replace(".","").replace(",",""))

def daily(s):
    s=s.strip().replace(" ","")
    # Final separator is the single displayed decimal; optional thousands group.
    if not re.fullmatch(r"\d+(?:[.,]\d)?|\d{1,3}[.,]\d{3}[.,]\d",s):
        raise ValueError(f"Unsupported daily average: {s!r}")
    if "." in s or "," in s:
        s=re.sub(r"[.,](?=\d{3}[.,])","",s)
        s=s.replace(",",".")
    return t.finite_nonnegative(s)

def parse(html,month,url,retrieved):
    t.month_valid(month);dt.date.fromisoformat(retrieved)
    tr=t.Page(html).table_rows
    hits=[i for i,r in enumerate(tr) if r and re.fullmatch(r"1\s*[ªº°]?\s*Semana",r[0],re.I)]
    if len(hits)!=1 or hits[0]==0:
        raise ValueError("Expected a unique complete weekly table")
    i=hits[0]
    monthly=tr[i-1]
    # The monthly label must actually match the requested month, not merely the URL.
    label=monthly[0].lower() if monthly else ""
    mon=t.MONTHS[int(month[-2:])-1]
    aliases={"janeiro":"jan","fevereiro":"fev","março":"mar","abril":"abr","maio":"mai","junho":"jun","julho":"jul","agosto":"ago","setembro":"set","outubro":"out","novembro":"nov","dezembro":"dez"}
    if not re.search(r"\b(?:"+re.escape(mon)+r"|"+aliases[mon]+r")\b",label) or not re.search(r"(?:\b"+month[:4]+r"\b|[/ -]"+month[2:4]+r"\b)",label):
        raise ValueError("Month row does not match requested period")
    if len(monthly)<6: raise ValueError("Missing monthly totals")
    D,X,M=whole(monthly[1]),whole(monthly[2]),whole(monthly[4])
    output=[]
    while i<len(tr):
        r=tr[i]
        match=re.fullmatch(r"(\d+)\s*[ªº°]?\s*Semana",r[0],re.I) if r else None
        if not match: break
        w=int(match.group(1))
        if w!=len(output)+1 or len(r)<6: raise ValueError("Noncontiguous weekly rows")
        output.append(dict(zip(FIELDS,[month,w,whole(r[1]),whole(r[2]),daily(r[3]),whole(r[4]),daily(r[5]),D,X,M,"",retrieved,"secondary_month_end",url])))
        i+=1
    return output

def audit(records):
    groups=defaultdict(list)
    for r in records: groups[(r["month"],r["source_url"])].append(r)
    result=[]
    for (mon,url),rows in sorted(groups.items()):
        t.month_valid(mon)
        rows.sort(key=lambda r:int(r["week"]))
        if [int(r["week"]) for r in rows]!=list(range(1,len(rows)+1)):
            raise ValueError("Duplicate or noncontiguous rows: "+mon)
        ref={(int(r["reported_month_days"]),int(r["reported_month_exports_usd_mn"]),int(r["reported_month_imports_usd_mn"])) for r in rows}
        if len(ref)!=1: raise ValueError("Conflicting reported month totals: "+mon)
        D,X,M=ref.pop()
        x=y=d=bad=0
        for r in rows:
            n=int(r["days_in_week"])
            if not 1<=n<=7: raise ValueError("Bad days: "+mon)
            xx,yy=int(r["exports_usd_mn"]),int(r["imports_usd_mn"])
            xd,yd=float(r["exports_daily_usd_mn"]),float(r["imports_daily_usd_mn"])
            for v in (xx,yy,xd,yd): t.finite_nonnegative(v)
            # Amounts rounded to US$1m, daily rates to US$0.1m.
            if abs(xx-xd*n)>.5+.05*n+1e-8 or abs(yy-yd*n)>.5+.05*n+1e-8: bad+=1
            x+=xx;y+=yy;d+=n
        tol=(len(rows)+1)*.5
        status="rounding_reconciled" if d==D and abs(x-X)<=tol and abs(y-M)<=tol and bad==0 else "review_required"
        result.append(dict(zip(COVERAGE,[mon,len(rows),D,d,X,M,x-X,y-M,bad,status,url])))
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("audit")
    a.add_argument("--input",type=Path,default=HISTORY/"advfn_month_end.csv")
    a.add_argument("--out",type=Path,default=t.ROOT/"output"/"history"/"advfn_audit.csv")
    b=sub.add_parser("parse")
    b.add_argument("--html",type=Path,required=True)
    b.add_argument("--month",required=True)
    b.add_argument("--url",required=True)
    b.add_argument("--retrieved",required=True)
    b.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.cmd=="parse":
        records=parse(a.html.read_text(encoding="utf-8-sig"),a.month,a.url,a.retrieved)
        t.write(a.out,records,FIELDS)
        print(audit(records))
    else:
        records=t.rows(a.input)
        if not records: raise ValueError("No source records")
        result=audit(records)
        t.write(a.out,result,COVERAGE)
        print(f"{len(records)} rows; {len(result)} months; {sum(r['status']=='rounding_reconciled' for r in result)} internally reconciled. Not real-time vintages.")

if __name__=="__main__":
    main()
