# Brazil inward direct investment — sector baseline (2026-11-19)

## Source and definition
Banco Central do Brasil, **Relatório de Investimento Direto 2025**, Figure 24, year-base 2024.
https://www.bcb.gov.br/content/publicacoes/relatorioidp/RelatoriaID2024/RID_2025.pdf

The chart reports **gross inward equity flows excluding reinvested earnings** by the Brazilian recipient's economic sector, total **USD 41.3 billion** in 2024. It is NOT headline net IDP and is NOT a measure of greenfield capital expenditure. Approximate USD amounts in the CSV are computed as 41.3 * percentage / 100; they inherit chart rounding.

## Results
Financial services (20.0%), other industries (19.2%), other services (16.8%), commerce excluding vehicles (12.5%), agriculture and mineral extraction (10.9%), and electricity/utilities (10.1%) collectively account for 89.5% of this gross-equity measure. The nine displayed shares sum to 100.0%.

**Interpretation:** project announcements concentrated in manufacturing, energy and data centers are not representative of all realized foreign equity transactions. A recipient in financial services is still genuine direct investment; sector does not identify whether funds were deployed as new physical capital.

## Historical series discovered, not yet ingested
Official BCB downloadable file: https://www.bcb.gov.br/ftp/notaecon/InvEstrp.xls
Official BCB combined country-sector file: https://www.bcb.gov.br/ftp/notaecon/IDP_matriz_pais_vs_setor_p.xlsx
Index: https://www.bcb.gov.br/htms/infecon/seriehistfluxoinvdir.asp?frame=1

The file links were identified and validated as BCB download endpoints, but their binary contents could not be retrieved in this run. **No fabricated 2015–2025 historical observations have been added.** The series' frequency, first/last year, and compatibility with the 2024 RID measure must be inspected after download.

## Methodology / next tasks
1. Ingest the BCB XLS and identify the period, sector taxonomy, gross vs net, and units.
2. Harmonize sectors cautiously: preserve original BCB names and record taxonomy breaks.
3. Construct annual sector shares and amounts for 2015–2025 only where conceptually comparable.
4. Compare 2015–19 vs 2020–24 vs latest available; rank absolute USD growth and share changes.
5. Separately build instrument decomposition (equity excluding reinvestment; reinvested earnings; intercompany debt) using BCB monthly series.
6. Treat project announcements and realized IDP as separate datasets.

## Validation checks
- Sum of sector shares equals 100% within rounding.
- Gross sector flow is not forced to reconcile to net headline IDP.
- Do not use 2024 sector shares as estimates of 2026 composition.
- For a future chart, distinguish observed years from any forecast.

## First analytical question
Did the sectors receiving fresh equity shift toward energy, industry and digital infrastructure, or did services and finance remain the dominant recipients?
