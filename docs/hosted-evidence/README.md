# Hosted GitHub Actions evidence

GitHub reports all three runs below as successful on `main` at commit `77e1aed` on December 6, 2026. Durations are the total times shown on the run summaries.

| Workflow | Trigger | Result | Run and screenshot |
| --- | --- | --- | --- |
| Pipeline tests #1 | Push | Success, 30 s | [Run](https://github.com/mhhajjar2001/lebanon-food-prices-pipeline/actions/runs/47692936961) · [Screenshot](ci-push.png) |
| Daily live pipeline #1 | Manual dispatch | Success, 32 s | [Run](https://github.com/mhhajjar2001/lebanon-food-prices-pipeline/actions/runs/47693333163) · [Screenshot](daily-manual-1.png) |
| Daily live pipeline #2 | Manual dispatch | Success, 28 s | [Run](https://github.com/mhhajjar2001/lebanon-food-prices-pipeline/actions/runs/47693537181) · [Screenshot](daily-manual-2.png) |

The CI workflow runs `python -m pytest -q` on every push. Its hosted log reports **15 passed in 1.33 s**, including the offline end-to-end replay, dashboard, and history test in the same suite. [CI configuration](../../.github/workflows/ci.yml) · [CI job](https://github.com/mhhajjar2001/lebanon-food-prices-pipeline/actions/runs/47692936961/job/146219330600)

The daily workflow declares `23 3 * * *` (03:23 UTC daily). Both observed runs were manual dispatches. No `schedule` run was found at verification time. [Daily configuration](../../.github/workflows/daily.yml)

## Persistent history

The first run created the history branch. The second runner restored the branch and appended its own execution. Each history commit identifies the corresponding Actions run. SQLite returned `ok` for its integrity check. [First history commit](https://github.com/mhhajjar2001/lebanon-food-prices-pipeline/commit/b504aa6b8a0616375c5b241b31740dadf9be54f8) · [Second history commit](https://github.com/mhhajjar2001/lebanon-food-prices-pipeline/commit/98c6787a56333ef1eb36ba005cc1e39124740429)

| Run | Start (UTC) | End (UTC) | Input rows | Status |
| --- | --- | --- | ---: | --- |
| 1 | 2026-12-06 19:45:21.839360 | 2026-12-06 19:45:27.467828 | 40,834 | success |
| 2 | 2026-12-06 19:47:19.442397 | 2026-12-06 19:47:22.322679 | 40,834 | success |

The CSV is a direct export of the hosted `pipeline_runs` table. The SHA-256 of the downloaded SQLite file is `15ded0a3de401ac3b254f51888b3a914c08b25214ab413622db72921778680ee`. [CSV export](run-history.csv) · [Pinned SQLite file](https://github.com/mhhajjar2001/lebanon-food-prices-pipeline/blob/98c6787a56333ef1eb36ba005cc1e39124740429/run-history.sqlite)

GitHub annotated all three successful runs with a Node.js 20 deprecation warning for the checkout and Python setup actions. The runs above used the workflow files in commit `77e1aed`.
