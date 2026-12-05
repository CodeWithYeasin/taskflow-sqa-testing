<p align="center">
  <img src="assets/banner.svg" alt="taskflow-sqa-testing, SQA test suite for Taskflow commit 62d13ef" width="100%">
</p>

<p align="center">
  <img alt="tests" src="https://img.shields.io/badge/planned%20tests-54%2F54%20passed-34d399?style=flat-square">
  <img alt="cases" src="https://img.shields.io/badge/automated%20cases-117-38bdf8?style=flat-square">
  <img alt="defects" src="https://img.shields.io/badge/defects%20logged-3-fbbf24?style=flat-square">
  <img alt="python" src="https://img.shields.io/badge/python-3.12-3776ab?style=flat-square">
  <img alt="selenium" src="https://img.shields.io/badge/selenium-4.27.1-43b02a?style=flat-square">
  <img alt="playwright" src="https://img.shields.io/badge/playwright-1.49.1-2ead33?style=flat-square">
  <img alt="app commit" src="https://img.shields.io/badge/app%20commit-62d13ef-8b5cf6?style=flat-square">
</p>

Automated and manual test suite for [Taskflow](https://github.com/el-amin-dev/taskflow), written for a Software Quality Assurance course project (CSE434/534). Author: Md Yeasin Arafat.

**Application under test: commit `62d13ef`** (1 Jul 2026, full hash `62d13effb6bb32828284874706a51df9fcf7d3f1`). Every result in the report refers to this commit.

## At a glance

<p align="center">
  <img src="assets/test-grid.svg" alt="54 planned tests, all executed and passed" width="100%">
</p>

| Level | Planned | Cases run | Passed | Tool |
|-------|---------|-----------|--------|------|
| Unit | 12 | 14 | 14 | pytest, AsyncMock |
| API | 14 | 74 | 74 | pytest + requests |
| Integration | 6 | 6 | 6 | pytest + requests (INT-04 also Playwright) |
| Selenium | 7 | 7 | 7 | Selenium 4, Chrome, Page Objects |
| Playwright | 7 | 7 | 7 | Playwright (Python), Page Objects, trace + video |
| Non-functional | 8 | 9 automated + NF-03 by hand | all | axe-core, Lighthouse, Playwright |
| **Total** | **54** | **117 automated** | **all** | execution rate 100%, pass rate 100% |

A planned test can expand into several cases (the API role matrix is 24 cases under one ID), so cases are counted separately from planned tests. Plus 8 exploratory probes (EXP-01 to EXP-08) that are not part of the planned counts.

**Defects found** (details and evidence in [`docs/02_defect_register.md`](docs/02_defect_register.md)):

| ID | What | Severity | Upstream |
|----|------|----------|----------|
| DEF-01 | The documented `docker compose exec api alembic upgrade head` fails, no `alembic.ini` in the image | Medium | not found |
| DEF-02 | Task creation is not written to the audit log | Medium | known, issue #55 |
| DEF-03 | `docs/API.md` says owner removal returns 400, the API returns 409 | Low (docs) | not found |

A 100% pass rate does not mean the application is defect-free. See [Limitations](#limitations).

## Documents

| File | Content |
|------|---------|
| [`docs/01_test_plan.md`](docs/01_test_plan.md) | Objective, scope, environment, strategy, risk table, traceability, limits |
| [`docs/02_defect_register.md`](docs/02_defect_register.md) | Defects, failed-test triage log, exploratory observations |
| [`docs/03_nf03_manual_accessibility_checklist.md`](docs/03_nf03_manual_accessibility_checklist.md) | NF-03 manual checklist (Chrome 158) |
| [`docs/04_test_catalog_and_traceability.xlsx`](docs/04_test_catalog_and_traceability.xlsx) | Test catalog (54 tests) and requirement-to-test matrix (20 requirements) |
| [`docs/05_video_script.md`](docs/05_video_script.md) | Script for the demo video |
| [`docs/06_execution_log.md`](docs/06_execution_log.md) | Every run with date, command, report file and outcome |
| [`docs/07_api_test_table.md`](docs/07_api_test_table.md) | API-01 to API-14: endpoint, method, request, expected, actual |
| [`report/Taskflow_SQA_Final_Report.docx`](report/Taskflow_SQA_Final_Report.docx) | Final report |

## Quick start

Requirements: Git, Docker with Compose, Python 3.12, Node.js LTS, and Chrome.

The commands below are for bash (Linux, macOS, Git Bash). **On Windows with Anaconda use the PowerShell version in section "Windows (Anaconda PowerShell)" further down**, which is the setup this project was actually run with.

### 1. Get the app at the right commit and install the test tools

```bash
git clone https://github.com/<your-user>/taskflow-sqa-testing.git
cd taskflow-sqa-testing
bash scripts/setup.sh
```

`setup.sh` clones the app into `./taskflow`, checks out `62d13ef`, creates a virtual environment, installs `requirements.txt` and downloads the Playwright browsers. Activate the environment in every new terminal:

```bash
source venv/bin/activate          # Windows Git Bash: source venv/Scripts/activate
```

### 2. Start the application (four gotchas)

1. **Start the backend from the app's root folder**, with a `JWT_SECRET` of at least 32 characters in `taskflow/backend/.env`:
   ```bash
   cd taskflow
   docker compose up -d
   ```
2. **Run the migrations yourself, from the host.** They do not run automatically, and the command `docker compose exec api alembic upgrade head` that the application's own README shows **fails at this commit** (`No config file 'alembic.ini' found`) because the API image contains only `app/`. This is defect DEF-01 in `docs/02_defect_register.md`. The working way is to run Alembic from the host virtual environment:
   ```bash
   pip install alembic
   cd backend
   export DATABASE_URL="postgresql+asyncpg://taskflow_user:taskflow_password@localhost:5432/taskflow_db"
   export REDIS_URL="redis://localhost:6379/0"
   export JWT_SECRET="a-test-secret-at-least-32-characters-long"
   alembic upgrade head                    # 7 revisions
   cd ..
   curl http://localhost:8000/ready        # expect {"status":"ready", ...}
   ```
   `/ready` only checks the database connection, so it also answers "ready" before the tables exist. Check that registration works after migrating.
3. **Start the UI in a second terminal.** It is not part of Docker. It also needs `VITE_API_URL=http://localhost:8000` in `taskflow/frontend/.env` (`setup.sh` copies the example file; open it and set the value):
   ```bash
   cd taskflow/frontend
   npm install
   npm run dev                              # http://localhost:5173
   ```
4. **Use Python 3.12 on the host** for running pytest. The unit tests import the app's code.

Save the API contract before testing, and note the commit:

```bash
curl http://localhost:8000/openapi.json -o evidence/openapi.json
git -C taskflow rev-parse HEAD > evidence/commit.txt
```

### 3. Run the tests

```bash
bash scripts/run_all.sh                       # every planned suite, reports in reports/
```

or one suite at a time:

```bash
pytest tests/unit --cov=app --cov-report=term-missing
pytest tests/api -v
pytest tests/integration -v
pytest tests/ui/selenium_tests -v             # add HEADED=1 to watch Chrome
pytest tests/ui/playwright_tests -v           # add HEADED=1 to watch; PW_BROWSER=firefox to switch engine
pytest tests/nonfunctional -v
pytest tests/exploratory -m exploratory -v    # run on its own
```

JUnit XML and HTML reports: `pytest <path> --junitxml=reports/<name>.xml --html=reports/<name>.html --self-contained-html`.

Open a Playwright trace: `playwright show-trace evidence/playwright/PW-06_trace.zip`.

## Windows (Anaconda PowerShell)

Use "Anaconda PowerShell Prompt". Open two windows: window A for commands, window B for the UI dev server (it keeps running and shows no prompt).

**Window A, one-time setup:**

```powershell
cd C:\work\taskflow-sqa-testing
conda create -n taskflow-sqa python=3.12 -y
conda activate taskflow-sqa
git clone https://github.com/el-amin-dev/taskflow.git taskflow
git -C taskflow checkout 62d13ef
pip install -r requirements.txt
playwright install chromium firefox webkit
Copy-Item taskflow\backend\.env.example taskflow\backend\.env
Copy-Item taskflow\frontend\.env.example taskflow\frontend\.env
notepad taskflow\frontend\.env          # make sure VITE_API_URL=http://localhost:8000 is set
```

**Window A, backend and migrations** (start Docker Desktop first and wait for "Engine running"):

```powershell
cd taskflow
docker compose up -d
docker compose ps                         # all containers Up (healthy)
pip install alembic
cd backend
$env:DATABASE_URL="postgresql+asyncpg://taskflow_user:taskflow_password@localhost:5432/taskflow_db"
$env:REDIS_URL="redis://localhost:6379/0"
$env:JWT_SECRET="a-test-secret-at-least-32-characters-long"
alembic upgrade head
cd ..\..
curl.exe http://localhost:8000/ready
```

**Window B, UI:**

```powershell
cd C:\work\taskflow-sqa-testing\taskflow\frontend
npm install
npm run dev                               # http://localhost:5173, leave this window open
```

**Window A, evidence and tests:**

```powershell
conda activate taskflow-sqa
cd C:\work\taskflow-sqa-testing
$env:PYTHONUTF8="1"
mkdir reports, evidence -Force
curl.exe http://localhost:8000/openapi.json -o evidence\openapi.json
git -C taskflow rev-parse HEAD > evidence\commit.txt

python -m pytest tests/unit --cov=app --cov-report=term-missing --junitxml=reports/unit.xml --html=reports/unit.html --self-contained-html
python -m pytest tests/api -v --junitxml=reports/api.xml --html=reports/api.html --self-contained-html
python -m pytest tests/integration -v --junitxml=reports/integration.xml --html=reports/integration.html --self-contained-html
python -m pytest tests/ui/selenium_tests -v --junitxml=reports/selenium.xml --html=reports/selenium.html --self-contained-html
python -m pytest tests/ui/playwright_tests -v --junitxml=reports/playwright.xml --html=reports/playwright.html --self-contained-html
python -m pytest tests/nonfunctional -v --junitxml=reports/nonfunctional.xml --html=reports/nonfunctional.html --self-contained-html
python -m pytest tests/exploratory -m exploratory -v --junitxml=reports/exploratory.xml --html=reports/exploratory.html --self-contained-html
```

Run them one at a time (access tokens last 15 minutes). The Lighthouse test (NF-05) runs six Lighthouse sessions. On this machine it took about 2 minutes on the 5 Dec rerun, and the whole non-functional run took about 54 minutes on the first run on 4 Dec (Chrome and npx were cold), so plan for both. Skip it with `-k "not NF_05"`. Headed mode: `$env:HEADED=1; python -m pytest tests/ui/selenium_tests -k SEL_06 -v`, then `Remove-Item Env:HEADED`. Other Playwright engine: `$env:PW_BROWSER="firefox"`.

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `TASKFLOW_API_URL` | `http://localhost:8000` | Backend base URL |
| `TASKFLOW_UI_URL` | `http://localhost:5173` | Frontend base URL |
| `TASKFLOW_REDIS_URL` | `redis://localhost:6379` | Used only to reset the rate limiter between tests |
| `TASKFLOW_BACKEND_DIR` | `./taskflow/backend` | Where unit tests import the app from |
| `HEADED` | `0` | `1` shows the browser |
| `PW_BROWSER` | `chromium` | `firefox` or `webkit` for the Playwright suite |
| `NF_API_P95_MS`, `NF_NAV_P95_MS` | `500`, `2000` | Non-functional thresholds (our assumptions) |

## Things to know before you run

- **Rate limits.** Taskflow allows 10 registrations per hour and 5 logins per minute per IP. The fixtures flush the limiter's Redis database (db 1) before every networked test. If Redis is not reachable on `localhost:6379`, a warning is printed and you will see HTTP 429 responses.
- **No cleanup of users and workspaces.** The API has no delete endpoint for them. Tests use unique `sqa-<hex>@example.com` emails and clean up tasks only. For a clean final run: `docker compose down -v` in `taskflow/`, then start again and migrate.
- **No single-task GET** (upstream issue #105). Tests read tasks through the list endpoint.
- **No status filter in the UI.** PW-04 tests the per-task status dropdown; filtering by status is tested in API-03.
- **Access tokens last 15 minutes.** The shared API fixtures are created once per run, so run suites separately rather than in one very long session.
- **The login and register forms work only after the page has hydrated.** They are submitted by a client-side handler, so a test that clicks too early gets a plain page reload. The page objects wait for the page to settle before submitting (see the triage log in the report).
- **Reserved email domains** such as `.test` are rejected by the backend's email validator, so the tests use `example.com`.

## Folder structure

```
taskflow-sqa-testing/
├── README.md
├── requirements.txt            pinned test dependencies
├── pytest.ini                  markers; exploratory tests excluded by default
├── apply_fix.py                one-off patch script for the hydration fix (already applied, kept for the record)
├── assets/                     animated SVGs used by this README
├── scripts/
│   ├── setup.sh                clone app at 62d13ef, create venv, install browsers
│   ├── run_all.sh              run all suites, write reports/
│   └── reset_rate_limits.py    manual limiter reset
├── tests/
│   ├── helpers.py, conftest.py shared HTTP helpers and fixtures (world, cleanup, limiter reset)
│   ├── pw_fixtures.py          shared Playwright fixtures (trace + video on)
│   ├── unit/                   UNIT-01..12
│   ├── api/                    API-01..14
│   ├── integration/            INT-01..06
│   ├── ui/
│   │   ├── pages/              Page Objects (selenium_pages.py, playwright_pages.py)
│   │   ├── selenium_tests/     SEL-01..07
│   │   └── playwright_tests/   PW-01..07
│   ├── nonfunctional/          NF-01, 02, 04..08 (NF-03 is a manual checklist)
│   └── exploratory/            EXP-01..08
├── catalog/                    catalog_data.py and build_catalog.py (generate the workbook)
├── docs/                       01 test plan, 02 defects, 03 NF-03, 04 workbook, 05 video script, 06 execution log, 07 API table
├── report/                     Taskflow_SQA_Final_Report.docx
├── evidence/                   screenshots, traces, videos, JSON (naming rules in evidence/README.md)
└── reports/                    JUnit XML and HTML reports
```

## Test catalog and traceability

`docs/04_test_catalog_and_traceability.xlsx` lists every planned test with objective, steps, expected result, actual result and status. The summary cells next to the table compute execution rate and pass rate. The second sheet maps 20 requirements to test IDs. Change `catalog/catalog_data.py` and run `python catalog/build_catalog.py` to rebuild it (this clears the Actual and Status columns, so do not rebuild after the results are entered).

## Test IDs

`UNIT-nn`, `API-nn`, `INT-nn`, `SEL-nn`, `PW-nn`, `NF-nn`, `EXP-nn`. Each ID appears in the test function name, the catalog, the traceability matrix, the evidence file names and the final report.

## Limitations

No security, load or long-running tests were done, and no production data was used. One commit was tested on one machine. See section 11 of `docs/01_test_plan.md`.
