"""Shared Playwright fixtures (imported by ui/playwright_tests/conftest.py and integration/conftest.py).

Playwright fixtures. Tracing and video are always on and saved under evidence/playwright/
as <TEST-ID>_trace.zip and <TEST-ID>_video.webm. Open a trace with:  playwright show-trace <file>

PW_BROWSER=chromium|firefox|webkit (default chromium), HEADED=1 to watch the run."""
import os
import shutil

import pytest
from playwright.sync_api import sync_playwright

import helpers as h
from ui.ui_common import EVIDENCE, HEADED, test_id_from

OUT = EVIDENCE / "playwright"
_PW = {}


def get_playwright():
    """The Playwright instance started by the session `browser` fixture (sync API allows only one)."""
    return _PW["p"]
BROWSER = os.getenv("PW_BROWSER", "chromium")


@pytest.fixture(scope="session")
def browser():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        _PW["p"] = p
        b = getattr(p, BROWSER).launch(headless=not HEADED)
        yield b
        b.close()


@pytest.fixture
def page(browser, request):
    tid = test_id_from(request.node.name)
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, record_video_dir=str(OUT / "_videos"))
    ctx.tracing.start(screenshots=True, snapshots=True)
    pg = ctx.new_page()
    pg.set_default_timeout(10_000)
    yield pg
    pg.screenshot(path=str(OUT / f"{tid}_final.png"))
    ctx.tracing.stop(path=str(OUT / f"{tid}_trace.zip"))
    video = pg.video
    ctx.close()  # the video file is finalised on close
    if video:
        shutil.move(video.path(), str(OUT / f"{tid}_video.webm"))


@pytest.fixture
def ui_user():
    return h.register()


@pytest.fixture
def seeded(ui_user):
    """The user plus a workspace and one task created through the API (fast, deterministic setup)."""
    h.login(ui_user)
    ws = h.create_workspace(ui_user.access, name="pw-seeded-ws")
    task = h.create_task(ui_user.access, ws["id"], title="pw seeded task")
    return ui_user, ws, task
