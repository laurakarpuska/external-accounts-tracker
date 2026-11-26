# Historical backfill — cut-off 2026-11-24

This is a research data layer. **Since v0.4 (2026-11-26), complete reconciled months train the reconstructed weekly-profile extension called by tracker.py. They are not promoted to its genuine-vintage backtest.** See [weekly-profile methodology](../../WEEKLY_PROFILE.md). No date is assigned to third-party snapshots unless it is evidenced by their publication. No missing weeks are filled.

## Recovered data
- `weekly_snapshots.csv`: 85 individual weekly-flow observations in 22 month snapshots, January 2025–October 2026. 15 rows from dated official SECEX monthly releases for August, September and October 2026, 70 from PortalBrasil's 2025/2026 archived tables. The latter are explicitly secondary, and often partial; source pages display evolving/undated snapshots. A month represented is NOT a fully recovered month. All weekly figures are in US$ million, not cumulative. Source date (when known), source URL, retrieval date, original reported daily averages and inferred days are preserved.
- `snapshot_coverage.csv`: one record per monthly snapshot, with weeks recovered, business days inferred independently from export/import averages, and published accumulated totals when the source excerpt provided them. Difference tolerances cover display rounding (up to US$0.6m); where total not available it is blank, not inferred as official.
- `weekly_news_review.csv`: 7 official article candidates, October 2023–May 2026, accumulated month-to-date values, page metadata and body-date evidence separately. Some pages were migrated in October/November 2026 and display a publication date that conflicts with the body. One candidate has no reliable original date. No candidate is automatically admitted to the nowcast. All are manually transcribed from public search excerpts; live HTML is not stored yet because direct network access was unavailable. Verify against release calendar and archive independent contemporary copies before promotion.
- `monthly_2026_snapshots.csv`: three official monthly publication dates (2026-09-04, 2026-10-06, 2026-11-06); 20 month/vintage rows. Never backdate a revised monthly value to its reference month. For September 2026, 06 Oct release X=34,418.1, M=26,677.5; 06 Nov revised X=33,962.6, M=26,692.5. The revision is real in the recovered tables and demonstrates why vintages matter.
- Official monthly notes are mutable URLs; archived search snapshots provided the dates and values above. Treat the URL plus recorded snapshot date as the identifier, not a promise that current HTTP contents match it. The raw bytes of these old snapshots were unavailable.

## Reproduce the extraction of profiles, not a real-time backtest
From repo root:

```sh
python weekly-trade/backfill.py audit
python -m unittest discover -s weekly-trade/tests -v
```

Outputs in weekly-trade/output/history. Audit checks chronological contiguity within each snapshot, independent business-day ratios, and reconciliation to reported totals. It constructs MTD sums from **one** common snapshot only and sets realtime_eligible=false for every row.

To extend via official news archive (online; resumable; caches by URL and archives SHA-256):
```sh
python weekly-trade/backfill.py crawl --start 2023 --end 2026 --limit 100
python weekly-trade/backfill.py crawl --start 2019 --end 2022 --limit 100
```
Run again to process remaining discoveries. `--refresh` re-fetches intentionally; normal runs use cached copies. Review crawl_index.csv for failed folders and pagination caps; crawl_candidates.csv contains parsed data or explicit failures. Old Ministry of Economy URLs are unverified candidates, not asserted to be complete. No automated promotion. Archive data/history/raw and provenance before manual review. The crawler has not run against the live internet in this session.

## Validation and next data gates
1. Obtain MDIC calendar workbook (official link on [raw data page](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta)). Verify business days and period cutoffs before promotion.
2. Resolve publication date, later edit, amounts and precision against release schedule/contemporaneous reporting. Missing dates remain unknown. Official release notices with only a mutable link are NOT a vintage.
3. Collect genuine archives via web archive CDX for both old/new domains and historical paths, respecting access policies; prioritize original HTML/summary spreadsheet. Explore Ministry of Finance/SPE internal weekly series (published chart is evidence of a series, not evidence of its vintage policy). Ask for raw figures, cutoff, revisions, and coverage. No claim of recovery for 2015–2022.
4. Promote only reviewed MTD releases with verified date, business-day denominator and source to the live weekly CSV; label reconstructions distinctly and evaluate sensitivity to rounding/revisions. The earlier hold on model development was superseded by the user's instruction to build with the available history: v0.4 now fits a parsimonious pooled profile to complete reconciled snapshots and evaluates it in a chronological reconstruction. This is not a true historical-vintage test.

## Sources
- [PortalBrasil 2025](https://portalbrasil.net/indices/balanca-comercial-brasileira/balanca-comercial-brasileira-2025/), [2026](https://portalbrasil.net/indices/balanca-comercial-brasileira/balanca-comercial-brasileira-2026/): month archives found with weekly tables. 2022–24 annual pages inspected contain only monthly tables; no weekly observations claimed there.
- Official month notes: source URLs per row; original dates above.
- [MDIC FAQ](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/perguntas-frequentes-faq/6-como-acesso-os): old weekly files overwritten, revisions within current month.
- [MDIC October 2026 news listing](https://www.gov.br/mdic/pt-br/assuntos/noticias/2026/outubro): archive pattern verified; some releases link to current data without preserved numbers.
- [SPE September 2025 macro panorama](https://www.gov.br/fazenda/pt-br/central-de-conteudo/publicacoes/conjuntura-economica/panorama-macroeconomico/2025/panmacro_spe_slides_-setembro2025.pdf): published weekly-series chart (not raw historical observations).

## SPE acquisition and 2015–2019 alternative (v0.3)
See [SPE_ACQUISITION.md](SPE_ACQUISITION.md) for evidence of the chart since 2014, contact/request drafts (not sent), and ingestion requirements. [advfn_month_end.csv](advfn_month_end.csv) adds 103 secondary weekly flows in 21 distinct months; [advfn_coverage.csv](advfn_coverage.csv) records internal rounding checks, and [secondary_realtime_candidates.csv](secondary_realtime_candidates.csv) records five additional dated press candidates. Separate historical layer; not a true real-time archive. Direct access to some ADVFN pages was unavailable, and no automated mass collection was performed. Run `python weekly-trade/advfn_archive.py audit` offline; use `parse --html FILE --month YYYY-MM --url URL --retrieved YYYY-MM-DD --out FILE` with legitimately obtained saved HTML to expand. No change to econometric models.
