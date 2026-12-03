"""UNIT-01 .. UNIT-12: service-layer unit tests against backend commit 62d13ef.

Repositories are replaced with AsyncMock objects, so these tests need no database.
Each test targets one business rule that the API docs or the service code states.
Run: pytest tests/unit --cov=app --cov-report=term-missing   (coverage measures only the
modules these tests import, so expect a low overall percentage; see docs/01_test_plan.md).
"""
import asyncio
import base64
import importlib
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from app.domain.task import TaskStatus
from app.domain.workspace import WorkspaceRole
from app.infra import refresh_store
from app.infra.security import hash_password
from app.services import comment_service, task_service, user_service, workspace_service

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)

pytestmark = pytest.mark.unit


def run(coro):
    return asyncio.run(coro)


def repo(*names):
    """A fake repository module whose listed functions are AsyncMocks."""
    return SimpleNamespace(**{n: AsyncMock() for n in names})


def session():
    s = MagicMock()
    s.commit = AsyncMock()
    s.rollback = AsyncMock()
    return s


def task_model(ws_id, created_by, **over):
    base = dict(
        id=uuid4(), workspace_id=ws_id, title="t", description=None, status="todo",
        assignee_id=None, deadline=None, created_by=created_by, created_at=NOW, updated_at=NOW,
    )
    base.update(over)
    return SimpleNamespace(**base)


# ---------------------------------------------------------------- task_service
def test_UNIT_01_member_cannot_update_another_users_task():
    ws, owner, caller = uuid4(), uuid4(), uuid4()
    m = task_model(ws, created_by=owner)
    tr = repo("find_by_id", "update")
    tr.find_by_id.return_value = m
    with patch.object(task_service, "task_repo", tr):
        with pytest.raises(task_service.TaskNotFound):
            run(task_service.update_task(
                session(), task_id=m.id, workspace_id=ws, caller_id=caller,
                caller_role=WorkspaceRole.MEMBER, fields={"title": "x"}))
    tr.update.assert_not_awaited()


def test_UNIT_02_admin_can_update_any_task_and_status_enum_is_stored_as_string():
    ws, owner, admin = uuid4(), uuid4(), uuid4()
    m = task_model(ws, created_by=owner)
    tr = repo("find_by_id", "update")
    tr.find_by_id.return_value = m
    tr.update.return_value = task_model(ws, owner, id=m.id, status="done")
    s = session()
    with patch.object(task_service, "task_repo", tr):
        out = run(task_service.update_task(
            s, task_id=m.id, workspace_id=ws, caller_id=admin,
            caller_role=WorkspaceRole.ADMIN, fields={"status": TaskStatus.DONE}))
    assert tr.update.await_args.kwargs["fields"]["status"] == "done"
    assert out.status is TaskStatus.DONE
    s.commit.assert_awaited_once()


def test_UNIT_03_update_task_from_another_workspace_is_not_found():
    own_ws, other_ws, user = uuid4(), uuid4(), uuid4()
    m = task_model(other_ws, created_by=user)
    tr = repo("find_by_id", "update")
    tr.find_by_id.return_value = m
    with patch.object(task_service, "task_repo", tr):
        with pytest.raises(task_service.TaskNotFound):
            run(task_service.update_task(
                session(), task_id=m.id, workspace_id=own_ws, caller_id=user,
                caller_role=WorkspaceRole.ADMIN, fields={"title": "x"}))
    tr.update.assert_not_awaited()


def test_UNIT_04_delete_task_soft_deletes_and_writes_audit_row():
    ws, actor = uuid4(), uuid4()
    m = task_model(ws, created_by=actor, title="to delete")
    tr, ar, s = repo("find_by_id", "soft_delete"), repo("record"), session()
    tr.find_by_id.return_value = m
    with patch.object(task_service, "task_repo", tr), patch.object(task_service, "audit_repo", ar):
        run(task_service.delete_task(s, task_id=m.id, workspace_id=ws, actor_user_id=actor))
    tr.soft_delete.assert_awaited_once()
    kw = ar.record.await_args.kwargs
    assert kw["action"] == "task.deleted"
    assert kw["target_id"] == m.id
    assert kw["payload"] == {"title": "to delete"}
    s.commit.assert_awaited_once()


