"""Vintage-aware weekly MDIC tracker. Python 3.11+, stdlib only."""
import argparse
import calendar
import csv
import datetime as dt
import hashlib
import json
import math
import re
import statistics
import time
import urllib.request
import urllib.error
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZipFile, BadZipFile
from io import BytesIO

ROOT = Path(__file__).resolve().parent
PRELIM = "https://balanca.mdic.gov.br/balanca/pg_principal_bc/principais_resultados.html"
FILES = "https://balanca.mdic.gov.br/balanca/semanal/"
API = "https://api-comexstat.mdic.gov.br/general?language=pt"
WF = ["release_date","month","week","elapsed_days","exports_usd_mn","imports_usd_mn","source_type","source_url"]
MF = ["available_date","month","exports_usd_mn","imports_usd_mn","source_type","source_url"]
MONTHS = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
FLOWS = ["exports_usd_mn", "imports_usd_mn"]
RANK = {"official_html": 3, "news_rounded": 1}
TODAY = lambda: dt.datetime.now(dt.timezone.utc).date().isoformat()

def rows(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def write(path, data, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(data)
    tmp.replace(path)

def append_unique(path, record, fields):
    existing = rows(path)
    normalized = {k: str(record[k]) for k in fields}
    if normalized not in existing:
        write(path, existing + [normalized], fields)

def month_valid(s):
    return dt.date.fromisoformat(s + "-01")

def number(s):
    # Brazilian display format, not raw API numeric format.
    return float(s.strip().replace(".", "").replace(",", "."))

def fmt_date(s):
    return dt.datetime.strptime(s,"%d/%m/%Y").date().isoformat()

def finite_nonnegative(x):
    x = float(x)
    if not math.isfinite(x) or x < 0:
        raise ValueError("Non-finite or negative flow")
    return x

class Page(HTMLParser):
    def __init__(self, content):
        super().__init__(convert_charrefs=True)
        self.texts, self.table_rows, self.row, self.cell = [], [], None, None
        self.feed(content)
    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        if tag in ("td","th") and self.row is not None:
            self.cell = []
    def handle_data(self, data):
        self.texts.append(data)
        if self.cell is not None:
            self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ("td","th") and self.cell is not None:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        if tag == "tr" and self.row is not None:
            self.table_rows.append(self.row)
            self.row = None
    @property
    def text(self):
        return " ".join(" ".join(self.texts).split())

def parse_prelim(content):
    p = Page(content)
    m = re.search(r"Atualizado\s+em\s*:?\s*(\d{2}/\d{2}/\d{4})",p.text,re.I)
    if not m:
        raise ValueError("Missing MDIC publication date")
    date = fmt_date(m.group(1))
    for r in p.table_rows:
        if not r:
            continue
        h = re.search(r"("+"|".join(MONTHS)+r")/(\d{4})\s*\(\s*até\s+a\s*(\d+)\s*[ºª°]?\s*semana",r[0],re.I)
        if not h or len(r)<9:
            continue
        mon = f"{h.group(2)}-{MONTHS.index(h.group(1).lower())+1:02d}"
        x,xd,y,yd,c,cd,s,sd = map(number,r[1:9])
        if min(x,xd,y,yd)<=0 or abs(x-y-s)>.25 or abs(x+y-c)>.25:
            raise ValueError("MDIC totals do not reconcile")
        days = round(x/xd)
        if days < 1 or abs(x/xd-days)>.025 or abs(y/yd-days)>.025:
            raise ValueError("Business day count mismatch")
        return dict(zip(WF,[date,mon,int(h.group(3)),days,x,y,"official_html",PRELIM]))
    raise ValueError("MDIC cumulative table not found; inspect archived HTML")

def parse_news(content,url,elapsed):
    p = Page(content)
    published = re.search(r"Publicado em\s+(\d{2}/\d{2}/\d{4})",p.text,re.I)
    week = re.search(r"Na\s+(\d+)\s*[ªº°a]?\s*semana de\s+("+"|".join(MONTHS)+r")\s+de\s+(\d{4})",p.text,re.I)
    if not published or not week:
        raise ValueError("Not a supported dated weekly article")
    w = int(week.group(1))
    if w == 1:
        pattern = r"exportações\s+no valor de\s+US\$\s*([\d.,]+)\s*bilh(?:ão|ões)\s+e importações\s+no valor de\s+US\$\s*([\d.,]+)\s*bilh(?:ão|ões)"
    else:
        pattern = r"No mês,\s+as exportações somam\s+US\$\s*([\d.,]+)\s*bilh(?:ão|ões)\s+e as importações,\s*US\$\s*([\d.,]+)\s*bilh(?:ão|ões)"
    a = re.search(pattern,p.text,re.I)
    if not a:
        raise ValueError("Cumulative amount wording not supported; transcribe with source")
    mon = f"{week.group(3)}-{MONTHS.index(week.group(2).lower())+1:02d}"
    return dict(zip(WF,[fmt_date(published.group(1)),mon,w,elapsed,number(a.group(1))*1000,number(a.group(2))*1000,"news_rounded",url]))

def download(url,payload=None):
    headers={"User-Agent":"WeeklyTradeTracker/0.1 (public statistics research)",
             "Accept":"application/json" if payload is not None else "*/*"}
    if payload is not None:
        headers.update({"Content-Type":"application/json","Origin":"https://comexstat.mdic.gov.br","Referer":"https://comexstat.mdic.gov.br/"})
    req=urllib.request.Request(url,headers=headers,data=None if payload is None else json.dumps(payload).encode())
    for i in range(3):
        try:
            with urllib.request.urlopen(req,timeout=90) as r:
                data=r.read(80*1024*1024+1)
                if len(data)>80*1024*1024:
                    raise ValueError("Download exceeds 80 MB safety limit")
                return data
        except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError) as e:
            if i == 2 or isinstance(e,urllib.error.HTTPError) and e.code not in (429,500,502,503,504):
                raise
            time.sleep(15*(2**i))
    raise RuntimeError("unreachable")

def archive(data, kind, date, name, content, url, extra=None):
    sha=hashlib.sha256(content).hexdigest()
    folder=data/"raw"/kind/date/sha
    folder.mkdir(parents=True,exist_ok=True)
    target=folder/name
    if not target.exists():
        target.write_bytes(content)
        meta={"source_url":url,"sha256":sha,"retrieved_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"bytes":len(content),"file":name}
        if extra:
            meta.update(extra)
        (folder/(name+".json")).write_text(json.dumps(meta,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return target

def capture(data):
    raw=download(PRELIM)
    archive(data,"prelim_html",TODAY(),"page.html",raw,PRELIM)
    r=parse_prelim(raw.decode("utf-8-sig"))
    # Verify current headline did not change during download; binaries are candidates,
    # retained unparsed until their reference period can be independently checked.
    failures=[]
    collected=[]
    for name in ["Tabela_Resumo.xlsx","Setores_Produtos.xlsx","Nota.pdf"]:
        try:
            b=download(FILES+name)
            if name.endswith(".xlsx"):
                with ZipFile(BytesIO(b)) as z:
                    if "xl/workbook.xml" not in z.namelist():
                        raise ValueError("Not XLSX")
            elif not b.startswith(b"%PDF"):
                raise ValueError("Not PDF")
            collected.append((name,b))
        except (OSError,ValueError,BadZipFile,urllib.error.URLError) as e:
            failures.append(f"{name}: {e}")
    after=download(PRELIM)
    if parse_prelim(after.decode("utf-8-sig"))!=r:
        raise ValueError("Release changed during capture; retry")
    for name,b in collected:
        archive(data,"weekly_candidates",r["release_date"],name,b,FILES+name,
                {"reference_month_candidate":r["month"],"reference_week_candidate":r["week"],"verified_reference":False})
    archive(data,"weekly_html",r["release_date"],"page.html",raw,PRELIM)
    append_unique(data/"weekly_captured.csv",r,WF)
    print(json.dumps(r,ensure_ascii=False))
    for failure in failures:
        print("WARNING:",failure)
    return 2 if failures else 0

def pull_monthly(data,start,end):
    month_valid(start);month_valid(end)
    if start>end:
        raise ValueError("start > end")
    if end>=TODAY()[:7]:
        raise ValueError("Only completed calendar months can be requested")
    results={}
    # Preserve retrieval dates; no invented historical publication dates.
    for i,flow in enumerate(["export","import"]):
        if i:
            time.sleep(45)
        payload={"flow":flow,"monthDetail":True,"period":{"from":start,"to":end},"filters":[],"details":[],"metrics":["metricFOB"]}
        content=download(API,payload)
        archive(data,"monthly_api",TODAY(),flow+".json",content,API,{"request":payload})
        records=json.loads(content)["data"]["list"]
        parsed={}
        for r in records:
            month=f"{int(r['year']):04d}-{int(r['monthNumber']):02d}"
            month_valid(month)
            if month in parsed or not start<=month<=end:
                raise ValueError("Unexpected monthly API duplicate/date")
            parsed[month]=finite_nonnegative(r["metricFOB"])/1e6
        if not parsed:
            raise ValueError("Empty monthly API response")
        results[flow]=parsed
    if results["export"].keys()!=results["import"].keys():
        raise ValueError("Monthly export/import dates disagree")
    for mon in sorted(results["export"]):
        r=dict(zip(MF,[TODAY(),mon,results["export"][mon],results["import"][mon],"api_retrieved",API]))
        append_unique(data/"monthly_captured.csv",r,MF)

def load(data):
    cal={}
    for c in rows(data/"calendar.csv"):
        month_valid(c["month"])
        if c["month"] in cal or not 1<=int(c["total_days"])<=calendar.monthrange(month_valid(c["month"]).year,month_valid(c["month"]).month)[1]:
            raise ValueError("Calendar duplicate or invalid days")
        cal[c["month"]]=c
    wk={}
    for r in rows(data/"weekly_seed.csv")+rows(data/"weekly_captured.csv"):
        dt.date.fromisoformat(r["release_date"]);month_valid(r["month"])
        if r["release_date"][:7]<r["month"] or not 1<=int(r["week"])<=6 or int(r["elapsed_days"])<=0:
            raise ValueError("Invalid weekly date/horizon")
        if r["month"] in cal and int(r["elapsed_days"])>int(cal[r["month"]]["total_days"]):
            raise ValueError("Elapsed business days exceed calendar")
        for f in FLOWS: finite_nonnegative(r[f])
        key=(r["month"],r["release_date"])
        if key not in wk or RANK.get(r["source_type"],0)>=RANK.get(wk[key]["source_type"],0):
            wk[key]=r
    closed=rows(data/"monthly_seed.csv")+rows(data/"monthly_captured.csv")
    for r in closed:
        dt.date.fromisoformat(r["available_date"]);month_valid(r["month"])
        if r["available_date"][:7]<=r["month"]:
            raise ValueError("Monthly observation cannot precede close")
        for f in FLOWS: finite_nonnegative(r[f])
    return sorted(wk.values(),key=lambda r:(r["release_date"],r["month"])),closed,cal

def closes_as_of(closed,date,strict=False,first=False):
    result={}
    for r in sorted(closed,key=lambda r:r["available_date"],reverse=first):
        if (r["available_date"]<date if strict else r["available_date"]<=date):
            result[r["month"]]=r
    return result

def fraction(r,cal):
    return int(r["elapsed_days"])/int(cal[r["month"]]["total_days"])

def weighted_median(items):
    items=sorted(items)
    half=sum(w for _,w in items)/2
    cum=0
    for x,w in items:
        cum+=w
        if cum>=half:
            return x
    raise ValueError("Empty sample")

def predict(r,weekly,closed,cal):
    mon,date=r["month"],r["release_date"]
    if mon not in cal:
        raise ValueError(f"Calendar missing for {mon}; add verified MDIC total days")
    prior=closes_as_of(closed,date,strict=True)
    p=fraction(r,cal)
    nearest={}
    for h in weekly:
        hm=h["month"]
        if not (hm<mon and h["release_date"]<date and hm in prior and hm in cal):
            continue
        dist=abs(fraction(h,cal)-p)
        if dist<=.15 and (hm not in nearest or dist<nearest[hm][0]):
            nearest[hm]=(dist,h)
    out={"release_date":date,"month":mon,"week":r["week"],"elapsed_days":r["elapsed_days"],
         "total_days":cal[mon]["total_days"],"calendar_status":cal[mon]["status"],"source_type":r["source_type"],
         "source_url":r["source_url"]}
    py=f"{int(mon[:4])-1:04d}{mon[4:]}"
    for f in FLOWS:
        name=f.split("_")[0]
        a=float(r[f]); b0=a/p
        sample=[]
        for hm,(_,h) in nearest.items():
            v=float(h[f])/fraction(h,cal)
            if v>0:
                sample.append((float(prior[hm][f])/v,2 if hm[5:]==mon[5:] else 1))
        n=len(sample)
        hist=b0*(1+n/(n+12)*(weighted_median(sample)-1)) if n>=12 else b0
        b1=None
        if py in prior and py in cal:
            b1=a+(int(cal[mon]["total_days"])-int(r["elapsed_days"]))*float(prior[py][f])/int(cal[py]["total_days"])
        out.update({name+"_mtd":a,name+"_b0":b0,name+"_b1":b1,name+"_h":hist,
                    name+"_training_months":n,name+"_method":"H" if n>=12 else "B0_fallback"})
    for model in ["mtd","b0","b1","h"]:
        x,y=out["exports_"+model],out["imports_"+model]
        out["balance_"+model]=None if x is None or y is None else x-y
    return out

def svg_chart(path,closed,predictions,as_of):
    actual=closes_as_of(closed,as_of)
    open_preds=[p for p in predictions if p["month"] not in actual]
    latest=max(open_preds,key=lambda p:p["release_date"],default=None)
    months=sorted(set(actual)|({latest["month"]} if latest else set()))
    if not months:
        return
    end=month_valid(months[-1])
    indexes=[end.year*12+end.month-1-i for i in reversed(range(24))]
    months=[f"{i//12:04d}-{i%12+1:02d}" for i in indexes]
    series={"Exports":[],"Imports":[],"Balance":[]}
    for mon in months:
        r=actual.get(mon)
        if r:
            x,y=float(r[FLOWS[0]])/1000,float(r[FLOWS[1]])/1000
            kind="actual"
        elif latest and mon==latest["month"]:
            x,y=latest.get("exports_profile",latest["exports_h"])/1000,latest.get("imports_profile",latest["imports_h"])/1000
            kind="nowcast"
        else:
            continue
        for name,val in zip(series,[x,y,x-y]): series[name].append((months.index(mon),val,kind))
    vals=[v for points in series.values() for _,v,_ in points]+[0]
    ymin=min(vals)-2;ymax=max(vals)+2
    W,H=920,470
    xp=lambda i:60+i*820/23
    yp=lambda y:385-(y-ymin)*310/(ymax-ymin)
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         '<rect width="100%" height="100%" fill="white"/>',
         '<g font-family="Arial,sans-serif" fill="#172b42">',
         '<text x="60" y="30" font-size="22" font-weight="bold">Brazil | Monthly trade and weekly nowcast</text>',
         f'<text x="60" y="52" font-size="13">US$ bn FOB | as of {as_of} | solid: closed; dashed/open: estimate</text>']
    for k in range(6):
        y=ymin+(ymax-ymin)*k/5
        out.append(f'<line x1="60" y1="{yp(y)}" x2="880" y2="{yp(y)}" stroke="#ddd"/><text x="52" y="{yp(y)+4}" text-anchor="end" font-size="11">{y:.1f}</text>')
    for i,m in enumerate(months):
        if i%3==0 or i==23:
            out.append(f'<text x="{xp(i)}" y="410" font-size="10" text-anchor="middle">{m}</text>')
    for j,(name,points) in enumerate(series.items()):
        color=["#25538a","#bf7433","#27816b"][j]
        for (i,v,kind),(ii,vv,kk) in zip(points,points[1:]):
            if ii==i+1:
                dash=' stroke-dasharray="6 4"' if kk=="nowcast" else ""
                out.append(f'<line x1="{xp(i)}" y1="{yp(v)}" x2="{xp(ii)}" y2="{yp(vv)}" stroke="{color}" stroke-width="2.5"{dash}/>')
        for i,v,k in points:
            fill="white" if k=="nowcast" else color
            out.append(f'<circle cx="{xp(i)}" cy="{yp(v)}" r="4" stroke="{color}" stroke-width="2" fill="{fill}"/>')
        out.append(f'<text x="{60+j*160}" y="447" font-size="13" fill="{color}">{escape(name)}</text>')
    out.append("</g></svg>")
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text("\n".join(out),encoding="utf-8")

def run(data,output,as_of):
    dt.date.fromisoformat(as_of)
    weekly,closed,cal=load(data)
    selected=[r for r in weekly if r["release_date"]<=as_of]
    if not selected:
        raise ValueError("No weekly observations by requested as-of")
    # Never fabricate missing calendar; skip historical rows and flag current failure.
    valid=[r for r in selected if r["month"] in cal]
    missing=sorted({r["month"] for r in selected if r["month"] not in cal})
    if missing: print("Missing calendar, excluded months:",missing)
    if selected[-1]["month"] not in cal:
        raise ValueError("Latest weekly release missing official/provisional calendar")
    pred=[predict(r,valid,closed,cal) for r in valid]
    # Historical profiles are a research extension; keep the genuine-vintage
    # benchmark columns and their backtest separate from reconstructed history.
    from weekly_profile import build_report
    history_files=("advfn_month_end.csv","advfn_coverage.csv","weekly_snapshots.csv","monthly_2026_snapshots.csv")
    profile_rows={}
    if all((data/"history"/name).exists() for name in history_files):
        report=build_report(data,output/"weekly-profile",as_of,weekly=valid,cal=cal)
        profile_rows={(r["month"],r["release_date"]):r for r in report["live"]}
    for p in pred:
        profile=profile_rows.get((p["month"],p["release_date"]))
        p["exports_profile"]=profile["PX"] if profile else p["exports_b0"]
        p["imports_profile"]=profile["PM"] if profile else p["imports_b0"]
        p["balance_profile"]=p["exports_profile"]-p["imports_profile"]
        p["profile_training_months"]=profile["training_months"] if profile else 0
        p["profile_method"]=profile["method"] if profile else "B0_fallback"
    write(output/"nowcasts.csv",pred,list(pred[0]))
    first=closes_as_of(closed,as_of,first=True)
    bt=[]
    for p in pred:
        target=first.get(p["month"])
        if not target or target["available_date"]<=p["release_date"]:
            continue
        x,y=[float(target[f]) for f in FLOWS]
        for measure,actual in zip(["exports","imports","balance"],[x,y,x-y]):
            for model in ["b0","b1","h"]:
                est=p[measure+"_"+model]
                if est is not None:
                    bt.append({"release_date":p["release_date"],"month":p["month"],"week":p["week"],
                               "measure":measure,"model":model,"forecast":est,"actual":actual,
                               "error":est-actual,"target_date":target["available_date"],
                               "target_source":target["source_type"],"source_type":p["source_type"]})
    fields=["release_date","month","week","measure","model","forecast","actual","error","target_date","target_source","source_type"]
    write(output/"backtest.csv",bt,fields)
    grouped=defaultdict(list)
    for r in bt: grouped[(r["week"],r["measure"],r["model"])].append(r["error"])
    scores=[dict(week=k[0],measure=k[1],model=k[2],n=len(v),mae=statistics.mean(abs(e) for e in v),
                 rmse=math.sqrt(statistics.mean(e*e for e in v))) for k,v in sorted(grouped.items())]
    write(output/"scores.csv",scores,["week","measure","model","n","mae","rmse"])
    svg_chart(output/"trade.svg",closed,pred,as_of)
    print(json.dumps(pred[-1],indent=2,ensure_ascii=False))

def allocate(weekly,weights,mon,as_of):
    current=month_valid(mon)
    dt.date.fromisoformat(as_of)
    index=current.year*12+current.month-1
    allowed={f"{i//12:04d}-{i%12+1:02d}" for i in range(index-12,index)}
    vintages=defaultdict(dict)
    for r in weights:
        if r["month"] not in allowed or r["available_date"]>=as_of:
            continue
        dt.date.fromisoformat(r["available_date"])
        if r["available_date"][:7]<=r["month"]:
            raise ValueError("Weights not yet observable at date")
        key=(r["month"],r["cell"],r["available_date"])
        if r["category"] in vintages[key]:
            raise ValueError("Duplicate weight cell/category/vintage")
        vintages[key][r["category"]]=finite_nonnegative(r["value_usd_mn"])
    last={}
    for key in sorted(vintages):
        last[key[:2]]=vintages[key]
    sums=defaultdict(lambda:defaultdict(float))
    counts=defaultdict(int)
    for (m,c),cats in last.items():
        counts[c]+=1
        for k,v in cats.items(): sums[c][k]+=v
    result=defaultdict(float)
    seen=set()
    total=0.
    for r in weekly:
        c=r["cell"]
        if c in seen:
            raise ValueError("Duplicate weekly cell")
        seen.add(c)
        a=finite_nonnegative(r["value_usd_mn"]);total+=a
        cats=sums[c];den=sum(cats.values())
        if counts[c]<12 or den<=0:
            result["unallocated"]+=a
            continue
        for k,v in cats.items(): result[k]+=a*v/den
    if not math.isclose(total,sum(result.values()),rel_tol=1e-10,abs_tol=1e-8):
        raise ValueError("Allocation does not reconcile")
    return [{"category":k,"value_usd_mn":v,"share":v/total if total else None,"status":"estimated"} for k,v in sorted(result.items())]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data-dir",type=Path,default=ROOT/"data")
    p.add_argument("--output-dir",type=Path,default=ROOT/"output")
    sub=p.add_subparsers(dest="cmd",required=True)
    runp=sub.add_parser("run");runp.add_argument("--as-of",default=TODAY())
    sub.add_parser("capture")
    mp=sub.add_parser("pull-monthly");mp.add_argument("--start",required=True);mp.add_argument("--end",required=True)
    np=sub.add_parser("parse-news");np.add_argument("--url",required=True);np.add_argument("--elapsed-days",required=True,type=int);np.add_argument("--total-days",required=True,type=int)
    ap=sub.add_parser("allocate");ap.add_argument("--weekly",type=Path,required=True);ap.add_argument("--weights",type=Path,required=True);ap.add_argument("--month",required=True);ap.add_argument("--as-of",required=True);ap.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.cmd=="run": run(a.data_dir,a.output_dir,a.as_of)
    elif a.cmd=="capture": raise SystemExit(capture(a.data_dir))
    elif a.cmd=="pull-monthly": pull_monthly(a.data_dir,a.start,a.end)
    elif a.cmd=="parse-news":
        if not a.url.startswith("https://www.gov.br/mdic/"):
            raise ValueError("Only MDIC official news accepted")
        if not 1<=a.elapsed_days<=a.total_days<=31:
            raise ValueError("Invalid business-day counts")
        raw=download(a.url)
        archive(a.data_dir,"news",TODAY(),"article.html",raw,a.url)
        r=parse_news(raw.decode("utf-8-sig"),a.url,a.elapsed_days)
        cal=rows(a.data_dir/"calendar.csv")
        existing=next((c for c in cal if c["month"]==r["month"]),None)
        if not existing or int(existing["total_days"])!=a.total_days:
            raise ValueError("Verify/add matching calendar.csv row before ingest")
        append_unique(a.data_dir/"weekly_captured.csv",r,WF)
    elif a.cmd=="allocate":
        result=allocate(rows(a.weekly),rows(a.weights),a.month,a.as_of)
        write(a.out,result,["category","value_usd_mn","share","status"])

if __name__=="__main__":
    main()
