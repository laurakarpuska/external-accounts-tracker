"""Backfill public trade release candidates without contaminating the live tracker.
Python 3.11+ stdlib. Crawl and audit are independent; no network for audit.
"""
import argparse
import datetime as dt
import re
import time
import unicodedata
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlencode
import tracker as t

HISTORY=t.ROOT/"data"/"history"
FIELDS=["url","sha256","retrieved_date","month","week","page_published_date",
        "page_updated_date","body_date_candidate","exports_mtd_usd_mn",
        "imports_mtd_usd_mn","status","error"]
NAMES=t.MONTHS
ROOTS={**{y:"https://www.gov.br/mdic/pt-br/assuntos/noticias/" for y in range(2023,2027)},
       **{y:"https://www.gov.br/economia/pt-br/assuntos/noticias/" for y in range(2019,2023)}}

def plain(s):
    return "".join(c for c in unicodedata.normalize("NFKD",s.lower()) if not unicodedata.combining(c))

class Links(HTMLParser):
    def __init__(self,raw):
        super().__init__(convert_charrefs=True)
        self.links=[]; self.href=None; self.buf=[]
        self.feed(raw)
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            self.href=dict(attrs).get("href"); self.buf=[]
    def handle_data(self,data):
        if self.href: self.buf.append(data)
    def handle_endtag(self,tag):
        if tag=="a" and self.href:
            self.links.append((self.href," ".join(self.buf)))
            self.href=None

def discover(raw,url):
    """Return candidate article URLs and explicit pagination links."""
    articles=set(); pages=set()
    path=urlsplit(url).path.rstrip("/")
    for href,label in Links(raw).links:
        link=urljoin(url,href)
        p=urlsplit(link)
        if p.scheme!="https" or p.netloc!="www.gov.br": continue
        slug=plain(p.path.rsplit("/",1)[-1]+" "+label)
        if p.path.rstrip("/")==path and ("b_start" in p.query or "pagina" in p.query):
            pages.add(link)
        if not p.path.startswith(path+"/"): continue
        if ("balanca" in slug or "corrente-de-comercio" in slug or
            "corrente de comercio" in slug or "superavit" in slug or "exportac" in slug):
            if "semana" in slug: articles.add(p._replace(query="",fragment="").geturl())
    return sorted(articles),sorted(pages)

def extract(raw,url):
    text=t.Page(raw).text
    clean=plain(text)
    num=r"([\d.,]+)"
    months="|".join(plain(n) for n in NAMES)
    h=re.search(r"(\d+)\s*[ªº°a]?\s*semana\s+de\s+("+months+r")\s+de\s+(\d{4})",clean)
    if not h: raise ValueError("Missing explicit month/week/year")
    w=int(h.group(1)); year=int(h.group(3))
    mon=f"{year:04d}-{[plain(n) for n in NAMES].index(h.group(2))+1:02d}"
    if not 1<=w<=6: raise ValueError("Invalid week")
    # Match MTD; first-week totals are the only case where standalone week equals MTD.
    m=re.search(r"no mes,?\s+as exportacoes\s+somam\s+us\$\s*"+num+r"\s*(?:bi(?:lhoes|lhao)?)[, ]+e as importacoes,?\s*(?:somam\s+)?us\$\s*"+num+r"\s*(?:bi(?:lhoes|lhao)?)",clean)
    if not m and w==1:
        m=re.search(r"exportacoes\s+no valor de\s+us\$\s*"+num+r"\s*(?:bi(?:lhoes|lhao)?)\s+e importacoes\s+no valor de\s+us\$\s*"+num+r"\s*(?:bi(?:lhoes|lhao)?)",clean)
    if not m: raise ValueError("Unsupported cumulative value wording")
    # Prefer explicit body disclosure date for migrated metadata, but do not promote automatically.
    pub=re.search(r"publicado em\s+(\d{2}/\d{2}/\d{4})",clean)
    upd=re.search(r"atualizado em\s+(\d{2}/\d{2}/\d{4})",clean)
    body=re.search(r"(?:segunda|terca|quarta|quinta|sexta)-feira\s*\((\d{1,2})/(\d{1,2})\)",clean)
    bd=""
    if body:
        y=year+int(mon.endswith("-12") and int(body.group(2))==1)
        bd=dt.date(y,int(body.group(2)),int(body.group(1))).isoformat()
        if not mon<=bd[:7] or (dt.date.fromisoformat(bd)-t.month_valid(mon)).days>38:
            bd=""
    return dict(month=mon,week=w,page_published_date=t.fmt_date(pub.group(1)) if pub else "",
                page_updated_date=t.fmt_date(upd.group(1)) if upd else "",body_date_candidate=bd,
                exports_mtd_usd_mn=t.number(m.group(1))*1000,imports_mtd_usd_mn=t.number(m.group(2))*1000,
                status="review_required")

def get_cached(url,data,kind,refresh=False):
    import hashlib
    cache=data/"crawl_cache"/hashlib.sha256(url.encode()).hexdigest()
    if cache.exists() and not refresh:
        return cache.read_bytes()
    raw=t.download(url)
    t.archive(data,kind,t.TODAY(),"page.html",raw,url)
    cache.parent.mkdir(parents=True,exist_ok=True); cache.write_bytes(raw)
    time.sleep(1)
    return raw

