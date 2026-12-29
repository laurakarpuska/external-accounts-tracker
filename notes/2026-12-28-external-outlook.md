# Brazil external accounts: stronger IDP, modest current-account revision

**Cutoff 28 December 2026.** BCB observations through November. Full-year 2026 is an estimate and 2027 is a conditional projection. See the [calculated tables](2026-12-28-projection-tables.md) and [results](../data/2026-12-28-projection-results.json).

## What changed

Inward direct investment reached USD 96.1bn in January–November, already USD 8.1bn above the original full-year estimate of USD 88bn. Preserving the original implied Q4 pace for December gives a USD 100.2bn closing estimate. The current-account deficit moves from USD 60bn to USD 62bn in 2026. Stronger goods exports are largely offset by higher imports and a larger primary-income deficit.

The 2027 deficit narrows from USD 61.1bn to USD 60.0bn, or 2.23% of GDP. The revision comes entirely from the higher 2026 goods base and its interaction with the unchanged 2027 growth assumptions. The original USD 85bn IDP judgment is retained in the data-only projection. It implies a USD 15.2bn decline from the new 2026 estimate. Preserving the original USD 3bn decline instead gives USD 97.2bn in 2027. This is a separate assumption change, not a consequence of the new data.

## Method and assumptions

The [18 November exercise](2026-11-18-projection-exercise.md) and its input file remain unchanged. The original model extrapolated Q4 goods, services and primary income using the Q3 year-on-year growth factor applied to Q4 2025. The update substitutes observed October–November flows and applies the updated Q3 factor to December 2025. The four closing flows retain the original whole-billion rounding convention. The revision bridge separates historical revisions, new observations, recalibration and rounding.

Secondary income stays at the original USD 6bn annual judgment. For IDP, the original USD 88bn annual judgment implied USD 12.3bn in Q4 after the January–September observation. The original exercise did not specify a monthly Q4 profile. We allocate that amount equally across the three months to estimate December at USD 4.1bn. This allocation is an explicit additional assumption. With zero December IDP, the year would close at USD 96.1bn. Monthly IDP can be negative.

All 2027 assumptions remain as on 18 November. Brent averages USD 89 in 2026 and USD 63 in 2027, as supplied by the author. Crude export volume rises 10%, other petroleum volumes are flat, and petroleum unit values move proportionally with Brent. Other export and import volumes grow 2% and 1%, respectively, with flat USD prices. Services and primary income are set at minus USD 56bn and minus USD 84bn. The GDP denominator retains the original real growth, deflator and average exchange-rate assumptions.

The oil calibration remains based on ANP data through September. Changes in BCB goods totals enter the residual of other goods and balance-of-payments coverage and valuation adjustments. This residual is a modeling bridge and cannot be interpreted as a measured non-oil trade series. No new oil-volume or price evidence is incorporated.

## Financing and the FX market

IDP covered 164% of the January–November current-account deficit on a balance-of-payments basis. Estimated coverage is 162% in 2026 and 142% in the 2027 data-only projection, equivalent to IDP exceeding the deficit by USD 38.2bn and USD 25.0bn, respectively. The alternative 2027 IDP assumption raises coverage to 162%. These comparisons use inward direct investment liabilities net of withdrawals, and exclude residents' direct investment abroad. They do not measure the full net financial-account balance or imply an equivalent surplus of dollars in the spot market.

The BCB reports USD 91.3bn of IDP and a USD 61.8bn current-account deficit over the 12 months through November, a different window from year-to-date. In November alone, the USD 11.3bn IDP included USD 6.0bn of reinvested earnings, USD 2.5bn of equity excluding reinvestment and USD 2.7bn of intercompany operations. Components are rounded independently. Reinvested earnings have a counterpart in primary income and need no contemporaneous FX conversion. The other components may include transactions without a domestic spot conversion as well.

For a separate market measure, the BCB reported contracted FX through 15 December of minus USD 0.626bn, comprising plus USD 2.408bn commercial and minus USD 3.034bn financial. Contracting and settlement dates can differ. This partial December figure cannot be compared directly with the full-year IDP projection. No realized FX settlement flow is inferred from IDP, and the tracker does not provide a matched cash-flow series here.

## Reproduction and sources

Run `python scripts/update_external_projection_20261228.py` from the repository root. It reads the frozen November and December monthly snapshots and the original inputs, then regenerates the JSON and tables. Run `python -m unittest discover -s tests -p 'test_external_projection_20261228.py' -v` for checks.

- [BCB monthly data at the 28 December commit](https://github.com/laurakarpuska/external-accounts-tracker/blob/ac92aad7bca7e8a2f59c3f583bd9cfaa8ae3d2d1/data/bcb/monthly.csv)
- [BCB release, 18 December, November reference month](https://www.bcb.gov.br/content/estatisticas/hist_estatisticassetorexterno/202612_Texto_de_estatisticas_do_setor_externo.pdf), including IDP composition and contracted FX through 15 December
- [Original model inputs](../data/2026-11-18-projection-inputs.json) and [original script](../scripts/project_external_accounts.py)
