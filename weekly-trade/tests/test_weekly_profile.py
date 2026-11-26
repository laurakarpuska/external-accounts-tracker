"""Behavioral checks for calendar normalization and sequential information use."""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tracker
import weekly_profile as profile


def constant_month(month, durations):
    days = sum(durations)
    weeks = [(i + 1, d, 10.0 * d, 7.0 * d) for i, d in enumerate(durations)]
    return month, days, 10.0 * days, 7.0 * days, weeks


def rescale_month(group, x_scale, m_scale):
    month, days, x, m, weeks = group
    return month, days, x * x_scale, m * m_scale, [
        (w, d, xx * x_scale, mm * m_scale) for w, d, xx, mm in weeks
    ]


class WeeklyProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = profile.load_history(profile.ROOT / "data")

    def test_flat_profile_reproduces_business_day_benchmark(self):
        flat = profile.fit_profile([], "X")
        for days in (1, 4, 9, 13, 19):
            with self.subTest(days=days):
                amount = 1234.5 * days
                self.assertAlmostEqual(profile.nowcast(amount, days, 19, flat), amount * 19 / days)
        self.assertEqual(profile.nowcast(999.0, 19, 19, flat), 999.0)

    def test_cdf_is_positive_monotone_and_closes(self):
        for flow in ("X", "M"):
            fitted = profile.fit_profile(self.groups, flow)
            self.assertEqual(fitted.cdf(0.0), 0.0)
            self.assertEqual(fitted.cdf(1.0), 1.0)
            values = [fitted.cdf(i / 200) for i in range(201)]
            self.assertTrue(all(a < b for a, b in zip(values, values[1:])))
            self.assertTrue(all(math.isfinite(v) and 0 <= v <= 1 for v in values))
            for invalid in (-0.1, 1.1, float("nan")):
                with self.assertRaises(ValueError):
                    fitted.cdf(invalid)

    def test_constant_daily_flow_is_invariant_to_week_partition(self):
        four_weeks = constant_month("2020-01", [5, 5, 5, 5])
        five_weeks = constant_month("2020-01", [1, 5, 5, 5, 4])
        for flow in ("X", "M"):
            first = profile.fit_profile([four_weeks] * 12, flow)
            second = profile.fit_profile([five_weeks] * 12, flow)
            for i in range(101):
                fraction = i / 100
                self.assertAlmostEqual(profile.historical_cdf(four_weeks, flow, fraction), fraction)
                self.assertAlmostEqual(profile.historical_cdf(five_weeks, flow, fraction), fraction)
                self.assertAlmostEqual(first.cdf(fraction), second.cdf(fraction))
                self.assertAlmostEqual(first.cdf(fraction), fraction)

    def test_rounded_monthly_closing_does_not_change_profile(self):
        group = constant_month("2020-01", [2, 5, 5, 5, 3])
        adjusted = (group[0], group[1], group[2] + 1, group[3] - 1, group[4])
        profile.validate_month(adjusted)
        for flow in ("X", "M"):
            for fraction in (0, 0.1, 0.2, 0.7, 1):
                self.assertAlmostEqual(profile.historical_cdf(group, flow, fraction),
                                       profile.historical_cdf(adjusted, flow, fraction))

    def test_future_months_cannot_change_earlier_predictions(self):
        target_month = self.groups[12][0]
        original, _ = profile.rolling_backtest(self.groups)
        altered = [rescale_month(g, 100.0, 0.01) if g[0] > target_month else g
                   for g in self.groups]
        changed, _ = profile.rolling_backtest(altered)
        self.assertEqual([r for r in original if r["month"] == target_month],
                         [r for r in changed if r["month"] == target_month])

    def test_target_closing_and_unobserved_weeks_do_not_change_prefix_forecast(self):
        group = self.groups[12]
        weeks = [row if row[0] <= 2 else (row[0], row[1], row[2] * 3, row[3] / 2)
                 for row in group[4]]
        replacement = (group[0], group[1], sum(r[2] for r in weeks), sum(r[3] for r in weeks), weeks)
        profile.validate_month(replacement)
        original, _ = profile.rolling_backtest(self.groups)
        changed, _ = profile.rolling_backtest(self.groups[:12] + [replacement] + self.groups[13:])
        original = [r for r in original if r["month"] == group[0] and r["week"] <= 2]
        changed = [r for r in changed if r["month"] == group[0] and r["week"] <= 2]
        self.assertEqual(len(original), 2)
        for first, second in zip(original, changed):
            for key in ("B0X", "B0M", "PX", "PM"):
                self.assertEqual(first[key], second[key])
            self.assertNotEqual(first["X"], second["X"])
            self.assertNotEqual(first["M"], second["M"])

    def test_real_sample_has_common_forecast_set_and_excludes_closure(self):
        rows, surprises = profile.rolling_backtest(self.groups)
        old_rows = profile.baseline.backtest(self.groups)
        self.assertEqual(len(self.groups), 23)
        self.assertEqual(sum(len(g[4]) for g in self.groups), 113)
        self.assertEqual(len(rows), 43)
        self.assertEqual(len({r["month"] for r in rows}), 11)
        self.assertEqual(rows[0]["training_months"], 12)
        self.assertTrue(all(r["elapsed_days"] < r["total_days"] for r in rows))
        self.assertTrue(all(r["last_training_month"] < r["month"] for r in rows))
        for new, old in zip(rows, old_rows):
            self.assertEqual((new["month"], new["week"]), (old["month"], old["week"]))
            for flow in ("X", "M"):
                self.assertAlmostEqual(new["B0" + flow], old["B0" + flow])
        self.assertFalse(any(r["week"] == 1 for r in surprises))
        self.assertEqual(sum(r["closure_week"] for r in surprises), 22)

    def test_known_future_publication_is_excluded_until_release(self):
        training = self.groups[:12]
        extra = ("2026-10", 20, 200.0, 140.0,
                 [(1, 5, 170.0, 10.0), (2, 5, 10.0, 10.0),
                  (3, 5, 10.0, 10.0), (4, 5, 10.0, 110.0)])
        rows = [
            {"month": "2026-11", "release_date": date, "week": week,
             "elapsed_days": days, "exports_usd_mn": 10.0 * days,
             "imports_usd_mn": 7.0 * days, "source_type": "test"}
            for date, week, days in [("2026-11-09", 1, 5), ("2026-11-16", 2, 10),
                                     ("2026-11-23", 3, 15)]
        ]
        calendar = {"2026-11": {"total_days": 20, "status": "test"}}
        dates = {"2026-10": "2026-11-15"}
        actual, surprises = profile.live_predictions(training + [extra], rows, calendar, "2026-11-16", dates)
        control, _ = profile.live_predictions(training, rows, calendar, "2026-11-16", {})
        self.assertEqual(len(actual), 2)
        self.assertEqual(actual[0], control[0])
        self.assertEqual(actual[0]["training_months"], 12)
        self.assertEqual(actual[1]["training_months"], 13)
        self.assertNotAlmostEqual(actual[1]["PX"], control[1]["PX"])
        self.assertEqual(len(surprises), 2)
        self.assertTrue(all(r["week"] == 2 for r in surprises))
        for item in surprises:
            flow = item["flow"]
            self.assertAlmostEqual(item["previous_forecast_recorded"], actual[0]["P" + flow])
            self.assertAlmostEqual(item["total_forecast_revision"],
                                   actual[1]["P" + flow] - actual[0]["P" + flow])
            self.assertAlmostEqual(item["total_forecast_revision"],
                                   item["profile_revision"] + item["forecast_revision"])
            self.assertNotAlmostEqual(item["profile_revision"], 0.0)

    def test_news_reconciles_to_forecast_update(self):
        fitted = profile.fit_profile(self.groups, "X")
        result = profile.news(100.0, 170.0, 5, 10, 20, fitted)
        self.assertAlmostEqual(result["forecast_after"] - result["forecast_before"],
                               result["forecast_revision"])
        self.assertAlmostEqual(result["observed_increment"] - result["expected_increment"],
                               result["news_usd_mn"])
        flat = profile.Profile((1.0,), 0)
        same_days = profile.news(100.0, 90.0, 5, 5, 20, flat)
        self.assertEqual(same_days["expected_increment"], 0.0)
        self.assertIsNone(same_days["news_pct"])
        self.assertEqual(same_days["news_usd_mn"], -10.0)
        self.assertEqual(same_days["forecast_revision"], -40.0)

    def test_seed_news_is_marked_as_including_revisions_and_rounding(self):
        weekly, _, calendar = tracker.load(profile.ROOT / "data")
        forecasts, surprises = profile.live_predictions(
            self.groups, weekly, calendar, "2026-11-26", profile.availability(profile.ROOT / "data"))
        self.assertEqual(len(forecasts), 4)
        self.assertEqual(len(surprises), 4)
        self.assertTrue(all(r["week"] > 1 for r in surprises))
        self.assertTrue(all(r["kind"] == "net_cumulative_news_including_revisions_and_rounding"
                            for r in surprises))
        last = forecasts[-1]
        self.assertEqual(last["release_date"], "2026-11-23")
        self.assertEqual(last["calendar_status"], "provisional_calendar")
        for flow in ("X", "M"):
            item = next(r for r in surprises if r["release_date"] == last["release_date"] and r["flow"] == flow)
            self.assertAlmostEqual(item["forecast_after"], last["P" + flow])

    def test_missing_current_month_calendar_fails_instead_of_using_old_forecast(self):
        weekly, _, calendar = tracker.load(profile.ROOT / "data")
        missing_current = {month: value for month, value in calendar.items() if month != "2026-11"}
        with self.assertRaisesRegex(ValueError, "Latest weekly release missing"):
            profile.live_predictions(self.groups, weekly, missing_current, "2026-11-26",
                                     profile.availability(profile.ROOT / "data"))

    def test_late_closed_month_revision_does_not_hide_current_month(self):
        weekly, _, calendar = tracker.load(profile.ROOT / "data")
        late_revision = dict(weekly[0], release_date="2026-11-25",
                             exports_usd_mn="29311", imports_usd_mn="21901")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            result = profile.build_report(profile.ROOT / "data", output, "2026-11-26",
                                          weekly=weekly + [late_revision], cal=calendar)
            payload = json.loads((output / "chart_data.json").read_text(encoding="utf-8"))
        summary = result["summary"]
        self.assertEqual(summary["latest"]["month"], "2026-11")
        self.assertEqual(summary["latest"]["release_date"], "2026-11-23")
        self.assertTrue(all(r["month"] == "2026-11" and r["release_date"] == "2026-11-23"
                            for r in summary["latest_news"]))
        self.assertEqual(payload["meta"]["latest_release"], "2026-11-23")
        self.assertEqual([r["month"] for r in payload["months"] if r["kind"] == "current"],
                         ["2026-11"])


if __name__ == "__main__":
    unittest.main()
