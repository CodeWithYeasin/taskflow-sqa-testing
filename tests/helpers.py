"""Shared helpers for API, integration, UI and non-functional tests.

Everything here talks to the running Taskflow stack over HTTP. Nothing imports
the app, so these helpers work for any suite except tests/unit.
"""
from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from urllib.parse import urlparse

import requests

API_URL = os.getenv("TASKFLOW_API_URL", "http://localhost:8000").rstrip("/")
UI_URL = os.getenv("TASKFLOW_UI_URL", "http://localhost:5173").rstrip("/")
REDIS_URL = os.getenv("TASKFLOW_REDIS_URL", "redis://localhost:6379")
TIMEOUT = 10
DEFAULT_PASSWORD = "Sqa-Passw0rd-2026"


# --------------------------------------------------------------------------
# Rate limiter reset
# --------------------------------------------------------------------------
def reset_rate_limits() -> bool:
    """Flush the app's slowapi storage (Redis db 1).

    Why: register is limited to 10/hour and login to 5/minute per IP, so a
    normal test run would hit 429 on its own. The upstream test suite does the
    same flush (backend/tests/conftest.py). Returns False if Redis is
    unreachable so callers can warn instead of crashing.
    """
    try:
        from redis import Redis

        parsed = urlparse(REDIS_URL)
        Redis(host=parsed.hostname or "localhost", port=parsed.port or 6379, db=1).flushdb()
        return True
    except Exception:  # noqa: BLE001 - best effort, reported by the caller
        return False


# --------------------------------------------------------------------------
# HTTP wrapper
# --------------------------------------------------------------------------
def call(method: str, path: str, token: str | None = None, **kwargs) -> requests.Response:
    """Send one request to the API. `path` starts with / (e.g. /v1/auth/me)."""
    headers = dict(kwargs.pop("headers", {}) or {})
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return requests.request(method, f"{API_URL}{path}", headers=headers, timeout=TIMEOUT, **kwargs)


def error_code(resp: requests.Response) -> str | None:
    """Return the app's machine-readable code from {"detail": {"detail", "code"}}."""
    try:
        detail = resp.json().get("detail")
    except ValueError:
        return None
    return detail.get("code") if isinstance(detail, dict) else None


def unique_email(prefix: str = "sqa") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}@example.com"


# --------------------------------------------------------------------------
# Users and workspaces
# --------------------------------------------------------------------------
@dataclass
class User:
    email: str
    password: str
    id: str
    access: str = ""
    refresh: str = ""


def register(email: str | None = None, password: str = DEFAULT_PASSWORD) -> User:
    email = email or unique_email()
    r = call("POST", "/v1/auth/register", json={"email": email, "password": password})
    assert r.status_code == 201, f"register failed: {r.status_code} {r.text}"
    return User(email=email, password=password, id=r.json()["id"])


def login(user: User) -> User:
    r = call("POST", "/v1/auth/login", json={"email": user.email, "password": user.password})
    assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
    body = r.json()
    user.access, user.refresh = body["access_token"], body["refresh_token"]
    return user


def register_and_login(email: str | None = None, password: str = DEFAULT_PASSWORD) -> User:
    return login(register(email, password))


def create_workspace(token: str, name: str | None = None) -> dict:
    r = call("POST", "/v1/workspaces", token, json={"name": name or f"ws-{uuid.uuid4().hex[:8]}"})
    assert r.status_code == 201, f"create workspace failed: {r.status_code} {r.text}"
    return r.json()


def invite(admin_token: str, ws_id: str, email: str, role: str) -> dict:
    r = call("POST", f"/v1/workspaces/{ws_id}/members", admin_token, json={"email": email, "role": role})
    assert r.status_code == 201, f"invite failed: {r.status_code} {r.text}"
    return r.json()


def create_task(token: str, ws_id: str, title: str | None = None, **extra) -> dict:
    body = {"title": title or f"task-{uuid.uuid4().hex[:8]}", **extra}
    r = call("POST", f"/v1/workspaces/{ws_id}/tasks", token, json=body)
    assert r.status_code == 201, f"create task failed: {r.status_code} {r.text}"
    return r.json()


def list_tasks(token: str, ws_id: str, **params) -> list[dict]:
    """There is no GET /tasks/{id} endpoint (upstream issue #105), so the list is the read path."""
    r = call("GET", f"/v1/workspaces/{ws_id}/tasks", token, params=params or None)
    assert r.status_code == 200, f"list tasks failed: {r.status_code} {r.text}"
    return r.json()


def create_comment(token: str, ws_id: str, task_id: str, body: str) -> dict:
    r = call("POST", f"/v1/workspaces/{ws_id}/tasks/{task_id}/comments", token, json={"body": body})
    assert r.status_code == 201, f"create comment failed: {r.status_code} {r.text}"
    return r.json()
