# Independent final examination

December 6, 2026 · DSC 620 individual project · T1 Food Prices in Lebanese Markets

**Ready for student review and an authorized first push.** The local submission meets the technical requirements and includes the report and defense materials. Hosted Actions, instructor access, the release tag, submission and the oral assessment remain pending. The [requirements matrix](traceability.md) maps the instructor’s brief to files, report sections and slides. The [verification record](verification.md) preserves commands and observed results.

## Findings and corrections

| Finding | Correction or consequence | Verification |
| --- | --- | --- |
| Snapshot replay accepted a manifest with an omitted page. A second reproduction removed both the entry and the file, allowing them to agree while leaving the advertised API response incomplete. | Replay now requires an exact file inventory, rejects duplicates and checks each indicator’s expected page files using the first response. The pipeline compares the accepted manifest and all payload checksums again before loading. | Reproduced both omissions. Regression cases cover the missing entry, duplicate entry, missing file with matching manifest, and manifest change during processing. |
| A refresh can occur between chart reads, and a raw archive can change before warehouse publication. | Retained the read-only dashboard transaction and the pre-load raw checks. The warehouse replacement is validated before publication. | Reconfirmed the refresh regression and all eight live HTTP filter responses. Both completed replays matched the live warehouse. |
| The ranking showed the endpoints without the eight year-by-year paths. The run-log proof appeared only in prose. | Added an annual index chart in the report and a native chart in the original deck. Added a table of actual persistent run records. Tightened the coverage explanation and kept all five timed parts. | Report p. 6, figure 4. Slides 8 and 11–12. The fresh 15.60-second live run, replays and scheduler proof are recorded in the verification evidence. |

## Template verification

