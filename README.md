# Workplace Security & Safety Incident Dashboard

**Where should leadership prioritize response reviews and prevention work?** This project follows 3,744 simulated reports from a messy intake log through PostgreSQL, Power Query and a four-page Power BI report. It covers eight fictional US workplaces from January 2024 through December 2025.

[Download the Power BI report](powerbi/Workplace%20Safety.pbix) · [Download the offline dashboard](Dashboard.html) · [Inspect the SQL](sql) · [Read the DAX](powerbi/Measures.dax)

![Executive summary with monthly incident counts, severity and response metrics](screenshots/overview.png)

## Leadership findings

| Question | Evidence | Suggested follow-up |
|---|---|---|
| Where is response slowest? | Dallas averaged **11.95 minutes** across 598 timed incidents, compared with 9.01 minutes overall. It also had the most reports (628). | Review the dispatch handoff and collect shift-level staffing data before changing coverage. |
| Which site has the highest serious share? | Phoenix recorded **129 high or critical incidents out of 611 (21.11%)**, compared with 505 of 3,600 (14.03%) overall. | Review serious cases by type and check consistency of severity coding. |
| Is volume falling? | December 2025 had **136 incidents**, down 13.38% from 157 in November. The rolling 90-day count edged down from 439 to 437. | Check the next quarter before interpreting the monthly decline as a sustained improvement. |
| How complete is the response metric? | **136 incidents lacked response times**. The average uses 3,464 observations. | Audit missing timestamps and track completeness alongside response speed. |

All results describe a simulation. The generator deliberately varies reporting volume, response times and severity by site. Counts cannot establish relative workplace risk without exposure data such as hours worked. No real employees or employers are represented.

## Explore the four pages

Open the downloaded PBIX in Power BI Desktop. The imported data is embedded. Refresh requires a PostgreSQL connection. The embedded US map works offline. Its eight site counts update when you select a severity. On Trends over time, choose a site to filter both charts and the monthly change table. For an offline tour, download Dashboard.html and open it locally. Use the tabs and year selector to explore the data. The audit always covers the entire import.

| Site comparison | Trends over time |
|---|---|
| ![US map and site metrics](screenshots/sites.png) | ![Monthly and trailing totals](screenshots/trends.png) |

![Quality checks and reconciliation](screenshots/quality.png)

These screenshots were captured directly in **Microsoft Power BI Desktop 2.160.1233.0** and cropped to the report canvas. The companion HTML dashboard has its own layout.

### Desktop verification

All four pages rendered with the embedded data. The overview matched PostgreSQL at 3,600 incidents, 9.01 minutes, 14.03% high or critical and −13.38% month over month. Selecting High alone returned 410 incidents across eight sites, including 115 in Phoenix. Selecting Dallas on the trends page changed December 2025 growth to −43.75% (18 reports versus 32 in November). Clearing the filters restored the overall results.

The file was built with pbix-mcp. PBIXRay independently compared all six embedded tables with their PostgreSQL exports and checked the four relationships and 20 measures. Live PostgreSQL refresh was not tested in Desktop.

## From intake to reporting

1. [Generate](scripts/generate.py) a reproducible incident log with repeated IDs, inconsistent site labels and missing values.
2. [Stage](sql/01_stage.sql) the source file with its original row order. [Clean](sql/02_clean.sql) by choosing the most complete record per ID, using source order to break ties. **144 duplicates** were removed, leaving **3,600 unique incidents**.
3. Standardize **630 site labels**. Assign Unknown to **67 missing types** and **83 missing severity values**. Preserve null response times. Cleanup counts can overlap.
4. Load the star schema with [Power Query](powerbi/PowerQuery.m). Compare [SQL aggregates](sql/03_analysis.sql) with the model and run the [verification script](scripts/verify.py).

### Data model

The fact table **Incidents** contains one row per incident ID, the occurrence date, three dimension keys and response minutes. Four active, single-direction relationships filter the fact table from the one side.

| Dimension | Key | Reporting fields |
|---|---|---|
| Sites | site_id | Site, latitude, longitude |
| Calendar | day | Continuous dates, year and sortable YYYY-MM |
| Categories | type_id | Incident type, including Unknown |
| Severities | severity_id | Unknown, Low, Moderate, High, Critical |

**Quality** is a disconnected audit table. This keeps source-level reconciliation independent of site and date selections.

### Metric definitions

- **Incident count** counts cleaned rows. **Incidents per site** divides by the number of selected sites. In a site row this returns that site's count.
- **High severity %** includes High and Critical in the numerator and all selected incidents, including Unknown, in the denominator.
- **Average response** excludes null minutes. A recorded zero remains valid.
- **MoM %** compares the latest calendar month in context to the preceding month. A missing or zero baseline returns blank.
- **Rolling 90 days** counts the ending date and 89 previous calendar days. The first 89 days have incomplete history.

## Reproduce the project

Use Python 3.12+ and PostgreSQL. Run from the repository root in PowerShell. The load replaces the named demo tables in the safety_demo schema, so use a sandbox database. Configure credentials through your local PostgreSQL password file or environment.

```powershell
python -m pip install -r requirements.txt
$env:DATABASE_URL = "postgresql://localhost:5432/postgres"
python scripts/generate.py
python scripts/load.py
python scripts/report.py
python scripts/verify.py
python scripts/preview.py
python scripts/screenshots.py
```

The original CSV and all extracts are included. To rebuild from those extracts, skip generation and loading. The optional screenshot script uses installed Google Chrome to write HTML previews to offline-previews/. It leaves the native Power BI screenshots untouched. The PBIX refresh queries target localhost on port 5432, database postgres, schema safety_demo. For a different server, change the source in Power Query or the connection settings in report.py before rebuilding. No credentials are stored in the report.

Both maps use [PublicaMundi US state boundaries](https://github.com/PublicaMundi/MappingAPI/blob/master/data/geojson/us-states.json) and approximate city coordinates. All incident data is synthetic.
