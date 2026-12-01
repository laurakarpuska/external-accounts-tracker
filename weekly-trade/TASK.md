# TASK — Historical trade data expansion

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
