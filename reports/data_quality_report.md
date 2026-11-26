# Data Quality Report

Generated 2026-11-24 19:53

| Check | Table | Status | Detail |
|---|---|---|---|
| unique (ticker,date) | fact_price_daily | PASS | 0 duplicates |
| close > 0 | fact_price_daily | PASS | 0 rows |
| high >= low | fact_price_daily | PASS | 0 rows |
| abs(daily return) <= 25% | fact_price_daily | PASS | 0 outlier days (review splits/bad ticks) |
| freshness <= 7 days | fact_price_daily | PASS | latest 2026-11-24 (0 days old) |
| all securities present | fact_price_daily | PASS | 8 tickers: CHP.UN, CRT.UN, FCR.UN, PMZ.UN, REI.UN, SRU.UN, TSX, XRE |
| SRU monthly distribution consistent | fact_distribution | WARN | modal amount 0.154 |
| rates within -1%..20% | fact_rate_daily | PASS | min 0.25, max 5.00 |
| KPI completeness >= 70% | fact_reit_kpi_quarterly | PASS | 74% of KPI cells populated |
| every KPI row has a source URL | fact_reit_kpi_quarterly | PASS | 0 missing |
