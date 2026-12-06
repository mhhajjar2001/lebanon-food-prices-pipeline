# Defense guide

Use the timed notes in the local rehearsal deck and the [demonstration guide](demo.md) for the ten-minute talk. Practice explaining the reasoning in your own words for the five-minute Q&A.

## From source to answer

1. Start at `run_pipeline.py`. A live run fetches one WFP CSV and two World Bank indicator series. A replay reads a previously saved directory. The manifest keeps the raw filenames, URLs, observation counts and hashes together.
2. Open `src/transform/staging.py`. It profiles original values, converts them to consistent types and sends invalid or conflicting records to quarantine. It keeps valid WFP rows in staging and applies a narrower scope for the monthly fact.
3. Open `src/transform/analysis.py`. Only complete market–staple series in 2019–2022 enter the ranking. Normalize first, average markets within each staple, and give eggs and lentils the same weight. Then attach national values at country-year grain.
4. Read `src/load/schema.sql` and `warehouse.py`. Look up the fact’s three dimension keys. A checked replacement warehouse makes the same inputs produce the same analytical tables each time.
5. Follow `dashboard/app.py`. The graph callback queries the warehouse and shows three related views. The governorate filter changes regional comparisons while the national series preserve their values.

## Research question and sources

1. **What question does the project answer?** Which Lebanese governorates saw the largest comparable staple-price increases since 2019, and how did those changes compare with Lebanon’s annual CPI inflation and official exchange rate?
2. **Who would use this result?** Food-security researchers, humanitarian organizations and policymakers can use the ranking to identify monitored regions for follow-up. The study measures changes within the observed two-staple panel.
3. **Why WFP through HDX?** It supplies prices by market, product, package and month. Those identifiers let the pipeline construct comparable price series and then group them by governorate.
4. **Why the World Bank API?** It provides a documented national CPI series and official exchange-rate series by country and year. These indicators contextualize WFP price movements and preserve their own units and scope.
5. **Why are CSV and JSON handled differently?** The HDX file is tabular and read as UTF-8 CSV. The World Bank response holds metadata and a list of nested observations. Staging flattens each observation into country, indicator, year and value.
6. **What does a real source record look like?** WFP reports 5,029 LBP for 30 eggs on January 15, 2019 in Beirut market 1689. The World Bank's Lebanon CPI record for 2022 stores 171.205491336641%, shown rounded to 171.21%.
7. **How does pagination work?** The extractor requests page 1 and follows the page count separately for each indicator. Both indicators returned pages with 50 and 16 observations. It checks page numbers, stable metadata, disjoint country-year keys across pages, and the final total. See `src/extract/sources.py`.
8. **Why preserve raw responses?** They are the exact inputs needed to debug a transformation or replay an earlier release. The manifest records stable source URLs, UTC extraction time, counts and SHA-256 hashes.

## Transformation and quality

9. **What is data profiling?** It summarizes received fields, distinct values, date patterns, ranges, nulls and duplicates before cleaning. The reports go in `data/staging/profiles.json`.
10. **How do you handle missing values?** Text placeholders are normalized during WFP staging, and required fields are checked. The World Bank's 49 unpublished inflation observations remain null. Zero would be a different observation.
11. **How do you handle duplicates?** Equal normalized WFP rows count once. Distinct records at the same monthly key are ambiguous, so both go to quarantine. Live extraction had zero duplicates and zero quarantined rows.
12. **What goes into quarantine?** Invalid or conflicting rows are recorded with a source, file, row locator, reason and original values. The tests cover invalid prices, missing categories, invalid IDs, conflicting keys and malformed indicator values.
13. **Why were 17,709 WFP observations excluded?** The valid staging table retains observations outside the actual-retail food-fact scope, including pre-2019 records and non-food rows. Exclusion from the fact is different from quarantine.
14. **What did the 15 runtime checks cover?** They checked manifest counts, reconciled WFP and World Bank counts, required fields, key uniqueness, month and price validity, accepted retail categories, expected indicators, warehouse integrity, foreign keys and join size.
15. **How is a changed or incomplete input detected?** Replay requires the directory and manifest to list the same files once, verifies their SHA-256 and reads what each API first page says should be present. A second check verifies the same manifest and payloads before publication. A partial copy with a missing page and an otherwise matching manifest must fail.
16. **What are the join keys and cardinality?** The comparison left-joins regional results on LBN and year to the unique national country-year row. Several governorates share each national year. The audit preserved all 32 input rows and found no missing macro values in that window.
17. **Why aggregate before joining?** WFP prices have a monthly market grain. The macro indicators have a national annual grain. Calculating regional annual indices first avoids presenting annual inflation or the official rate as monthly observations.

## Warehouse, methodology and results

