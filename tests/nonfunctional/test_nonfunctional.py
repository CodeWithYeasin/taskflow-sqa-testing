"""NF-01, NF-02, NF-04, NF-06, NF-07, NF-08 (NF-03 is a manual checklist, NF-05 is in test_nf05_lighthouse.py).

Every check writes its raw numbers/findings to evidence/nonfunctional/ so the report can quote the file.
Thresholds below are OUR assumptions (the app documents none); they are named in docs/01_test_plan.md.
Environment: local Docker stack, one machine, so absolute timings are indicative only."""
import os
import time

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import expect, sync_playwright

import helpers as h
from pw_fixtures import get_playwright
from nonfunctional.nf_utils import NF_DIR, save, summarize

pytestmark = pytest.mark.nonfunctional

P95_LIMIT_MS = float(os.getenv("NF_API_P95_MS", "500"))       # assumption, see test plan
NAV_P95_LIMIT_MS = float(os.getenv("NF_NAV_P95_MS", "2000"))  # assumption, see test plan
AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]


@pytest.fixture
def ui_session(page, ui_user):
    """A logged-in page plus a workspace/task, so authenticated pages have content to scan."""
    h.login(ui_user)
    ws = h.create_workspace(ui_user.access, name="nf workspace")
    task = h.create_task(ui_user.access, ws["id"], title="nf task")
    page.goto(f"{h.UI_URL}/login", wait_until="networkidle")
    page.get_by_label("Email").fill(ui_user.email)
    page.get_by_label("Password").fill(ui_user.password)
    page.get_by_role("button", name="Log in").click()
    expect(page).to_have_url(f"{h.UI_URL}/workspaces")
    return page, ui_user, ws, task


# ----------------------------------------------------------------------------- NF-01
def test_NF_01_axe_scan_has_no_serious_or_critical_violations(page, ui_session):
    """Pages: /login (logged out), /workspaces, task detail. Rule set: WCAG 2.0/2.1 A and AA via axe-core."""
    _, _, ws, task = ui_session
    report, blocking = {}, []

    def scan(label, url):
        page.goto(url)
        page.wait_for_load_state("networkidle")
        result = Axe().run(page, options={"runOnly": {"type": "tag", "values": AXE_TAGS}}).response
        report[label] = [{"id": v["id"], "impact": v["impact"], "help": v["help"], "nodes": len(v["nodes"])}
                         for v in result["violations"]]
        blocking.extend(f"{label}: {v['id']} ({v['impact']})" for v in report[label]
                        if v["impact"] in ("serious", "critical"))

    scan("workspaces", f"{h.UI_URL}/workspaces")
    scan("task-detail", f"{h.UI_URL}/workspaces/{ws['id']}/tasks/{task['id']}")
    page.context.clear_cookies()
    scan("login", f"{h.UI_URL}/login")

    save("NF-01_axe_violations.json", report)
    assert not blocking, f"serious/critical violations: {blocking}"


# ----------------------------------------------------------------------------- NF-02
def test_NF_02_login_works_with_keyboard_only(page, ui_user):
    page.goto(f"{h.UI_URL}/login", wait_until="networkidle")
    tabs_to_email = 0
    for _ in range(15):  # focus order is recorded as evidence
        page.keyboard.press("Tab")
        tabs_to_email += 1
        if page.evaluate("document.activeElement && document.activeElement.type") == "email":
            break
    else:
        pytest.fail("email field never received keyboard focus within 15 Tab presses")
    page.keyboard.type(ui_user.email)
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.type") == "password"
    page.keyboard.type(ui_user.password)
    page.keyboard.press("Enter")
    expect(page).to_have_url(f"{h.UI_URL}/workspaces")
    save("NF-02_keyboard.json", {"tabs_to_reach_email": tabs_to_email, "submitted_with": "Enter"})


