"""End-to-end pipeline: extract -> transform -> validate -> load.

Usage
-----
    python pipeline.py                 # live run: Yahoo Finance, BoC Valet, web scraping -> MySQL
    python pipeline.py --offline       # synthetic sample data -> SQLite (for tests / no internet)
    python pipeline.py --skip-scrape   # live prices & rates, skip WOWA / SmartCentres scraping
    python pipeline.py --db-url sqlite:///reit.db
"""
from __future__ import annotations

import argparse
import json
import logging

import pandas as pd

from src import config
from src.transform import transform as T
from src.transform.validate import run_checks, write_report

log = logging.getLogger("pipeline")


def extract(offline: bool, skip_scrape: bool) -> dict[str, pd.DataFrame]:
    if offline:
        src = config.SAMPLE
        log.warning("OFFLINE MODE: using SYNTHETIC sample data in %s (not real market data)", src)
        return {
            "prices": pd.read_csv(src / "yf_prices_raw.csv"),
            "dividends": pd.read_csv(src / "yf_dividends_raw.csv"),
            "rates": pd.read_csv(src / "boc_rates_raw.csv"),
        }
    from src.extract import boc_valet, prices, web_scrape

    px, dv = prices.fetch_prices_and_dividends()
    out = {"prices": px, "dividends": dv, "rates": boc_valet.fetch_all()}
    if not skip_scrape:
        try:
            out["wowa"] = web_scrape.scrape_wowa()
        except Exception as exc:  # scraping is best-effort; log and continue
            log.error("WOWA scrape failed: %s", exc)
        try:
            rel = web_scrape.scrape_smartcentres_releases()
            out["sru_declarations"] = web_scrape.parse_distribution_declarations(rel)
        except Exception as exc:
            log.error("SmartCentres scrape failed: %s", exc)
    return out


def transform(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    prices = T.clean_prices(raw["prices"])
    dividends = T.clean_dividends(raw["dividends"])
    rates = T.clean_rates(raw["rates"])
    kpis = T.clean_kpis(pd.read_csv(config.MANUAL / "reit_quarterly_kpis.csv"))
    peers = pd.read_csv(config.MANUAL / "peer_snapshot_2026q3.csv")

    start = min(pd.to_datetime(prices["date"]).min(), pd.to_datetime(kpis["period_end"]).min())
    end = max(pd.to_datetime(prices["date"]).max(), pd.Timestamp.today())
    tables = {
        "dim_date": T.build_dim_date(start, end),
        "dim_security": T.build_dim_security(),
        "dim_rate_series": T.build_dim_rate_series(),
        "fact_price_daily": prices,
        "fact_distribution": dividends,
        "fact_rate_daily": rates,
        "fact_reit_kpi_quarterly": kpis,
        "fact_peer_snapshot": peers,
        "fact_monthly_metrics": T.monthly_yield_spread(prices, dividends, rates),
    }
    for extra in ("wowa", "sru_declarations"):
        if extra in raw and raw[extra] is not None and not raw[extra].empty:
            df = T.clean_wowa(raw[extra]) if extra == "wowa" else raw[extra]
            df.to_csv(config.PROCESSED / f"{extra}_clean.csv", index=False)
    return tables


def analyse(tables: dict[str, pd.DataFrame]) -> dict:
    prices = tables["fact_price_daily"]
    sru = prices[prices["ticker"] == "SRU.UN"].sort_values("date")
    risk = T.risk_return_summary(prices)
    risk.to_csv(config.PROCESSED / "risk_return_summary.csv", index=False)
    summary = {
        "rate_sensitivity": T.rate_sensitivity(prices, tables["fact_rate_daily"]),
        "valuation": T.valuation_snapshot(tables["fact_reit_kpi_quarterly"],
                                          float(sru["close"].iloc[-1]), annual_distribution=1.85),
    }
    (config.PROCESSED / "analysis_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--skip-scrape", action="store_true")
    ap.add_argument("--skip-load", action="store_true")
    ap.add_argument("--db-url", default=None)
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(name)s: %(message)s")

    for d in (config.RAW, config.PROCESSED, config.REPORTS):
        d.mkdir(parents=True, exist_ok=True)

    raw = extract(args.offline, args.skip_scrape)
    tables = transform(raw)
    for name, df in tables.items():
        df.to_csv(config.PROCESSED / f"{name}.csv", index=False)

    checks = run_checks(tables)
    write_report(checks, config.REPORTS / "data_quality_report.md")
    log.info("data quality: %s", checks["status"].value_counts().to_dict())
    if (checks["status"] == "FAIL").any():
        raise SystemExit("Data-quality FAIL - see reports/data_quality_report.md")

    summary = analyse(tables)
    log.info("valuation snapshot: %s", summary["valuation"])

    if not args.skip_load:
        from src.load.load_db import load

        url = args.db_url or ("sqlite:///data/processed/reit_offline.db" if args.offline else config.DB_URL)
        load(tables, url)


if __name__ == "__main__":
    main()
