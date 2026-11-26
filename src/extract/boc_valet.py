"""Extract interest-rate and FX series from the Bank of Canada Valet API."""
from __future__ import annotations

import json
import logging

import pandas as pd
import requests

from src import config

log = logging.getLogger(__name__)


def fetch_series(series: str, start: str = config.PRICE_START) -> pd.DataFrame:
    url = f"{config.BOC_VALET_BASE}/observations/{series}/json"
    resp = requests.get(url, params={"start_date": start}, timeout=30,
                        headers={"User-Agent": config.USER_AGENT})
    resp.raise_for_status()
    payload = resp.json()
    (config.RAW / f"boc_{series}.json").write_text(json.dumps(payload))
    rows = [
        {"date": obs["d"], "series_code": series, "value": obs.get(series, {}).get("v")}
        for obs in payload.get("observations", [])
    ]
    return pd.DataFrame(rows)


def fetch_all(start: str = config.PRICE_START) -> pd.DataFrame:
    config.RAW.mkdir(parents=True, exist_ok=True)
    frames = []
    for code in config.BOC_SERIES:
        log.info("BoC Valet: %s", code)
        try:
            frames.append(fetch_series(code, start))
        except requests.HTTPError as exc:  # keep the pipeline running; log for the DQ report
            log.error("BoC series %s failed: %s", code, exc)
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    df.to_csv(config.RAW / "boc_rates_raw.csv", index=False)
    return df
