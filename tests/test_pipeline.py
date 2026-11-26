import pandas as pd
import pytest

from src.transform import transform as T
from src.extract.web_scrape import parse_distribution_declarations


def test_clean_prices_drops_bad_rows_and_dupes():
    raw = pd.DataFrame({
        "Date": ["2026-01-02", "2026-01-02", "2026-01-05", "2026-01-06"],
        "Open": [1, 1, 1, 1], "High": [1, 1, 1, 1], "Low": [1, 1, 1, 1],
        "Close": [27.0, 27.1, -1.0, 27.5], "Adj Close": [27.0, 27.1, -1.0, 27.5],
        "Volume": [10, 10, 10, 10], "ticker": ["SRU.UN"] * 4,
    })
    out = T.clean_prices(raw)
    assert len(out) == 2                       # duplicate collapsed, negative price removed
    assert out["close"].tolist() == [27.1, 27.5]


def test_clean_rates_coerces_text_to_nan_and_drops():
    raw = pd.DataFrame({"date": ["2026-11-10", "2026-11-11"],
                        "series_code": ["V39079"] * 2, "value": ["2.50", "Bank holiday"]})
    out = T.clean_rates(raw)
    assert out["value"].tolist() == [2.5]


def test_kpi_occupancy_guard():
    bad = pd.DataFrame({"ticker": ["SRU.UN"], "fiscal_quarter": ["2026Q3"], "period_end": ["2026-09-30"],
                        "occupancy_pct": [982.0]})
    with pytest.raises(ValueError):
        T.clean_kpis(bad)


def test_valuation_snapshot_matches_hand_calc():
    k = T.clean_kpis(pd.read_csv("data/manual/reit_quarterly_kpis.csv"))
    v = T.valuation_snapshot(k, last_price=27.69, annual_distribution=1.85)
    assert v["nav_per_unit"] == pytest.approx(35.49)
    assert v["discount_to_nav_pct"] == pytest.approx(-22.0, abs=0.1)
    assert v["ffo_annualized"] == pytest.approx((0.54 + 0.58 + 0.54) / 3 * 4, abs=1e-3)
    assert v["distribution_yield_pct"] == pytest.approx(6.68, abs=0.01)


def test_parse_distribution_declaration():
    rel = pd.DataFrame([{
        "published": "2026-09-14", "link": "https://example.org/x",
        "body_text": "declared a distribution for the month of September 2026 of $0.15417 per unit, "
                     "representing $1.85 per unit on an annualized basis.",
    }])
    out = parse_distribution_declarations(rel)
    assert out.iloc[0]["amount_per_unit"] == 0.15417
    assert out.iloc[0]["annualized_per_unit"] == 1.85


def test_dim_date_has_unique_keys_and_all_quarters():
    d = T.build_dim_date("2026-01-01", "2026-12-31")
    assert d["date_key"].is_unique
    assert len(d) == 365
    assert set(d["quarter"]) == {1, 2, 3, 4}