# Project management

**Method:** Scrum, compressed into short sprints, tracked on a Hive board
(columns: Backlog → To do → In progress → In review (PR open) → Done).
**Ceremonies:** sprint planning at the start of each sprint, 15-minute stand-up on the team
chat each weekday, review + retrospective at the end of each sprint.

## Roles

| Member | Role(s) | Owns |
|---|---|---|
| Nidhi Tandel | Business analyst, Scrum master, documenter | Problem statement, investment thesis, final report, README, Hive board |
| Temitope Lawal | Data engineer | Extractors, transformations, MySQL schema and load |
| Shiv | Dashboard developer, QA | Power BI dashboard, data-quality checks, presentation demo |

## Backlog and sprint plan (final sprint: 24 Nov – 1 Dec 2026)

| # | Task (user story) | Owner | Due | Branch |
|---|---|---|---|---|
| 1 | Repo skeleton, README, .gitignore, PR template | Nidhi | 24 Nov | `feature/docs-readme` |
| 2 | yfinance price + distribution extractor | Temitope | 25 Nov | `feature/extract-prices` |
| 3 | BoC Valet extractor (policy rate, 5y/10y, USD/CAD) | Temitope | 25 Nov | `feature/extract-boc` |
| 4 | WOWA + SmartCentres scraping, OpenRefine recipe | Shiv | 26 Nov | `feature/scrape-wowa` |
| 5 | Curate quarterly KPIs from MD&A / press releases (source URL per row) | Nidhi | 26 Nov | `feature/data-manual-kpis` |
| 6 | Star schema, views, loader | Temitope | 27 Nov | `feature/db-schema` |
| 7 | Data-quality checks + tests | Shiv | 27 Nov | `feature/dq-tests` |
| 8 | Power BI dashboard on MySQL views | Shiv | 28 Nov | `feature/dashboard-powerbi` |
| 9 | Final report (APA 7) with screenshots | Nidhi | 29 Nov | `feature/docs-report` |
| 10 | PowerPoint + 10-minute video (all present) | All | 30 Nov | — |
| 11 | DataCamp certificates, peer evaluation, Brightspace submission | All | 1 Dec | — |

Each member therefore creates at least two feature branches and opens at least two PRs, each
reviewed by another member before merging to `main`.

## Definition of done
* PR reviewed and approved by one teammate; tests pass; offline run succeeds.
* Data-quality report has no FAIL rows.
* Any new column is added to `docs/data_dictionary.md`.

## Git commands (cheat sheet)

```bash
git checkout main && git pull
git checkout -b feature/extract-boc
# ...work...
git add -A && git commit -m "Add BoC Valet extractor for policy rate and GoC yields"
git push -u origin feature/extract-boc
# open a PR on GitHub, request a reviewer, merge after approval
```

Repository settings: private, named `8730-assignment`, collaborators = all members + `amaniati`,
branch protection on `main` (require PR + 1 approval).
