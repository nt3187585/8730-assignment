"""Load processed tables into MySQL (or any SQLAlchemy database)."""
from __future__ import annotations

import logging
import re

import pandas as pd
from sqlalchemy import create_engine, text

from src import config

log = logging.getLogger(__name__)

LOAD_ORDER = [
    "dim_date", "dim_security", "dim_rate_series",
    "fact_price_daily", "fact_distribution", "fact_rate_daily",
    "fact_reit_kpi_quarterly", "fact_peer_snapshot", "fact_monthly_metrics",
]


def _statements(sql: str) -> list[str]:
    sql = re.sub(r"--.*", "", sql)
    return [s.strip() for s in sql.split(";") if s.strip()]


def load(tables: dict[str, pd.DataFrame], db_url: str = config.DB_URL) -> None:
    engine = create_engine(db_url)
    is_mysql = engine.dialect.name == "mysql"
    with engine.begin() as conn:
        if not is_mysql:
            conn.exec_driver_sql("PRAGMA foreign_keys = ON")
        for stmt in _statements((config.ROOT / "sql" / "schema.sql").read_text()):
            conn.execute(text(stmt))
        for name in LOAD_ORDER:
            df = tables.get(name)
            if df is None or df.empty:
                log.warning("skip %s (empty)", name)
                continue
            df.to_sql(name, conn, if_exists="append", index=False, chunksize=1000,
                      method="multi" if is_mysql else None)
            log.info("loaded %-26s %8d rows", name, len(df))
        if is_mysql:
            for stmt in _statements((config.ROOT / "sql" / "views.sql").read_text()):
                conn.execute(text(stmt))
    log.info("database load complete: %s", engine.url.render_as_string(hide_password=True))
