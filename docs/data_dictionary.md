# Data dictionary

## Dimensions

**dim_date** — one row per calendar day. `date_key` (yyyymmdd, PK), `date`, `year`, `quarter`,
`month`, `month_name`, `year_quarter` (e.g. 2026Q3), `is_month_end`, `is_weekday`.

**dim_security** — `ticker` (TSX symbol, PK), `yahoo_symbol`, `security_name`,
`role` (`target` = SRU.UN, `peer`, `benchmark` = XRE ETF and S&P/TSX Composite).

**dim_rate_series** — `series_code` (BoC Valet code, PK), `description`, `source`.

## Facts

| Table | Grain | Key columns | Measures |
|---|---|---|---|
| fact_price_daily | security × trading day | ticker, date | open, high, low, close, adj_close (CAD), volume, daily_return (decimal) |
| fact_distribution | security × ex-date | ticker, ex_date | amount_per_unit (CAD) |
| fact_rate_daily | BoC series × business day | series_code, date | value (% p.a.; USD/CAD as rate) |
| fact_reit_kpi_quarterly | REIT × fiscal quarter | ticker, fiscal_quarter | ffo_per_unit_diluted, affo_per_unit_diluted (CAD), payout_ratio_affo_pct, occupancy_pct, debt_to_aggregate_assets_pct, adj_debt_to_adj_ebitda_x, nav_per_unit_diluted, same_property_noi_growth_pct, source_url |
| fact_peer_snapshot | peer REIT (latest quarter) | ticker | occupancy_pct, ffo_growth_yoy_pct, distribution_yield_pct, basis/as-of text, source_url |
| fact_monthly_metrics | security × month-end | ticker, month_end | close, ttm_distribution, ttm_yield_pct, goc_5y_pct, goc_10y_pct, policy_rate_pct, usdcad, spread_vs_10y_pp |

## Definitions

* **FFO** (funds from operations) and **AFFO** (adjusted FFO) follow the REALPAC White Paper
  (January 2022) as reported by each REIT. AFFO subtracts recurring capital spending from FFO, so
  it is the better measure of cash available for distributions.
* **Payout ratio to AFFO** = declared distributions ÷ AFFO.
* **TTM yield** = sum of distributions with ex-dates in the trailing 12 months ÷ month-end close.
* **Spread vs 10y** = TTM yield − Government of Canada 10-year benchmark yield (percentage points).
* **Price/NAV** = unit price ÷ reported diluted NAV per unit; below 1.0 means a discount.

## Known gaps (documented in the report)
* Quarterly KPI cells are NULL where the figure was not disclosed in the documents collected
  (e.g. FFO for Q4 2024 and Q4 2025). The validator reports completeness (74% at last run).
* Peer occupancy is not on an identical basis (committed vs in-place, retail-only vs total);
  `occupancy_basis` records the basis for each REIT.
