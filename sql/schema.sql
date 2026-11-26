-- =====================================================================
-- reit_analytics : star schema for the SmartCentres REIT investment study
-- Target DBMS: MySQL 8.x (InnoDB). DDL is kept ANSI-friendly so the same
-- file also runs on SQLite for offline tests.
-- Grain:
--   fact_price_daily          one row per security per trading day
--   fact_distribution         one row per security per ex-distribution date
--   fact_rate_daily           one row per BoC series per business day
--   fact_reit_kpi_quarterly   one row per REIT per fiscal quarter (MD&A / press releases)
--   fact_peer_snapshot        one row per peer REIT, latest reported quarter
--   fact_monthly_metrics      one row per security per month-end (derived)
-- =====================================================================

DROP TABLE IF EXISTS fact_monthly_metrics;
DROP TABLE IF EXISTS fact_peer_snapshot;
DROP TABLE IF EXISTS fact_reit_kpi_quarterly;
DROP TABLE IF EXISTS fact_rate_daily;
DROP TABLE IF EXISTS fact_distribution;
DROP TABLE IF EXISTS fact_price_daily;
DROP TABLE IF EXISTS dim_rate_series;
DROP TABLE IF EXISTS dim_security;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_date (
    date_key      INT          NOT NULL PRIMARY KEY,   -- yyyymmdd
    date          DATE         NOT NULL UNIQUE,
    year          SMALLINT     NOT NULL,
    quarter       TINYINT      NOT NULL,
    month         TINYINT      NOT NULL,
    month_name    CHAR(3)      NOT NULL,
    year_quarter  CHAR(6)      NOT NULL,
    is_month_end  BOOLEAN      NOT NULL,
    is_weekday    BOOLEAN      NOT NULL
);

CREATE TABLE dim_security (
    ticker         VARCHAR(10)  NOT NULL PRIMARY KEY,   -- TSX symbol, e.g. SRU.UN
    yahoo_symbol   VARCHAR(15)  NOT NULL,
    security_name  VARCHAR(80)  NOT NULL,
    role           VARCHAR(10)  NOT NULL                -- target | peer | benchmark
);

CREATE TABLE dim_rate_series (
    series_code  VARCHAR(30)  NOT NULL PRIMARY KEY,
    description  VARCHAR(120) NOT NULL,
    source       VARCHAR(60)  NOT NULL
);

CREATE TABLE fact_price_daily (
    ticker        VARCHAR(10)    NOT NULL,
    date          DATE           NOT NULL,
    open          DECIMAL(12,4),
    high          DECIMAL(12,4),
    low           DECIMAL(12,4),
    close         DECIMAL(12,4)  NOT NULL,
    adj_close     DECIMAL(12,4),
    volume        BIGINT,
    daily_return  DOUBLE,
    PRIMARY KEY (ticker, date),
    FOREIGN KEY (ticker) REFERENCES dim_security(ticker)
);

CREATE TABLE fact_distribution (
    ticker           VARCHAR(10)   NOT NULL,
    ex_date          DATE          NOT NULL,
    amount_per_unit  DECIMAL(10,5) NOT NULL,
    PRIMARY KEY (ticker, ex_date),
    FOREIGN KEY (ticker) REFERENCES dim_security(ticker)
);

CREATE TABLE fact_rate_daily (
    series_code  VARCHAR(30)  NOT NULL,
    date         DATE         NOT NULL,
    value        DECIMAL(10,4) NOT NULL,
    PRIMARY KEY (series_code, date),
    FOREIGN KEY (series_code) REFERENCES dim_rate_series(series_code)
);

CREATE TABLE fact_reit_kpi_quarterly (
    ticker                        VARCHAR(10)  NOT NULL,
    fiscal_quarter                CHAR(6)      NOT NULL,   -- e.g. 2026Q3
    period_end                    DATE         NOT NULL,
    ffo_per_unit_diluted          DECIMAL(6,3),
    affo_per_unit_diluted         DECIMAL(6,3),
    payout_ratio_affo_pct         DECIMAL(6,2),
    occupancy_pct                 DECIMAL(5,2),
    debt_to_aggregate_assets_pct  DECIMAL(5,2),
    adj_debt_to_adj_ebitda_x      DECIMAL(5,2),
    nav_per_unit_diluted          DECIMAL(8,2),
    same_property_noi_growth_pct  DECIMAL(5,2),
    source_document               VARCHAR(160),
    source_url                    VARCHAR(300) NOT NULL,
    PRIMARY KEY (ticker, fiscal_quarter),
    FOREIGN KEY (ticker) REFERENCES dim_security(ticker)
);

CREATE TABLE fact_peer_snapshot (
    ticker                  VARCHAR(10)  NOT NULL PRIMARY KEY,
    yahoo_symbol            VARCHAR(15),
    name                    VARCHAR(80),
    focus                   VARCHAR(120),
    occupancy_pct           DECIMAL(5,2),
    occupancy_basis         VARCHAR(60),
    ffo_growth_yoy_pct      DECIMAL(6,2),
    ffo_growth_basis        VARCHAR(80),
    distribution_yield_pct  DECIMAL(5,2),
    yield_as_of             VARCHAR(10),
    notes                   VARCHAR(160),
    source_url              VARCHAR(300) NOT NULL,
    FOREIGN KEY (ticker) REFERENCES dim_security(ticker)
);

CREATE TABLE fact_monthly_metrics (
    ticker             VARCHAR(10)  NOT NULL,
    month_end          DATE         NOT NULL,
    close              DECIMAL(12,4),
    amount_per_unit    DECIMAL(10,5),
    ttm_distribution   DECIMAL(10,5),
    ttm_yield_pct      DOUBLE,
    goc_5y_pct         DOUBLE,
    goc_10y_pct        DOUBLE,
    policy_rate_pct    DOUBLE,
    usdcad             DOUBLE,
    spread_vs_10y_pp   DOUBLE,
    PRIMARY KEY (ticker, month_end),
    FOREIGN KEY (ticker) REFERENCES dim_security(ticker)
);

CREATE INDEX ix_price_date ON fact_price_daily (date);
CREATE INDEX ix_rate_date  ON fact_rate_daily (date);
