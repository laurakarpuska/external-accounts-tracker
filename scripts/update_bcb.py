#!/usr/bin/env python3
"""Fetch monthly BCB SGS balance-of-payments data and rebuild annual/YTD panels.

Stdlib only. Each SGS series is USD millions, except ratios (% of GDP).
Never extrapolate a partial year into an actual annual observation.
"""
import argparse
import csv
import datetime as dt
import io
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

SERIES = {
    "current_account": (22701, "flow"),
    "goods_exports": (22708, "flow"),
    "goods_imports": (22709, "flow"),
    "goods_balance": (22707, "flow"),
    "services": (22719, "flow"),
    "primary_income": (22800, "flow"),
    "secondary_income": (22838, "flow"),
    "idp": (22885, "flow"),
    "current_account_pct_gdp_12m": (23079, "ratio"),
    "idp_pct_gdp_12m": (23080, "ratio"),
}
FIELDS = ["date", "year", "month", *SERIES]
ANNUAL_FIELDS = ["year", "months_complete", *[k for k,v in SERIES.items() if v[1]=="flow"]]
YTD_FIELDS = ["year", "last_month", "months_observed", *[k for k,v in SERIES.items() if v[1]=="flow"]]
BASE = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados"

def request_json(url, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "external-accounts-tracker/1.0 (research; public BCB API)", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=35) as resp:
                data = json.load(resp)
            if not isinstance(data, list):
                raise ValueError("Unexpected BCB response, expected list")
            return data
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            if attempt == retries-1:
                raise RuntimeError(f"BCB request failed after {retries} attempts: {url}") from exc
            time.sleep(min(2**attempt, 8))

def fetch_series(code, start_year, end_year):
    observations = {}
    # Keep every request below BCB's 10-year maximum window; year chunks aid retries.
    for year in range(start_year, end_year+1):
        params = urllib.parse.urlencode({
            "formato": "json", "dataInicial": f"01/01/{year}",
            "dataFinal": f"31/12/{year}"
        })
        for item in request_json(f"{BASE.format(code=code)}?{params}"):
            day = dt.datetime.strptime(item["data"], "%d/%m/%Y").date()
            if day.year != year:
                continue
            value = float(str(item["valor"]).replace(",", "."))
            key = day.strftime("%Y-%m")
            if key in observations and observations[key] != value:
                raise ValueError(f"Duplicate month with inconsistent values: {code} {key}")
            observations[key] = value
    return observations

def build_panel(series_by_name):
    all_dates = sorted(set().union(*(set(v) for v in series_by_name.values())))
    rows = []
    for month in all_dates:
        y, m = month.split("-")
        row = {"date": month, "year": int(y), "month": int(m)}
        for key, (code, kind) in SERIES.items():
            raw = series_by_name[key].get(month)
            # Flows: USD million -> USD billion; ratio: BCB's percentage points -> percentage points.
            row[key] = (raw / 1000 if kind == "flow" else raw) if raw is not None else None
        rows.append(row)
    return rows

def aggregate(rows):
    by_year = defaultdict(list)
    for row in rows:
        by_year[row["year"]].append(row)
    annual, ytd = [], []
    flow_names = [k for k,(_,kind) in SERIES.items() if kind=="flow"]
    for year, year_rows in sorted(by_year.items()):
        monthly = {r["month"]:r for r in year_rows}
        # Require all months and all series for any period, never fill missing with zero.
        available = [m for m in range(1,13) if m in monthly and all(monthly[m][k] is not None for k in flow_names)]
        consecutive = 0
        for m in range(1,13):
            if m in available: consecutive=m
            else: break
        if consecutive:
            row = {"year": year, "last_month": consecutive, "months_observed": consecutive}
            row.update({k: round(sum(monthly[m][k] for m in range(1,consecutive+1)),6) for k in flow_names})
            ytd.append(row)
        if len(available)==12:
            row = {"year":year, "months_complete":12}
            row.update({k:round(sum(monthly[m][k] for m in range(1,13)),6) for k in flow_names})
            annual.append(row)
    return annual,ytd

def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "" if row.get(k) is None else row[k] for k in fields})

def check(rows, label):
    for r in rows:
        if all(r.get(k) is not None for k in ("goods_exports","goods_imports","goods_balance")):
            gap=r["goods_exports"]-r["goods_imports"]-r["goods_balance"]
            if abs(gap)>0.025:
                raise ValueError(f"{label}: trade identity discrepancy {r['year']} {gap:.4f} USD bn")
        if all(r.get(k) is not None for k in ("goods_balance","services","primary_income","secondary_income","current_account")):
            gap=sum(r[k] for k in ("goods_balance","services","primary_income","secondary_income"))-r["current_account"]
            if abs(gap)>0.025:
                raise ValueError(f"{label}: CA identity discrepancy {r['year']} {gap:.4f} USD bn")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--start-year",type=int,default=2015)
    parser.add_argument("--end-year",type=int,default=dt.date.today().year)
    parser.add_argument("--output-dir",type=Path,default=Path(__file__).resolve().parents[1]/"data"/"bcb")
    args=parser.parse_args()
    if args.start_year>args.end_year: parser.error("start-year must not exceed end-year")
    data={name:fetch_series(code,args.start_year,args.end_year) for name,(code,_) in SERIES.items()}
    monthly=build_panel(data)
    annual,ytd=aggregate(monthly)
    check(annual,"annual")
    check(ytd,"ytd")
    if not monthly: raise RuntimeError("BCB returned no monthly data; refusing to overwrite existing files")
    write_csv(args.output_dir/"monthly.csv",FIELDS,monthly)
    write_csv(args.output_dir/"annual.csv",ANNUAL_FIELDS,annual)
    write_csv(args.output_dir/"ytd.csv",YTD_FIELDS,ytd)
    latest=monthly[-1]["date"]
    metadata={"source":"Banco Central do Brasil SGS", "url":"https://dadosabertos.bcb.gov.br/",
      "retrieved_at_utc":dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
      "last_month_any_series":latest,"last_complete_year":annual[-1]["year"] if annual else None,
      "series":{k:{"sgs":v[0],"kind":v[1]} for k,v in SERIES.items()},
      "units":{"flows":"USD billions","ratios":"percent of GDP (percentage points)"},
      "warning":"Annual rows require all 12 months. YTD contains only consecutive observed months; 12m ratios are not summed."}
    (args.output_dir/"metadata.json").write_text(json.dumps(metadata,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(f"BCB updated: {len(monthly)} monthly rows; {len(annual)} complete annual rows; latest month {latest}")

if __name__=="__main__": main()
