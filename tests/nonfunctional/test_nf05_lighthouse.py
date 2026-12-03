"""NF-05: Lighthouse performance, 3 runs per page. Needs Node (npx) and Chrome installed.

Only public pages are measured (/login, /register): Lighthouse starts with a clean profile, so
authenticated pages would need cookie injection. Authenticated load time is covered by NF-06."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

import helpers as h
from nonfunctional.nf_utils import save, summarize

pytestmark = pytest.mark.nonfunctional

LIGHTHOUSE = "lighthouse@12"  # major version pinned; npx resolves the latest 12.x


@pytest.mark.skipif(shutil.which("npx") is None, reason="npx (Node.js) not installed")
def test_NF_05_lighthouse_three_runs_per_public_page():
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for page_path in ("/login", "/register"):
            scores, lcp = [], []
            for i in range(3):
                out = Path(tmp) / f"lh{page_path.strip('/')}{i}.json"
                subprocess.run(
                    [shutil.which("npx"), "--yes", LIGHTHOUSE, f"{h.UI_URL}{page_path}", "--only-categories=performance,accessibility",
                     "--output=json", f"--output-path={out}", "--chrome-flags=--headless=new --no-sandbox", "--quiet"],
                    check=True, timeout=240)  # shutil.which resolves npx.cmd on Windows
                data = json.loads(out.read_text(encoding="utf-8"))
                scores.append(data["categories"]["performance"]["score"] * 100)
                lcp.append(data["audits"]["largest-contentful-paint"]["numericValue"])
            results[page_path] = {"performance_scores": scores, "lcp_ms": lcp,
                                  "performance_summary": summarize(scores), "lcp_summary": summarize(lcp)}
    save("NF-05_lighthouse.json", results)
    # Assumption (ours): a small server-rendered page should score at least 50 in every run on a dev machine.
    assert all(min(v["performance_scores"]) >= 50 for v in results.values())
