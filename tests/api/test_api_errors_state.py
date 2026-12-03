"""API-11 .. API-14: error responses and state changes (401, 403, 404 incl. cross-tenant, refresh reuse)."""
import pytest

import helpers as h

# --------------------------------------------------------------------------- API-11
PROTECTED = [
    ("GET", "/v1/auth/me", None),
    ("GET", "/v1/workspaces", None),
    ("POST", "/v1/workspaces", {"name": "no-token"}),
    ("GET", "/v1/workspaces/{ws}/tasks", None),
]


@pytest.mark.parametrize("auth", ["no-header", "garbage-token"])
@pytest.mark.parametrize("method,path,body", PROTECTED, ids=[f"{m}-{p.split('/')[-1]}" for m, p, _ in PROTECTED])
def test_API_11_protected_routes_return_401_invalid_token(world, method, path, body, auth):
    token = "not.a.jwt" if auth == "garbage-token" else None
    r = h.call(method, path.format(ws=world.ws_id), token, json=body)
    assert r.status_code == 401
    assert h.error_code(r) == "invalid_token"


# --------------------------------------------------------------------------- API-12
ROLES = ["admin", "member", "viewer", "outsider"]

# (action, {role: expected status}). Source: docs/API.md RBAC columns. Non-members and
# insufficient roles both get 404 workspace_not_found (existence is never disclosed).
RBAC = {
    "create_task":    {"admin": 201, "member": 201, "viewer": 404, "outsider": 404},
    "list_tasks":     {"admin": 200, "member": 200, "viewer": 200, "outsider": 404},
    "delete_task":    {"admin": 204, "member": 404, "viewer": 404, "outsider": 404},
    "read_audit":     {"admin": 200, "member": 404, "viewer": 404, "outsider": 404},
    "read_activity":  {"admin": 200, "member": 200, "viewer": 200, "outsider": 404},
    "create_comment": {"admin": 201, "member": 201, "viewer": 201, "outsider": 404},
}
RBAC_CASES = [(a, r, RBAC[a][r]) for a in RBAC for r in ROLES]


@pytest.mark.parametrize("action,role,expected", RBAC_CASES, ids=[f"{a}-{r}" for a, r, _ in RBAC_CASES])
def test_API_12_rbac_matrix_per_role(world, cleanup, action, role, expected):
    ws, token = world.ws_id, getattr(world, role).access
    base = f"/v1/workspaces/{ws}"
    admin = world.admin.access

    if action == "create_task":
        r = h.call("POST", f"{base}/tasks", token, json={"title": f"rbac {role}"})
        if r.status_code == 201:
            cleanup.append((ws, r.json()["id"]))
    elif action == "list_tasks":
        r = h.call("GET", f"{base}/tasks", token)
    elif action == "delete_task":
        task = h.create_task(admin, ws, title="rbac delete target")
        cleanup.append((ws, task["id"]))
        r = h.call("DELETE", f"{base}/tasks/{task['id']}", token)
    elif action == "read_audit":
        r = h.call("GET", f"{base}/audit", token)
    elif action == "read_activity":
        r = h.call("GET", f"{base}/activity", token)
    else:  # create_comment
        task = h.create_task(admin, ws, title="rbac comment target")
        cleanup.append((ws, task["id"]))
        r = h.call("POST", f"{base}/tasks/{task['id']}/comments", token, json={"body": f"hello from {role}"})

    assert r.status_code == expected
    if expected == 404:
        assert h.error_code(r) == "workspace_not_found"


# --------------------------------------------------------------------------- API-13
def test_API_13_comment_ownership_403_404_and_cross_tenant_404(world, cleanup):
    ws = world.ws_id
    task = h.create_task(world.admin.access, ws, title="api-13 task")
    cleanup.append((ws, task["id"]))
    base = f"/v1/workspaces/{ws}/tasks/{task['id']}/comments"
    comment = h.create_comment(world.member.access, ws, task["id"], "written by member")
    item = f"{base}/{comment['id']}"

    # Edit is author-only, even for the workspace admin.
    for who in (world.viewer, world.admin):
        r = h.call("PATCH", item, who.access, json={"body": "edited by someone else"})
        assert r.status_code == 403 and h.error_code(r) == "not_comment_author"
    assert h.call("PATCH", item, world.member.access, json={"body": "edited by author"}).status_code == 200

    # Delete: non-author non-admin is refused, admin is allowed.
    r = h.call("DELETE", item, world.viewer.access)
    assert r.status_code == 403 and h.error_code(r) == "not_comment_author"
    assert h.call("DELETE", item, world.admin.access).status_code == 204

    # State change: the deleted comment is gone.
    r = h.call("PATCH", item, world.member.access, json={"body": "too late"})
    assert r.status_code == 404 and h.error_code(r) == "comment_not_found"

    # Cross-tenant: the outsider's own workspace cannot reach this task by id.
    other_ws = h.create_workspace(world.outsider.access, name="api-13 other ws")
    r = h.call("GET", f"/v1/workspaces/{other_ws['id']}/tasks/{task['id']}/comments", world.outsider.access)
    assert r.status_code == 404 and h.error_code(r) == "task_not_found"


# --------------------------------------------------------------------------- API-14
def test_API_14_refresh_token_rotation_and_reuse_detection():
    user = h.register_and_login()
    first = user.refresh

    r = h.call("POST", "/v1/auth/refresh", json={"refresh_token": first})
    assert r.status_code == 200
    second = r.json()["refresh_token"]
    assert second != first
    assert h.call("GET", "/v1/auth/me", r.json()["access_token"]).status_code == 200

    # Replaying the already-rotated token must fail with the same generic 401 ...
    replay = h.call("POST", "/v1/auth/refresh", json={"refresh_token": first})
    assert replay.status_code == 401 and h.error_code(replay) == "invalid_token"

    # ... and the reuse kills the family, so the legitimate newest token is dead as well.
    descendant = h.call("POST", "/v1/auth/refresh", json={"refresh_token": second})
    assert descendant.status_code == 401 and h.error_code(descendant) == "invalid_token"
