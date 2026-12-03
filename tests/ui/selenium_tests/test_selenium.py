"""SEL-01 .. SEL-07: Selenium WebDriver (Chrome) tests against the SvelteKit UI at TASKFLOW_UI_URL."""
import pytest
from selenium.webdriver.common.by import By

import helpers as h
from ui.pages.selenium_pages import (LoginPage, RegisterPage, TaskDetailPage, TasksPage, WorkspacesPage)

pytestmark = pytest.mark.selenium


def test_SEL_01_valid_login_lands_on_workspaces(driver, ui_user):
    page = LoginPage(driver).login(ui_user.email, ui_user.password)
    page.wait_for_path("/workspaces")
    page.visible(By.XPATH, f"//span[normalize-space()='{ui_user.email}']")  # header shows the signed-in user


def test_SEL_02_invalid_login_shows_generic_error_and_stays_on_login(driver, ui_user):
    page = LoginPage(driver).login(ui_user.email, "definitely-the-wrong-password")
    assert page.error_text() == "Incorrect email or password."
    assert page.path == "/login"


def test_SEL_03_register_with_short_password_is_blocked_in_the_form(driver):
    # The password input declares minlength=8, so the browser should refuse to submit 7 characters.
    page = RegisterPage(driver).fill(h.unique_email(), "x" * 7)
    page.submit()
    assert page.path == "/register"
    assert page.password_is_valid() is False


def test_SEL_04_workspaces_redirects_to_login_when_logged_out(driver):
    page = LoginPage(driver).open("/workspaces")
    page.wait_for_path("/login")


def test_SEL_05_create_workspace_shows_it_in_the_list(driver, ui_user):
    LoginPage(driver).login(ui_user.email, ui_user.password).wait_for_path("/workspaces")
    name = f"sel-05-{h.unique_email('w').split('@')[0]}"
    page = WorkspacesPage(driver).create(name)
    assert page.link(name).is_displayed()


def test_SEL_06_multi_step_workspace_task_and_comment(driver, ui_user):
    LoginPage(driver).login(ui_user.email, ui_user.password).wait_for_path("/workspaces")
    ws_name, task_title, comment = "sel-06 workspace", "sel-06 task", "sel-06 comment text"

    WorkspacesPage(driver).create(ws_name).open_workspace(ws_name).open_tasks()
    TasksPage(driver).create(task_title).open_task(task_title)
    TaskDetailPage(driver).add_comment(comment).comment_visible(comment)

    # Cross-check through the API (same user, separate login) that the UI really persisted the data.
    token = h.login(ui_user).access
    ws = next(w for w in h.call("GET", "/v1/workspaces", token).json() if w["name"] == ws_name)
    task = next(t for t in h.list_tasks(token, ws["id"]) if t["title"] == task_title)
    comments = h.call("GET", f"/v1/workspaces/{ws['id']}/tasks/{task['id']}/comments", token).json()["items"]
    assert [c["body"] for c in comments] == [comment]


def test_SEL_07_logout_returns_to_landing_and_protects_workspaces(driver, ui_user):
    page = LoginPage(driver).login(ui_user.email, ui_user.password)
    page.wait_for_path("/workspaces")
    page.logout()
    page.wait_for_path("/")
    page.visible(By.XPATH, "//a[normalize-space()='Login']")
    page.open("/workspaces")
    page.wait_for_path("/login")
