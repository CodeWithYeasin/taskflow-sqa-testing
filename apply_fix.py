"""Patch the UI tests for the SvelteKit hydration race (run once from the project root)."""
from pathlib import Path

def patch(path, pairs):
    p = Path(path)
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        assert s.count(old) == 1, f"{path}: expected exactly one match for:\n{old}"
        s = s.replace(old, new)
    p.write_text(s, encoding="utf-8")
    print("patched", path)

# ---- Playwright page objects: wait for hydration, then wait for the redirect after login
patch("tests/ui/pages/playwright_pages.py", [
('''    def login(self, email: str, password: str):
        self.page.goto(f"{UI_URL}/login")
        self.page.get_by_label("Email").fill(email)
        self.page.get_by_label("Password").fill(password)
        self.page.get_by_role("button", name="Log in").click()
        return self
''',
'''    def login(self, email: str, password: str, expect_success: bool = True):
        # The login form is handled by client-side JS. If it is submitted before SvelteKit has
        # hydrated, the browser does a native submit and the page just reloads at /login.
        # So: wait for the network to go idle first, and after the click wait for the redirect.
        self.page.goto(f"{UI_URL}/login", wait_until="networkidle")
        self.page.get_by_label("Email").fill(email)
        self.page.get_by_label("Password").fill(password)
        self.page.get_by_role("button", name="Log in").click()
        if expect_success:
            self.page.wait_for_url(f"{UI_URL}/workspaces")
        return self
'''),
('''        self.page.goto(f"{UI_URL}/register")
''', '''        self.page.goto(f"{UI_URL}/register", wait_until="networkidle")  # let SvelteKit hydrate first
'''),
])

# ---- Selenium page objects: wait until the page has finished loading its scripts
patch("tests/ui/pages/selenium_pages.py", [
('''from urllib.parse import urlparse
''', '''import time
from urllib.parse import urlparse
'''),
('''    @property
    def path(self) -> str:''', '''    def wait_hydrated(self, quiet: float = 0.8, timeout: float = 10.0):
        """Wait until readyState is complete and no new resources have loaded for `quiet` seconds.
        Taskflow's forms are client-side (onsubmit handler); before SvelteKit hydrates, a submit
        is a native GET that reloads the page. The app has no 'hydrated' marker, so we watch the
        resource count instead of using a fixed sleep."""
        end = time.monotonic() + timeout
        last, stable_since = -1, time.monotonic()
        while time.monotonic() < end:
            n = self.driver.execute_script(
                "return document.readyState === 'complete' ? performance.getEntriesByType('resource').length : -1")
            if n != last:
                last, stable_since = n, time.monotonic()
            elif n >= 0 and time.monotonic() - stable_since >= quiet:
                return
            time.sleep(0.1)

    @property
    def path(self) -> str:'''),
('''        self.open("/login")
        self.visible(By.CSS_SELECTOR, "input[type=email]").send_keys(email)''',
'''        self.open("/login")
        self.wait_hydrated()
        self.visible(By.CSS_SELECTOR, "input[type=email]").send_keys(email)'''),
('''        self.open("/register")
        self.visible(By.CSS_SELECTOR, "input[type=email]").send_keys(email)''',
'''        self.open("/register")
        self.wait_hydrated()
        self.visible(By.CSS_SELECTOR, "input[type=email]").send_keys(email)'''),
])

# ---- Playwright fixtures: expose the running Playwright instance (NF-07 must not start a second one)
patch("tests/pw_fixtures.py", [
('''OUT = EVIDENCE / "playwright"''', '''OUT = EVIDENCE / "playwright"
_PW = {}


def get_playwright():
    """The Playwright instance started by the session `browser` fixture (sync API allows only one)."""
    return _PW["p"]'''),
('''    with sync_playwright() as p:
        b = getattr(p, BROWSER)''', '''    with sync_playwright() as p:
        _PW["p"] = p
        b = getattr(p, BROWSER)'''),
])

# ---- NF-07: reuse that instance, and let the page hydrate before logging in
patch("tests/nonfunctional/test_nonfunctional.py", [
('''import helpers as h
from nonfunctional.nf_utils''', '''import helpers as h
from pw_fixtures import get_playwright
from nonfunctional.nf_utils'''),
('''def test_NF_07_login_workspace_task_workflow_in_each_browser(browser_name, ui_user):
    with sync_playwright() as p:
        browser = getattr(p, browser_name).launch()
        page = browser.new_page()
        page.set_default_timeout(15_000)
        try:
            page.goto(f"{h.UI_URL}/login")''',
'''def test_NF_07_login_workspace_task_workflow_in_each_browser(browser_name, ui_user, browser):
    # `browser` is requested only so the session Playwright instance exists; the sync API
    # allows one instance per process, so we launch the engine under test from that instance.
    p = get_playwright()
    if True:
        browser = getattr(p, browser_name).launch()
        page = browser.new_page()
        page.set_default_timeout(15_000)
        try:
            page.goto(f"{h.UI_URL}/login", wait_until="networkidle")'''),
])
