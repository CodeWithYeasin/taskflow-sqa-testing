# Test Plan: Taskflow

Course project: Software Quality Assurance. Author: Yeasin. Version 1.0, written 2 December 2026, deadline 5 December 2026.

## 1. Objective

Find out how well Taskflow's backend API and web UI behave against their own documentation, and give evidence for each statement in the final report. The suite checks functional behaviour at five levels (unit, API, integration, Selenium, Playwright) and three non-functional attributes (accessibility, performance, compatibility).

The plan targets a thorough and honest result, not a perfect pass rate. A failing test is expected to be triaged as test bug, environment issue or application defect, and only application defects go in the defect register.

## 2. Scope

In scope:

- Backend REST API under `/v1` and the unversioned `/health` and `/ready` endpoints.
- Web UI routes `/login`, `/register`, `/workspaces`, `/workspaces/[id]`, `/workspaces/[id]/tasks` and the task detail page with comments.
- Roles admin, member and viewer, including cross-tenant isolation.
- Token handling: bearer access token (15 min) and rotating refresh token.
- Audit log and activity feed.
- Accessibility, performance and compatibility checks listed in section 6.

Out of scope (stated again in the limitations section of the final report):

- Security testing beyond functional access control (no penetration test, no fuzzing campaign, no dependency scan).
- Load, stress and long-running tests.
- The `cli/` component (it is marked planned in the README and has its own upstream test suite).
- Production data, deployment, Kubernetes and cloud pieces (planned upstream, not present).
- Rate-limit behaviour as a test target. The limits exist (register 10/hour, login 5/minute per IP), but the suite resets them so that tests can run. Their effect is described under risks.

## 3. System under test

| Item | Value |
|------|-------|
| Repository | https://github.com/el-amin-dev/taskflow |
| Commit | `62d13ef` (1 Jul 2026, "ci(cli): add GitHub Actions workflow (#115)") |
| Backend | FastAPI, async SQLAlchemy, PostgreSQL 16, Redis 7 (refresh tokens in db 2, rate limiter in db 1) |
| Frontend | SvelteKit, Tailwind, cookie-based session, served by Vite dev server on port 5173 |
| API contract | `docs/API.md` and the generated `openapi.json` (saved to `evidence/openapi.json`) |

Facts that shaped the tests (all read from the repository at the commit above):

