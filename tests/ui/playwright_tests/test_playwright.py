"""PW-01 .. PW-07: Playwright (sync API) tests against the SvelteKit UI at TASKFLOW_UI_URL.

Deviation from the plan: the tasks page has no status *filter* control (checked in
frontend/src/routes/workspaces/[id]/tasks/+page.svelte). PW-04 therefore tests the per-task status
dropdown, and filtering by status is covered at API level in API-03."""
import pytest
from playwright.sync_api import expect

import helpers as h
from ui.pages.playwright_pages import (LoginPage, RegisterPage, TaskDetailPage, TasksPage, WorkspacesPage)
from ui.ui_common import eventually

pytestmark = pytest.mark.playwright


def test_PW_01_valid_login_lands_on_workspaces_and_shows_user(page, ui_user):
    LoginPage(page).login(ui_user.email, ui_user.password)
    expect(page).to_have_url(f"{h.UI_URL}/workspaces")
    expect(page.get_by_text(ui_user.email)).to_be_visible()


def test_PW_02_register_through_the_ui_creates_a_working_account(page):
    email = h.unique_email()
    RegisterPage(page).register(email, h.DEFAULT_PASSWORD)
    expect(page).to_have_url(f"{h.UI_URL}/workspaces")
    # State check: the account the UI just created can log in through the API.
    assert h.login(h.User(email=email, password=h.DEFAULT_PASSWORD, id="")).access


def test_PW_03_empty_states_for_new_user_and_new_workspace(page, ui_user):
    LoginPage(page).login(ui_user.email, ui_user.password)
    expect(page.get_by_text("No workspaces yet")).to_be_visible()

    h.login(ui_user)
    h.create_workspace(ui_user.access, name="pw-03 empty ws")
    page.reload()
    WorkspacesPage(page).open_workspace("pw-03 empty ws")
    WorkspacesPage(page).open_tasks()
    expect(page.get_by_text("No tasks yet")).to_be_visible()


def test_PW_04_status_dropdown_updates_the_task(page, seeded):
    user, ws, task = seeded
    LoginPage(page).login(user.email, user.password)
    TasksPage(page).open(ws["id"]).status_select().select_option("done")
    done = eventually(lambda: [t for t in h.list_tasks(user.access, ws["id"], status="done") if t["id"] == task["id"]])
    assert done, "task did not reach status=done according to the API"


def test_PW_05_edit_task_title_on_detail_page(page, seeded):
    user, ws, task = seeded
    LoginPage(page).login(user.email, user.password)
    TasksPage(page).open(ws["id"]).task_link("pw seeded task").click()
    TaskDetailPage(page).edit_title("pw seeded task (edited)")
    expect(page.get_by_role("heading", name="pw seeded task (edited)")).to_be_visible()
    titles = eventually(lambda: [t["title"] for t in h.list_tasks(user.access, ws["id"])
                                 if t["title"].endswith("(edited)")])
    assert titles == ["pw seeded task (edited)"]


def test_PW_06_delete_task_removes_it_from_list_and_api(page, seeded):
    user, ws, task = seeded
    LoginPage(page).login(user.email, user.password)
    tasks = TasksPage(page).open(ws["id"])
    expect(tasks.task_link("pw seeded task")).to_be_visible()
    tasks.delete_first_task()
    expect(tasks.task_link("pw seeded task")).to_have_count(0)
    assert eventually(lambda: h.list_tasks(user.access, ws["id"]) == [])


def test_PW_07_multi_step_comment_add_edit_delete(page, seeded):
    user, ws, task = seeded
    LoginPage(page).login(user.email, user.password)
    TasksPage(page).open(ws["id"]).task_link("pw seeded task").click()
    detail = TaskDetailPage(page)

    detail.add_comment("first version")
    expect(detail.comment("first version")).to_be_visible()
    detail.edit_comment("second version")
    expect(detail.comment("second version")).to_be_visible()
    detail.delete_comment()
    expect(page.get_by_text("No comments yet.")).to_be_visible()

    items = h.call("GET", f"/v1/workspaces/{ws['id']}/tasks/{task['id']}/comments", user.access).json()["items"]
    assert items == []  # soft-deleted comments are not listed
