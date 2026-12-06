# Regional Food Price Dynamics in Lebanon

DSC 620 Data Engineering · Lebanese American University

> Which Lebanese governorates have experienced the largest percentage increases in comparable staple-food prices since 2019, and how do these trends compare with Lebanon’s annual inflation and official exchange rate?

For food-security researchers, humanitarian organizations, and policymakers assessing regional price pressure.

![Dashboard from the verified live WFP and World Bank data](docs/dashboard.png)

[Report PDF](docs/Final_Report.pdf) · [Editable report and build instructions](docs/report-source/README.md) · [Slides PDF](docs/Final_Presentation.pdf)

[Live demo](docs/demo.md) · [Defense questions](docs/defense-guide.md) · [Final rubric audit](docs/final-audit.md) · [Verification evidence](docs/verification.md)

The report’s [editable LaTeX source, bibliography and figures](docs/report-source/README.md) are available locally.

The course requires the final revision to carry the `v1.0` tag. Tagging is a separate submission step. [Official project repository](https://github.com/mhhajjar2001/lebanon-food-prices-pipeline)

## Run on Windows

Use Python 3.13. Copy these commands into the PowerShell terminal at the repository root.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run_pipeline.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m dashboard.app
```

Open [the local dashboard](http://127.0.0.1:8050/) and change the governorate. The index and macro comparison update. All charts read the same warehouse revision in one SQLite transaction when the filter runs. Reload the page or change the filter after a pipeline refresh to view the new revision. Press Ctrl+C in the terminal to stop Dash. The default pipeline requires internet access. The tests use deterministic data generated in a temporary directory and run offline. For GitHub Actions use the workflow named **Pipeline tests** to see the result of each push.

The pipeline writes the original response bodies and a manifest under `data/raw/<snapshot>/`, profiles and counts under `data/staging/`, the warehouse to `data/warehouse.sqlite`, and details to `data/pipeline.log`. The timestamp in the raw snapshot directory is UTC. No secrets or API keys are required. See `.env.example`.

Replay the latest complete snapshot after a successful download to reproduce its results offline.

```powershell
$snapshot = Get-ChildItem data/raw -Directory |
    Where-Object { Test-Path (Join-Path $_.FullName 'manifest.json') } |
    Sort-Object Name -Descending | Select-Object -First 1
.\.venv\Scripts\python.exe run_pipeline.py --snapshot $snapshot.FullName
```

## Sources and architecture

| Source | Data and access |
| --- | --- |
| World Food Programme via HDX | Monthly retail market prices. The official catalogue identifies the UTF-8 CSV download. WFP data is attributed under CC BY 3.0 IGO. [HDX dataset and licence](https://data.humdata.org/dataset/wfp-food-prices-for-lebanon) |
| World Bank Indicators API | Annual CPI inflation (`FP.CPI.TOTL.ZG`) and official period-average LBP per US dollar (`PA.NUS.FCRF`). We retrieve the available history across pages and preserve unpublished values as SQL NULL. [API documentation](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation) · [Data terms](https://datacatalog.worldbank.org/public-licenses) |

```mermaid
flowchart LR
  WFP[WFP CSV] --> Raw[Raw snapshots and manifests]
  WB[World Bank JSON] --> Raw
  Raw --> Stage[Pandas profiles and two staging tables]
  Stage --> Checks[Quality checks and annual join]
  Checks --> Q[Quarantine with reasons]
  Checks --> DB[SQLite star and annual views]
  DB --> Dash[Dash and Plotly]
```

| Path | Purpose |
| --- | --- |
| `run_pipeline.py` | One command, progress logging, optional replay and operational run history |
| `src/extract/sources.py` | HTTP retries, catalogue lookup, pagination, raw bytes and file hashes |
| `src/transform/` | Profiles, staging, row dispositions, fixed-cohort analysis and annual join |
| `src/quality/` | Checks that run every time |
| `src/load/` | SQLite schema, constraints and verified replacement |
| `dashboard/app.py` | SQLite queries, Plotly charts and governorate filter |
| `tests/` | Pytest cases and offline end-to-end verification |
| `docs/` | Dashboard screenshot, report, slides and rubric evidence |
| `.github/workflows/` | CI and daily live extraction |

## What the ranking measures

The fact grain is one month, WFP market ID, commodity ID, and package unit for an actual retail price in LBP. Month, market, and commodity-package are the three dimensions. The annual national lookup has one row per country and year. The annual comparison joins a regional year to the corresponding national year, with a many-to-one check and before-and-after counts. Dash shows each national series once.

The ranking uses a fixed basket of red lentils (kg) and eggs (30 pieces). A series must have 12 observations per year for the same market and product from 2019 to 2022. For each market-product series, divide its annual mean price by its 2019 mean and multiply by 100. Average market indices within each staple and governorate, then give the two staples equal weight. Subtract 100 from the 2022 index to report the cumulative percentage increase. The macro chart uses year-over-year changes in the regional index and shows national CPI inflation in percent and the official rate in LBP per US dollar.

The raw file continues into 2026. The full 2025 data has no matching 2019–2025 cohort across all eight governorates under the same product and market rules. For example, the 2025 Mount Lebanon market has a different ID from the 2019 district markets. Rice and pita bread are absent in 2019, red lentils in kg disappear after 2022, and the 2026 food year is partial. World Bank national context is displayed through 2025. The basket is nominal, uses monitored markets, and does not measure the cost of the national CPI basket, real purchasing power, or the parallel exchange rate.

## Data quality and repeatability

The snapshot directory must match its manifest. The pipeline verifies the manifest, SHA-256 hashes and the World Bank page inventory before processing and again before publication. Extraction checks that page counts and totals stay consistent and that country-year keys do not overlap across an indicator's pages. The pipeline normalizes spacing, date formats, and categorical fields and converts textual missing placeholders. Identical normalized rows are counted once. Conflicting observations for the same series and month are quarantined with a file, source row, and reason. Unpublished World Bank values are retained, and valid out-of-scope WFP rows remain in staging. A failed integrity check prevents publishing a replacement SQLite warehouse.

The warehouse is rebuilt in a temporary directory next to the destination, then replaced after validation. Replaying the same snapshot preserves table contents without accumulating rows. The run log and extraction timestamps are operational evidence outside that comparison.

To show idempotency during the demo, set `$snapshot` using the replay commands above. Run this PowerShell block and check that it prints the same hash twice:

```powershell
$hashSql = "import hashlib, sqlite3; db = sqlite3.connect('data/warehouse.sqlite'); print(hashlib.sha256(chr(10).join(db.iterdump()).encode()).hexdigest()); db.close()"
1..2 | ForEach-Object {
    .\.venv\Scripts\python.exe run_pipeline.py --snapshot $snapshot.FullName
    if ($LASTEXITCODE -ne 0) { throw 'Snapshot replay failed' }
    .\.venv\Scripts\python.exe -c $hashSql
}
```

## Daily run history

Hosted CI passed on push. Two manual runs of the daily workflow also passed and both records persisted in SQLite. The automatic schedule is configured for 03:23 UTC daily, and a cron-triggered execution has yet to be observed. [GitHub Actions screenshots, run links and persisted results](docs/hosted-evidence/README.md)

In GitHub, open **Actions → Daily live pipeline → Run workflow** after the workflow has been pushed to the default branch. The cron runs at 03:23 UTC daily (05:23 in Beirut in December, 06:23 during UTC+3). The workflow retrieves the SQLite run history from the `pipeline-run-history` branch if it exists. It downloads fresh data, records the UTC start and end times, input rows and outcome, then saves the run-log file back to the branch even when the Python pipeline exits with an error. The branch holds only the small operational database. The workflow requires permission to write repository contents, as declared in the workflow. GitHub can delay scheduled runs and can disable idle public-repository schedules. Runner setup failures or a job cancelled before the pipeline can write its record appear in GitHub’s Actions history.

To demonstrate the table locally, run the pipeline with `--run-log data/run-history.sqlite`, or download `run-history.sqlite` from the history branch to `data/`. Then run:

```powershell
.\.venv\Scripts\python.exe -c "import sqlite3; print(*sqlite3.connect('data/run-history.sqlite').execute('SELECT * FROM pipeline_runs ORDER BY run_id'), sep=chr(10))"
```
