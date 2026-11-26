"""Web scraping: WOWA Canadian REIT table and SmartCentres press releases.

* WOWA (https://wowa.ca/reit-canada) publishes a sector-wide REIT table
  (yield, price, sector). We save the raw HTML snapshot, then parse every
  <table> with pandas.read_html. The raw table is also the input for the
  OpenRefine recipe in /openrefine.
* SmartCentres runs WordPress, so press releases are available as JSON from
  /wp-json/wp/v2/posts. We pull titles + bodies and parse monthly
  distribution declarations ("$0.15417 per unit") with regular expressions.

Respect robots.txt and terms of use; requests are throttled.
"""
from __future__ import annotations

import io
import logging
import re
import time

import pandas as pd
import requests
from bs4 import BeautifulSoup

from src import config

log = logging.getLogger(__name__)
HEADERS = {"User-Agent": config.USER_AGENT}

DIST_RE = re.compile(r"distribution for the month of (\w+ \d{4}) of \$([0-9.]+) per unit", re.I)
ANNUAL_RE = re.compile(r"representing \$([0-9.]+) per unit on an annualized basis", re.I)


def scrape_wowa() -> pd.DataFrame:
    resp = requests.get(config.WOWA_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    (config.RAW / "wowa_reit_canada.html").write_text(resp.text, encoding="utf-8")
    tables = pd.read_html(io.StringIO(resp.text))
    if not tables:
        raise ValueError("No tables found on WOWA page - layout may have changed")
    df = max(tables, key=len)  # the main REIT list is the largest table
    df.to_csv(config.RAW / "wowa_reits_raw.csv", index=False)
    log.info("WOWA: %d rows, columns=%s", len(df), list(df.columns))
    return df


def scrape_smartcentres_releases(max_pages: int = 10) -> pd.DataFrame:
    rows = []
    for page in range(1, max_pages + 1):
        resp = requests.get(config.SMARTCENTRES_WP_API,
                            params={"per_page": 100, "page": page},
                            headers=HEADERS, timeout=30)
        if resp.status_code == 400:  # past the last page
            break
        resp.raise_for_status()
        for post in resp.json():
            text = BeautifulSoup(post["content"]["rendered"], "lxml").get_text(" ", strip=True)
            rows.append({
                "post_id": post["id"],
                "published": post["date"][:10],
                "title": BeautifulSoup(post["title"]["rendered"], "lxml").get_text(),
                "link": post["link"],
                "body_text": text,
            })
        time.sleep(1.0)
    df = pd.DataFrame(rows)
    df.to_csv(config.RAW / "smartcentres_releases_raw.csv", index=False)
    return df


def parse_distribution_declarations(releases: pd.DataFrame) -> pd.DataFrame:
    """Turn 'Declares Distribution' releases into a tidy table."""
    out = []
    for _, r in releases.iterrows():
        m = DIST_RE.search(r["body_text"] or "")
        if not m:
            continue
        annual = ANNUAL_RE.search(r["body_text"])
        out.append({
            "ticker": "SRU.UN",
            "distribution_month": pd.to_datetime(m.group(1), format="%B %Y").date(),
            "amount_per_unit": float(m.group(2)),
            "annualized_per_unit": float(annual.group(1)) if annual else None,
            "announced": r["published"],
            "source_url": r["link"],
        })
    return pd.DataFrame(out).drop_duplicates(subset=["distribution_month"])
