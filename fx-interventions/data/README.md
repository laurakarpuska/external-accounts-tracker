# Data contract and event-study conventions

## Event register: episodes.csv

Fields: event_date (São Paulo local date), instrument, spot_usd_bn, paired_reverse_swap, amount_status, source_status, note. The initial case is a *placeholder based on the conversation*, not an imported official auction record.

## Intended event-level file: interventions.csv (not yet populated)

Fields: auction_id,announcement_datetime_brt,trade_date,settlement_date,instrument,accepted_usd,paired_swap_usd,tenor_days,auction_rate,reference_url,observation_status,source_downloaded_at.

**Positive spot_usd denotes BCB USD sales**, consistent within this module; the parent note's chart used a different purchases-positive convention. Add an explicit sign conversion when reconciling.

## Intended daily panel: fx_daily.csv (not yet populated)

Fields: date,usdbrl_ptax_sale,usdbrl_spot_close,benchmark,brl_em_relative_return,fx_flow_commercial_usd_mn,fx_flow_financial_usd_mn,spot_bid_ask,cupom_cambial,source_urls.

Use PTAX as PTAX, never label it spot close. Dataset must have continuous trading-day ordering, missing-value flags and source lineage. For a sale on date t calculate conditions using price observations **through t-1**; daily changes should be log differences unless a clearly stated alternative is implemented. Annualized realized volatility: sample standard deviation of prior N log returns × sqrt(252). Store 5/10/20-day vol and 5/20-day returns, and exact window conventions.

## Reconciliation

- Trade versus settlement date (year-end transactions can settle in January).
- Spot sold alone versus paired with reverse swaps.
- Gross reserve drawdown versus derivative-offset *net exposure*.
- Official data series definition and unit conversion.
- Public announcements versus actual accepted volume.

## Data quality

The numbers in the dated note are prior conversational findings **not validated from underlying files in this repository**. No raw official sample, full dates or matched-market panel is shipped here yet. Do not extrapolate a count of 52 to other definitions of intervention.
