"""Data wrangling and feature engineering.

Every function takes raw frames and returns tidy frames whose columns match
the MySQL star schema in sql/schema.sql.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config

TRADING_DAYS = 252


# --------------------------------------------------------------------- dims
def build_dim_security() -> pd.DataFrame:
    return pd.DataFrame(
        [{"ticker": t, "yahoo_symbol": y, "security_name": n, "role": r}
         for t, y, n, r in config.SECURITIES]
    )


def build_dim_date(start: str, end: str) -> pd.DataFrame:
    d = pd.DataFrame({"date": pd.date_range(start, end, freq="D")})
    d["date_key"] = d["date"].dt.strftime("%Y%m%d").astype(int)
    d["year"] = d["date"].dt.year
    d["quarter"] = d["date"].dt.quarter
    d["month"] = d["date"].dt.month
    d["month_name"] = d["date"].dt.strftime("%b")
    d["year_quarter"] = d["year"].astype(str) + "Q" + d["quarter"].astype(str)
    d["is_month_end"] = d["date"].dt.is_month_end
    d["is_weekday"] = d["date"].dt.dayofweek < 5
    d["date"] = d["date"].dt.date
    return d


def build_dim_rate_series() -> pd.DataFrame:
    return pd.DataFrame(
        [{"series_code": k, "description": v, "source": "Bank of Canada Valet API"}
         for k, v in config.BOC_SERIES.items()]
    )


# -------------------------------------------------------------------- facts
def clean_prices(raw: pd.DataFrame) -> pd.DataFrame:
    if raw.empty:
        return raw
    df = raw.rename(columns={
        "Date": "date", "Open": "open", "High": "high", "Low": "low",
        "Close": "close", "Adj Close": "adj_close", "Volume": "volume",
    })
    df["date"] = pd.to_datetime(df["date"], utc=True).dt.tz_convert(None).dt.normalize()
    keep = ["ticker", "date", "open", "high", "low", "close", "adj_close", "volume"]
    df = df[[c for c in keep if c in df.columns]].copy()
    if "adj_close" not in df:
        df["adj_close"] = df["close"]
    num = ["open", "high", "low", "close", "adj_close", "volume"]
    df[num] = df[num].apply(pd.to_numeric, errors="coerce")
    df = df.dropna(subset=["close"])
    df = df[df["close"] > 0]                                   # bad ticks
    df = df.drop_duplicates(subset=["ticker", "date"], keep="last")
    df = df.sort_values(["ticker", "date"]).reset_index(drop=True)
    df["daily_return"] = df.groupby("ticker")["adj_close"].pct_change()
    df["date"] = df["date"].dt.date
    return df


def clean_dividends(raw: pd.DataFrame) -> pd.DataFrame:
    if raw.empty:
        return pd.DataFrame(columns=["ticker", "ex_date", "amount_per_unit"])
    df = raw.rename(columns={"Date": "ex_date", "Dividends": "amount_per_unit"})
    df["ex_date"] = pd.to_datetime(df["ex_date"], utc=True).dt.tz_convert(None).dt.date
    df["amount_per_unit"] = pd.to_numeric(df["amount_per_unit"], errors="coerce")
    df = df[df["amount_per_unit"] > 0].drop_duplicates(subset=["ticker", "ex_date"])
    return df[["ticker", "ex_date", "amount_per_unit"]].sort_values(["ticker", "ex_date"])


def clean_rates(raw: pd.DataFrame) -> pd.DataFrame:
    if raw.empty:
        return raw
    df = raw.copy()
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df["value"] = pd.to_numeric(df["value"], errors="coerce")       # 'NA' / holidays -> NaN
    df = df.dropna(subset=["value"]).drop_duplicates(subset=["series_code", "date"])
    return df.sort_values(["series_code", "date"]).reset_index(drop=True)


def clean_kpis(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["period_end"] = pd.to_datetime(df["period_end"]).dt.date
    num = [c for c in df.columns if c.endswith(("_pct", "_x", "_diluted"))]
    df[num] = df[num].apply(pd.to_numeric, errors="coerce")
    bad = df["occupancy_pct"].notna() & ~df["occupancy_pct"].between(50, 100)
    if bad.any():
        raise ValueError(f"Occupancy outside 50-100%: {df.loc[bad, 'fiscal_quarter'].tolist()}")
    return df.sort_values(["ticker", "period_end"]).reset_index(drop=True)


def clean_wowa(raw: pd.DataFrame) -> pd.DataFrame:
    """Python equivalent of openrefine/wowa_cleaning_ops.json."""
    df = raw.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_").replace("(", "").replace(")", "")
                  for c in df.columns]
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].astype(str).str.strip()
            looks_numeric = df[c].str.replace(r"[%$,]", "", regex=True).str.match(r"^-?\d+(\.\d+)?$")
            if looks_numeric.mean() > 0.8:
                df[c] = pd.to_numeric(df[c].str.replace(r"[%$,]", "", regex=True), errors="coerce")
    return df


# ------------------------------------------------------------------ metrics
def monthly_yield_spread(prices: pd.DataFrame, dividends: pd.DataFrame,
                         rates: pd.DataFrame) -> pd.DataFrame:
    """Trailing-12-month distribution yield vs GoC 10y and policy rate, month-end."""
    p = prices.copy()
    p["date"] = pd.to_datetime(p["date"])
    me = (p.set_index("date").groupby("ticker")["close"].resample("ME").last()
          .reset_index().rename(columns={"date": "month_end"}))

    d = dividends.copy()
    d["ex_date"] = pd.to_datetime(d["ex_date"])
    monthly_div = (d.set_index("ex_date").groupby("ticker")["amount_per_unit"]
                   .resample("ME").sum().reset_index().rename(columns={"ex_date": "month_end"}))
    me = me.merge(monthly_div, on=["ticker", "month_end"], how="left").fillna({"amount_per_unit": 0})
    me["ttm_distribution"] = (me.groupby("ticker")["amount_per_unit"]
                              .transform(lambda s: s.rolling(12, min_periods=12).sum()))
    me = me[me["month_end"] <= p["date"].max()]  # drop the current, unfinished month
    me["ttm_yield_pct"] = 100 * me["ttm_distribution"] / me["close"]

    r = rates.copy()
    r["date"] = pd.to_datetime(r["date"])
    r_me = (r.set_index("date").groupby("series_code")["value"].resample("ME").last()
            .unstack(0).reset_index().rename(columns={"date": "month_end"}))
    r_me = r_me.rename(columns={"BD.CDN.10YR.DQ.YLD": "goc_10y_pct", "V39079": "policy_rate_pct",
                                "BD.CDN.5YR.DQ.YLD": "goc_5y_pct", "FXUSDCAD": "usdcad"})
    out = me.merge(r_me, on="month_end", how="left")
    if "goc_10y_pct" in out:
        out["spread_vs_10y_pp"] = out["ttm_yield_pct"] - out["goc_10y_pct"]
    out["month_end"] = out["month_end"].dt.date
    return out


def risk_return_summary(prices: pd.DataFrame, benchmark: str = "XRE") -> pd.DataFrame:
    p = prices.copy()
    p["date"] = pd.to_datetime(p["date"])
    wide = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    rets = wide.pct_change(fill_method=None)
    rows = []
    for t in wide.columns:
        s, r = wide[t].dropna(), rets[t].dropna()
        if len(s) < 60:
            continue
        years = (s.index[-1] - s.index[0]).days / 365.25
        cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / years) - 1 if years > 0 else np.nan
        vol = r.std() * np.sqrt(TRADING_DAYS)
        dd = (s / s.cummax() - 1).min()
        beta = np.nan
        if benchmark in rets and t != benchmark:
            pair = rets[[t, benchmark]].dropna()
            if len(pair) > 60:
                beta = pair.cov().iloc[0, 1] / pair[benchmark].var()
        one_y = s[s.index >= s.index[-1] - pd.DateOffset(years=1)]
        rows.append({
            "ticker": t, "start_date": s.index[0].date(), "end_date": s.index[-1].date(),
            "cagr_total_return_pct": 100 * cagr, "annual_volatility_pct": 100 * vol,
            "max_drawdown_pct": 100 * dd, "beta_vs_" + benchmark.lower(): beta,
            "return_1y_pct": 100 * (one_y.iloc[-1] / one_y.iloc[0] - 1),
            "sharpe_like": cagr / vol if vol else np.nan,
        })
    return pd.DataFrame(rows)


def rate_sensitivity(prices: pd.DataFrame, rates: pd.DataFrame, ticker: str = "SRU.UN") -> dict:
    """OLS slope of monthly unit-price return on monthly change in GoC 10y (pp)."""
    p = prices[prices["ticker"] == ticker].copy()
    p["date"] = pd.to_datetime(p["date"])
    px = p.set_index("date")["adj_close"].resample("ME").last().pct_change()
    r = rates[rates["series_code"] == "BD.CDN.10YR.DQ.YLD"].copy()
    r["date"] = pd.to_datetime(r["date"])
    dy = r.set_index("date")["value"].resample("ME").last().diff()
    df = pd.concat([px.rename("ret"), dy.rename("dy")], axis=1).dropna()
    if len(df) < 12:
        return {"ticker": ticker, "months": len(df), "slope": None, "correlation": None}
    slope = np.polyfit(df["dy"], df["ret"], 1)[0]
    return {"ticker": ticker, "months": len(df), "slope_pct_per_100bp": 100 * slope,
            "correlation": df["ret"].corr(df["dy"])}


def valuation_snapshot(kpis: pd.DataFrame, last_price: float, annual_distribution: float) -> dict:
    k = kpis[kpis["ticker"] == "SRU.UN"].sort_values("period_end")
    latest = k.iloc[-1]
    this_year = k[pd.to_datetime(k["period_end"]).dt.year == pd.to_datetime(latest["period_end"]).year]
    ffo_ytd = this_year["ffo_per_unit_diluted"].sum()
    ffo_annualized = ffo_ytd / len(this_year) * 4
    snap = {
        "price": last_price,
        "nav_per_unit": latest["nav_per_unit_diluted"],
        "price_to_nav": last_price / latest["nav_per_unit_diluted"],
        "discount_to_nav_pct": 100 * (last_price / latest["nav_per_unit_diluted"] - 1),
        "ffo_annualized": ffo_annualized,
        "p_ffo": last_price / ffo_annualized,
        "distribution_yield_pct": 100 * annual_distribution / last_price,
        "distribution_to_ffo_pct": 100 * annual_distribution / ffo_annualized,
    }
    return {k: round(float(v), 4) for k, v in snap.items()}
