# Video script: Taskflow SQA (target 6 minutes)

Record the screen with a microphone. Speak slowly. Keep the application running (Docker Desktop, UI window, `taskflow-sqa` environment active in a PowerShell window at `C:\work\taskflow-sqa-testing`).

Before you press record:

- Close other windows and notifications. Zoom the PowerShell font so it is readable (Ctrl and mouse wheel).
- Open these tabs or files so you can switch quickly: `docs/04_test_catalog_and_traceability.xlsx` (Traceability sheet), `reports/unit.html`, `evidence/DEF-02_task_created_not_audited.png`, the final report.
- Run `cls` before each demo command.

## 0:00 to 0:45 Introduction and the application

Show: the login page at `http://localhost:5173/login`, then the workspaces page.

Say:
"Hello, I am Yeasin. This is my SQA project on Taskflow, an open source team task manager. I tested one fixed version, commit 62d13ef from 1 July 2026. Users work in workspaces with three roles: admin, member and viewer. They manage tasks and comments, and the system keeps an audit log. The backend is FastAPI with PostgreSQL and Redis in Docker, and the UI is SvelteKit. Everything ran on my own laptop."

## 0:45 to 1:45 Strategy and traceability

Show: the Traceability sheet of the workbook, then the risk table in `docs/01_test_plan.md`.

Say:
"I followed a testing pyramid: 12 unit tests, 14 API tests, 6 integration tests, 7 Selenium and 7 Playwright UI tests, and 8 non-functional checks, 54 planned tests in total. This sheet maps 20 requirements to the tests, and every requirement has at least one test, so I can see what each test covers. The main risks were the rate limits, no delete for users, a UI without test ids, and no single-task endpoint. I handled them with fixtures that reset the limiter, unique test data, Page Objects and list-based checks."

## 1:45 to 3:45 Live demo

Run these one at a time.

**Unit (about 10 s):**

```powershell
python -m pytest tests/unit -q
```

Say: "Unit tests run the service layer with mocked repositories: 14 cases passed."

**API (about 15 s):**

```powershell
python -m pytest tests/api -q
```

Say: "74 API cases passed. The 14 planned tests expand to 74 cases because of the role matrix, boundary values and cursor checks."

**One Selenium workflow, visible browser:**

```powershell
$env:HEADED=1
python -m pytest tests/ui/selenium_tests -k SEL_06 -v
Remove-Item Env:HEADED
```

Say while Chrome runs: "SEL-06 is a multi-step flow: log in, create a workspace, create a task, add a comment, then the test checks the result through the API."

**One Playwright workflow, visible browser:**

```powershell
$env:HEADED=1
python -m pytest tests/ui/playwright_tests -k PW_07 -v
Remove-Item Env:HEADED
```

Say: "PW-07 adds, edits and deletes a comment. Playwright records a trace and a video for every test."

Optional, 10 seconds: `playwright show-trace evidence\playwright\PW-07_trace.zip`.

## 3:45 to 5:15 Results and defects

Show: the results table in the report, then the defect table, then the DEF-02 screenshot.

Say:
"All 54 planned tests were executed and all of them passed in the end, including NF-03, the manual accessibility checklist, where all 8 checks passed in Chrome. The first run was not clean: 7 test cases failed, and in every case the root cause was a test bug, not an application bug. The login form only works after the page has hydrated, my tests clicked too early. I fixed the page objects and the tests passed. In the Selenium and Playwright comparison, Playwright finished in 15.5 seconds and Selenium in 66 seconds.

Exploratory testing found three defects. DEF-01: the migration command in the README fails because the Docker image has no alembic.ini. DEF-02: creating a task is not written to the audit log. This is a known upstream issue, number 55, and I reproduced it with my own test. DEF-03: the API documentation says 400 when removing the workspace owner, but the server and the OpenAPI spec return 409.

Non-functional results: API median 31 milliseconds, page load median 47 milliseconds, no axe violations, no horizontal scroll on a 375 pixel phone width. Lighthouse scored 58 and 59, and the Largest Contentful Paint was about 12 seconds on the development server, so that needs a production build to judge."

## 5:15 to 6:00 Limitations and recommendation

Show: section 7 of the report.

Say:
"A 100 percent pass rate does not mean the application has no defects. Unit coverage is 65 percent, the API checks look at status codes and key fields, and browser tests cannot judge layout or feel. I did not test security beyond access control, load, long-running behaviour, real production data or the CLI, and I tested one commit on one machine. My recommendations: add test ids to the UI, make the rate limits configurable for tests, add a single-task endpoint, fix the three defects, and run this suite in CI on every commit. Thank you."

## Checklist before you stop recording

- [ ] You said the commit 62d13ef.
- [ ] Unit, API, one Selenium and one Playwright test were shown running.
- [ ] You showed the traceability sheet and a defect screenshot.
- [ ] You said that all 8 NF-03 checks passed.
- [ ] You said what was not tested.
- [ ] Length is between 5 and 7 minutes.

## Recording on Windows 11

Press Windows + G for Xbox Game Bar, choose Capture, and record the active window, or use OBS Studio (free) to record the whole screen with the microphone. Do one practice take of the commands first, then record 1 or 2 takes. Keep the best take as `Taskflow_SQA_Video.mp4`.
