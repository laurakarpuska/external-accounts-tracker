#!/usr/bin/env python3
"""Calculate lagged USD/BRL conditions for an official event ledger.

Requires stdlib Python 3.9+. Expects validated local CSVs:
  fx-interventions/data/fx_daily.csv with date,usdbrl_ptax_sale
  fx-interventions/data/interventions.csv with trade_date,instrument
No network access. Will fail explicitly if these sources have not been added.
"""
import csv
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

def rows(path):
    if not path.exists():
        raise SystemExit(f"Missing validated input: {path}. See data/README.md")
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))

def main():
    daily = rows(DATA / "fx_daily.csv")
    interventions = rows(DATA / "interventions.csv")
    daily = sorted(daily, key=lambda r: r["date"])
    dates = [r["date"] for r in daily]
    prices = [float(r["usdbrl_ptax_sale"]) for r in daily]
    if len(dates) != len(set(dates)) or any(p <= 0 for p in prices):
        raise SystemExit("Duplicate dates or invalid prices")
    log_returns = [None] + [math.log(prices[i] / prices[i - 1]) for i in range(1, len(prices))]
    index = {date: i for i, date in enumerate(dates)}
    out = []
    for event in interventions:
        day = event["trade_date"]
        if day not in index:
            raise SystemExit(f"No daily PTAX row on event day {day}")
        t = index[day]
        row = {"trade_date": day, "instrument": event["instrument"]}
        row["ptax_tminus1"] = prices[t - 1] if t > 0 else ""
        for n in (5, 20):
            row[f"usd_return_{n}d_pct"] = (100 * (prices[t - 1] / prices[t - 1 - n] - 1)) if t - 1 - n >= 0 else ""
        for n in (5, 10, 20):
            window = log_returns[max(1, t - n):t]
            row[f"vol_{n}d_ann_pct"] = 100 * statistics.stdev(window) * math.sqrt(252) if len(window) == n else ""
        out.append(row)
    path = DATA / "intervention_conditions.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["trade_date", "instrument", "ptax_tminus1", "usd_return_5d_pct", "usd_return_20d_pct", "vol_5d_ann_pct", "vol_10d_ann_pct", "vol_20d_ann_pct"])
        writer.writeheader()
        writer.writerows(out)
    print(f"Wrote {len(out)} event records to {path}")

if __name__ == "__main__":
    main()
