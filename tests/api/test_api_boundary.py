"""API-07 .. API-10: boundary values. Limits come from /openapi.json (password 8-128, title 1-200,
comment body 1-10000) and from the route code for pagination (limit is clamped to 1..100, not rejected)."""
import pytest

import helpers as h


@pytest.mark.parametrize(
    "length,expected",
    [(7, 422), (8, 201), (128, 201), (129, 422)],
    ids=["7-too-short", "8-min", "128-max", "129-too-long"],
)
def test_API_07_password_length_boundaries(length, expected):
    r = h.call("POST", "/v1/auth/register", json={"email": h.unique_email(), "password": "p" * length})
    assert r.status_code == expected


@pytest.mark.parametrize(
    "limit,effective",
    [(0, 1), (1, 1), (100, 100), (101, 100)],
    ids=["0-clamped-to-1", "1", "100", "101-clamped-to-100"],
)
def test_API_08_pagination_limit_boundaries_on_activity(world, limit, effective):
    # Documented behaviour (docs/API.md "Pagination"): limit is clamped server-side, never a 422.
    # The shared workspace has at least 3 activity rows (workspace.created + 2 member.invited).
    r = h.call("GET", f"/v1/workspaces/{world.ws_id}/activity", world.admin.access, params={"limit": limit})
    assert r.status_code == 200
    body = r.json()
    assert min(effective, 3) <= len(body["items"]) <= effective
    if effective == 1:
        assert body["next_cursor"] is not None  # more than one row exists, so a next page is offered


@pytest.mark.parametrize(
    "length,expected",
    [(0, 422), (1, 201), (200, 201), (201, 422)],
    ids=["0-empty", "1-min", "200-max", "201-too-long"],
)
def test_API_09_task_title_length_boundaries(world, cleanup, length, expected):
    r = h.call("POST", f"/v1/workspaces/{world.ws_id}/tasks", world.admin.access, json={"title": "t" * length})
    assert r.status_code == expected
    if r.status_code == 201:
        cleanup.append((world.ws_id, r.json()["id"]))
        assert len(r.json()["title"]) == length


@pytest.mark.parametrize(
    "length,expected",
    [(0, 422), (1, 201), (10000, 201), (10001, 422)],
    ids=["0-empty", "1-min", "10000-max", "10001-too-long"],
)
def test_API_10_comment_body_length_boundaries(world, cleanup, length, expected):
    task = h.create_task(world.admin.access, world.ws_id, title="api-10 task")
    cleanup.append((world.ws_id, task["id"]))
    r = h.call("POST", f"/v1/workspaces/{world.ws_id}/tasks/{task['id']}/comments",
               world.admin.access, json={"body": "c" * length})
    assert r.status_code == expected
