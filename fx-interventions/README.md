# FX interventions and flows tracker

**Started:** 2026-11-19 | **Status:** research scaffold, not automated.

## Research question

What explains the BCB's choice of FX intervention instrument? Does the choice reflect demand for physical USD liquidity, funding/basis market conditions, a change in private-sector FX exposure, or an effort to smooth disorderly market conditions?

The immediate case is the **19 November 2026 USD 1bn outright spot sale**, contrasted with recent **spot sales combined with reverse FX swaps**. We do **not** identify a motive from the instrument choice alone. Source validation and detailed transaction reconciliation remain necessary.

## Files

- [2026-11-19 episode note](notes/2026-11-19-spot-sale.md): intervention hypotheses, descriptive comparison and important qualifications.
- [Instrument guide](notes/instrument-guide.md): economic mechanisms and cross-market distinctions.
- [Data dictionary](data/README.md): panel specifications, source hierarchy and definitions.
- [Episode register](data/episodes.csv): initial case and relevant controls, with explicit evidence status.
- [Research agenda](RESEARCH_AGENDA.md): prioritized extensions, including FX flows and year-end seasonality.
- [Source inventory](SOURCES.md): official BCB data endpoints and checks.
- [Analysis script](scripts/analyze_interventions.py): self-contained calculation on a future validated daily panel (no implied completed dataset).

## Analytical design

1. **Intervention events**: type, auction announcement/time, trade date, settlement date, announced/accepted amounts, BCB notionals and accompanying derivatives. Do not conflate outright spot with spot-plus-reverse-swap, or transaction date with settlement date.
2. **Predetermined market conditions**: prior-day USD/BRL, 5/10/20-day return and annualized realized volatility. Daily PTAX is not an intraday executable spot quote.
3. **Cross-section**: BRL returns relative to liquid EM FX baskets over matching windows, without relying on arbitrary single peers.
4. **Flows/liquidity**: contracted FX flow, commercial vs financial flow, year-end seasonality, spot liquidity, bid–ask, futures basis/cupom cambial and funding indicators where available.
5. **Interpretation**: compare the spot decision with matched episodes, then distinguish supply of physical dollars from changes in net FX exposure.

## Status and reproducibility

This folder preserves the discussion and research design. **It does not claim the complete 52-event sample or the previously discussed 2026 calculations have been imported or independently verified.** Underlying historical files and scripts from the earlier analysis are not available as readable bytes in the current workspace. Values mentioned in the episode note are explicitly marked *provisional / previously reported*. Do not present them as regenerated results.

Public research inputs only; avoid uploading unpublished employer research materials or confidential market data.

The parent repository's current-account and trade modules are unchanged.
