# TASK — Historical trade data expansion

## December 4, 2026 — next release priorities

- [x] Preserve the November 23 P and B0 forecast values in a dated November close evaluation artifact; never retrospectively refit the November forecasts.
- [x] Record the November 2026 month-end X/M at reported press precision with a date-of-availability and reconciliation caveat.
- [x] Publish a standalone comparison dashboard for November forecast errors and December benchmark scenarios.
- [ ] Verify the November month-end numbers against the original MDIC detailed consolidated XLSX/CSV, including rounding and revisions, and update provenance accordingly.
- [ ] Collect original consolidated weekly breakdown for November (single coherent snapshot, no mixing) and verify 19-business-day calendar before appending the month to profile training.
- [ ] Collect first actual December weekly vintage, calendar and publication date. Only then compute December P/B0 forecast with pre-vintage information; do not present seasonal comparator as the weekly forecast.
- [ ] Re-run the entire tracker and profile scripts, unit tests and publication charts once original official weekly breakdown is validated. Save command, timestamp, hashes, exact model predictions and model performance report.
- [ ] Expand and audit historical vintage coverage and generate a real-time vintage-only holdout with explicit sample size; the existing 43 predictions remain a reconstructed-history diagnostic.
- [ ] Automate dashboard rendering from the machine-readable release JSON rather than manually encoding published values in HTML; assert numerical consistency between dashboard, source data and generated figures.


Owner: research intern. Scope: data acquisition and validation, not model redesign. Baseline: v0.4, 26 November 2026. Target: 2015–2026 at minimum if available; seek 2014 and earlier where feasible. Report actual coverage, not assumed coverage.

## 1. Inventory and reproduce
Read [README](README.md), [history inventory](data/history/README.md), [sources](SOURCES.md), [profile methodology](WEEKLY_PROFILE.md) and [SPE acquisition register](data/history/SPE_ACQUISITION.md). From repository root run:
```sh
python weekly-trade/backfill.py audit
python weekly-trade/advfn_archive.py audit
python -m unittest discover -s weekly-trade/tests -v
python weekly-trade/tracker.py run --as-of 2026-11-24
```
Record baseline counts, failures and coverage before changing data.

## 2. Acquire historical data (priority)
- Seek the original SPE weekly series evidenced since 2014; review the existing request draft with supervisor before sending. Ask for individual weekly X/M, period boundaries, business days, units, revisions and original release dates. Do not assume a retrospective workbook contains vintages.
- Recover dated SECEX/MDIC releases and original spreadsheets or archived copies. Use the existing crawler: `python weekly-trade/backfill.py crawl --start 2023 --end 2026 --limit 100`, then 2019–2022; extend earlier only after inspecting source paths. Review failures, pagination and mutable URLs. Preserve original files and hashes; never bypass access restrictions.
- Extend secondary ADVFN/PortalBrasil snapshots where official history is unavailable. Keep them separate from dated releases.
- Recover monthly customs X/M closures and dated revisions; use Comex Stat for retrospective monthly targets, not as proof of historical availability. Existing command: `python weekly-trade/tracker.py pull-monthly --start 2015-01 --end 2026-11`. Validate endpoint and response before accepting.
- Obtain official MDIC business-day calendar and verify each period, including November 2026.

## 3. Normalize and reconcile
Follow existing CSV contracts in data/ and data/history/; inspect headers before ingestion. Maintain reference month, week boundaries, publication date (unknown if unverified), retrieval date, source URL, snapshot ID/hash, elapsed/total business days, X/M individual and cumulative amounts where reported, monthly X/M and revision status. Units: FOB US$ million. Compute balance as X minus M. Distinguish reported from derived fields.
Do not mix weeks from different snapshots to fabricate a complete month. Reconcile weekly sums to monthly totals within documented source rounding; flag larger discrepancies (including September 2016, US$900m import discrepancy). Never silently overwrite prior vintages or impute missing weeks. Keep reconstructed snapshots distinct from genuine dated releases. A dated monthly table with weekly breakdown is not evidence of weekly publication dates.

## 4. Deliverables and acceptance
- Versioned raw sources/manifests, reproducible collection scripts and normalized CSVs following existing schemas.
- Coverage table by year/month: expected and recovered weeks, complete reconciled months, verified release vintages, calendar status, gaps and source quality.
- Audit report with discrepancies, duplicates, revision examples, exclusions and remaining blockers.
- Run existing audits/tests; record commands and results. Rerun unchanged B0 and P on expanded data only after review; report MAE/RMSE/bias by horizon for X/M/balance, with reconstructed and genuine-vintage evaluations separate. Preserve baseline report and date new outputs.
- Submit changes on a branch/PR for review. Do not modify model parameters or promote unverified rows into the live dataset without approval. Do not commit credentials or confidential material.

First checkpoint: source inventory, baseline reproduction and feasibility of SPE acquisition. Second: expanded data and coverage report. Third: validated ingestion and unchanged-model rerun. Agree dates with supervisor; no deadline assumed.
