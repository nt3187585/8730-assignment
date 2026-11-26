"""Generate SYNTHETIC raw files in data/sample/ for offline runs and CI tests.

These numbers are random walks shaped like the real sources (same columns as
yfinance and the BoC Valet API). They are NOT market data and must never be
used for the investment analysis itself.
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "sample"
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(8730)

days = pd.bdate_range("2021-01-04", "2026-11-20", tz="America/Toronto")
start_px = {"SRU.UN": 25, "REI.UN": 18, "CHP.UN": 14, "CRT.UN": 16, "PMZ.UN": 14,
            "FCR.UN": 17, "XRE": 17, "TSX": 18000}
monthly_div = {"SRU.UN": 0.15417, "REI.UN": 0.096, "CHP.UN": 0.0633, "CRT.UN": 0.0788,
               "PMZ.UN": 0.0717, "FCR.UN": 0.0720, "XRE": 0.065, "TSX": 0.0}

price_rows, div_rows = [], []
for t, p0 in start_px.items():
    rets = rng.normal(0.0002, 0.012, len(days))
    close = p0 * np.exp(np.cumsum(rets))
    month_ends = set(pd.Series(days).groupby(days.strftime("%Y-%m")).max())
    for d, c in zip(days, close):
        div = monthly_div[t] if d in month_ends else 0.0
        price_rows.append({"Date": d, "Open": c * 0.998, "High": c * 1.006, "Low": c * 0.994,
                           "Close": c, "Adj Close": c, "Volume": int(rng.integers(1e5, 1e6)),
                           "Dividends": div, "Stock Splits": 0.0, "ticker": t})
        if div:
            div_rows.append({"Date": d, "Dividends": div, "ticker": t})

pd.DataFrame(price_rows).to_csv(OUT / "yf_prices_raw.csv", index=False)
pd.DataFrame(div_rows).to_csv(OUT / "yf_dividends_raw.csv", index=False)

rate_rows = []
y10 = 1.5 + np.cumsum(rng.normal(0.0015, 0.03, len(days)))
for d, y in zip(days.tz_localize(None).date, y10):
    rate_rows += [{"date": d, "series_code": "BD.CDN.10YR.DQ.YLD", "value": round(float(np.clip(y, 0.5, 5)), 2)},
                  {"date": d, "series_code": "BD.CDN.5YR.DQ.YLD", "value": round(float(np.clip(y - 0.3, 0.3, 5)), 2)},
                  {"date": d, "series_code": "V39079", "value": 2.25},
                  {"date": d, "series_code": "FXUSDCAD", "value": round(1.3 + rng.normal(0, 0.02), 4)}]
rate_rows.append({"date": "2026-11-11", "series_code": "BD.CDN.10YR.DQ.YLD", "value": "Bank holiday"})
pd.DataFrame(rate_rows).to_csv(OUT / "boc_rates_raw.csv", index=False)
print("synthetic sample written to", OUT)
