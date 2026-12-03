"""Flush the app's rate-limiter storage (Redis db 1). Same thing the test fixtures do automatically."""
import sys

sys.path.insert(0, "tests")
import helpers  # noqa: E402

print("flushed" if helpers.reset_rate_limits() else "Redis not reachable at TASKFLOW_REDIS_URL")
