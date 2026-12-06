# Ten-minute defense and live demo

Open the local rehearsal PowerPoint in Presenter View for the timed notes. The [presentation PDF](Final_Presentation.pdf) follows the same order. Slides 1–12 fill ten minutes. Slides 13–15 support the fallback and five-minute Q&A. Slide 14 contains saved live-run evidence.

## Before the talk

Use the Windows setup in the [README](../README.md). Verify that both the pipeline and the dashboard run on the presentation machine. Open the dashboard in a separate PowerShell terminal and keep that terminal running.

```powershell
.\.venv\Scripts\python.exe -m dashboard.app
```

Open the local app at [127.0.0.1:8050](http://127.0.0.1:8050/). Choose Beirut and confirm that Akkar is available. In a second terminal at the project root, type the live pipeline command and leave it ready for slide 6.

```powershell
.\.venv\Scripts\python.exe run_pipeline.py --run-log data/run-history.sqlite
```

## Speaking plan

| Part | Block | Slides |
| --- | --- | --- |
| 1. The question and the sources | 0:00–2:00 | 1–3 |
| 2. The architecture | 2:00–4:00 | 4–5 |
| 3. A live run of the pipeline | 4:00–6:00 | 6 |
| 4. The dashboard and the answer | 6:00–8:00 | 7–10 |
| 5. One problem found in the data and its solution | 8:00–10:00 | 11–12 |

| Time | Slide | Explain or show |
| --- | ---: | --- |
| 0:00–0:30 | 1 | Introduce the regional price question and its audience. |
| 0:30–1:10 | 2 | Explain why keeping market, staple and package constant matters. |
| 1:10–2:00 | 3 | Contrast the monthly CSV record with a World Bank country-year observation. |
| 2:00–3:05 | 4 | Follow a source response through raw files, manifest, staging, quarantine, warehouse and Dash. |
| 3:05–4:00 | 5 | Explain the composite fact key, its three dimension links and the country-year join. |
| 4:00–6:00 | 6 | Run the live pipeline and walk through the log checkpoints below. |
| 6:00–6:30 | 7 | Read the top and bottom rankings and say “cumulative since 2019.” |
| 6:30–6:55 | 8 | Follow the eight annual index lines from their common baseline of 100 to their 2022 endpoints. |
| 6:55–7:35 | 9 | Compare Beirut’s annual change and CPI in 2022. Point to the separate exchange-rate chart. |
| 7:35–8:00 | 10 | Switch from Beirut to Akkar in Dash and point out the changed regional traces. |
| 8:00–9:05 | 11 | Explain how the WFP counts by year and package and the market IDs exposed the coverage break. |
| 9:05–10:00 | 12 | Show how the fixed cohort narrowed the conclusion. |
| After 10:00 | 13–15 | Take questions. Use the worked Beirut example or open the linked repository if asked. |

## Walk through the live output

1. Show the source counts during extraction. The audited snapshot returned **40,702 WFP** records and **132 World Bank** records. Each World Bank series returned one 50-record page and one 16-record page.
2. Point to the row dispositions, passed checks and the **32 → 32** annual join with zero unmatched years. The audit loaded **22,993 price facts**. A future source revision can legitimately change these counts.
3. Show the successful final line and inspect the fact count in SQLite. The fresh run took **15.60 seconds**. Have the inspection command below ready so a provider delay leaves room for the rest of the demo.
4. On slide 10 reload the dashboard or change the filter to read the latest warehouse. Change Beirut to Akkar. Show how the regional index and annual basket trace update while the national series retain their values. Hover on a ranking bar for the number of eligible markets. Return to the talk.

```powershell
.\.venv\Scripts\python.exe -m sqlite3 data/warehouse.sqlite "SELECT COUNT(*) FROM fact_price"
Get-Content data/pipeline.log -Tail 20
```

## Verified fallback

Before presenting, identify a complete snapshot and test replay. Keep the successful warehouse and slide 10’s genuine capture available.

```powershell
$snapshot = Get-ChildItem data/raw -Directory |
    Where-Object { Test-Path (Join-Path $_.FullName 'manifest.json') } |
    Sort-Object Name -Descending | Select-Object -First 1
.\.venv\Scripts\python.exe run_pipeline.py --snapshot $snapshot.FullName
```

If the live connection fails, show the real failure line and start the prepared offline replay. If live extraction is still waiting by 4:55, stop that command before starting replay. Audited replays took 3.64 and 3.23 seconds. Say which run mode produced the warehouse. If replay cannot finish in time, open slide 14. Identify it as the saved December 6 live run. Continue with the last verified warehouse or the slide capture. The full excerpt is in the [verification record](verification.md). Switch to the ranking by 6:00. Use the [defense guide](defense-guide.md) for preparation.
