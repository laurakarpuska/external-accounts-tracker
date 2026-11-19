# Research agenda — FX interventions, flows and market functioning

## Priority 1 — reproducible intervention history

- [ ] Download official BCB intervention auction records; archive request URLs, extraction dates and document identifiers.
- [ ] Build normalized event ledger with instrument type, trade date, settlement date, amount, reverse-swap pairing, and maturities.
- [ ] Reconcile BCB annual totals and unusual year-end settlement carryovers.
- [ ] Recreate 52 historical outright spot sale dates only **if** that count follows from validated filtering; flag paired trades.
- [ ] Merge prior-day PTAX/spot and compute reproducible 5/10/20-day realized vol, 5/20-day BRL returns and peer-relative moves.

## Priority 2 — flow tracker

- [ ] Ingest public BCB contracted FX flows (commercial and financial legs), including publication lag and revisions.
- [ ] Track net spot demand vs BCB supply; calculate cumulative flows by month/year.
- [ ] Construct Nov/Dec seasonal distributions by week and identify holiday/calendar settlement effects.
- [ ] Compare calendar-year outflows with BoP financial-account entries; **do not equate FX contracted flow with BOP flows**.
- [ ] Incorporate spot/futures basis, cupom cambial and bid–ask where licensed market data permit.

## Priority 3 — intervention interpretation

- [ ] Contrast outright spot sales with spot+reverse-swap and repo lines for similar pre-event volatility, USD/BRL returns and net flows.
- [ ] Build EM peer basket and normalize for broad dollar/global factors.
- [ ] Test whether 2026-11-19 resembles the liquidity/funding episodes or an episode of unusual directional BRL pressure.
- [ ] Distinguish market inference of a defended exchange rate from BCB's stated objectives.
- [ ] Track immediate and multi-day market reaction while flagging endogeneity of intervention.

## Operating rule

Update the episode register when a new BCB operation occurs; retain the original dated note and write a new note for each material episode. Every quantitative claim should cite raw series and reproducible code. No daily automated job is set up in this folder yet.
