"""Fixtures shared by api/, integration/, ui/, nonfunctional/ and exploratory/.

unit/ has its own conftest and never touches the network.
"""
from __future__ import annotations

import warnings
from types import SimpleNamespace

import pytest

import helpers as h


@pytest.fixture(autouse=True)
def _reset_limits(request):
    """Flush the rate limiter before every networked test (see helpers.reset_rate_limits)."""
    if "unit" in request.node.path.parts:
        yield
        return
    if not h.reset_rate_limits():
        warnings.warn(
            "Redis not reachable at TASKFLOW_REDIS_URL; rate-limit state was NOT reset. "
            "Expect 429 responses (register 10/hour, login 5/minute).",
            stacklevel=1,
        )
    yield


@pytest.fixture(scope="session")
def world():
    """One shared workspace with four users: admin, member, viewer, outsider.

    outsider is registered but is not a member of world.ws, which makes it the
    cross-tenant probe. Registering four users costs 4 of the 10 register slots
    and 4 of the 5 login slots in the current window, so limits are flushed first.
    """
    h.reset_rate_limits()
    users = {role: h.register_and_login() for role in ("admin", "member", "viewer", "outsider")}
    ws = h.create_workspace(users["admin"].access, name="sqa-shared-ws")
    h.invite(users["admin"].access, ws["id"], users["member"].email, "member")
    h.invite(users["admin"].access, ws["id"], users["viewer"].email, "viewer")
    return SimpleNamespace(ws=ws, ws_id=ws["id"], **users)


@pytest.fixture
def cleanup(world):
    """Collect (ws_id, task_id) pairs; the workspace admin soft-deletes them at teardown.

    Taskflow has no DELETE endpoint for users or workspaces, so tasks are the only
    thing the suite can clean up. Test data is isolated by uuid-based emails and names.
    """
    created: list[tuple[str, str]] = []
    yield created
    for ws_id, task_id in created:
        h.call("DELETE", f"/v1/workspaces/{ws_id}/tasks/{task_id}", world.admin.access)
