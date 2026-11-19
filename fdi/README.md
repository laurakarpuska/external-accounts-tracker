# FDI / Investimento Direto no País — Brazil

Research initiated: 2026-11-19. **Status: preliminary; do not treat announced investment as realized FDI.**

## Research question
How much of Brazil's headline inward direct investment is fresh cross-border capital, and which sectors have actually received it? Can observed sectoral flows and a verified project pipeline support our 2027–28 forecast?

## Three non-interchangeable concepts
1. **Headline IDP (BOP)**: equity (including reinvested earnings) plus intercompany debt, under BCB's BPM6 accounting. Appropriate for the external accounts forecast, not synonymous with new dollar inflows.
2. **Gross equity inflows excluding reinvested earnings**: closer to new cross-border equity transactions, but includes M&A of existing assets and does not equal greenfield capex.
3. **Realized productive capex / greenfield**: economic investment in new capacity; may be financed locally or through retained earnings, so cannot be equated to BOP FDI.

**Sector of recipient ≠ financial nature of transaction.** FDI into a bank is still direct investment; intercompany debt to a manufacturer can finance productive capex.

## Baseline observations to verify and document
- BCB September 2026 headline IDP: approximately USD 11.3bn, provisionally split into USD 4.3bn equity excluding reinvestment, USD 3.8bn reinvested earnings, and USD 3.2bn intercompany operations (rounded, from earlier research discussion; recheck against the BCB release).
- Trailing 12-month IDP around USD 88.3bn / 3.43% GDP as of September 2026 (verify latest BCB release and revisions).
- BCB 2025 Direct Investment Report, year-base 2024: gross equity inflows excluding reinvestment around USD 41.3bn; preliminary sector shares financial services 20%, trade 12.5%, agriculture/extractive 10.9%, electricity/utilities 10.1%. **These shares must be independently rechecked in source tables before use in a published chart.**
- The latest annual sector breakdown may lag aggregate monthly data. Do not infer 2026 sector weights from 2024.

## Data inventory / primary sources
- BCB direct investment annual reports: https://www.bcb.gov.br/publicacoes/relatorioid
- BCB historical sector/country investment series: https://www.bcb.gov.br/htms/infecon/seriehistfluxoinvdir.asp?frame=1
- BCB external sector statistics releases: https://www.bcb.gov.br/estatisticas/estatisticassetorexterno
- BCB SGS monthly BOP collector already in this repository: scripts/update_bcb.py and data/bcb/README.md

## Work plan
1. Download official BCB sector series, record source dates, concepts, revisions, units and coverage; produce a 2015–2025 annual panel where possible.
2. Compare sector weights and dollar amounts for 2015–19, 2020–24, 2025 (if available); separately identify equity excluding reinvestment, retained earnings and intercompany debt.
3. Reconcile each component with headline IDP; document discrepancies (gross/net, valuation, coverage, methodology).
4. Build a 2027–30 project-level pipeline with project, investor, recipient sector, announced amount, financing structure, stage, execution dates, possible FDI recognition, import content, and sources. No announcement totals counted as realized IDP.
5. Assess 2027–28 forecast: headline IDP ~USD 94–95bn (3.5%, 3.4% of GDP respectively, based on current nominal GDP assumptions). Explicitly distinguish a forecast from a project sum.

## Preliminary hypotheses — not findings
- Strong headline IDP may coexist with a much smaller volume of fresh cross-border equity.
- Services and financial-sector recipients may be important, even while energy, pulp and data centers dominate project headlines.
- New projects can affect both FDI and the current account (capital-goods imports first, exports later).

## Next deliverables
- data/fdi/sector_flows.csv with documented source and classification
- data/fdi/instrument_flows.csv (equity ex-reinvestment, reinvestment, intercompany debt)
- data/fdi/project_pipeline.csv with confidence/status fields
- figures: sectoral composition over time; headline vs fresh equity vs reinvestment

**Editorial guardrail:** never describe 3.5% of GDP in headline IDP as 3.5% of GDP in new dollars entering Brazil.