# ----------------------------------------------------------------------------- NF-04
def test_NF_04_api_latency_30_requests(world):
    """GET /v1/workspaces/{id}/tasks, sequential, one warm-up request discarded. Rate limit is 60/min per user."""
    url = f"/v1/workspaces/{world.ws_id}/tasks"
    h.call("GET", url, world.admin.access)  # warm-up
    samples = []
    for _ in range(30):
        start = time.perf_counter()
        r = h.call("GET", url, world.admin.access)
        samples.append((time.perf_counter() - start) * 1000)
        assert r.status_code == 200
    stats = summarize(samples)
    save("NF-04_latency.json", {"endpoint": url, "unit": "ms", "stats": stats, "samples": samples})
    assert stats["p95"] < P95_LIMIT_MS, f"p95 {stats['p95']:.1f} ms >= {P95_LIMIT_MS} ms"


# ----------------------------------------------------------------------------- NF-06
def test_NF_06_navigation_timing_10_runs(page, ui_session):
    """Playwright reads the browser's own Navigation Timing entry; /workspaces after login, 10 cold-cache loads."""
    runs = []
    for _ in range(10):
        page.goto(f"{h.UI_URL}/workspaces", wait_until="load")
        t = page.evaluate("""() => { const n = performance.getEntriesByType('navigation')[0];
            return {dcl: n.domContentLoadedEventEnd, load: n.loadEventEnd, ttfb: n.responseStart}; }""")
        runs.append(t)
    summary = {k: summarize([r[k] for r in runs]) for k in ("dcl", "load", "ttfb")}
    save("NF-06_navigation_timing.json", {"page": "/workspaces", "unit": "ms", "summary": summary, "runs": runs})
    assert summary["load"]["p95"] < NAV_P95_LIMIT_MS


# ----------------------------------------------------------------------------- NF-07
@pytest.mark.parametrize("browser_name", ["chromium", "firefox", "webkit"])
def test_NF_07_login_workspace_task_workflow_in_each_browser(browser_name, ui_user, browser):
    # `browser` is requested only so the session Playwright instance exists; the sync API
    # allows one instance per process, so we launch the engine under test from that instance.
    p = get_playwright()
    if True:
        browser = getattr(p, browser_name).launch()
        page = browser.new_page()
        page.set_default_timeout(15_000)
        try:
            page.goto(f"{h.UI_URL}/login", wait_until="networkidle")
            page.get_by_label("Email").fill(ui_user.email)
            page.get_by_label("Password").fill(ui_user.password)
            page.get_by_role("button", name="Log in").click()
            expect(page).to_have_url(f"{h.UI_URL}/workspaces")
            page.get_by_role("button", name="New workspace").click()
            page.locator("input[name=name]").fill(f"nf-07 {browser_name}")
            page.get_by_role("button", name="Create", exact=True).click()
            expect(page.get_by_text(f"nf-07 {browser_name}")).to_be_visible()
            page.get_by_role("link", name=f"nf-07 {browser_name}").click()
            page.locator("a[href$='/tasks']").click()
            page.get_by_role("button", name="New task").click()
            page.locator("form[action='?/create'] input[name=title]").fill("cross-browser task")
            page.get_by_role("button", name="Create task").click()
            expect(page.get_by_role("link", name="cross-browser task")).to_be_visible()
        finally:
            NF_DIR.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(NF_DIR / f"NF-07_{browser_name}.png"))
            browser.close()


# ----------------------------------------------------------------------------- NF-08
def test_NF_08_mobile_viewport_375x667_has_no_horizontal_scroll(browser, ui_user):
    ctx = browser.new_context(viewport={"width": 375, "height": 667}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    findings = {}
    try:
        for label, path in (("login", "/login"), ("register", "/register")):
            page.goto(f"{h.UI_URL}{path}")
            findings[label] = page.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        page.goto(f"{h.UI_URL}/login", wait_until="networkidle")
        page.get_by_label("Email").fill(ui_user.email)
        page.get_by_label("Password").fill(ui_user.password)
        page.get_by_role("button", name="Log in").click()
        expect(page).to_have_url(f"{h.UI_URL}/workspaces")
        findings["workspaces"] = page.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
        expect(page.get_by_role("button", name="New workspace")).to_be_visible()
        NF_DIR.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(NF_DIR / "NF-08_mobile_workspaces.png"))
    finally:
        ctx.close()
    save("NF-08_mobile.json", findings)
    overflow = {k: v for k, v in findings.items() if v["sw"] > v["iw"]}
    assert not overflow, f"horizontal overflow at 375px: {overflow}"