# ------------------------------------------------------------- comment_service
def _comment(author_id, task_id):
    return SimpleNamespace(id=uuid4(), task_id=task_id, author_id=author_id)


def _comment_repos(task_ws, comment):
    tr = repo("find_by_id")
    tr.find_by_id.return_value = SimpleNamespace(workspace_id=task_ws)
    cr = repo("find_by_id", "update_body", "soft_delete")
    cr.find_by_id.return_value = comment
    return tr, cr, repo("record")


def test_UNIT_05_only_the_author_may_edit_a_comment():
    ws, task_id, author, other = uuid4(), uuid4(), uuid4(), uuid4()
    c = _comment(author, task_id)
    tr, cr, _ = _comment_repos(ws, c)
    with patch.object(comment_service, "task_repo", tr), patch.object(comment_service, "comment_repo", cr):
        with pytest.raises(comment_service.NotCommentAuthor):
            run(comment_service.edit_comment(
                session(), workspace_id=ws, task_id=task_id, comment_id=c.id, caller_id=other, body="x"))
    cr.update_body.assert_not_awaited()


def test_UNIT_06_workspace_admin_may_delete_someone_elses_comment_and_audit_records_it():
    ws, task_id, author, admin = uuid4(), uuid4(), uuid4(), uuid4()
    c = _comment(author, task_id)
    tr, cr, ar = _comment_repos(ws, c)
    with patch.object(comment_service, "task_repo", tr), patch.object(comment_service, "comment_repo", cr), \
            patch.object(comment_service, "audit_repo", ar):
        run(comment_service.delete_comment(
            session(), workspace_id=ws, task_id=task_id, comment_id=c.id, caller_id=admin, caller_role="admin"))
    cr.soft_delete.assert_awaited_once()
    assert ar.record.await_args.kwargs["payload"]["was_author"] is False


@pytest.mark.parametrize("role", ["member", "viewer"])
def test_UNIT_07_non_author_non_admin_cannot_delete_a_comment(role):
    ws, task_id, author, other = uuid4(), uuid4(), uuid4(), uuid4()
    c = _comment(author, task_id)
    tr, cr, ar = _comment_repos(ws, c)
    with patch.object(comment_service, "task_repo", tr), patch.object(comment_service, "comment_repo", cr), \
            patch.object(comment_service, "audit_repo", ar):
        with pytest.raises(comment_service.NotCommentAuthor):
            run(comment_service.delete_comment(
                session(), workspace_id=ws, task_id=task_id, comment_id=c.id, caller_id=other, caller_role=role))
    cr.soft_delete.assert_not_awaited()
    ar.record.assert_not_awaited()


# ----------------------------------------------------------- workspace_service
def test_UNIT_08_workspace_owner_cannot_be_removed():
    owner, ws = uuid4(), uuid4()
    wr, mr, ar = repo("find_by_id"), repo("delete"), repo("record")
    wr.find_by_id.return_value = SimpleNamespace(owner_id=owner)
    with patch.object(workspace_service, "workspace_repo", wr), patch.object(workspace_service, "membership_repo", mr), \
            patch.object(workspace_service, "audit_repo", ar):
        with pytest.raises(workspace_service.CannotRemoveOwner):
            run(workspace_service.remove_member(session(), target_user_id=owner, workspace_id=ws, actor_user_id=uuid4()))
    mr.delete.assert_not_awaited()
    ar.record.assert_not_awaited()


def test_UNIT_09_inviting_an_existing_member_raises_already_member_and_adds_nothing():
    ws, invitee = uuid4(), SimpleNamespace(id=uuid4())
    ur, mr, ar = repo("find_by_email"), repo("find", "create"), repo("record")
    ur.find_by_email.return_value = invitee
    mr.find.return_value = SimpleNamespace(user_id=invitee.id)  # membership already exists
    with patch.object(workspace_service, "user_repo", ur), patch.object(workspace_service, "membership_repo", mr), \
            patch.object(workspace_service, "audit_repo", ar):
        with pytest.raises(workspace_service.AlreadyMember):
            run(workspace_service.invite_member(
                session(), workspace_id=ws, invitee_email="a@example.com",
                role=WorkspaceRole.MEMBER, actor_user_id=uuid4()))
    mr.create.assert_not_awaited()
    ar.record.assert_not_awaited()


