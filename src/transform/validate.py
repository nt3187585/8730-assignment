"""Data-quality checks. Results are written to reports/data_quality_report.md."""
from __future__ import annotations

import datetime as dt

import pandas as pd


def _row(check, table, ok, detail, severity="error"):
    return {"check": check, "table": table,
            "status": "PASS" if ok else ("WARN" if severity == "warn" else "FAIL"),
            "detail": detail}


def run_checks(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    res = []
    p = tables.get("fact_price_daily")
    if p is not None and not p.empty:
        dups = p.duplicated(["ticker", "date"]).sum()
        res.append(_row("unique (ticker,date)", "fact_price_daily", dups == 0, f"{dups} duplicates"))
        bad = (p["close"] <= 0).sum()
        res.append(_row("close > 0", "fact_price_daily", bad == 0, f"{bad} rows"))
        hl = (p["high"] < p["low"]).sum()
        res.append(_row("high >= low", "fact_price_daily", hl == 0, f"{hl} rows"))
        jumps = (p["daily_return"].abs() > 0.25).sum()
        res.append(_row("abs(daily return) <= 25%", "fact_price_daily", jumps == 0,
                        f"{jumps} outlier days (review splits/bad ticks)", "warn"))
        last = pd.to_datetime(p["date"]).max()
        stale = (pd.Timestamp(dt.date.today()) - last).days
        res.append(_row("freshness <= 7 days", "fact_price_daily", stale <= 7,
                        f"latest {last.date()} ({stale} days old)", "warn"))
        cover = p.groupby("ticker")["date"].agg(["min", "max", "count"])
        res.append(_row("all securities present", "fact_price_daily", len(cover) >= 6,
                        f"{len(cover)} tickers: " + ", ".join(cover.index), "warn"))
    d = tables.get("fact_distribution")
    if d is not None and not d.empty:
        sru = d[d["ticker"] == "SRU.UN"]
        if not sru.empty:
            mode = sru["amount_per_unit"].round(5).mode().iloc[0]
            res.append(_row("SRU monthly distribution consistent", "fact_distribution",
                            sru["amount_per_unit"].round(5).nunique() <= 3,
                            f"modal amount {mode}", "warn"))
    r = tables.get("fact_rate_daily")
    if r is not None and not r.empty:
        rng = r[r["series_code"] != "FXUSDCAD"]["value"]
        res.append(_row("rates within -1%..20%", "fact_rate_daily", rng.between(-1, 20).all(),
                        f"min {rng.min():.2f}, max {rng.max():.2f}"))
    k = tables.get("fact_reit_kpi_quarterly")
    if k is not None and not k.empty:
        miss = k.drop(columns=["source_document", "source_url"]).isna().mean().mean()
        res.append(_row("KPI completeness >= 70%", "fact_reit_kpi_quarterly", miss <= 0.30,
                        f"{100 * (1 - miss):.0f}% of KPI cells populated", "warn"))
        res.append(_row("every KPI row has a source URL", "fact_reit_kpi_quarterly",
                        k["source_url"].notna().all(), f"{k['source_url'].isna().sum()} missing"))
    return pd.DataFrame(res)


def write_report(checks: pd.DataFrame, path) -> None:
    lines = ["# Data Quality Report", "", f"Generated {dt.datetime.now():%Y-%m-%d %H:%M}", "",
             "| Check | Table | Status | Detail |", "|---|---|---|---|"]
    lines += [f"| {c.check} | {c.table} | {c.status} | {c.detail} |" for c in checks.itertuples()]
    path.write_text("\n".join(lines) + "\n")
