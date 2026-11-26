"""Exploratory reconstructed-history backtest; NOT a real-time vintage test."""
import csv
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def read(name, history_dir=None):
    with ((history_dir or ROOT / "data/history") / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def load(history_dir=None):
    a, c, b, m = [read(n, history_dir) for n in ("advfn_month_end.csv", "advfn_coverage.csv", "weekly_snapshots.csv", "monthly_2026_snapshots.csv")]
    groups = []
    for r in c:
        if r["status"] != "rounding_reconciled":
            continue
        rows = [(int(x["week"]), int(x["days_in_week"]), float(x["exports_usd_mn"]), float(x["imports_usd_mn"])) for x in a if x["month"] == r["month"]]
        groups.append((r["month"], int(r["reported_days"]), float(r["reported_month_exports_usd_mn"]), float(r["reported_month_imports_usd_mn"]), rows))
    for month in sorted({x["month"] for x in b if x["source_type"] == "official_consolidated"}):
        t = min((x for x in m if x["month"] == month), key=lambda x: x["available_date"])
        rows = [(int(x["week"]), int(x["days_in_week_inferred"]), float(x["exports_usd_mn"]), float(x["imports_usd_mn"])) for x in b if x["month"] == month and x["source_type"] == "official_consolidated" and x["snapshot_date"] == t["available_date"]]
        groups.append((month, int(t["total_days_inferred"]), float(t["exports_usd_mn"]), float(t["imports_usd_mn"]), rows))
    groups.sort()
    assert len({g[0] for g in groups}) == len(groups)
    for month,D,X,M,rows in groups:
        assert [r[0] for r in sorted(rows)] == list(range(1,len(rows)+1)), month
        assert sum(r[1] for r in rows) == D and all(r[1]>0 and r[2]>=0 and r[3]>=0 for r in rows), month
        assert abs(sum(r[2] for r in rows)-X)<=2 and abs(sum(r[3] for r in rows)-M)<=2, month
    return groups

def points(g):
    d=x=m=0
    for w,dd,xx,mm in sorted(g[4]):
        d+=dd; x+=xx; m+=mm
        if d<g[1]:
            yield w,d,x,m

def backtest(groups):
    results=[]
    for i,g in enumerate(groups):
        if i<12: continue
        for p in points(g):
            w,d=p[:2]
            out={"month":g[0],"week":w,"elapsed_days":d,"total_days":g[1]}
            for f,j in (("X",2),("M",3)):
                base=p[j]*g[1]/d
                ratios=[]
                for t in groups[:i]:
                    q=min(points(t),key=lambda q:abs(q[1]/t[1]-d/g[1]),default=None)
                    if q and q[j]>0 and abs(q[1]/t[1]-d/g[1])<=.15:
                        ratios.append(t[j]/(q[j]*t[1]/q[1]))
                n=len(ratios)
                out.update({f:g[j],"B0"+f:base,"H"+f:base*(1+n/(n+12)*(statistics.median(ratios)-1)) if n>=12 else base,"n"+f:n})
            results.append(out)
    return results

def scores(results):
    for horizon in [None]+sorted({r["week"] for r in results}):
        rows=[r for r in results if horizon is None or r["week"]==horizon]
        for f in ("X","M","S"):
            for model in ("B0","H"):
                e=[(r[model+"X"]-r[model+"M"])-(r["X"]-r["M"]) if f=="S" else r[model+f]-r[f] for r in rows]
                yield {"week":horizon or "all","flow":f,"model":model,"n":len(e),"mae":statistics.mean(map(abs,e)),"rmse":math.sqrt(statistics.mean(x*x for x in e))}

def main():
    groups=load()
    results=backtest(groups)
    if not results: raise ValueError("Insufficient complete months")
    out=ROOT/"output"/"pseudo"
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in (("predictions.csv",results),("scores.csv",list(scores(results)))):
        with (out/name).open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
    print(f"{len(groups)} complete months; {len(results)} predictions; pseudo-real-time only")

if __name__=="__main__":
    main()