# ---------------------------------------------------------------- user_service
def test_UNIT_10_unknown_user_and_wrong_password_fail_identically_and_both_run_a_hash_check():
    real_hash = hash_password("the-right-password")
    ur, ar = repo("find_by_email"), repo("record")
    with patch.object(user_service, "user_repo", ur), patch.object(user_service, "audit_repo", ar), \
            patch.object(user_service, "verify_password", wraps=user_service.verify_password) as vp:
        ur.find_by_email.return_value = None  # unknown account
        with pytest.raises(user_service.InvalidCredentials) as unknown:
            run(user_service.authenticate(session(), email="ghost@example.com", password="whatever-1"))
        ur.find_by_email.return_value = SimpleNamespace(id=uuid4(), hashed_password=real_hash)  # wrong password
        with pytest.raises(user_service.InvalidCredentials) as wrong:
            run(user_service.authenticate(session(), email="real@example.com", password="not-the-password"))
    assert type(unknown.value) is type(wrong.value)
    assert vp.call_count == 2, "verify_password must run for the unknown user too (constant-time design)"
    ar.record.assert_not_awaited()


# --------------------------------------------------------------- refresh_store
class FakeRedis:
    """Just enough of redis.Redis for refresh_store: get/set/sadd/expire/smembers/delete/pipeline."""

    def __init__(self):
        self.kv, self.sets = {}, {}

    def get(self, k):
        return self.kv.get(k)

    def set(self, k, v, **_kw):
        self.kv[k] = v

    def sadd(self, k, *vals):
        self.sets.setdefault(k, set()).update(vals)

    def expire(self, *_a, **_kw):
        pass

    def smembers(self, k):
        return set(self.sets.get(k, set()))

    def delete(self, *keys):
        for k in keys:
            self.kv.pop(k, None)
            self.sets.pop(k, None)

    def pipeline(self):
        return _Pipe(self)


class _Pipe:
    def __init__(self, r):
        self._r, self._ops = r, []

    def __getattr__(self, name):
        fn = getattr(self._r, name)
        return lambda *a, **k: (self._ops.append((fn, a, k)), self)[1]

    def execute(self):
        for fn, a, k in self._ops:
            fn(*a, **k)
        self._ops = []


def test_UNIT_11_reusing_a_rotated_refresh_token_is_detected_and_kills_the_whole_family():
    fake, user_id = FakeRedis(), uuid4()
    with patch.object(refresh_store, "_client", lambda: fake):
        first, family = refresh_store.create(user_id)
        rotated = refresh_store.rotate(first)
        assert isinstance(rotated, refresh_store.Rotated) and rotated.new_token != first

        replay = refresh_store.rotate(first)  # attacker replays the old token
        assert isinstance(replay, refresh_store.ReuseDetected)
        assert str(replay.family_id) == family and replay.user_id == user_id

        # the legitimate descendant token is dead too
        assert isinstance(refresh_store.rotate(rotated.new_token), refresh_store.NotFound)


# -------------------------------------------------------------- cursor parsing
def _b64(s: str) -> str:
    return base64.urlsafe_b64encode(s.encode()).decode()


BAD_CURSORS = [
    "not-base64!!",                                   # not base64
    _b64("no-separator-here"),                        # base64 ok, missing "|"
    _b64("not-a-date|" + str(uuid4())),               # bad timestamp
    _b64(NOW.isoformat() + "|not-a-uuid"),            # bad uuid
    "",                                               # empty
]


@pytest.mark.parametrize("module_path", ["app.api.v1.workspaces", "app.api.v1.comments"])
def test_UNIT_12_malformed_cursors_raise_valueerror_and_valid_cursor_round_trips(module_path):
    mod = importlib.import_module(module_path)
    for bad in BAD_CURSORS:
        with pytest.raises(ValueError):  # routes translate ValueError/TypeError into 400 invalid_cursor
            mod._decode_cursor(bad)
    row_id = uuid4()
    ts, rid = mod._decode_cursor(_b64(f"{NOW.isoformat()}|{row_id}"))
    assert ts == NOW and rid == row_id
