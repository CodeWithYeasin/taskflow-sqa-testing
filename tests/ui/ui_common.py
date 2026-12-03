"""Small helpers shared by the Selenium and Playwright suites."""
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "evidence"
HEADED = os.getenv("HEADED", "0") == "1"


def test_id_from(name: str) -> str:
    """'test_SEL_03_register_short_password' -> 'SEL-03'. Falls back to the raw name."""
    m = re.search(r"((?:SEL|PW|INT|NF|EXP)_\d+)", name)
    return m.group(1).replace("_", "-") if m else re.sub(r"\W+", "_", name)


def eventually(fn, timeout: float = 6.0, interval: float = 0.25):
    """Poll fn() until it returns a truthy value (used to verify state through the API after a UI action)."""
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        last = fn()
        if last:
            return last
        time.sleep(interval)
    return last
