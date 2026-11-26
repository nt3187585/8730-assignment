# 8730-assignment — SmartCentres REIT Investment Data Pipeline

**BSMM 8730 Data Acquisition and Management · University of Windsor · Fall 2026 · Team 8**
Instructor: Dr. Andreas S. Maniatis (GitHub `amaniati`)

An end-to-end data pipeline that collects market, interest-rate, and fundamental data on
**SmartCentres Real Estate Investment Trust (TSX: SRU.UN)** and its Canadian retail-REIT peers,
cleans and validates it, stores it in a **MySQL star schema**, and serves analysis-ready views
to Power BI / Tableau. The output supports an investment recommendation written for a
non-technical investor.

| Team member | Primary role | Secondary role |
|---|---|---|
| Nidhi Tandel | Business analyst, Scrum master | Documenter (report, README) |
| Temitope Lawal | Data engineer (extract, transform, load) | Database design |
| Shiv | Dashboard developer (Power BI) | QA / data-quality checks |

---

## 1. Architecture

```
 SOURCES                     EXTRACT (src/extract)        TRANSFORM (src/transform)        LOAD (src/load)         SERVE
 Yahoo Finance (yfinance) -> prices.py              -\                                                               
 Bank of Canada Valet API -> boc_valet.py            |-> clean_* / feature engineering -> load_db.py -> MySQL    -> Power BI /
 wowa.ca REIT table       -> web_scrape.py  (HTML)   |   validate.py (DQ report)          (schema.sql,        Tableau,
 smartcentres.com WP API  -> web_scrape.py  (JSON)   |   OpenRefine recipe (wowa)          views.sql)          analysis.sql
 MD&A / press releases    -> data/manual/*.csv     -/
   (SEDAR+, GlobeNewswire)
```

## 2. Repository layout

```
pipeline.py                  orchestrator: extract -> transform -> validate -> load
src/config.py                tickers, BoC series, DB connection (reads .env)
src/extract/                 yfinance, BoC Valet, web scraping
src/transform/transform.py   cleaning, dimensions, monthly yield spread, risk metrics, valuation
src/transform/validate.py    data-quality checks -> reports/data_quality_report.md
src/load/load_db.py          runs sql/schema.sql then loads every table (MySQL or SQLite)
sql/schema.sql               star schema (3 dimensions, 6 facts)
sql/views.sql                BI views (yield spread, peers, KPI trend, price vs NAV, monthly returns)
sql/analysis.sql             SQL answering each business question
data/manual/                 hand-curated fundamentals with a source URL on every row
data/sample/                 SYNTHETIC data for offline runs and tests (not market data)
openrefine/                  OpenRefine operation history for the scraped WOWA table
scripts/make_figures.py      report figures from the curated data
tests/                       pytest unit tests
docs/                        data dictionary, DB connection guide, project management, LLM log
```

## 3. Setup

Requirements: Python 3.10+, MySQL 8.x (Community Server or Workbench), Git.

```bash
git clone https://github.com/<owner>/8730-assignment.git
cd 8730-assignment
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env               # then edit MySQL credentials
```

Create the database and user once (MySQL shell or Workbench):

```sql
CREATE DATABASE reit_analytics CHARACTER SET utf8mb4;
CREATE USER 'reit_user'@'localhost' IDENTIFIED BY 'change_me';
GRANT ALL PRIVILEGES ON reit_analytics.* TO 'reit_user'@'localhost';
```

## 4. Run

```bash
python pipeline.py                 # full live run -> MySQL (needs internet)
python pipeline.py --skip-scrape   # prices + rates only
python pipeline.py --offline       # synthetic sample -> SQLite, no internet needed
python -m pytest -q                # unit tests
python scripts/make_figures.py     # figures used in the report
```

A run writes raw snapshots to `data/raw/`, clean CSVs to `data/processed/`, a data-quality report
to `reports/data_quality_report.md`, and `data/processed/analysis_summary.json` (valuation and
rate-sensitivity results). It stops if any data-quality check returns FAIL.

## 5. Connecting a BI tool

See `docs/database_connection.md`. In short: Power BI → *Get data → MySQL database* →
server `localhost:3306`, database `reit_analytics`, then pick the `vw_*` views.

## 6. Data sources

| Source | What we take | Method |
|---|---|---|
| Yahoo Finance via `yfinance` | Daily OHLCV and distributions for SRU.UN, 5 peers, XRE, S&P/TSX | Python API |
| Bank of Canada Valet API | Policy rate (V39079), GoC 5y and 10y yields, USD/CAD | REST/JSON |
| wowa.ca/reit-canada | Sector-wide REIT table (yield, price, sector) | HTML scraping + OpenRefine |
| smartcentres.com | Press releases (distribution declarations) | WordPress JSON API + regex |
| SmartCentres MD&A / press releases (SEDAR+, GlobeNewswire, Business Wire) | FFO, AFFO, payout, occupancy, leverage, NAV | Manual curation, source URL per row |

SEDAR+ blocks automated downloads, so quarterly filings are retrieved manually and keyed into
`data/manual/reit_quarterly_kpis.csv`; every row stores its source URL, and the validator fails
the run if one is missing.

## 7. Git workflow

* `main` is protected; work happens on feature branches named `feature/<area>-<short-name>`.
* Every change reaches `main` through a pull request with at least one reviewer (template in `.github/`).
* Each member opens at least two branches and two PRs (plan in `docs/project_management.md`).

## 8. Academic integrity and AI use

Generative AI was used as a coding and drafting assistant. The statement and the prompts used are in
`docs/LLM_usage.md`. Every factual figure in the report is cited to a primary or reputable source,
not to an AI tool.

*This repository is coursework. Nothing here is investment advice.*
