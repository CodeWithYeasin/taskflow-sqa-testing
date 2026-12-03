# Evidence folder

Everything the report quotes must be traceable to a file here. File names start with the test ID.

| Pattern | Produced by | Example |
|---------|-------------|---------|
| `openapi.json` | `curl http://localhost:8000/openapi.json -o evidence/openapi.json` (save it on day 1) | |
| `API-03_response.png` | screenshot of the pytest output or the response, taken by you | `API-03_response.png` |
| `selenium/SEL-01_final.png` | Selenium suite, taken at the end of every test | `selenium/SEL-06_final.png` |
| `playwright/PW-06_trace.zip`, `PW-06_video.webm`, `PW-06_final.png` | Playwright suite (always on) | `playwright show-trace evidence/playwright/PW-06_trace.zip` |
| `nonfunctional/NF-04_latency.json` and the other NF files | non-functional suite | `nonfunctional/NF-01_axe_violations.json` |
| `DEF-01_<short>.png` | your own screenshot when you reproduce a defect | `DEF-02_owner_removal_409.png` |
| `commit.txt` | `git -C taskflow rev-parse HEAD > evidence/commit.txt` | |
