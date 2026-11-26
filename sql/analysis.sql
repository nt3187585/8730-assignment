-- Business questions answered directly in SQL (MySQL 8).

-- Q1. Is the distribution covered? FFO/AFFO trend and payout ratio by quarter.
SELECT fiscal_quarter, ffo_per_unit_diluted, affo_per_unit_diluted, payout_ratio_affo_pct
FROM fact_reit_kpi_quarterly
WHERE ticker = 'SRU.UN'
ORDER BY period_end;

-- Q2. How is leverage moving?
SELECT fiscal_quarter, debt_to_aggregate_assets_pct, adj_debt_to_adj_ebitda_x
FROM fact_reit_kpi_quarterly
WHERE ticker = 'SRU.UN' AND adj_debt_to_adj_ebitda_x IS NOT NULL
ORDER BY period_end;

-- Q3. How much extra yield does SRU.UN pay over Government of Canada 10y bonds?
SELECT month_end, ROUND(ttm_yield_pct, 2) AS yield_pct, goc_10y_pct, ROUND(spread_vs_10y_pp, 2) AS spread_pp
FROM vw_sru_yield_spread
ORDER BY month_end DESC
LIMIT 24;

-- Q4. Average spread by year - is today's spread wide or narrow vs history?
SELECT YEAR(month_end) AS yr, ROUND(AVG(spread_vs_10y_pp), 2) AS avg_spread_pp,
       ROUND(MIN(spread_vs_10y_pp), 2) AS min_spread_pp, ROUND(MAX(spread_vs_10y_pp), 2) AS max_spread_pp
FROM vw_sru_yield_spread
GROUP BY YEAR(month_end)
ORDER BY yr;

-- Q5. Peer comparison: yield and operating quality side by side.
SELECT p.ticker, p.name, p.occupancy_pct, p.ffo_growth_yoy_pct,
       COALESCE(ROUND(y.ttm_yield_pct, 2), p.distribution_yield_pct) AS yield_pct
FROM fact_peer_snapshot p
LEFT JOIN vw_peer_yield_latest y ON y.ticker = p.ticker
ORDER BY yield_pct DESC;

-- Q6. Trailing 1-year price return by security.
SELECT p.ticker,
       ROUND(100 * (MAX(CASE WHEN p.date = x.last_d THEN p.adj_close END) /
                    MAX(CASE WHEN p.date = x.first_d THEN p.adj_close END) - 1), 2) AS return_1y_pct
FROM fact_price_daily p
JOIN (SELECT ticker, MAX(date) AS last_d,
             MIN(CASE WHEN date >= DATE_SUB((SELECT MAX(date) FROM fact_price_daily), INTERVAL 1 YEAR)
                      THEN date END) AS first_d
      FROM fact_price_daily GROUP BY ticker) x ON x.ticker = p.ticker
GROUP BY p.ticker
ORDER BY return_1y_pct DESC;

-- Q7. Price discount to NAV at each reported quarter.
SELECT * FROM vw_price_vs_nav ORDER BY period_end;
