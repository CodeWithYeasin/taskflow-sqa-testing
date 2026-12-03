#!/usr/bin/env bash
# Run every planned suite and write JUnit XML + HTML reports to reports/.
# Prerequisites: docker compose stack up, migrations applied, UI running on :5173 (see README).
# Suites run separately so one failing suite does not hide the others; the exit code is non-zero if any failed.
set -uo pipefail
mkdir -p reports
export TASKFLOW_BACKEND_DIR="${TASKFLOW_BACKEND_DIR:-$(pwd)/taskflow/backend}"
status=0

run() {  # run <name> <pytest args...>
  local name=$1; shift
  echo "=== $name ==="
  python -m pytest "$@" --junitxml="reports/${name}.xml" --html="reports/${name}.html" --self-contained-html || status=1
}

run unit        tests/unit --cov=app --cov-report=term-missing --cov-report=html:reports/coverage_html
run api         tests/api
run integration tests/integration
run selenium    tests/ui/selenium_tests
run playwright  tests/ui/playwright_tests
run nonfunctional tests/nonfunctional

echo "Exploratory probes are run separately: pytest tests/exploratory -m exploratory"
exit $status
