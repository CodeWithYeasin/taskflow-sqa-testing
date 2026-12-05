"""INT-01 .. INT-06: multi-step flows that cross components (API + database + audit log; INT-04 also the UI).

Source of truth for expectations: docs/API.md, docs/DECISIONS.md and docs/SECURITY.md at commit 62d13ef.
Cleanup: workspaces and users cannot be deleted through the API, so every test uses uuid-based
emails/names; tasks are removed via the `cleanup` fixture where the test does not delete them itself."""
import uuid

import pytest
from playwright.sync_api import expect

import helpers as h
from ui.ui_common import eventually

pytestmark = pytest.mark.integration


def test_INT_01_register_login_workspace_task_then_list_shows_it():
    user = h.register_and_login()
    ws = h.create_workspace(user.access, name="int-01 ws")
    assert ws["id"] in [w["id"] for w in h.call("GET", "/v1/workspaces", user.access).json()]
    task = h.create_task(user.access, ws["id"], title="int-01 task")
    listed = h.list_tasks(user.access, ws["id"])
    assert [t["id"] for t in listed] == [task["id"]]
    assert listed[0]["title"] == "int-01 task" and listed[0]["status"] == "todo"


def test_INT_02_patch_is_visible_in_list_and_activity_feed_stays_readable(record_property):
    user = h.register_and_login()
    ws = h.create_workspace(user.access, name="int-02 ws")
    task = h.create_task(user.access, ws["id"], title="before", status="todo")

    r = h.call("PATCH", f"/v1/workspaces/{ws['id']}/tasks/{task['id']}", user.access,
               json={"title": "after", "status": "done"})
    assert r.status_code == 200 and r.json()["title"] == "after"

    listed = h.list_tasks(user.access, ws["id"])
    assert [(t["title"], t["status"]) for t in listed] == [("after", "done")]
    assert listed[0]["updated_at"] >= task["updated_at"]

    # Activity feed: docs/DECISIONS.md says task *creation* is not audited (#55); updates are not in
    # ACTIVITY_ACTIONS either. We only assert the feed answers 200 and keep its content as evidence.
    feed = h.call("GET", f"/v1/workspaces/{ws['id']}/activity", user.access)
    assert feed.status_code == 200
    record_property("activity_actions", ",".join(i["action"] for i in feed.json()["items"]))


def test_INT_03_invalid_task_is_rejected_and_nothing_is_stored():
    user = h.register_and_login()
    ws = h.create_workspace(user.access, name="int-03 ws")
    h.create_task(user.access, ws["id"], title="valid one")
    activity_before = h.call("GET", f"/v1/workspaces/{ws['id']}/activity", user.access).json()["items"]

    bad = h.call("POST", f"/v1/workspaces/{ws['id']}/tasks", user.access, json={"title": "x" * 201, "status": "nope"})
    assert bad.status_code == 422

    assert len(h.list_tasks(user.access, ws["id"])) == 1
    activity_after = h.call("GET", f"/v1/workspaces/{ws['id']}/activity", user.access).json()["items"]
    assert activity_after == activity_before


def test_INT_04_task_created_in_the_ui_is_stored_by_the_api(page):
    user = h.register_and_login()
    ws = h.create_workspace(user.access, name="int-04 ws")
    title = f"int-04 ui task {uuid.uuid4().hex[:6]}"

    page.goto(f"{h.UI_URL}/login", wait_until="networkidle")
    page.get_by_label("Email").fill(user.email)
    page.get_by_label("Password").fill(user.password)
    page.get_by_role("button", name="Log in").click()
    expect(page).to_have_url(f"{h.UI_URL}/workspaces")

    page.goto(f"{h.UI_URL}/workspaces/{ws['id']}/tasks")
    page.get_by_role("button", name="New task").click()
    page.locator("form[action='?/create'] input[name=title]").fill(title)
    page.get_by_role("button", name="Create task").click()
    expect(page.get_by_role("link", name=title, exact=True)).to_be_visible()

    stored = eventually(lambda: [t for t in h.list_tasks(user.access, ws["id"]) if t["title"] == title])
    assert len(stored) == 1 and stored[0]["created_by"] == user.id


def test_INT_05_admin_adds_viewer_viewer_can_read_but_not_create():
    admin, viewer = h.register_and_login(), h.register_and_login()
    ws = h.create_workspace(admin.access, name="int-05 ws")
    task = h.create_task(admin.access, ws["id"], title="int-05 visible to viewer")
    assert h.call("GET", f"/v1/workspaces/{ws['id']}/tasks", viewer.access).status_code == 404  # not a member yet

    assert h.invite(admin.access, ws["id"], viewer.email, "viewer")["role"] == "viewer"

    assert [t["id"] for t in h.list_tasks(viewer.access, ws["id"])] == [task["id"]]
    denied = h.call("POST", f"/v1/workspaces/{ws['id']}/tasks", viewer.access, json={"title": "viewer attempt"})
    assert denied.status_code == 404 and h.error_code(denied) == "workspace_not_found"
    assert len(h.list_tasks(admin.access, ws["id"])) == 1  # the denied write left no trace


def test_INT_06_delete_is_soft_hides_the_task_and_is_recorded_in_the_audit_log():
    admin = h.register_and_login()
    ws = h.create_workspace(admin.access, name="int-06 ws")
    task = h.create_task(admin.access, ws["id"], title="int-06 doomed")

    r = h.call("DELETE", f"/v1/workspaces/{ws['id']}/tasks/{task['id']}", admin.access)
    assert r.status_code == 204
    assert h.list_tasks(admin.access, ws["id"]) == []

    audit = h.call("GET", f"/v1/workspaces/{ws['id']}/audit", admin.access, params={"action": "task.deleted"})
    assert audit.status_code == 200
    rows = audit.json()["items"]
    assert [(r_["target_id"], r_["payload"]) for r_ in rows] == [(task["id"], {"title": "int-06 doomed"})]
    assert rows[0]["actor_user_id"] == admin.id

    again = h.call("DELETE", f"/v1/workspaces/{ws['id']}/tasks/{task['id']}", admin.access)
    assert again.status_code == 404 and h.error_code(again) == "task_not_found"
