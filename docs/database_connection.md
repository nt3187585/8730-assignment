# Connecting to the `reit_analytics` database

## Connection details

| Setting | Value |
|---|---|
| DBMS | MySQL 8.x |
| Host / port | `localhost` / `3306` (or the host in `.env`) |
| Database (schema) | `reit_analytics` |
| User | `reit_user` (read-only user recommended for BI tools) |

Create a read-only login for dashboards:

```sql
CREATE USER 'reit_bi'@'%' IDENTIFIED BY '<password>';
GRANT SELECT ON reit_analytics.* TO 'reit_bi'@'%';
```

## Rebuilding from scratch

```bash
mysql -u reit_user -p reit_analytics < sql/schema.sql   # tables (drops and recreates)
python pipeline.py                                       # loads data and creates views
mysql -u reit_user -p reit_analytics < sql/views.sql     # (views only, if needed)
```

## MySQL Workbench
*Database → Connect to Database*, enter the host, port and user above, then open
`sql/analysis.sql` and run each query (Ctrl+Enter).

## Power BI Desktop
1. *Get data → MySQL database* (install the MySQL Connector/NET if prompted).
2. Server `localhost:3306`, database `reit_analytics`, mode *Import*.
3. Select `vw_sru_yield_spread`, `vw_peer_yield_latest`, `vw_kpi_trend`, `vw_price_vs_nav`,
   `vw_monthly_returns`, plus `dim_date` and `dim_security`.
4. Relationships: `dim_security[ticker]` 1→* each fact/view `ticker`; `dim_date[date]` 1→* `month_end` / `date`.

## Tableau
*Connect → MySQL*, same settings; drag the views onto the canvas and join on `ticker`.

## SQLite (offline copy)
`python pipeline.py --offline` creates `data/processed/reit_offline.db` from synthetic data. Open it
with DB Browser for SQLite to inspect the schema without a MySQL server.
## Troubleshooting
* **Power BI says the MySQL connector "requires additional components":** install MySQL Connector/NET **8.0.32** from [downloads.mysql.com](https://downloads.mysql.com/archives/c-net/) (9.x versions are not recognised by Power BI), then restart the PC.
* **Access denied for user 'reit_user':** the password in `.env` must match the one used in `CREATE USER`.
* **Tables disappeared:** never run `DROP DATABASE`; to rebuild everything, just run `python pipeline.py` again.
* **Power BI refresh shows "Waiting for other queries":** wait for the pipeline to finish loading, then click Refresh again.