def crawl(data,start,end,max_pages,limit,refresh=False):
    """Month archives first; old URL patterns are candidates, not verified endpoints."""
    import hashlib
    found=set(); report=[]
    for year in range(start,end+1):
        for month in NAMES:
            if f"{year:04d}-{NAMES.index(month)+1:02d}">t.TODAY()[:7]: continue
            if year not in ROOTS: continue
            root=ROOTS[year]+str(year)+"/"+plain(month)
            queue=[root]; seen=set()
            while queue and len(seen)<max_pages:
                url=queue.pop(0)
                if url in seen: continue
                seen.add(url)
                try:
                    raw=get_cached(url,data,"news_index",refresh)
                    arts,pages=discover(raw.decode("utf-8-sig"),url)
                    found.update(arts);queue.extend(p for p in pages if p not in seen)
                    report.append([url,"ok",len(arts),""])
                except Exception as exc:
                    report.append([url,"error",0,str(exc)])
            if queue: report.append([root,"pagination_cap",0,str(len(queue))])
    t.write(data/"crawl_index.csv",[dict(zip(["url","status","articles","error"],r)) for r in report],
            ["url","status","articles","error"])
    existing={r["url"]:r for r in t.rows(data/"crawl_candidates.csv")}
    todo=[u for u in sorted(found) if refresh or u not in existing or existing[u]["status"]=="fetch_error"]
    for i,url in enumerate(todo[:limit] if limit else todo,1):
        r={k:"" for k in FIELDS};r.update(url=url,retrieved_date=t.TODAY())
        try:
            raw=get_cached(url,data,"news_article",refresh)
            r["sha256"]=hashlib.sha256(raw).hexdigest()
            try: r.update(extract(raw.decode("utf-8-sig"),url))
            except Exception as exc: r.update(status="parse_error",error=str(exc))
        except Exception as exc: r.update(status="fetch_error",error=str(exc))
        existing[url]=r
        t.write(data/"crawl_candidates.csv",[existing[k] for k in sorted(existing)],FIELDS)
        print(i,url,r["status"],flush=True)
    print("Discovered:",len(found),"recorded:",len(existing),"remaining:",max(0,len(todo)-(limit or len(todo))))

def audit(data,out):
    records=t.rows(data/"weekly_snapshots.csv")
    expected={r["month"]:r for r in t.rows(data/"snapshot_coverage.csv")}
    by=defaultdict(list)
    for r in records: by[(r["month"],r["snapshot_date"],r["source_type"])].append(r)
    profiles=[];summary=[]
    for (mon,date,kind),rs in sorted(by.items()):
        rs.sort(key=lambda r:int(r["week"]))
        weeks=[int(r["week"]) for r in rs]
        if weeks!=list(range(1,len(rs)+1)): raise ValueError("Noncontiguous snapshot "+mon)
        x=y=0.; days=0
        for r in rs:
            d=int(r["days_in_week_inferred"])
            if not 1<=d<=7: raise ValueError("Invalid days "+mon)
            a,b=[t.finite_nonnegative(r[k]) for k in ("exports_usd_mn","imports_usd_mn")]
            if abs(a/float(r["exports_daily_usd_mn"])-d)>.025 or abs(b/float(r["imports_daily_usd_mn"])-d)>.025:
                raise ValueError("Daily average discrepancy "+mon)
            x+=a;y+=b;days+=d
            profiles.append(dict(month=mon,week=r["week"],snapshot_date=date,source_type=kind,
                                 elapsed_days=days,exports_mtd_usd_mn=round(x,1),imports_mtd_usd_mn=round(y,1),
                                 realtime_eligible="false",source_url=r["source_url"]))
        ref=expected[mon]
        if ref["weeks_observed"]!=str(len(rs)) or ref["days_observed"]!=str(days):
            raise ValueError("Coverage ledger mismatch "+mon)
        for k,v in [("reported_exports_usd_mn",x),("reported_imports_usd_mn",y)]:
            if ref[k] and abs(float(ref[k])-v)>.6: raise ValueError("Snapshot sum mismatch "+mon)
        summary.append(dict(month=mon,source_type=kind,weeks=len(rs),days=days,exports=round(x,1),imports=round(y,1)))
    t.write(out/"snapshot_profiles.csv",profiles,["month","week","snapshot_date","source_type","elapsed_days","exports_mtd_usd_mn","imports_mtd_usd_mn","realtime_eligible","source_url"])
    t.write(out/"coverage_audit.csv",summary,["month","source_type","weeks","days","exports","imports"])
    print(f"{len(records)} weekly rows; {len(by)} monthly snapshots; {sum(r['source_type']=='official_consolidated' for r in records)} official consolidated rows. All excluded from real-time backtest.")

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--history-dir",type=Path,default=HISTORY)
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("audit");a.add_argument("--out",type=Path,default=t.ROOT/"output"/"history")
    c=sub.add_parser("crawl");c.add_argument("--start",type=int,default=2023);c.add_argument("--end",type=int,default=2026)
    c.add_argument("--max-pages",type=int,default=15);c.add_argument("--limit",type=int,default=0);c.add_argument("--refresh",action="store_true")
    args=p.parse_args()
    if args.cmd=="audit": audit(args.history_dir,args.out)
    else:
        if not 2019<=args.start<=args.end<=2026 or args.max_pages<1 or args.limit<0:
            p.error("Supported candidate archives 2019-2026; positive page cap")
        crawl(args.history_dir,args.start,args.end,args.max_pages,args.limit,args.refresh)

if __name__=="__main__": main()
