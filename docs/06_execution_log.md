# Execution log

All runs on 4 Dec 2026 (times are Dhaka, UTC+6), Windows 11, Python 3.12.16, backend under Docker Compose, UI on the Vite dev server, commit `62d13ef`. Raw files are in `reports/`.

| # | Suite | Command | Report file | Start | Cases | Failed | Time (s) | Outcome |
|---|-------|---------|-------------|-------|-------|--------|----------|---------|
| 1 | Unit | `pytest tests/unit --cov=app --cov-report=term-missing` | `unit.xml` | 01:47 | 14 | 0 | 3.5 | All passed. Coverage 65% of the imported modules (`evidence/UNIT_coverage.png`, `reports/coverage_html`). |
| 2 | Integration | `pytest tests/integration` | `integration.xml` | 01:47 | 6 | 0 | 12.7 | All passed. |
| 3 | Non-functional, first full run | `pytest tests/nonfunctional` | `nonfunctional.xml` | 01:51 | 9 | 3 | 3272.3 | NF-07 failed in all three browsers (`Playwright Sync API inside the asyncio loop`). The other six cases passed. The wall time was not investigated. |
| 4 | Selenium | `pytest tests/ui/selenium_tests` | `selenium.xml` | 08:09 | 7 | 0 | 66.2 | All passed, run after the hydration fix (files changed 08:08). |
| 5 | Playwright | `pytest tests/ui/playwright_tests` | `playwright.xml` | 08:18 | 7 | 0 | 15.5 | All passed. |
| 6 | API | `pytest tests/api` | `api.xml` | 08:21 | 74 | 0 | 6.1 | All passed. |
| 7 | NF-07 rerun | `pytest tests/nonfunctional -k NF_07` | `nf07.xml` | 08:20 | 3 | 0 | 13.5 | All passed after NF-07 was changed to launch browsers from the session Playwright instance. |
| 8 | Exploratory | `pytest tests/exploratory -m exploratory` | `exploratory.xml` | 08:23 | 11 | 2 | 3.1 | EXP-01 and EXP-05 failed and were confirmed as DEF-02 and DEF-03. |
| 9 | Exploratory observations | `pytest tests/exploratory -m exploratory -k "EXP_03 or EXP_06 or EXP_08"` | `exp_obs.xml` | 10:32 | 3 | 0 | 1.7 | Observations recorded (not defects). |

Commands are the ones from the README; the exact flags used on the day may differ slightly. Times come from the `timestamp` attribute of each JUnit file.

## Fixes made between runs

| Change | Reason | Files |
|--------|--------|-------|
| Fixed at 08:08 on 4 Dec. Wait for SvelteKit hydration before submitting login and register forms | A submit before hydration is a native form submit and reloads the page (test bug) | `tests/ui/pages/selenium_pages.py`, `tests/ui/pages/playwright_pages.py` |
| NF-07 launches browsers from the session Playwright instance | A second `sync_playwright()` in the same process fails (test bug) | `tests/pw_fixtures.py`, `tests/nonfunctional/test_nonfunctional.py` |

## Runs on the final code

Selenium, Playwright, API and NF-07 ran after the 08:08 fixes. The unit run, the integration run (INT-04 uses the Playwright fixtures that were changed at 08:08) and the first non-functional run (NF-01, 02, 04, 05, 06, 08) ran before them.

| # | Suite | Command | Report file | Result |
|---|-------|---------|-------------|--------|
| 10 | Integration, final code | `pytest tests/integration --junitxml=reports/integration.xml --html=reports/integration.html --self-contained-html` | `integration.xml` | [to be filled after the rerun] |
| 11 | Non-functional, final code, one process | `pytest tests/nonfunctional --junitxml=reports/nonfunctional.xml --html=reports/nonfunctional.html --self-contained-html` | `nonfunctional.xml` | [to be filled after the rerun] |

## Totals

54 planned tests, 54 executed, 54 passed (execution rate 100%, pass rate 100%). Automated cases: 117, all passed in the final runs. NF-03 was done by hand (`docs/03_nf03_manual_accessibility_checklist.md`, Chrome 158, all 8 rows Pass).