18. **Why SQLite?** It needs no separate server, fits the dataset size and supports transactions, primary and foreign keys, indexes and read-only connections. The project can run locally from a clean copy.
19. **What is a star schema here?** `fact_price` holds the numeric price. `dim_month`, `dim_market` and `dim_product` describe the corresponding month, market and commodity-package combination. The schema is in `src/load/schema.sql`.
20. **What is the exact grain and primary key?** One actual monthly retail LBP price per market, commodity and package unit. The key is `(month, market_id, commodity_id, unit)`.
21. **How large are the warehouse tables?** There are 22,993 food-price facts, 92 month rows, 27 markets and 28 product-package combinations. The two staging tables hold 40,702 WFP records and 132 World Bank indicator records.
22. **Why use a fixed basket?** New markets or changing package sizes can change an average even if comparable prices do not. The balanced panel holds the monitored market-product-unit series fixed over 2019–2022.
23. **Why red lentils and eggs?** They are the selected staples with comparable kg and 30-piece series across all eight governorates under the complete-year rule. The study uses their equal staple weights and makes no claim about typical household expenditure weights.
24. **What is the panel selection rule?** Require 12 observations, one per month, in each of the four years for the same market, commodity and package. There are 36 eligible series, or 1,728 observations, out of 2,184 candidate months.
25. **How do you calculate a series index?** First average the monthly prices for a series-year. Then divide the annual average by that series' own 2019 annual mean and multiply by 100. Every retained series starts at 100.
26. **How are governorate indices weighted?** Average market indices within each staple and governorate. Then average the two staple indices with 50% weight each. This prevents a staple with more monitored markets from dominating the basket.
27. **Show a worked example.** In Beirut, the annual egg averages were 5,119.58 and 121,771.17 LBP in 2019 and 2022, and lentil averages were 2,209.33 and 50,684.17 LBP. The two 2022 indices were 2,378.54 and 2,294.09. The average was 2,336.31 and the change from 100 was +2,236.31%. The code uses unrounded means.
28. **How do annual and cumulative changes differ?** Annual growth is 100 × (current index ÷ previous index − 1). Cumulative change is the index minus its 2019 baseline of 100. Beirut's +204.17% in 2022 is annual, while +2,236.31% is cumulative.
29. **What are the main rankings?** Beirut +2,236.31%, Mount Lebanon +2,208.49% and Baalbek-El Hermel +2,170.52% lead. Akkar is lowest at +1,894.69%. The displayed Beirut–Akkar spread is 341.62 percentage points.
30. **How does the study compare with CPI and the exchange rate?** All eight regional year-over-year changes exceeded CPI in 2020 and 2021. In 2022 the range was 160.94%–204.17% and CPI was 171.21%. The official rate was 1,507.5 LBP per US dollar through 2022. The exchange-rate chart plots a level, and the study does not test causality.
31. **Why end the regional comparison in 2022?** The later data no longer supports the same fixed panel. In particular, kg red lentils disappear after 2022 and Mount Lebanon's 2025 market ID differs from its 2019 district IDs. The 2023–2025 World Bank values are available national context.

## Application, reliability and defense

32. **How does the dashboard update?** The governorate callback reads the ranking, selected regional rows and the national series within one read-only SQLite transaction. The three charts therefore use the same warehouse revision even when the pipeline refreshes it. See `dashboard/app.py`.
33. **How do you avoid counting CPI multiple times?** The analytical join associates it with each regional row, but the chart loads national CPI and the official rate directly from the unique country-year lookup and plots each once.
34. **What does idempotency mean here?** Rerunning the pipeline on the same inputs yields the same analytical warehouse. Replays build a replacement database, so they do not accumulate duplicate facts. Operational run timestamps are separate.
35. **How did you verify reproducibility?** Two replays of a live snapshot produced the same full SQLite dump hash and kept all six response hashes unchanged. An independent Decimal calculation from the raw CSV reproduced the regional values.
36. **What does CI do?** Each push triggers the dependency install and offline pytest suite, including a small end-to-end pipeline run. All 15 cases passed locally, and a separate intentional failure returned exit 1. Hosted verification requires the first approved push.
37. **How is daily scheduling configured?** GitHub Actions schedules 03:23 UTC and accepts a manual dispatch. It runs the live pipeline with `--run-log`. SQLite stores start time, end time, processed input count and success or failure.
38. **How does the log persist across runners?** The workflow restores the SQLite file from a dedicated history branch and writes back the updated file. A conditional step persists the row even if the pipeline command fails after recording it. Local runner checks passed. A hosted branch write is still pending.
39. **What happens if the live demo loses network access?** Show the log and state that live extraction failed. Use the documented `--snapshot` command to replay a known complete snapshot, or open the already verified warehouse and dashboard. Describe the fallback as replay.
40. **What are the study's main limits, and what would you change in production?** The two-staple basket, local-market coverage and equal weights limit generalization. Track provider revisions and panel coverage, monitor failed executions, and evaluate a separately labeled later cohort or alternative staple weights.
41. **How was AI used?** OpenAI Codex assisted with code, QA, documentation, report and slide design. Describe any changes you actually made after reviewing the deliverables. Be ready to explain the decisions yourself, particularly the grain, weights and fallback.

## Practice before the defense

- **Explain a single record from source to chart.** Find the Beirut eggs example in the report. Point to the stable market, commodity and package keys. Show where the archive, staging and analytical responsibilities appear in the extractor, `staging.py`, `schema.sql` and `analysis.py`.
- **Recalculate the example without reading the answer.** Divide each staple’s 2022 annual mean by its own 2019 annual mean, multiply by 100, average the two indices, and subtract 100. Then use the 2021 index of 768.10 as the denominator for the annual change. Explain why the figures serve different purposes.
- **Run the live and fallback paths.** Rehearse two terminals, slide timing and the dropdown. Use the commands in [the demo guide](demo.md) and the README. Know how to point to a genuine runtime failure or a logged data check.
- **Prepare personal answers.** Confirm the original topic approval, describe your actual edits to AI-assisted work, and decide how you would prioritize an improvement if you had another week. Only a hosted run can substantiate a statement about the GitHub schedule.
