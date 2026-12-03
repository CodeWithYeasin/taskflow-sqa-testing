# Defect register (template)

Rules used in this project:

1. A row is added only after the problem was reproduced in my own run and the evidence file exists in `evidence/`.
2. If the problem is already an upstream GitHub issue, the row says so (column "Upstream").
3. Severity scale: Critical (data loss or security hole), High (feature broken), Medium (wrong behaviour with a workaround), Low (cosmetic or documentation).
4. A failing test is not automatically a defect. Classify it first: test bug, environment issue, or application defect.

| ID | Title | Found by (test ID) | Steps to reproduce | Expected | Actual | Severity | Evidence file | Upstream | Status |
|----|-------|--------------------|--------------------|----------|--------|----------|---------------|----------|--------|
| DEF-01 | | | | | | | | | |

## Failed-test triage log (root cause)

| Test ID | Failure message (short) | Root cause class (test bug / environment / app defect) | Fix applied | Retest result |
|---------|--------------------------|--------------------------------------------------------|-------------|---------------|
| | | | | |
