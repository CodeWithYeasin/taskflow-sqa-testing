"""API-04 .. API-06: malformed input. FastAPI validation errors are 422; bad cursors are 400 invalid_cursor."""
import base64
import uuid

import pytest

import helpers as h

VALID_EMAIL = "valid@example.com"


@pytest.mark.parametrize(
    "kwargs",
    [
        {"json": {}},
        {"json": {"email": "not-an-email", "password": h.DEFAULT_PASSWORD}},
        {"json": {"email": VALID_EMAIL}},
        {"data": "this is not json", "headers": {"Content-Type": "application/json"}},
    ],
    ids=["empty-object", "bad-email", "missing-password", "non-json-body"],
)
def test_API_04_register_rejects_malformed_bodies_with_422(kwargs):
    r = h.call("POST", "/v1/auth/register", **kwargs)
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], list)  # FastAPI HTTPValidationError shape


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"title": ""},
        {"title": "ok", "status": "blocked"},
        {"title": "ok", "assignee_id": "not-a-uuid"},
        {"title": "ok", "deadline": "next tuesday"},
    ],
    ids=["no-title", "empty-title", "bad-status", "bad-assignee", "bad-deadline"],
)
def test_API_05_create_task_rejects_malformed_payload_and_creates_nothing(world, payload):
    before = len(h.list_tasks(world.admin.access, world.ws_id))
    r = h.call("POST", f"/v1/workspaces/{world.ws_id}/tasks", world.admin.access, json=payload)
    assert r.status_code == 422
    assert len(h.list_tasks(world.admin.access, world.ws_id)) == before


def _b64(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode()).decode()


BAD_CURSORS = {
    "not-base64": "not-base64!!",
    "no-separator": _b64("no-separator-here"),
    "bad-timestamp": _b64(f"not-a-date|{uuid.uuid4()}"),
    "bad-uuid": _b64("2026-12-01T00:00:00+00:00|not-a-uuid"),
}


@pytest.mark.parametrize("cursor", BAD_CURSORS.values(), ids=BAD_CURSORS.keys())
@pytest.mark.parametrize("endpoint", ["activity", "audit", "comments"])
def test_API_06_malformed_cursor_returns_400_invalid_cursor(world, cleanup, endpoint, cursor):
    if endpoint == "comments":
        task = h.create_task(world.admin.access, world.ws_id, title="api-06 task")
        cleanup.append((world.ws_id, task["id"]))
        path = f"/v1/workspaces/{world.ws_id}/tasks/{task['id']}/comments"
    else:
        path = f"/v1/workspaces/{world.ws_id}/{endpoint}"
    r = h.call("GET", path, world.admin.access, params={"cursor": cursor})
    assert r.status_code == 400
    assert h.error_code(r) == "invalid_cursor"
