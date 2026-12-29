#!/usr/bin/env python3
"""Reproduce the 28 December update against the frozen 18 November exercise."""
import csv
import json
import math
from pathlib import Path
from project_external_accounts import baseline_2026, project_2027, complete_totals, markdown_tables

ROOT = Path(__file__).resolve().parents[1]
KEYS = ("goods_exports", "goods_imports", "services", "primary_income", "secondary_income", "idp")
CALIBRATED = KEYS[:4]


def read_monthly(path):
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return {(int(r["year"]), int(r["month"])): {k: float(r[k]) for k in (*KEYS, "current_account")} for r in rows}


def total(rows, year, months, key):
    return sum(rows[year, month][key] for month in months)


def calculate():
    inputs = json.loads((ROOT / "data/2026-11-18-projection-inputs.json").read_text())
    old_rows = read_monthly(ROOT / "data/bcb/monthly-20261120.csv")
    rows = read_monthly(ROOT / "data/bcb/monthly-20261228.csv")
    old_base = baseline_2026(inputs)
    old_forward = project_2027(inputs, old_base)
    base = dict(old_base)
    bridge = {}
    forecasts = {}
    for k in CALIBRATED:
        raw = inputs["bcb_closing_calibration_2026"][k]
        old_factor = raw["2026_q3_actual"] / raw["2025_q3_actual"]
        new_factor = total(rows, 2026, range(7, 10), k) / total(rows, 2025, range(7, 10), k)
        old_raw = raw["2026_jan_sep_actual"] + raw["2025_q4_actual"] * old_factor
        dec_old = old_rows[2025, 12][k]
        dec_new = rows[2025, 12][k]
        unrounded = total(rows, 2026, range(1, 12), k) + dec_new * new_factor
        base[k] = float(round(unrounded))
        steps = {
            "undo_original_rounding": old_raw - old_base[k],
            "jan_sep_revisions": total(rows, 2026, range(1, 10), k) - raw["2026_jan_sep_actual"],
            "oct_nov_news": total(rows, 2026, (10, 11), k) - total(old_rows, 2025, (10, 11), k) * old_factor,
            "dec_2025_revision": (dec_new - dec_old) * old_factor,
            "q3_factor_revision": dec_new * (new_factor - old_factor),
            "new_rounding": base[k] - unrounded,
        }
        bridge[k] = steps
        forecasts[k] = {"observed_jan_nov": total(rows, 2026, range(1, 12), k),
                        "december_estimate": dec_new * new_factor, "unrounded_year": unrounded,
                        "old_q3_factor": old_factor, "new_q3_factor": new_factor}
        assert math.isclose(sum(steps.values()), base[k] - old_base[k], abs_tol=1e-8)
    # Secondary income retains the original annual judgment. IDP was a judgment
    # of 88 for the year, implying a Q4 amount. Split it equally over Q4 months
    # to preserve the original implied December pace after replacing Oct-Nov.
    k = "idp"
    original_jan_sep = total(old_rows, 2026, range(1, 10), k)
    old_dec_idp = (old_base[k] - original_jan_sep) / 3
    new_jan_nov_idp = total(rows, 2026, range(1, 12), k)
    base[k] = new_jan_nov_idp + old_dec_idp
    bridge[k] = {
        "jan_sep_revisions": total(rows, 2026, range(1, 10), k) - original_jan_sep,
        "oct_nov_news": total(rows, 2026, (10, 11), k) - 2 * old_dec_idp,
    }
    forecasts[k] = {"observed_jan_nov": new_jan_nov_idp, "december_estimate": old_dec_idp,
                    "unrounded_year": base[k]}
    bridge["secondary_income"] = {"annual_judgment_unchanged": 0.0}
    forecasts["secondary_income"] = {
        "observed_jan_nov": total(rows, 2026, range(1, 12), "secondary_income"),
        "december_estimate": base["secondary_income"] - total(rows, 2026, range(1, 12), "secondary_income"),
        "unrounded_year": base["secondary_income"],
    }
    # Oil remains the original ANP-based estimate; revised BP totals change the residual.
    for direction, flows in (("exports", ("crude_exports", "products_exports")),
                             ("imports", ("crude_imports", "products_imports"))):
        base["other_" + direction + "_including_bp_adjustments"] = base["goods_" + direction] - sum(
            base["oil"][flow]["usd_bn"] for flow in flows)
    base["other_goods_balance"] = base["other_exports_including_bp_adjustments"] - base["other_imports_including_bp_adjustments"]
    base.pop("closing_calculation", None)
    base.pop("oil_q4_estimate", None)
    complete_totals(base)
    forward = project_2027(inputs, base)
    revision = {}
    for period, before, after in (("2026", old_base, base), ("2027", old_forward, forward)):
        revision[period] = {k: after[k] - before[k] for k in
            ("goods_exports", "goods_imports", "goods_balance", "services", "primary_income",
             "secondary_income", "current_account", "idp", "current_account_pct_gdp", "idp_pct_gdp")}
        assert math.isclose(revision[period]["current_account"], sum(revision[period][k] for k in
            ("goods_balance", "services", "primary_income", "secondary_income")), abs_tol=1e-8)
    # Exact propagation with oil and all 2027 assumptions fixed.
    propagation = {
        "export_base": revision["2026"]["goods_exports"],
        "export_growth_interaction": revision["2026"]["goods_exports"] * inputs["assumptions_2027"]["other_exports_volume_growth"],
        "import_base": -revision["2026"]["goods_imports"],
        "import_growth_interaction": -revision["2026"]["goods_imports"] * inputs["assumptions_2027"]["other_imports_volume_growth"],
    }
    # Original other-goods price growth is zero. Fail if assumptions change.
    assert inputs["assumptions_2027"]["other_exports_usd_price_growth"] == 0
    assert inputs["assumptions_2027"]["other_imports_usd_price_growth"] == 0
    assert math.isclose(sum(propagation.values()), revision["2027"]["current_account"], abs_tol=1e-8)
    assert math.isclose(sum(bridge["idp"].values()), revision["2026"]["idp"], abs_tol=1e-8)
    for k in CALIBRATED:
        assert math.isclose(sum(bridge[k].values()), revision["2026"][k], abs_tol=1e-8)
    observed = {k: total(rows, 2026, range(1, 12), k) for k in KEYS}
    observed["goods_balance"] = observed["goods_exports"] - observed["goods_imports"]
    observed["current_account"] = total(rows, 2026, range(1, 12), "current_account")
    def coverage(p):
        deficit = -p["current_account"]
        return {"idp_to_deficit_pct": 100 * p["idp"] / deficit if deficit > 0 else None,
                "idp_less_deficit": p["idp"] - deficit}
    # Alternative only, keeping the old year-on-year IDP dollar change of -3.
    carry = dict(forward)
    carry["idp"] = base["idp"] + old_forward["idp"] - old_base["idp"]
    scenarios = []
    for label, overrides in (
        ("Other import volume -2%", {"other_imports_volume_growth": -.02}),
        ("Other import volume +3%", {"other_imports_volume_growth": .03}),
        ("Brent USD 55", {"brent_2027": 55}),
        ("Brent USD 75", {"brent_2027": 75}),
        ("Crude export volume +5%", {"crude_export_volume_growth": .05}),
        ("No improvement in services or primary income", {"services": base["services"], "primary_income": base["primary_income"]}),
    ):
        case = project_2027(inputs, base, overrides)
        scenarios.append({"label": label, "overrides": overrides, "current_account": case["current_account"],
                          "current_account_pct_gdp": case["current_account_pct_gdp"]})
    return {"sensitivities_2027": scenarios, "metadata": {"cutoff": "2026-12-28", "bcb_last_observation": "2026-11",
            "oil_vintage": "2026-09 (unchanged)", "status": "Conditional data-only update; no changes to 2027 assumptions",
            "source": "https://github.com/laurakarpuska/external-accounts-tracker/blob/ac92aad7bca7e8a2f59c3f583bd9cfaa8ae3d2d1/data/bcb/monthly.csv",
            "prior_vintage": "2026-11-20 BCB snapshot; original exercise inputs dated 2026-11-18",
            "idp_december_method": "Equal monthly allocation of the original implied Q4 IDP, not an observed flow",
            "units": "USD billions except ratios in percent"},
        "observed_jan_nov_2026": observed, "closing_estimates": forecasts,
        "old_2026": old_base, "updated_2026": base, "old_2027": old_forward, "updated_2027": forward,
        "revision_2026_steps": bridge, "revisions": revision, "forward_revision_bridge": propagation,
        "coverage": {"observed_jan_nov": coverage(observed), "old_2026": coverage(old_base),
                     "updated_2026": coverage(base), "old_2027": coverage(old_forward),
                     "updated_2027": coverage(forward), "alternative_2027_carry": coverage(carry)},
        "alternative_2027_carry": {"idp": carry["idp"], "rule": "Preserve original -3bn change from 2026"},
        "december_idp_zero_2026": new_jan_nov_idp,
        "checks": "All revision bridges and accounting identities passed within floating-point tolerance"}


