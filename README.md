# taskflow-sqa-testing

Automated and manual test suite for [Taskflow](https://github.com/el-amin-dev/taskflow), written for a Software Quality Assurance course project.

**Application under test: commit `62d13ef`** (1 Jul 2026). Every result in the report refers to this commit.

| Level | Planned tests | Tool |
|-------|---------------|------|
| Unit | 12 | pytest, AsyncMock |
| API | 14 | pytest + requests |
| Integration | 6 | pytest + requests (INT-04 also Playwright) |
| Selenium | 7 | Selenium 4, Chrome, Page Objects |
| Playwright | 7 | Playwright (Python), Page Objects, trace + video |
| Non-functional | 8 | axe-core, Lighthouse, Playwright |

Plus 8 exploratory probes (EXP-01 to EXP-08) that are not part of the planned counts.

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

Run them one at a time (access tokens last 15 minutes). The Lighthouse test (NF-05) runs six Lighthouse sessions and can take most of an hour on a slow machine. Skip it with `-k "not NF_05"`. Headed mode: `$env:HEADED=1; python -m pytest tests/ui/selenium_tests -k SEL_06 -v`, then `Remove-Item Env:HEADED`. Other Playwright engine: `$env:PW_BROWSER="firefox"`.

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
├── docs/
│   ├── 01_test_plan.md
│   ├── 02_defect_register.md
│   ├── 03_nf03_manual_accessibility_checklist.md
│   └── 04_test_catalog_and_traceability.xlsx
├── evidence/                   screenshots, traces, videos, JSON (naming rules in evidence/README.md)
└── reports/                    JUnit XML and HTML reports
```

## Test catalog and traceability

`docs/04_test_catalog_and_traceability.xlsx` lists every planned test with objective, steps and expected result. The yellow columns Actual and Status are filled after each run; the summary cells next to the table compute execution rate and pass rate. The second sheet maps 20 requirements to test IDs. Change `catalog/catalog_data.py` and run `python catalog/build_catalog.py` to rebuild it (this clears manual entries, so do it before running tests).

## Test IDs

`UNIT-nn`, `API-nn`, `INT-nn`, `SEL-nn`, `PW-nn`, `NF-nn`, `EXP-nn`. Each ID appears in the test function name, the catalog, the traceability matrix, the evidence file names and the final report.

## Limitations

No security, load or long-running tests were done, and no production data was used. One commit was tested on one machine. See section 11 of `docs/01_test_plan.md`.
