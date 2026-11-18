#!/usr/bin/env python3
"""Reproduce the dated Brazil external-account working projection.

Python standard library only. No network calls. Inputs distinguish observed data,
the 2026 closing estimate, user-supplied Brent assumptions, and own 2027 judgments.
Run from the repository root: python scripts/project_external_accounts.py
"""

import argparse
import copy
import json
import math
from pathlib import Path


FLOWS = ("crude_exports", "crude_imports", "products_exports", "products_imports")
SIGNS = {"crude_exports": 1, "products_exports": 1,
         "crude_imports": -1, "products_imports": -1}


def complete_totals(result):
    result["goods_balance"] = result["goods_exports"] - result["goods_imports"]
    result["current_account"] = sum(result[k] for k in
        ("goods_balance", "services", "primary_income", "secondary_income"))
    result["current_account_pct_gdp"] = 100 * result["current_account"] / result["gdp_usd_bn"]
    result["idp_pct_gdp"] = 100 * result["idp"] / result["gdp_usd_bn"]
    return result


def baseline_2026(inputs):
    baseline, closing_detail = {}, {}
    for key, raw in inputs["bcb_closing_calibration_2026"].items():
        factor = raw["2026_q3_actual"] / raw["2025_q3_actual"]
        unrounded = raw["2026_jan_sep_actual"] + raw["2025_q4_actual"] * factor
        baseline[key] = float(round(unrounded))
        closing_detail[key] = {"q3_yoy_factor": factor, "unrounded_2026": unrounded,
            "rounded_2026": baseline[key],
            "implied_q4_2026": baseline[key] - raw["2026_jan_sep_actual"]}
    baseline.update(inputs["bcb_closing_judgment_2026"])
    baseline["gdp_usd_bn"] = inputs["gdp_2026_anchor"]["usd_billions"]
    oil, q4 = {}, {}
    q4_inputs = inputs["oil_q4_2026_assumptions"]
    for key in FLOWS:
        observed = inputs["oil_observed_jan_sep_2026"][key]
        quarter = inputs["oil_observed_q3_2026"][key]
        unit_value = quarter["usd_fob"] / quarter["barrels"]
        if key == "crude_exports":
            volume = q4_inputs["crude_export_barrels_per_day"] * q4_inputs["days"]
        else:
            volume = quarter["barrels"] * q4_inputs["days"] / quarter["days"]
        value = volume * unit_value
        annual_volume = observed["barrels"] + volume
        annual_value = observed["usd_fob"] + value
        oil[key] = {"usd_bn": annual_value / 1e9, "barrels": annual_volume,
                    "mbd": annual_volume / 365 / 1e6,
                    "unit_value_usd_per_barrel": annual_value / annual_volume}
        q4[key] = {"barrels": volume, "unit_value_usd_per_barrel": unit_value,
                   "usd_bn": value / 1e9}
    baseline["oil"] = oil
    baseline["other_exports_including_bp_adjustments"] = baseline["goods_exports"] - sum(
        oil[k]["usd_bn"] for k in ("crude_exports", "products_exports"))
    baseline["other_imports_including_bp_adjustments"] = baseline["goods_imports"] - sum(
        oil[k]["usd_bn"] for k in ("crude_imports", "products_imports"))
    baseline["oil_balance"] = sum(SIGNS[k] * oil[k]["usd_bn"] for k in FLOWS)
    baseline["other_goods_balance"] = baseline["other_exports_including_bp_adjustments"] - baseline["other_imports_including_bp_adjustments"]
    baseline["closing_calculation"] = closing_detail
    baseline["oil_q4_estimate"] = q4
    return complete_totals(baseline)