def main():
    out = calculate()
    dest = ROOT / "data/2026-12-28-projection-results.json"
    dest.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    render_tables(out)
    print("Wrote", dest)



def render_tables(r):
    lines = ["# External accounts projection tables — 28 December 2026", "",
             "USD bn unless indicated. A = observed, E = estimated year-end, P = conditional projection.",
             "The 2026 full year is not yet observed. Figures may differ due to rounding.", "",
             "## Levels and revisions", "",
             "| Item | Jan–Nov 2026 A | Nov 18: 2026 E | Updated 2026 E | Revision | Nov 18: 2027 P | Updated 2027 P | Revision |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    labels = {"goods_exports": "Goods exports", "goods_imports": "Goods imports",
              "goods_balance": "Goods balance", "services": "Services", "primary_income": "Primary income",
              "secondary_income": "Secondary income", "current_account": "Current account",
              "current_account_pct_gdp": "Current account / GDP (%)", "idp": "Inward direct investment (IDP)",
              "idp_pct_gdp": "IDP / GDP (%)"}
    def f(x, digits=1):
        return f"{x:,.{digits}f}"
    for k, label in labels.items():
        o = r["observed_jan_nov_2026"]
        values = [f(o[k]) if k in o else "—"]
        for year in ("2026", "2027"):
            values += [f(r["old_" + year][k]), f(r["updated_" + year][k]),
                       f(r["revisions"][year][k], 2)]
        lines.append("| " + label + " | " + " | ".join(values) + " |")
    lines += ["", "## December 2026 closing assumptions", "",
              "| Item | Jan–Nov observed | December estimate | Full-year unrounded |",
              "|---|---:|---:|---:|"]
    for k, v in r["closing_estimates"].items():
        lines.append(f"| {labels[k]} | {f(v['observed_jan_nov'])} | {f(v['december_estimate'])} | {f(v['unrounded_year'], 3)} |")
    lines += ["", "The four calibrated balance-of-payments flows are rounded to whole billions as in the original model. "
              "The IDP December estimate preserves one third of the original implied Q4 flow. Secondary income retains the original annual judgment.",
              "", "## 2026 revision bridge", "",
              "| Step | Exports | Imports | Services | Primary income | IDP |",
              "|---|---:|---:|---:|---:|---:|"]
    step_labels = [("undo_original_rounding", "Undo original rounding"), ("jan_sep_revisions", "Jan–Sep revisions"),
                   ("oct_nov_news", "Oct–Nov actual less old estimate"), ("dec_2025_revision", "December 2025 revision"),
                   ("q3_factor_revision", "Updated Q3 growth factor"), ("new_rounding", "New rounding")]
    for step, label in step_labels:
        vals = [r["revision_2026_steps"][k].get(step, 0) for k in (*CALIBRATED, "idp")]
        lines.append("| " + label + " | " + " | ".join(f(v, 3) for v in vals) + " |")
    lines.append("| Total revision | " + " | ".join(f(r["revisions"]["2026"][k], 3) for k in (*CALIBRATED, "idp")) + " |")
    lines += ["", "## 2027 current-account revision bridge", "",
              "| Channel | USD bn |", "|---|---:|"]
    for k, label in [("export_base", "Export base"), ("export_growth_interaction", "Export growth interaction"),
                     ("import_base", "Import base"), ("import_growth_interaction", "Import growth interaction")]:
        lines.append(f"| {label} | {f(r['forward_revision_bridge'][k], 2)} |")
    lines += [f"| Total | {f(r['revisions']['2027']['current_account'], 2)} |", "",
              "## IDP coverage of the current-account deficit", "",
              "| Period | IDP / deficit (%) | IDP less deficit, USD bn |", "|---|---:|---:|"]
    for k, label in [("observed_jan_nov", "Jan–Nov 2026 A"), ("old_2026", "Original 2026 E"),
                     ("updated_2026", "Updated 2026 E"), ("old_2027", "Original 2027 P"),
                     ("updated_2027", "Updated 2027 P"), ("alternative_2027_carry", "2027 alternative IDP carry")]:
        v = r["coverage"][k]
        lines.append(f"| {label} | {f(v['idp_to_deficit_pct'])} | {f(v['idp_less_deficit'])} |")
    lines += ["", f"The alternative keeps the original USD 3 bn year-on-year IDP decline, giving USD {f(r['alternative_2027_carry']['idp'])} bn in 2027. "
              f"With zero December IDP, 2026 would close at USD {f(r['december_idp_zero_2026'])} bn.",
              "", "## Partial 2027 sensitivities", "",
              "| Change from central | Current account, USD bn | Current account / GDP (%) |", "|---|---:|---:|"]
    for case in r["sensitivities_2027"]:
        lines.append(f"| {case['label']} | {f(case['current_account'])} | {f(case['current_account_pct_gdp'], 2)} |")
    lines += ["", "These are one-at-a-time sensitivities with the GDP denominator held fixed."]
    (ROOT / "notes/2026-12-28-projection-tables.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
