# Defect register

Application: Taskflow, commit 62d13effb6bb32828284874706a51df9fcf7d3f1 (62d13ef). Local Docker stack, tester: Yeasin.

Rules used in this project:

1. A row is added only after the problem was reproduced in my own run and the evidence file exists in `evidence/`.
2. If the problem is already an upstream GitHub issue or a documented known issue, the row says so (column "Upstream").
3. Severity scale: Critical (data loss or security hole), High (feature broken), Medium (wrong behaviour with a workaround), Low (cosmetic or documentation).
4. A failing test is not automatically a defect. Each failure was classified first: test bug, environment issue, or application defect (see triage log).

| ID | Title | Found by (test ID) | Steps to reproduce | Expected | Actual | Severity | Evidence file | Upstream | Status |
|----|-------|--------------------|--------------------|----------|--------|----------|---------------|----------|--------|
| DEF-01 | Quick-start migration command fails: `alembic.ini` and `migrations/` are not in the API image | Manual setup (no automated test) | 1. `docker compose up -d` 2. Run the README command `docker compose exec api alembic upgrade head` | Migrations apply (README line 100 and docs/DEVELOPMENT.md line 38 say to run it this way) | `FAILED: No config file 'alembic.ini' found, or file has no '[alembic]' section`. The Dockerfile copies only `app/`. docs/DEVELOPMENT.md line 123 says migrations run from the host venv, so the docs contradict each other. Workaround: run `alembic upgrade head` in `backend/` from a host venv with `DATABASE_URL` set. Until then `/ready` reports ok but register/login have no tables | Medium | `evidence/DEF-01_alembic_ini_missing.png` | Not checked against the upstream issue list | Open (workaround exists) |
| DEF-02 | Task creation is not written to the audit log | EXP-01 | 1. Register an admin, create a workspace 2. `POST /v1/workspaces/{id}/tasks` 3. `GET /v1/workspaces/{id}/audit?limit=100` | An entry `task.created` for the new task (deletion is audited as `task.deleted`) | Audit shows only `workspace.created`. No `task.created` entry | Medium | `evidence/DEF-02_task_created_not_audited.png`, `reports/exploratory.html` | Yes, upstream issue #55 (also listed in docs/SECURITY.md and docs/DECISIONS.md). Reproduced independently by my own test EXP-01 | Open (upstream known) |
| DEF-03 | docs/API.md documents `400 cannot_remove_owner`, the server returns 409 | EXP-05 | 1. Create a workspace as admin (owner) 2. `DELETE /v1/workspaces/{id}/members/{owner_id}` | Status 400, code `cannot_remove_owner` (docs/API.md routes table and error table) | Status 409, code `cannot_remove_owner`. The error code matches, the status does not. The live `evidence/openapi.json` also declares 409 for this route (204, 401, 404, 409, 422), so docs/API.md disagrees with both the spec and the runtime | Low (documentation) | `evidence/DEF-03_owner_removal_status.png`, `evidence/openapi.json`, `reports/exploratory.html` | Not found in upstream docs | Open |

## Failed-test triage log (root cause)

| Test ID | Failure message (short) | Root cause class (test bug / environment / app defect) | Fix applied | Retest result |
|---------|--------------------------|--------------------------------------------------------|-------------|---------------|
| SEL-02 | TimeoutException: error `p.text-red-700` never visible | Test bug. The login form is submitted by a client-side `onsubmit` handler. The test submitted before SvelteKit hydrated, so the browser did a native submit and reloaded `/login` | Added `wait_hydrated()` (waits for readyState and a quiet resource list) to Selenium login and register page objects | Pass (7/7 Selenium on rerun) |
| SEL-05 | TimeoutException: expected path /workspaces, at /login | Test bug, same hydration race | Same fix | Pass |
| PW-04 | Locator.select_option timeout, page still at /login | Test bug. `LoginPage.login` returned right after the click, so the next `goto` aborted the login. Same hydration race underneath | `login()` now loads with `wait_until="networkidle"` and waits for `/workspaces` after the click. `register` also waits for network idle | Pass (7/7 Playwright on rerun) |
| PW-05 | Locator.click timeout (link not found), page at /login | Test bug, same as PW-04 | Same fix | Pass |
| PW-06 | Task link not visible, page at /login | Test bug, same as PW-04 | Same fix | Pass |
| PW-07 | Locator.click timeout (link not found), page at /login | Test bug, same as PW-04 | Same fix | Pass |
| NF-07 [chromium, firefox, webkit] | "Playwright Sync API inside the asyncio loop" | Test bug. The session `browser` fixture already runs a sync Playwright instance, and a second `sync_playwright()` is not allowed in one process | NF-07 now reuses the running instance through `get_playwright()`, and waits for network idle before login | Pass (3/3) |
| EXP-01 | `task.created` missing from audit log | App defect (DEF-02, upstream #55) | None (not fixed in the application under test) | Still reproduces |
| EXP-05 | 409 returned, test expected 400 from docs/API.md | Documentation defect (DEF-03). Runtime behaviour is consistent with the error code | None | Still reproduces |
| NF-05 | First run seemed to hang (Lighthouse, 3 runs for each of 2 pages) | Environment. The whole non-functional run took about 54 minutes on this machine (Chrome plus npx on first use) | None, the test passed | Pass |

## Exploratory observations (not logged as defects)

| Test ID | What was observed | Why it is not a defect |
|---------|-------------------|------------------------|
| EXP-03 | Two identical `POST /tasks` calls returned 201 and 201, and the task list contained 2 tasks | No idempotency key is documented, so duplicates are expected. Worth knowing for double-click and retry risk in the UI |
| EXP-06 | A member sending `PATCH` on a task created by another member got 404 `task_not_found` | Matches the service rule that hides other users' tasks from non-admins (UNIT-01 covers it). docs/API.md lists PATCH for admin and member without stating the ownership rule, so the rule is a documentation gap rather than a behaviour fault |
| EXP-08 | `GET /tasks/{id}` returned 405 | Matches upstream issue #105 (no single-task endpoint). The task list endpoint is used to retrieve tasks in the tests |
| EXP-02, EXP-04, EXP-07 | Large and special-character input round-trips unchanged, duplicate invite returns 409 `already_member`, odd login emails (SQL-like, NUL byte, 300 chars, HTML-like) return 401 or 422 and never a server error | Expected behaviour |
| NF-03 row 2 | Chrome DevTools Issues panel on /login reports 6 form fields that have no `id` or `name` attribute | Labels are present and the manual checks passed, so this is a minor quality note (browser autofill and password managers use these attributes), not a failed accessibility check. Evidence: `evidence/nonfunctional/NF-03_row2_issues_panel.png` |
