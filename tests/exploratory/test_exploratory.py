"""EXP-01 .. EXP-08: exploratory probes (not part of the planned test counts).

Run separately:  pytest tests/exploratory -m exploratory -v
Rule for the defect register: log a defect only from YOUR run, with a screenshot/log in evidence/.
Where an expectation comes from the docs, the docstring names the document so the failure is traceable.
Tests that only observe use record_property() so the value lands in the JUnit XML."""
import pytest

import helpers as h

pytestmark = pytest.mark.exploratory


def _ws_with_admin():
    admin = h.register_and_login()
    return admin, h.create_workspace(admin.access, name="exp ws")


def test_EXP_01_task_creation_appears_in_audit_log():
    """Testable assumption: creating a task is audited like deleting one (task.deleted exists).
    docs/SECURITY.md and docs/DECISIONS.md list 'task creation is not audited' as known upstream issue #55."""
    admin, ws = _ws_with_admin()
    task = h.create_task(admin.access, ws["id"], title="exp-01 task")
    r = h.call("GET", f"/v1/workspaces/{ws['id']}/audit", admin.access, params={"limit": 100})
    assert r.status_code == 200
    entries = [(i["action"], i["target_id"]) for i in r.json()["items"]]
    assert ("task.created", task["id"]) in entries, f"audit actions seen: {sorted({a for a, _ in entries})}"


def test_EXP_02_large_and_special_character_input_round_trips_unchanged():
    admin, ws = _ws_with_admin()
    title = "<script>alert(1)</script> ' OR 1=1 -- ñ 漢字 🙂".ljust(200, "x")[:200]
    description = ("line1\nline2 \"quoted\" \\ backslash " * 400)[:10_000]
    task = h.create_task(admin.access, ws["id"], title=title, description=description)
    stored = next(t for t in h.list_tasks(admin.access, ws["id"]) if t["id"] == task["id"])
    assert stored["title"] == title and stored["description"] == description


def test_EXP_03_duplicate_task_post_creates_two_tasks(record_property):
    """Observation only: no idempotency key is documented, so two identical POSTs are expected to create two rows."""
    admin, ws = _ws_with_admin()
    a = h.call("POST", f"/v1/workspaces/{ws['id']}/tasks", admin.access, json={"title": "dup"})
    b = h.call("POST", f"/v1/workspaces/{ws['id']}/tasks", admin.access, json={"title": "dup"})
    record_property("statuses", f"{a.status_code},{b.status_code}")
    record_property("tasks_in_list", len(h.list_tasks(admin.access, ws["id"])))
    assert a.status_code == b.status_code == 201


def test_EXP_04_duplicate_invite_returns_409_already_member():
    """docs/API.md: POST /members -> 409 already_member."""
    admin, ws = _ws_with_admin()
    member = h.register()
    h.invite(admin.access, ws["id"], member.email, "member")
    r = h.call("POST", f"/v1/workspaces/{ws['id']}/members", admin.access, json={"email": member.email, "role": "member"})
    assert r.status_code == 409 and h.error_code(r) == "already_member"


def test_EXP_05_removing_the_owner_returns_the_status_documented_in_api_md():
    """docs/API.md table says '400 cannot_remove_owner'; /openapi.json lists 409 for this route.
    This test asserts the API.md value, so a failure is evidence of a docs/spec/runtime mismatch."""
    admin, ws = _ws_with_admin()
    r = h.call("DELETE", f"/v1/workspaces/{ws['id']}/members/{admin.id}", admin.access)
    assert h.error_code(r) == "cannot_remove_owner"
    assert r.status_code == 400


def test_EXP_06_member_editing_another_members_task(record_property):
    """Observation only: docs/API.md lists PATCH as 'admin, member' without an ownership rule, while
    task_service._assert_task_authz hides tasks created by others from non-admins. Record what happens."""
    admin, ws = _ws_with_admin()
    m1, m2 = h.register_and_login(), h.register_and_login()
    h.invite(admin.access, ws["id"], m1.email, "member")
    h.invite(admin.access, ws["id"], m2.email, "member")
    task = h.create_task(m1.access, ws["id"], title="owned by m1")
    r = h.call("PATCH", f"/v1/workspaces/{ws['id']}/tasks/{task['id']}", m2.access, json={"title": "hijacked?"})
    record_property("status", r.status_code)
    record_property("code", h.error_code(r))


@pytest.mark.parametrize(
    "email",
    ["' OR 1=1 --", "a@b.com\u0000", "x" * 300 + "@example.com", "<script>@example.com"],
    ids=["sqli-like", "nul-byte", "300-chars", "html-like"],
)
def test_EXP_07_odd_login_emails_never_cause_a_server_error(email):
    r = h.call("POST", "/v1/auth/login", json={"email": email, "password": "whatever-123"})
    assert r.status_code in (401, 422), f"unexpected {r.status_code}: {r.text[:200]}"


def test_EXP_08_no_single_task_get_endpoint(record_property):
    """Upstream issue #105: there is no GET /tasks/{id}. Observation: record the status the server returns."""
    admin, ws = _ws_with_admin()
    task = h.create_task(admin.access, ws["id"], title="exp-08")
    r = h.call("GET", f"/v1/workspaces/{ws['id']}/tasks/{task['id']}", admin.access)
    record_property("status", r.status_code)
    assert r.status_code in (404, 405)
