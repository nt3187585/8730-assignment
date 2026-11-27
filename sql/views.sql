-- Analysis-ready views for Power BI / Tableau (MySQL 8). Run after schema.sql + load.

CREATE OR REPLACE VIEW vw_sru_yield_spread AS
SELECT m.month_end, m.close, m.ttm_yield_pct, m.goc_10y_pct, m.policy_rate_pct,
       m.spread_vs_10y_pp
FROM fact_monthly_metrics m
WHERE m.ticker = 'SRU.UN';

CREATE OR REPLACE VIEW vw_peer_yield_latest AS
SELECT s.ticker, s.security_name, s.role, m.month_end, m.close, m.ttm_yield_pct, m.spread_vs_10y_pp
FROM fact_monthly_metrics m
JOIN dim_security s ON s.ticker = m.ticker
WHERE m.month_end = (SELECT MAX(month_end) FROM fact_monthly_metrics);

CREATE OR REPLACE VIEW vw_kpi_trend AS
SELECT k.*,
       k.ffo_per_unit_diluted
         - LAG(k.ffo_per_unit_diluted, 4) OVER (PARTITION BY k.ticker ORDER BY k.period_end)
         AS ffo_change_vs_4q_prior
FROM fact_reit_kpi_quarterly k;

CREATE OR REPLACE VIEW vw_price_vs_nav AS
SELECT k.fiscal_quarter, k.period_end, k.nav_per_unit_diluted, p.close AS close_at_quarter_end,
       ROUND(100 * (p.close / k.nav_per_unit_diluted - 1), 1) AS premium_discount_pct
FROM fact_reit_kpi_quarterly k
JOIN fact_price_daily p
  ON p.ticker = k.ticker
 AND p.date = (SELECT MAX(p2.date) FROM fact_price_daily p2
               WHERE p2.ticker = k.ticker AND p2.date <= k.period_end)
WHERE k.nav_per_unit_diluted IS NOT NULL;

CREATE OR REPLACE VIEW vw_monthly_returns AS
SELECT s.ticker, s.role, d.year, d.month,
       MAX(p.date) AS month_last_trading_day,
       EXP(SUM(LN(1 + COALESCE(p.daily_return, 0)))) - 1 AS monthly_return
FROM fact_price_daily p
JOIN dim_security s ON s.ticker = p.ticker
JOIN dim_date d     ON d.date = p.date
GROUP BY s.ticker, s.role, d.year, d.month;
CREATE OR REPLACE VIEW vw_sru_distribution_history AS
SELECT d.ex_date, d.amount_per_unit,
       SUM(d.amount_per_unit) OVER (ORDER BY d.ex_date
           ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) AS rolling_12m_distribution
FROM fact_distribution d
WHERE d.ticker = 'SRU.UN';
