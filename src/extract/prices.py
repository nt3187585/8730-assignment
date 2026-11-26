"""Extract daily prices and distributions from Yahoo Finance via yfinance."""
from __future__ import annotations

import logging

import pandas as pd

from src import config

log = logging.getLogger(__name__)


def fetch_prices_and_dividends(start: str = config.PRICE_START) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (prices, dividends) in long format and write raw CSV snapshots."""
    import yfinance as yf  # imported lazily so offline runs don't need it

    price_frames, div_frames = [], []
    for ticker, yahoo, _name, _role in config.SECURITIES:
        log.info("yfinance: %s (%s)", ticker, yahoo)
        t = yf.Ticker(yahoo)
        hist = t.history(start=start, auto_adjust=False, actions=True)
        if hist.empty:
            log.warning("No price history for %s", yahoo)
            continue
        hist = hist.reset_index()
        hist["ticker"] = ticker
        price_frames.append(hist)

        divs = hist.loc[hist.get("Dividends", 0) > 0, ["Date", "Dividends"]].copy()
        divs["ticker"] = ticker
        div_frames.append(divs)

    prices = pd.concat(price_frames, ignore_index=True) if price_frames else pd.DataFrame()
    dividends = pd.concat(div_frames, ignore_index=True) if div_frames else pd.DataFrame()

    config.RAW.mkdir(parents=True, exist_ok=True)
    prices.to_csv(config.RAW / "yf_prices_raw.csv", index=False)
    dividends.to_csv(config.RAW / "yf_dividends_raw.csv", index=False)
    return prices, dividends