def project_2027(inputs, base, overrides=None):
    assumptions = dict(inputs["assumptions_2027"])
    assumptions.update(overrides or {})
    change = assumptions["brent_2027"] / assumptions["brent_2026"] - 1
    result = {key: assumptions[key] for key in
              ("services", "primary_income", "secondary_income", "idp")}
    oil = {}
    for flow in FLOWS:
        stem = flow.removesuffix("s")
        growth = assumptions[stem + "_volume_growth"]
        beta_key = "crude_price_beta" if flow.startswith("crude") else stem + "_price_beta"
        price_change = assumptions[beta_key] * change
        if flow == "products_imports" and assumptions["products_import_price_growth_override"] is not None:
            price_change = assumptions["products_import_price_growth_override"]
        volume = base["oil"][flow]["barrels"] * (1 + growth)
        price = base["oil"][flow]["unit_value_usd_per_barrel"] * (1 + price_change)
        oil[flow] = {"barrels": volume, "mbd": volume / 365 / 1e6,
                     "unit_value_usd_per_barrel": price, "usd_bn": volume * price / 1e9,
                     "volume_growth": growth, "usd_price_growth": price_change}
    result["oil"] = oil
    for direction in ("exports", "imports"):
        name = "other_" + direction + "_including_bp_adjustments"
        result[name] = base[name] * (1 + assumptions["other_" + direction + "_volume_growth"]) * (
            1 + assumptions["other_" + direction + "_usd_price_growth"])
        result["goods_" + direction] = result[name] + oil["crude_" + direction]["usd_bn"] + oil["products_" + direction]["usd_bn"]
    result["oil_balance"] = sum(SIGNS[k] * oil[k]["usd_bn"] for k in FLOWS)
    result["other_goods_balance"] = result["other_exports_including_bp_adjustments"] - result["other_imports_including_bp_adjustments"]
    result["gdp_brl_bn"] = inputs["gdp_2026_anchor"]["brl_billions"] * (1 + assumptions["real_gdp_growth"]) * (1 + assumptions["gdp_deflator_growth"])
    result["gdp_usd_bn"] = result["gdp_brl_bn"] / assumptions["average_brl_per_usd"]
    result["assumptions"] = assumptions
    return complete_totals(result)


def compact_case(label, result):
    return {"label": label, **{k: result[k] for k in
        ("goods_exports", "goods_imports", "goods_balance", "current_account",
         "current_account_pct_gdp", "gdp_usd_bn")}}


def calculate(inputs):
    base = baseline_2026(inputs)
    central = project_2027(inputs, base)
    bridge_keys = ("oil_balance", "other_goods_balance", "services", "primary_income", "secondary_income")
    bridge = {k: central[k] - base[k] for k in bridge_keys}
    assert math.isclose(sum(bridge.values()), central["current_account"] - base["current_account"], abs_tol=1e-10)
    assert math.isclose(central["goods_balance"], central["oil_balance"] + central["other_goods_balance"], abs_tol=1e-10)
    for period in (base, central):
        for flow in FLOWS:
            item = period["oil"][flow]
            assert math.isclose(item["barrels"] * item["unit_value_usd_per_barrel"] / 1e9,
                                item["usd_bn"], abs_tol=1e-10)
    scenarios = [
        ("Demais importações: volume -2%", {"other_imports_volume_growth": -.02}),
        ("Central", {}),
        ("Demais importações: volume +3%", {"other_imports_volume_growth": .03}),
        ("Brent US$55", {"brent_2027": 55}),
        ("Brent US$75", {"brent_2027": 75}),
        ("Volume de bruto exportado +5%", {"crude_export_volume_growth": .05}),
        ("Volume de bruto exportado +15%", {"crude_export_volume_growth": .15}),
        ("Serviços e renda primária sem melhora", {"services": base["services"], "primary_income": base["primary_income"]}),
        ("Preço de derivados importados cai apenas 15%", {"products_import_price_growth_override": -.15}),
        ("Preço das demais exportações -2%", {"other_exports_usd_price_growth": -.02}),
        ("Preço das demais exportações +2%", {"other_exports_usd_price_growth": .02}),
    ]
    sensitivities = []
    for label, overrides in scenarios:
        case = compact_case(label, project_2027(inputs, base, overrides))
        case["overrides"] = overrides
        case["current_account_change_from_central"] = case["current_account"] - central["current_account"]
        sensitivities.append(case)
    grid = []
    for brent in (55, 63, 75):
        for imports_growth in (-.02, .01, .03):
            result = project_2027(inputs, base, {"brent_2027": brent, "other_imports_volume_growth": imports_growth})
            grid.append({"brent": brent, "other_imports_volume_growth": imports_growth,
                "current_account": result["current_account"], "current_account_pct_gdp": result["current_account_pct_gdp"]})
    # Sensitivity of the oil split only: hold aggregate BOP2026 totals fixed.
    alternative_inputs = copy.deepcopy(inputs)
    observed_q3 = inputs["oil_observed_q3_2026"]["crude_exports"]
    alternative_inputs["oil_q4_2026_assumptions"]["crude_export_barrels_per_day"] = observed_q3["barrels"] / observed_q3["days"]
    alternative_base = baseline_2026(alternative_inputs)
    alternative = compact_case("Q4 bruto repete volume Q3; agregado BP2026 fixo", project_2027(alternative_inputs, alternative_base))
    return {"metadata": inputs["metadata"], "historical_2025": inputs["historical_2025"],
        "baseline_2026": base, "central_2027": central, "bridge_2027_minus_2026_usd_bn": bridge,
        "sensitivities_partial": sensitivities, "sensitivity_grid_partial": grid,
        "oil_split_baseline_sensitivity": alternative,
        "published_comparators": inputs["published_comparators"],
        "checks": {"goods_identity": "passed", "current_account_bridge": "passed", "oil_value_volume_price": "passed"}}


