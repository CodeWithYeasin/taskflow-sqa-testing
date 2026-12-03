"""API-01 .. API-03: successful requests. Contract source: /openapi.json and docs/API.md (commit 62d13ef)."""
import helpers as h

REQUIRED_USER_KEYS = {"id", "email", "role", "created_at"}


def test_API_01_register_returns_201_and_never_exposes_the_password():
    email = h.unique_email()
    r = h.call("POST", "/v1/auth/register", json={"email": email, "password": h.DEFAULT_PASSWORD})
    assert r.status_code == 201
    body = r.json()
    assert REQUIRED_USER_KEYS <= body.keys()
    assert body["email"] == email
    assert not {"password", "hashed_password"} & body.keys()


def test_API_02_login_returns_token_pair_and_token_works_on_me(world):
    r = h.call("POST", "/v1/auth/login", json={"email": world.member.email, "password": world.member.password})
    assert r.status_code == 200
    body = r.json()
    assert {"access_token", "refresh_token", "token_type", "expires_in"} <= body.keys()
    assert body["token_type"] == "bearer"
    # Testable assumption: default JWT_ACCESS_TTL_MINUTES=15 (backend/.env.example), so 900 seconds.
    assert body["expires_in"] == 900
    me = h.call("GET", "/v1/auth/me", body["access_token"])
    assert me.status_code == 200 and me.json()["email"] == world.member.email


def test_API_03_workspace_task_create_list_and_status_filter(world, cleanup):
    ws = h.create_workspace(world.admin.access, name="api-03-ws")
    assert ws["owner_id"] == world.admin.id
    task = h.create_task(world.admin.access, ws["id"], title="api-03 task", status="in_progress")
    cleanup.append((ws["id"], task["id"]))
    assert task["status"] == "in_progress" and task["created_by"] == world.admin.id

    ids = lambda tasks: {t["id"] for t in tasks}  # noqa: E731
    assert task["id"] in ids(h.list_tasks(world.admin.access, ws["id"]))
    assert task["id"] in ids(h.list_tasks(world.admin.access, ws["id"], status="in_progress"))
    assert task["id"] not in ids(h.list_tasks(world.admin.access, ws["id"], status="done"))
