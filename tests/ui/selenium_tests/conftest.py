"""Selenium fixtures. Chrome is started through Selenium Manager (no manual chromedriver download).
Set HEADED=1 to watch the browser (useful for the demo video)."""
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

import helpers as h
from ui.ui_common import EVIDENCE, HEADED, test_id_from

SHOTS = EVIDENCE / "selenium"


@pytest.fixture
def driver(request):
    opts = Options()
    if not HEADED:
        opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1280,900")
    d = webdriver.Chrome(options=opts)
    d.implicitly_wait(0)  # explicit waits only; mixing both makes timing unpredictable
    yield d
    SHOTS.mkdir(parents=True, exist_ok=True)
    d.save_screenshot(str(SHOTS / f"{test_id_from(request.node.name)}_final.png"))
    d.quit()


@pytest.fixture
def ui_user():
    """A fresh account for each UI test (created by API so the test starts logged out)."""
    return h.register()