def fmt(value, digits=1):
    return f"{value:,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def markdown_tables(results):
    a, b, c = (results[k] for k in ("historical_2025", "baseline_2026", "central_2027"))
    lines = ["# Tabelas do exercício de projeção — 18/11/2026", "",
        "2025 realizado revisado do BC; 2026 estimativa de fechamento; 2027 projeção própria condicional. US$ bilhões, exceto percentuais.", "",
        "| Rubrica | 2025 A | 2026 E | 2027 P |", "|---|---:|---:|---:|"]
    for label, key in [("Exportações de bens — BP", "goods_exports"), ("Importações de bens — BP", "goods_imports"),
        ("Balança de bens — BP", "goods_balance"), ("Serviços", "services"), ("Renda primária", "primary_income"),
        ("Renda secundária", "secondary_income"), ("Conta corrente", "current_account"),
        ("Conta corrente / PIB (%)", "current_account_pct_gdp"), ("IDP", "idp"), ("IDP / PIB (%)", "idp_pct_gdp")]:
        lines.append(f"| {label} | {fmt(a[key])} | {fmt(b[key])} | {fmt(c[key])} |")
    lines += ["", "## Ponte da conta corrente", "", "| Componente | Variação 2027–2026, US$ bi |", "|---|---:|"]
    labels = {"oil_balance": "Petróleo e derivados — calibração ANP", "other_goods_balance": "Demais bens e ajustes de cobertura/valoração",
              "services": "Serviços", "primary_income": "Renda primária", "secondary_income": "Renda secundária"}
    for key, val in results["bridge_2027_minus_2026_usd_bn"].items():
        lines.append(f"| {labels[key]} | {fmt(val, 3)} |")
    lines.append(f"| Mudança da conta corrente | {fmt(c['current_account'] - b['current_account'], 3)} |")
    lines += ["", "## Sensibilidades parciais", "", "Todas as outras hipóteses e o denominador do PIB são mantidos. Não são intervalos de confiança nem cenários macroeconômicos completos.", "",
        "| Alteração isolada | Bens, US$ bi | Conta corrente, US$ bi | Conta corrente / PIB, % |", "|---|---:|---:|---:|"]
    for case in results["sensitivities_partial"]:
        lines.append(f"| {case['label']} | {fmt(case['goods_balance'])} | {fmt(case['current_account'])} | {fmt(case['current_account_pct_gdp'], 2)} |")
    return "\n".join(lines) + "\n"


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, default=root / "data/2026-11-18-projection-inputs.json")
    parser.add_argument("--output", type=Path, default=root / "data/2026-11-18-projection-results.json")
    parser.add_argument("--tables", type=Path, default=root / "notes/2026-11-18-projection-tables.md")
    args = parser.parse_args()
    inputs = json.loads(args.inputs.read_text(encoding="utf-8"))
    results = calculate(inputs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.tables.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.tables.write_text(markdown_tables(results), encoding="utf-8")
    print(json.dumps({"baseline_2026": compact_case("2026", results["baseline_2026"]),
        "central_2027": compact_case("2027", results["central_2027"]), "checks": results["checks"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
