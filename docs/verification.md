# Final verification evidence

The final examination used a fresh Windows copy and a newly created Python 3.13.14 environment on December 6, 2026. The working raw files and warehouse stayed in place. The latest live snapshot was `20261206T184451488055Z`. The new raw files, staging, logs, warehouse, replays, workflow probes and final proofs are under the ignored `data/submission-qc/` directory.

| Check | Executed method | Observed output |
| --- | --- | --- |
| Windows setup | Created a new virtual environment, installed the pinned requirements and ran `python -m pip check`. | Installation succeeded. No broken requirements. |
| Automated suite | `python -m pytest -q` in the final clean copy. | Clean copy `15 passed in 8.38s`. Includes unit, replay, dashboard and end-to-end cases. |
| Snapshot regression | Probed a raw archive with a missing World Bank manifest entry. Then removed both the entry and file from an isolated copy. | Both omissions originally passed their respective inventory checks. Final replay rejects a mismatch or a reduced archive that disagrees with upstream page metadata. Manifest mutation also prevents publication. |
| Live run | `python run_pipeline.py --run-log data/run-history.sqlite` | `Pipeline finished: success, 40834 rows, 15.60 seconds`. All 15 data checks passed. |
| Raw preservation and replay | `python run_pipeline.py --snapshot <snapshot dir> --data-dir <new output dir>`, twice. | Six response hashes unchanged. Replays took 3.56 and 3.06 seconds. The complete SQLite dump matched the live output. |
| Independent mathematics | Parsed raw CSV and JSON with standard Python. Used `Decimal` to recompute the annual means, indices, ranking and CPI and exchange-rate joins. | 2,184 candidate months, 36 eligible series and 1,728 retained observations. All 32 regional rows and 132 national indicator records matched. |
| Warehouse | Queried counts, `PRAGMA integrity_check` and `PRAGMA foreign_key_check` in live and replay outputs. | `ok`, zero foreign-key violations, identical logical warehouse after replay. |
| Dashboard | Started the actual WSGI app on loopback, requested layout and dependencies and called the callback with all eight governorates. Opened a real browser at two viewport widths. | HTTP 200. The eight rankings, regional indices and annual changes, national CPI, and official rates matched expected values. Browser captures checked at 1,150 and 480 px. |
| CI | Checked the push trigger and the hosted pytest log, including the suite's offline end-to-end case. An earlier isolated deliberate failure also exited 1. | Hosted push run passed all 15 tests. [Run and screenshot](hosted-evidence/README.md) |
| Schedule | Checked the 03:23 UTC cron and inspected the hosted SQLite history branch after two manual dispatches. | Both 40,834-input successes persisted across hosted runners. An earlier local probe exercised the failure path. No cron-triggered run was observed. [Hosted records](hosted-evidence/README.md#persistent-history) |
| Deliverables | Matched the attached report PDF to the published Jennings preview and compared the installed LaTeX rebuild with the final PDF. Exported the supplied Slidesgo deck in PowerPoint and compared the template package parts. Inspected every page and slide, checked hyperlinks and validated the native charts and notes. | The report rebuild matched the text and pixels of all eight pages. The deck retained all three masters, 37 layouts, four theme parts and 25 embedded font files. Twelve main slides cover five two-minute blocks from 0:00–10:00. Three support fallback and Q&A. |

## Source counts and warehouse

| Source | Extracted | Staged | Loaded or published | Excluded or missing | Duplicates | Quarantined |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| WFP | 40,702 | 40,702 | 22,993 facts | 17,709 valid exclusions | 0 | 0 |
| World Bank | 132 | 132 | 83 reported values | 49 unpublished values retained as NULL | 0 | 0 |

Each World Bank indicator supplied two pages of 50 and 16 observations. The checked annual join preserved the 32 regional rows against 66 unique country-years, with no unmatched years or missing joined indicators. The warehouse has 92 month rows, 27 market rows and 28 product-package rows.

The SHA-256 below is for the full SQLite dump with `"\n".join(db.iterdump()).encode()`. The isolated replays matched the live result. In the targeted review, two consecutive replays to the **same** output directory each retained 22,993 price facts and 32 regional rows. They took 3.64 and 3.23 seconds. Both complete SQL dumps shared this hash.

```
4681eb083fad851ad451a6f8a59b2b06244d7c524593111d6aa85ab51228db10
```

## Earlier local run-history probe

These rows survived restore and persistence across two distinct local runner directories. The workflow used stubbed Git storage. The second run deliberately requested a missing snapshot.

| Run | Start (UTC) | End (UTC) | Input rows | Status |
| ---: | --- | --- | ---: | --- |
| 1 | 2026-12-06 18:44:51.487519 | 2026-12-06 18:45:07.075024 | 40,834 | success |
| 2 | 2026-12-06 18:45:56.511235 | 2026-12-06 18:45:56.511730 | 0 | failed |

## Additional source and live demonstration evidence

Sequential WFP fact exclusions total 17,709. Of these, 12,839 precede 2019. From the remaining records, 76 are aggregate prices and 4,794 fall outside the food category or represent fuel or exchange-rate quotes. The raw data contain 267 red-lentil kilogram quotes in 2022 and zero in 2023–2025. Mount Lebanon has six distinct raw market IDs in 2019 and one new ID, 10076, in 2025. These are scope and coverage findings. The quarantine table records invalid records separately and was empty on this live run.

This excerpt is from the successful live log. The report’s SQLite inspection command returned 22,993.

```text
2026-12-06 20:45:06,321 INFO Annual join: regional=32 national=66 joined=32 unmatched years=[] missing={'inflation_pct': [], 'official_lbp_per_usd': []}
2026-12-06 20:45:07,089 INFO Pipeline finished: success, 40834 rows, 15.60 seconds
```

[Machine-readable results](examination-evidence.json) · [Traceability](traceability.md) · [Grading assessment](final-audit.md)

## Pre-publication recheck

The full suite passed in 6.23 seconds. The end-to-end replay, dashboard and history test also passed separately in 2.81 seconds. Both verified snapshot replays reproduced the SQLite dump, and all eight dashboard selections matched the independent calculations. The report and presentation hashes matched the reviewed exports.

The Git candidate inventory contains 35 files totaling about 2.4 MB. The editable PowerPoint is the largest file at 1.57 MB. The credential-pattern scan covered source and documentation text, PDF text and links, and PowerPoint XML. No matches were found. Two unused chart exports are retained under the ignored `data/prepublication/archive/` directory. The editable report’s default build output is now ignored.

The publication selection keeps the report and slides PDFs, with the student name and ID removed. The presentation attribution and analytical content are preserved. The named course copies and editable PowerPoint remain local.
