"""Central configuration for the SmartCentres REIT data pipeline."""
from __future__ import annotations

import os
from pathlib import Path

try:  # optional: load DB credentials from .env
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
MANUAL = DATA / "manual"
SAMPLE = DATA / "sample"
REPORTS = ROOT / "reports"

# Securities tracked. Yahoo Finance uses "-UN.TO" for TSX trust units.
SECURITIES = [
    # ticker,   yahoo,        name,                              role
    ("SRU.UN", "SRU-UN.TO", "SmartCentres REIT", "target"),
    ("REI.UN", "REI-UN.TO", "RioCan REIT", "peer"),
    ("CHP.UN", "CHP-UN.TO", "Choice Properties REIT", "peer"),
    ("CRT.UN", "CRT-UN.TO", "CT REIT", "peer"),
    ("PMZ.UN", "PMZ-UN.TO", "Primaris REIT", "peer"),
    ("FCR.UN", "FCR-UN.TO", "First Capital REIT", "peer"),
    ("XRE", "XRE.TO", "iShares S&P/TSX Capped REIT Index ETF", "benchmark"),
    ("TSX", "^GSPTSE", "S&P/TSX Composite Index", "benchmark"),
]

PRICE_START = os.getenv("PRICE_START", "2016-01-01")

# Bank of Canada Valet API series (https://www.bankofcanada.ca/valet-api-how-to/)
BOC_VALET_BASE = "https://www.bankofcanada.ca/valet"
BOC_SERIES = {
    "V39079": "Target for the overnight rate (policy rate)",
    "BD.CDN.5YR.DQ.YLD": "Government of Canada 5-year benchmark bond yield",
    "BD.CDN.10YR.DQ.YLD": "Government of Canada 10-year benchmark bond yield",
    "FXUSDCAD": "USD/CAD daily exchange rate",
}

WOWA_URL = "https://wowa.ca/reit-canada"
SMARTCENTRES_WP_API = "https://smartcentres.com/wp-json/wp/v2/posts"

USER_AGENT = "UWindsor-BSMM8730-student-project/1.0 (academic use)"

# Database: MySQL by default; any SQLAlchemy URL works (sqlite for offline tests).
DB_URL = os.getenv(
    "DB_URL",
    "mysql+pymysql://{u}:{p}@{h}:{port}/{db}".format(
        u=os.getenv("MYSQL_USER", "reit_user"),
        p=os.getenv("MYSQL_PASSWORD", "change_me"),
        h=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=os.getenv("MYSQL_PORT", "3306"),
        db=os.getenv("MYSQL_DB", "reit_analytics"),
    ),
)
