# API test table (API-01 to API-14)

One row per planned API test. Parametrised tests run several cases under one ID (74 cases in total). Source of expectations: `docs/API.md` and `evidence/openapi.json` for commit `62d13ef`. Actual results come from `reports/api.xml` (run of 4 Dec 2026, 74 of 74 cases passed).

| ID | Endpoint | Method | Request | Expected | Actual | Status |
|----|----------|--------|---------|----------|--------|--------|
| API-01 | POST /v1/auth/register | POST | {email: unique address, password: 17 characters} | 201; body has id, email, role, created_at; no password field | Passed as expected (0.1 s). | PASS |
| API-02 | /v1/auth/login, then /v1/auth/me | POST, GET | Valid credentials; then Bearer access token | 200 token pair, token_type bearer, expires_in 900; /me returns the same email | Passed as expected (0.1 s). | PASS |
| API-03 | /v1/workspaces and /v1/workspaces/{id}/tasks (?status=) | POST, POST, GET | Workspace name; task {title, status: in_progress}; list with no filter, status=in_progress, status=done | 201, 201; task listed unfiltered and with in_progress, absent with done | Passed as expected (0.2 s). | PASS |
| API-04 | /v1/auth/register | POST | 4 bodies: {}, bad email, missing password, non-JSON text | 422 with a detail list each time | Passed. 4 cases, all as expected (0.1 s). | PASS |
| API-05 | /v1/workspaces/{id}/tasks | POST | 5 payloads: no title, empty title, bad status, bad assignee_id, bad deadline | 422 each time; task count unchanged | Passed. 5 cases, all as expected (0.4 s). | PASS |
| API-06 | /v1/workspaces/{id}/activity, /audit, /tasks/{task}/comments | GET | ?cursor= with 4 bad values (not base64, no separator, bad timestamp, bad uuid) on 3 endpoints = 12 cases | 400 with code invalid_cursor | Passed. 12 cases, all as expected (0.6 s). | PASS |
| API-07 | /v1/auth/register | POST | Password of 7, 8, 128, 129 characters | 422, 201, 201, 422 | Passed. 4 cases, all as expected (0.4 s). | PASS |
| API-08 | /v1/workspaces/{id}/activity | GET | ?limit=0, 1, 100, 101 | 200 each time (clamped); limit 0 and 1 return one item and a next_cursor; 100 and 101 return at most 100 | Passed. 4 cases, all as expected (1.2 s). | PASS |
| API-09 | /v1/workspaces/{id}/tasks | POST | Title of 0, 1, 200, 201 characters | 422, 201, 201, 422 | Passed. 4 cases, all as expected (0.2 s). | PASS |
| API-10 | /v1/workspaces/{id}/tasks/{task}/comments | POST | Body of 0, 1, 10000, 10001 characters | 422, 201, 201, 422 | Passed. 4 cases, all as expected (0.4 s). | PASS |
| API-11 | /v1/auth/me, /v1/workspaces (GET and POST), /v1/workspaces/{id}/tasks | GET, POST | No Authorization header, and 'Bearer not.a.jwt' (4 routes x 2 = 8 cases) | 401 with code invalid_token | Passed. 8 cases, all as expected (0.2 s). | PASS |
| API-12 | create task, list tasks, delete task, read audit, read activity, create comment (6 actions) | POST, GET, DELETE | Each action as admin, member, viewer and outsider (24 cases) | Statuses per docs/API.md; denied calls return 404 workspace_not_found | Passed. 24 cases, all as expected (1.3 s). | PASS |
| API-13 | /v1/workspaces/{id}/tasks/{task}/comments and /comments/{comment} | POST, PATCH, DELETE, GET | Member writes a comment; viewer and admin edit it; viewer deletes; admin deletes; member edits the deleted comment; outsider reads the task through another workspace | 403 not_comment_author (x3); author edit 200; admin delete 204; 404 comment_not_found; 404 task_not_found | Passed as expected (0.3 s). | PASS |
| API-14 | /v1/auth/refresh | POST | Refresh with token 1; again with token 1; with token 2 | 200 new pair; 401 invalid_token (replay); 401 invalid_token (family revoked) | Passed as expected (0.3 s). | PASS |