- There is no `GET /tasks/{id}` endpoint (upstream issue #105), so the task list is the read path for every test.
- Non-members and members with too low a role both receive 404 `workspace_not_found`; 403 appears only for comment ownership.
- `limit` on paginated endpoints is clamped to 1..100 by the route code, never rejected.
- Users and workspaces cannot be deleted through the API. Tests isolate data with uuid-based emails and names, and clean up tasks only.
- The tasks page has no status filter control. Status can be changed per task through a dropdown, so PW-04 tests that, and filtering is covered at API level.

## 4. Test environment

| Item | Setting |
|------|---------|
| OS | Windows or Linux developer machine, single host, all services on localhost |
| Python | 3.12 (needed on the host to run pytest and import the app for unit tests) |
| Node.js | Current LTS (frontend, Lighthouse via npx) |
| Browsers | Chrome (Selenium), Chromium, Firefox and WebKit (Playwright) |
| Backend | `docker compose up -d` from the repo root, then `docker compose exec api alembic upgrade head` |
| Frontend | `cd frontend && npm install && npm run dev`, with `VITE_API_URL=http://localhost:8000` in `frontend/.env` |
| Configuration | `JWT_SECRET` at least 32 characters in `backend/.env` |
| Test tooling | `requirements.txt` in this repository, installed in a fresh virtual environment |

Setup problems found while reading the repository, so they are listed once here: migrations do not run automatically; the UI needs its own `.env`; the UI is started separately from Docker; the host needs Python 3.12 for unit tests.

## 5. Test strategy

### 5.1 Levels and tools

| Code | Level | Planned | Tools | What it checks | IDs |
|------|-------|---------|-------|----------------|-----|
| UNIT | Unit | 12 | pytest, unittest.mock (AsyncMock), in-memory fake Redis | Service-layer business rules with mocked repositories | UNIT-01 to UNIT-12 |
| API | API | 14 | pytest + requests against http://localhost:8000 | HTTP contract: statuses, error codes, validation, RBAC matrix | API-01 to API-14 |
| INT | Integration | 6 | pytest + requests; INT-04 also Playwright | Multi-step flows across API, database and audit log | INT-01 to INT-06 |
| SEL | Selenium | 7 | Selenium 4 + Chrome, Page Object pattern, explicit waits | UI flows in the SvelteKit app | SEL-01 to SEL-07 |
| PW | Playwright | 7 | Playwright (Python, sync API), Page Object pattern, trace + video on | UI flows in the SvelteKit app | PW-01 to PW-07 |
| NF | Non-functional | 8 | axe-core, Lighthouse 12, Playwright, requests | Accessibility, performance, compatibility | NF-01 to NF-08 |

Total planned: 54 tests. Parametrised tests (for example the RBAC matrix) count as one planned test with several cases; the report states case counts separately.

### 5.2 Techniques

- Equivalence partitioning and boundary value analysis for input limits (API-07 to API-10).
- Decision table for roles against actions (API-12).
- State-based checks after writes (INT-02, INT-03, INT-06, PW-04 to PW-07): every UI action that changes data is verified again through the API.
- Mocking of repositories at unit level so that business rules are tested without a database.
- Exploratory testing (section 5.6) for large input, special characters, unauthorised access and duplicate requests.

### 5.3 Test oracles

Expected results come from, in this order: `docs/API.md`, the generated `openapi.json`, `docs/SECURITY.md` and `docs/DECISIONS.md`, then the source code. When the source is the only evidence, the catalog marks the expectation as a testable assumption. Examples: `expires_in == 900` (default 15 minutes), and the latency and page-load limits in section 6.

### 5.4 Test data

Every test creates what it needs. Emails look like `sqa-<12 hex>@example.com` and workspace names carry a test ID. The email-validator used by the backend rejects reserved domains such as `.test`, so `example.com` is used. A shared session fixture builds one workspace with admin, member, viewer and outsider users for the API suite.

### 5.5 Entry and exit criteria

Entry: the stack answers `/health` and `/ready`, migrations are applied, the UI loads on port 5173, `evidence/openapi.json` is saved.

Exit: all planned tests have been executed at least once, every failure has a triage entry, the defect register holds only reproduced application defects with evidence, and the report numbers match the JUnit files in `reports/`.

Definitions used in the report:

- Execution rate = executed tests / planned tests.
- Pass rate = passed tests / executed tests.
- A blocked test counts as planned and not executed.

### 5.6 Exploratory testing

Run separately (`pytest tests/exploratory -m exploratory`) and outside the planned counts. Eight probes: audit trail of task creation (EXP-01), special characters and maximum-length input (EXP-02), duplicate task POST (EXP-03), duplicate invite (EXP-04), owner removal status code against `docs/API.md` (EXP-05), member editing another member's task (EXP-06), odd login emails (EXP-07), missing single-task GET (EXP-08). A defect enters the register only with the tester's own evidence file.

## 6. Non-functional approach

| ID | Attribute | Method | Repetition | Limitation |
|----|-----------|--------|------------|------------|
| NF-01 | Accessibility | axe-core (WCAG 2.0/2.1 A and AA) on /login, /workspaces, task page | 1 scan per page | Automated rules find only part of all issues |
| NF-02 | Accessibility | Keyboard-only login with Playwright | 1 run | One workflow |
| NF-03 | Accessibility | Manual checklist: labels, focus, contrast | 1 pass | One browser, no screen reader |
| NF-04 | Performance | 30 sequential GET task list requests, median and p95 | 30 + 1 warm-up | Local machine, one endpoint |
| NF-05 | Performance | Lighthouse 12 on /login and /register | 3 per page | Public pages only |
| NF-06 | Performance | Navigation Timing on /workspaces | 10 | Dev server, not a production build |
| NF-07 | Compatibility | Same workflow in Chromium, Firefox, WebKit | 1 per engine | Playwright builds, not branded browsers |
| NF-08 | Compatibility | 375x667 viewport with touch emulation, overflow check | 1 per page | Emulation, not a real phone |

Thresholds (p95 API latency 500 ms, page load p95 2000 ms, Lighthouse score 50) are our own assumptions because the project documents none. They are environment variables, so the report can state the exact value used.

Rate limiter note: login allows 5 requests per minute per IP. Repeated logins can return 429 even when nothing is wrong. That is the application's intended behaviour. The fixtures flush the limiter storage (Redis db 1) before every networked test, as the upstream test suite does.

## 7. Risks

| # | Risk | Likelihood | Impact | Mitigation |
|---|------|------------|--------|------------|
| R1 | The stack does not start within 1.5 hours | Medium | High | Follow the four setup steps exactly; check `/ready`; fall back to the Toolshop demo app only if Docker cannot run at all |
| R2 | Rate limiting (register 10/hour, login 5/minute) returns 429 during a run | High | Medium | Autouse fixture flushes Redis db 1; warning is printed if Redis is unreachable |
| R3 | Access tokens expire after 15 minutes during a long session | Medium | Low | Each suite runs on its own command with fresh users; NF-04 takes seconds |
| R4 | UI tests are flaky because of timing | Medium | Medium | Explicit waits in Selenium, auto-waiting in Playwright, no sleeps; failures are retried once manually before triage |
| R5 | UI has no test ids, so locators break when markup changes | Medium | Medium | Locators use form actions, input names, roles and aria-labels; Page Objects keep them in one place |
| R6 | Documentation and runtime disagree, so the oracle is unclear | Medium | Medium | Order of authority in 5.3; ambiguous expectations are marked as assumptions in the catalog |
| R7 | No single-task GET endpoint limits verification | High | Low | Verify through the list endpoint |
| R8 | Test data accumulates because users and workspaces cannot be deleted | High | Low | uuid-based names; fresh Docker volume (`docker compose down -v`) before the final run |
| R9 | Browser or driver versions differ between machines | Medium | Medium | Selenium Manager downloads a matching driver; Playwright pins browser builds; versions are written in the report |
| R10 | Unit coverage looks low because only the service layer is targeted | High | Low | Report coverage per module and say which layers the unit tests do not touch |
| R11 | Time: three working days for 54 planned tests and a report | High | High | Fixed daily order in section 9; buffer day kept for retests and the report |
| R12 | A reported defect is really a test bug | Medium | High | Triage log before any defect entry; reproduce manually first |

## 8. Traceability matrix (requirement to tests)

The same matrix, with one column per test, is in `docs/04_test_catalog_and_traceability.xlsx`.

| Requirement | Description | Tests |
|-------------|-------------|-------|
| REQ-01 | Registration: email + password 8-128 chars; response never contains the password | API-01, API-04, API-07, INT-01, SEL-03, PW-02 |
| REQ-02 | Login returns bearer token pair; failure is a generic 401 (no account oracle) | UNIT-10, API-02, INT-01, SEL-01, SEL-02, PW-01 |
| REQ-03 | Protected routes reject missing/invalid bearer token with 401 invalid_token | API-02, API-11, SEL-04, SEL-07 |
| REQ-04 | Refresh tokens rotate once; reuse is detected and kills the token family | UNIT-11, API-14 |
| REQ-05 | Workspace create and list (caller's own memberships only) | API-03, INT-01, SEL-05, SEL-06, PW-03 |
| REQ-06 | Role-based access (admin/member/viewer); non-members and insufficient roles get 404 | UNIT-01, API-12, INT-05 |
| REQ-07 | Cross-tenant isolation: a task or comment is unreachable through another workspace | UNIT-03, API-13 |
| REQ-08 | Task create/list with optional status filter | API-03, API-05, API-09, INT-01, INT-03, INT-04, SEL-06, PW-04 |
| REQ-09 | Task update (admin: any task; member: own tasks per service code) | UNIT-01, UNIT-02, UNIT-03, INT-02, PW-04, PW-05 |
| REQ-10 | Task delete is a soft delete, admin only, and is audited | UNIT-04, API-12, INT-06, PW-06 |
| REQ-11 | Comments: create/list for all roles; edit author-only; delete author or admin | UNIT-05, UNIT-06, UNIT-07, API-10, API-13, SEL-06, PW-07 |
| REQ-12 | Member management: invite, duplicate 409, owner cannot be removed | UNIT-08, UNIT-09, INT-05 |
| REQ-13 | Pagination: limit clamped to 1..100; malformed cursor gives 400 invalid_cursor | UNIT-12, API-06, API-08 |
| REQ-14 | Audit log (admin) and activity feed (all members) record state changes | UNIT-04, UNIT-06, API-08, API-12, INT-02, INT-06 |
| REQ-15 | Input validation: field limits enforced with 422 (title 200, description/comment 10000, name 100) | API-04, API-05, API-07, API-09, API-10, INT-03 |
| REQ-16 | Web UI: login, register, protected routes, logout | SEL-01, SEL-02, SEL-03, SEL-04, SEL-07, PW-01, PW-02 |
| REQ-17 | Web UI: workspace, task and comment management | INT-04, SEL-05, SEL-06, PW-03, PW-04, PW-05, PW-06, PW-07 |
| NFR-01 | Accessibility: WCAG 2.1 A/AA automated scan, keyboard operation, manual label/focus/contrast checks | NF-01, NF-02, NF-03 |
| NFR-02 | Performance: API latency, page load, navigation timing | NF-04, NF-05, NF-06 |
| NFR-03 | Compatibility: Chromium, Firefox, WebKit, 375x667 mobile viewport | NF-07, NF-08 |

Every requirement has at least one test. Not covered on purpose: rate-limit enforcement, refresh-token expiry (30 days), JWT expiry, password hashing parameters, and the CLI.

## 9. Schedule

| Day | Work |
|-----|------|
| Wed 2 Dec | Start the stack, save `openapi.json`, test plan, unit and API tests |
| Thu 3 Dec | Integration, Selenium, Playwright, non-functional checks, evidence folder |
| Fri 4 Dec | Full run with JUnit/HTML reports, exploratory testing, final report, video, README check, ZIP |
| Sat 5 Dec | Buffer: fix failing tests, polish report, retake video, submit in the morning |

## 10. Deliverables and evidence rules

- `tests/`: all test code. `docs/`: this plan, defect register, manual checklist, catalog workbook. `reports/`: JUnit XML and HTML per suite. `evidence/`: screenshots, traces, videos, JSON from non-functional checks.
- File names start with the test ID, for example `API-03_response.png`, `PW-06_trace.zip`.
- A number in the report must match a log, a JUnit file or a screenshot in `evidence/`.

## 11. Known limitations

- No security, load or long-running tests; no real production data.
- The suite checks one commit (`62d13ef`) on one machine.
- Unit tests touch the service layer, token store and cursor parsing; repositories, models and most routes are exercised only through API and integration tests.
- UI tests drive a development server, not a production build.
- A 100 percent pass rate would show that the checked behaviours work as expected. It would not show that the application is free of defects.
