"""Pooled business-day profiles and sequential news; reconstructed-history research.

The monthly level is inferred from the observed MTD amount, never the target
month's closing value. Five progress bins and 12-month shrinkage are fixed design
choices, not tuned on the evaluation months. All calculations use the stdlib.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import statistics
from dataclasses import dataclass
from pathlib import Path

import pseudo_backtest as baseline

ROOT = Path(__file__).resolve().parent
BINS = 5
SHRINK_MONTHS = 12
MIN_TRAIN = 12
FLOW_INDEX = {"X": 2, "M": 3}


def read_csv(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        if not rows:
            return  # Clear stale outputs when the new run has no observations.
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def validate_month(group):
    month, total_days, exports, imports, weeks = group
    dt.date.fromisoformat(month + "-01")
    if not weeks or not 1 <= total_days <= 31:
        raise ValueError(f"Invalid monthly calendar: {month}")
    if [w[0] for w in weeks] != list(range(1, len(weeks) + 1)):
        raise ValueError(f"Missing, repeated or unsorted week: {month}")
    if sum(w[1] for w in weeks) != total_days or any(w[1] <= 0 for w in weeks):
        raise ValueError(f"Weekly days do not sum to monthly days: {month}")
    for j, target in ((2, exports), (3, imports)):
        if not math.isfinite(target) or target <= 0:
            raise ValueError(f"Invalid closing flow: {month}")
        if any(not math.isfinite(w[j]) or w[j] < 0 for w in weeks):
            raise ValueError(f"Invalid weekly flow: {month}")
        if abs(sum(w[j] for w in weeks) - target) > 2:
            raise ValueError(f"Weekly flows do not reconcile: {month}")


def load_history(data):
    history = data / "history"
    groups = baseline.load(history)
    groups = [(m, d, x, y, sorted(w)) for m, d, x, y, w in groups]
    for group in groups:
        validate_month(group)
    return groups


def availability(data):
    result = {}
    for row in read_csv(data / "history/monthly_2026_snapshots.csv"):
        month = row["month"]
        result[month] = min(result.get(month, row["available_date"]), row["available_date"])
    return result


def prior_months(groups, month, release_date=None, known_dates=None):
    dates = known_dates or {}
    return [g for g in groups if g[0] < month and
            (release_date is None or g[0] not in dates or dates[g[0]] <= release_date)]


def historical_cdf(group, flow, progress):
    """Linear interpolation within each observed weekly block; endpoints exact.

    Normalize by the sum of one snapshot's weeks, not a different revised monthly
    vintage. The reported closing value remains the evaluation target.
    """
    if not 0 <= progress <= 1:
        raise ValueError("Progress outside [0, 1]")
    j = FLOW_INDEX[flow]
    total = sum(w[j] for w in group[4])
    target_day = progress * group[1]
    elapsed = amount = 0.0
    for _, days, x, y in group[4]:
        value = x if flow == "X" else y
        used = max(0.0, min(days, target_day - elapsed))
        amount += value * used / days
        elapsed += days
    return min(1.0, max(0.0, amount / total))


@dataclass(frozen=True)
class Profile:
    shares: tuple
    training_months: int

    def cdf(self, progress):
        if not math.isfinite(progress) or not 0 <= progress <= 1:
            raise ValueError("Progress outside [0, 1]")
        if progress == 1:
            return 1.0
        position = progress * len(self.shares)
        index = int(position)
        return sum(self.shares[:index]) + self.shares[index] * (position - index)

    def daily_index(self, progress):
        index = min(int(progress * len(self.shares)), len(self.shares) - 1)
        return 100 * len(self.shares) * self.shares[index]


def fit_profile(groups, flow, bins=BINS, shrink=SHRINK_MONTHS):
    if bins < 1 or shrink < 0:
        raise ValueError("Invalid profile configuration")
    n = len(groups)
    if n < MIN_TRAIN:
        return Profile(tuple([1 / bins] * bins), n)
    masses = []
    weight = n / (n + shrink)
    for k in range(bins):
        observed = statistics.mean(historical_cdf(g, flow, (k + 1) / bins) -
                                   historical_cdf(g, flow, k / bins) for g in groups)
        masses.append((1 - weight) / bins + weight * observed)
    # Preserve exact closure despite floating point arithmetic.
    masses = [v / sum(masses) for v in masses]
    return Profile(tuple(masses), n)


def nowcast(amount, elapsed_days, total_days, profile):
    if not math.isfinite(amount) or amount < 0 or not 0 < elapsed_days <= total_days:
        raise ValueError("Invalid MTD flow or elapsed days")
    return amount / profile.cdf(elapsed_days / total_days)


def news(previous_amount, amount, previous_days, days, total_days, profile):
    """Pre-release expected increment, innovation and implied forecast update.

    With cumulative releases this is net news INCLUDING revisions/rounding.
    With within-snapshot individual weeks it is a reconstructed weekly surprise.
    No first-week surprise is identified without an independent monthly prior.
    """
    if not 0 < previous_days <= days <= total_days:
        raise ValueError("Invalid sequential business days")
    previous_forecast = nowcast(previous_amount, previous_days, total_days, profile)
    before = profile.cdf(previous_days / total_days)
    after = profile.cdf(days / total_days)
    expected = previous_forecast * (after - before)
    observed = amount - previous_amount
    innovation = observed - expected
    return {
        "observed_increment": observed,
        "expected_increment": expected,
        "news_usd_mn": innovation,
        "news_pct": 100 * innovation / expected if expected > 0 else None,
        "forecast_before": previous_forecast,
        "forecast_after": nowcast(amount, days, total_days, profile),
        "forecast_revision": innovation / after,
    }


def rolling_backtest(groups):
    predictions, surprises = [], []
    for group in groups:
        training = prior_months(groups, group[0])
        if len(training) < MIN_TRAIN:
            continue
        profiles = {f: fit_profile(training, f) for f in FLOW_INDEX}
        prev_d = 0
        accum = {"X": 0.0, "M": 0.0}
        for week, days, x, m in group[4]:
            d = prev_d + days
            for flow, value in (("X", x), ("M", m)):
                previous_amount = accum[flow]
                accum[flow] += value
                if prev_d > 0:
                    surprises.append({"month": group[0], "week": week, "flow": flow,
                                      "kind": "within_snapshot_reconstruction",
                                      "closure_week": d == group[1],
                                      **news(previous_amount, accum[flow], prev_d, d, group[1], profiles[flow])})
            if d < group[1]:
                row = {"month": group[0], "week": week, "elapsed_days": d,
                       "total_days": group[1], "training_months": len(training),
                       "last_training_month": training[-1][0]}
                for flow, j in FLOW_INDEX.items():
                    row.update({flow: group[j], "B0" + flow: accum[flow] * group[1] / d,
                                "P" + flow: nowcast(accum[flow], d, group[1], profiles[flow])})
                predictions.append(row)
            prev_d = d
    return predictions, surprises


def score_rows(predictions):
    results = []
    for horizon in ["all"] + sorted({r["week"] for r in predictions}):
        rows = [r for r in predictions if horizon == "all" or r["week"] == horizon]
        for flow in ("X", "M", "S"):
            for model in ("B0", "P"):
                errors = [(r[model + "X"] - r[model + "M"]) - (r["X"] - r["M"])
                          if flow == "S" else r[model + flow] - r[flow] for r in rows]
                results.append({"week": horizon, "flow": flow, "model": model,
                                "n": len(errors), "months": len({r["month"] for r in rows}),
                                "mae": statistics.mean(abs(e) for e in errors),
                                "rmse": math.sqrt(statistics.mean(e * e for e in errors)),
                                "bias": statistics.mean(errors)})
    return results


def live_predictions(groups, weekly, calendar, as_of, known_dates):
    forecasts, surprises = [], []
    previous = {}
    previous_forecasts = {}
    eligible = [r for r in weekly if r["release_date"] <= as_of]
    if eligible:
        latest = max(eligible, key=lambda r: (r["month"], r["release_date"]))
        if latest["month"] not in calendar:
            raise ValueError("Latest weekly release missing official/provisional calendar")
    for row in sorted(weekly, key=lambda r: (r["release_date"], r["month"])):
        if row["release_date"] > as_of or row["month"] not in calendar:
            continue
        month = row["month"]
        total_days = int(calendar[month]["total_days"])
        days = int(row["elapsed_days"])
        training = prior_months(groups, month, row["release_date"], known_dates)
        result = {"month": month, "release_date": row["release_date"], "week": int(row["week"]),
                  "elapsed_days": days, "total_days": total_days,
                  "calendar_status": calendar[month]["status"], "source_type": row["source_type"],
                  "training_months": len(training), "method": "P" if len(training) >= MIN_TRAIN else "B0_fallback"}
        for flow, field in (("X", "exports_usd_mn"), ("M", "imports_usd_mn")):
            profile = fit_profile(training, flow)
            amount = float(row[field])
            result["B0" + flow] = nowcast(amount, days, total_days, Profile((1.0,), 0))
            result["P" + flow] = nowcast(amount, days, total_days, profile)
            prev = previous.get(month)
            if prev and 0 < int(prev["elapsed_days"]) <= days:
                update = news(float(prev[field]), amount, int(prev["elapsed_days"]), days, total_days, profile)
                recorded = previous_forecasts[month]["P" + flow]
                surprises.append({"month": month, "release_date": row["release_date"],
                                  "previous_release_date": prev["release_date"],
                                  "previous_elapsed_days": int(prev["elapsed_days"]),
                                  "elapsed_days": days,
                                  "week": int(row["week"]), "flow": flow,
                                  "kind": "net_cumulative_news_including_revisions_and_rounding",
                                  "calendar_status": calendar[month]["status"],
                                  **update,
                                  "previous_forecast_recorded": recorded,
                                  "profile_revision": update["forecast_before"] - recorded,
                                  "total_forecast_revision": result["P" + flow] - recorded})
        result["PS"] = result["PX"] - result["PM"]
        result["B0S"] = result["B0X"] - result["B0M"]
        forecasts.append(result)
        previous[month] = row
        previous_forecasts[month] = result
    return forecasts, surprises


def descriptive_stack(groups):
    rows = []
    for month, total_days, x, m, weeks in groups:
        elapsed = 0
        for week, days, xx, mm in weeks:
            rows.append({"month": month, "week": week, "days": days, "total_days": total_days,
                         "progress_mid": (elapsed + days / 2) / total_days,
                         "x_index": 100 * (xx / days) / (x / total_days),
                         "m_index": 100 * (mm / days) / (m / total_days)})
            elapsed += days
    return rows


def chart_payload(groups, predictions, live, as_of):
    months = []
    for month in sorted({r["month"] for r in predictions}):
        rows = [r for r in predictions if r["month"] == month]
        months.append({"month": month, "kind": "backtest", "total_days": rows[0]["total_days"],
                       "x_actual": rows[0]["X"], "m_actual": rows[0]["M"],
                       "points": [{"week": r["week"], "elapsed_days": r["elapsed_days"],
                                   "x_b0": r["B0X"], "m_b0": r["B0M"],
                                   "x_profile": r["PX"], "m_profile": r["PM"]} for r in rows]})
    if live:
        current = max(live, key=lambda r: (r["month"], r["release_date"]))["month"]
        if current not in {g[0] for g in groups}:
            rows = [r for r in live if r["month"] == current]
            months.append({"month": current, "kind": "current", "total_days": rows[0]["total_days"],
                           "x_actual": None, "m_actual": None,
                           "points": [{"week": r["week"], "elapsed_days": r["elapsed_days"],
                                       "x_b0": r["B0X"], "m_b0": r["B0M"],
                                       "x_profile": r["PX"], "m_profile": r["PM"]} for r in rows]})
    profiles = {f: fit_profile(groups, f) for f in FLOW_INDEX}
    return {
        "meta": {"as_of": as_of, "latest_release": max(live, key=lambda r: (r["month"], r["release_date"]))["release_date"] if live else None,
                 "training_months": len(groups), "initial_training_months": MIN_TRAIN,
                 "test_months": len({r["month"] for r in predictions}),
                 "forecast_points": len(predictions),
                 "historical_note": "Meses descontínuos; reconstrução com snapshots, sem vintages históricas semanais."},
        "months": months,
        "stack": descriptive_stack(groups),
        "profile_curve": [{"progress": k / 100, "x_index": profiles["X"].daily_index(k / 100),
                           "m_index": profiles["M"].daily_index(k / 100)} for k in range(101)],
    }


def build_report(data, output, as_of, weekly=None, cal=None):
    dt.date.fromisoformat(as_of)
    groups = load_history(data)
    dates = availability(data)
    # The report never evaluates future closing months, including known official releases.
    groups = [g for g in groups if g[0] < as_of[:7] and (g[0] not in dates or dates[g[0]] <= as_of)]
    if weekly is None or cal is None:
        import tracker
        weekly, _, cal = tracker.load(data)
    predictions, historical_news = rolling_backtest(groups)
    live, current_news = live_predictions(groups, weekly, cal, as_of, dates)
    scores = score_rows(predictions) if predictions else []
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "predictions.csv", predictions)
    write_csv(output / "scores.csv", scores)
    write_csv(output / "weekly_surprises.csv", historical_news)
    write_csv(output / "live_nowcasts.csv", live)
    write_csv(output / "release_news.csv", current_news)
    write_csv(output / "stacked_weeks.csv", descriptive_stack(groups))
    profiles = {f: fit_profile(groups, f) for f in FLOW_INDEX}
    profile_rows = [{"flow": f, "bin": k + 1, "progress_start": k / BINS,
                     "progress_end": (k + 1) / BINS, "share": share,
                     "daily_index": 100 * BINS * share, "training_months": len(groups)}
                    for f, p in profiles.items() for k, share in enumerate(p.shares)]
    write_csv(output / "profile_bins.csv", profile_rows)
    payload = chart_payload(groups, predictions, live, as_of)
    (output / "chart_data.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sources = [data / "history" / n for n in ("advfn_coverage.csv", "advfn_month_end.csv",
               "monthly_2026_snapshots.csv", "weekly_snapshots.csv")]
    sources += [p for p in (data / "weekly_seed.csv", data / "weekly_captured.csv", data / "calendar.csv") if p.exists()]
    latest = max(live, key=lambda r: (r["month"], r["release_date"])) if live else None
    summary = {"as_of": as_of, "complete_months": len(groups),
               "weekly_rows": sum(len(g[4]) for g in groups), "initial_training_months": MIN_TRAIN,
               "test_months": len({r["month"] for r in predictions}), "forecast_points": len(predictions),
               "design": {"progress_bins": BINS, "shrink_months": SHRINK_MONTHS, "tuned_on_test": False},
               "evaluation": "reconstructed chronological backtest, not a real-time vintage test",
               "scores": [r for r in scores if r["week"] == "all"],
               "latest": latest,
               "latest_news": [r for r in current_news if latest and r["month"] == latest["month"] and r["release_date"] == latest["release_date"]],
               "input_sha256": {str(p.relative_to(data)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"summary": summary, "live": live}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--out", type=Path, default=ROOT / "reports/weekly-profile")
    parser.add_argument("--as-of", default=dt.date.today().isoformat())
    args = parser.parse_args()
    result = build_report(args.data_dir, args.out, args.as_of)
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