**Report PASS.** The attached PDF matches the published Jennings preview byte for byte. Compared the rendered handover with the attachment. Retained the article typography, 2 cm margins, one-and-a-half line spacing in prose, title page, figure and table lists, and IEEE references. The cover uses LAU course information in place of the sample university graphic and supervisor details. Tectonic renders the text with Latin Modern fonts. Code and references are single-spaced to meet the eight-page limit. The editable source rebuild matched each final page pixel for pixel. [Original Overleaf template](https://www.overleaf.com/latex/templates/academic-report-template/whgbbgqzncxb)

**Presentation template PASS.** The attached *Formulating a Research Problem for University Students* PowerPoint is the base file. Direct file comparison confirmed all three original masters, 37 layouts, four themes and 25 embedded font files. The deck retains the grayscale graphics and required credits. It contains twelve main slides with speaker notes and three backup slides.

## Assessment against the official rubric

Estimated **69/70 across the seven locally assessable rubric categories**. The remaining 30 points cover the original proposal, the actual live presentation and individual Q&A. These estimates are an examination aid. The instructor determines the grade and deductions.

| Official criterion and full-mark requirement | Max | Evidence and verification method | Status | Estimated marks and possible deductions |
| --- | ---: | --- | --- | --- |
| Proposal. Precise question, sources clear the checks, 50 records per source. | 5 | Report §§1–2, README and two locally verified 50-record proof files. Original submission, topic approval and dates are external. | **PENDING** | Unscored. Confirm the original proposal and instructor approval. |
| Extraction. Code-driven, untouched raw, keys handled, pagination, errors, rate limits and politeness. | 15 | Live CSV and JSON, 50 + 16 results for each indicator, verified SHA-256, complete replay inventory, controlled pagination and cooldown failures. | **PASS** | **15.** Live fetch, retry and pagination checks, and snapshot hash verification passed. |
| Transformation. Staging per source, joins with count checks, documented business rules. | 12 | Two staging tables and a 32-to-32 checked annual join. Independently recalculated the fixed cohort and all regional values from raw data. | **PASS** | **12.** The analysis is limited to the monitored two-staple panel. |
| Data quality. Runtime checks, quarantine with reasons and row counts. | 8 | Fifteen passing live checks. Zero invalid live records. Fixtures test actual reject paths and preserve sources and reasons. | **PASS** | **8.** Use the invalid fixture to demonstrate quarantine. |
| Warehouse. Star, stated grain and idempotent loading. | 10 | Three dimensions, 22,993 facts, correct keys, zero foreign-key violations and identical full dumps after two replays. | **PASS** | **10.** |
| Dashboard. Clear answer and interaction. | 5 | Actual loopback app, all eight filter responses compared with raw calculations, desktop and narrow renders. | **PASS** | **5.** |
| Engineering. Single command, logs, unit tests, working README and clean repository. | 5 | Clean Windows installation and live run, 15 pytest cases, candidate file check and ignored runtime data. | **PASS locally** | **5.** Hosted repository access remains a submission condition. |
| Report. Complete, precise, with diagrams and real numbers. | 15 | Sections 1–10, verified profiling, worked calculation, genuine captures, checked source and repository links, and an academic page proof. | **PASS** | **14.** Reserve one estimated point until the student confirms what they changed in the AI-assisted output. |
| Presentation. Clear, on time, working live demonstration. | 15 | Twelve main slides with a continuous 0:00–10:00 notes plan, verified chart data, two-minute live-run block and three backup slides. | **PENDING** | Unscored. Live timing and operator decisions matter. |
| Questions. Answers that show individual understanding of the code. | 10 | Forty-one questions, a worked example and rehearsal exercises tied to the source files. | **PENDING** | Unscored. Practice explaining replay, the join and scope without reading prepared answers. |

## Bonus assessment

The individual scope on p. 3 says “None required; one earns a bonus.” An individual has **zero mandatory extensions**. Either qualifying extension can meet the bonus condition, and the cap on pp. 3 and 6 is **five points total**. Both implementations are eligible for instructor review. Hosted checks remain pending.

| Extension | Required behavior | Evidence | Status and remaining verification |
| --- | --- | --- | --- |
| Continuous Integration | Run unit tests and a small end-to-end run on every push using GitHub Actions. | [.github/workflows/ci.yml](../.github/workflows/ci.yml). Push and manual triggers, read-only contents, pinned install and portable pytest fixtures. Fifteen cases passed. The isolated intentional CI failure exited 1. | **PARTIAL.** Local pass. Confirm the Actions run on the approved revision for hosted evidence. |
| Daily Scheduling | Execute automatically every day and write start, end, rows and status to a run-log table. | [.github/workflows/daily.yml](../.github/workflows/daily.yml) and [pipeline runner](../run_pipeline.py). Cron at 03:23 UTC and manual dispatch. The scheduled command enables SQLite logging. Actual success and failure rows survived restore and persistence in two local runner directories. Git operations were stubbed. | **PARTIAL.** Local pass. Confirm hosted dispatch, remote history and the scheduled trigger. |

## Report section assessment

| Section | Status | Evidence |
| --- | --- | --- |
| 1. Question and users | **PASS** | Approved wording, audience and monitoring purpose. |
| 2. Sources | **PASS** | Explicit five-attribute comparison, actual profiles and representative source records. |
| 3. Architecture | **PASS** | Source, extraction, raw archive, staging, transformation, validation, quarantine, warehouse and dashboard diagram. |
| 4. Extraction | **PASS** | HTTP retrieval, format, pagination, retry and cooldown behavior, lineage and raw preservation. |
| 5. Transformation and data quality | **PASS** | Staging, dispositions, join cardinality, runtime and code tests, cohort formulas and Beirut example. |
| 6. Data model | **PASS** | Star diagram, fact grain, PK/FK relationships, sizes and SQLite rationale. |
| 7. Results | **PASS** | Ranking, genuine dashboard captures, and regional annual change, CPI and exchange-rate context. |
| 8. Running and reliability | **PASS** locally | Clone and setup instructions, run and inspection commands, repeatability digest and local extension evidence. Repository access is pending. |
| 9. Limitations and next steps | **PASS** | Coverage and representativeness limits, annual national grain, official rate interpretation and actionable maintenance steps. |
| 10. Contributions and AI assistant disclosure | **PARTIAL** | Individual decisions and tool use are explicit. The student must personally confirm and describe any edits to assisted output. |

## Presentation part assessment

| Part | Time | Materials and evidence | Status |
| --- | --- | --- | --- |
| Question and sources | 0:00–2:00 | Slides 1–3. Approved question, intended users and why the two grains are needed. | **PASS** materials |
| Architecture | 2:00–4:00 | Slides 4–5. Actual pipeline, quarantine, warehouse, method and join. | **PASS** materials |
| Live run | 4:00–6:00 | Slide 6. Exact command, 15.60-second live benchmark, logs, warehouse check and two measured replays. | **PASS** local execution. **PENDING** graded demonstration. |
| Dashboard and answer | 6:00–8:00 | Slides 7–10. All eight filter responses, ranking, index trajectories, annual comparison and rate chart. | **PASS** materials and local demo. **PENDING** delivery. |
| Data problem and solution | 8:00–10:00 | Slides 11–12. Observed coverage break, risk of mixing markets, fixed-panel rule and independently verified effect. | **PASS** materials |

## Visual evidence inventory

| Visual | Location | Audit outcome |
| --- | --- | --- |
| Architecture and star schema | Report pp. 4 and 6. Slides 4–5. | Source-to-dashboard stages, quarantine, fact grain and dimension relationships verified. |
| Source comparison, profiling, reconciliation and quality | Report pp. 3–5. Slides 3 and 6. | Actual inputs, stages, excluded and quarantined rows, fact totals and all 15 quality outcomes are shown. |
| Ranking, trajectories and interactive dashboard | Report p. 6, figures 3–4, and p. 7, figure 5. Slides 7–10. | Preserved the actual filter in a tighter crop. Added eight index trajectories rebased to 100 in 2019. The ranking slide retains all eight exact cumulative values. |
| Annual CPI comparison and official rate | Report p. 7, figure 5. Slide 9. | The annual percentages and rate levels have separate plots and axes. The national series continue through 2025. |
| After-2022 coverage and fixed cohort | Report pp. 5 and 8. Slides 11–13. | Added the 2022 and 2023–2025 lentil counts, market-ID explanation and candidate-to-retained comparison. The backup demonstrates the index arithmetic. |
| Live run, replay and extension history | Report p. 8, table 4. Slides 6 and 14. [Run history table](verification.md#persistent-run-history). | Updated the genuine log to the latest live run. Two same-destination replays matched. The new history table records the saved success and failure. |

## Deliverable cleanup

The package keeps one report PDF and LaTeX source, and one slide PDF and PowerPoint file. The current audit replaced the prior versions at the same submission paths. Its previous copies and the attached templates are retained with local audit evidence. The earlier report PDFs and Word files, slide decks and slide PDF exports were moved to a recoverable local archive outside the workspace. The separate extended report, its LaTeX file and its appendix-only chart moved to the same archive. Useful source dispositions and coverage evidence remain in the [verification record](verification.md). The archive inventory records each original path and hash.

## Submission gates

- [ ] Confirm the original proposal, topic approval and assigned December 8–11 presentation slot in the course records.
- [ ] Review the AI disclosure and add the changes you personally made. Re-export and recheck pagination if you edit the report. Rehearse the talk and five-minute Q&A using a complete snapshot. [Live-demo and timing guide](demo.md) · [Defense guide](defense-guide.md)
- [x] Approve publication of the verified project files. The GitHub PDF copies omit the student name and ID. The named originals are retained locally for course submission.
- [x] Keep the editable Slidesgo PowerPoint local for rehearsal. The presentation PDF retains the template attribution. [Slidesgo licensing terms, §§7–8](https://slidesgo.com/terms-conditions)
- [ ] After authorization, verify hosted **Pipeline tests** on the default branch. Manually dispatch **Daily live pipeline**, inspect its history branch and confirm a scheduled event when available. Scheduled workflows run on the default branch. [GitHub Actions schedule and dispatch requirements](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
- [ ] Tag the reviewed final revision `v1.0` and submit the repository URL, [report PDF](Final_Report.pdf) and [slides PDF](Final_Presentation.pdf) by **December 8, 2026 at 9:00 a.m. Beirut time**.

Repository write operations and publication remain subject to explicit approval.
