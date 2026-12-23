"""Проверки, для которых примеры сами являются предметом тестирования."""

import os

from conftest import login, signup
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import engine
from app.main import app
from app.models import Client, Project, Task, User


def test_seed_before_registration(guest):
    """Данные существуют сразу после запуска, ещё до первого HTTP-запроса."""
    with Session(engine) as db:
        owner = db.scalar(select(User).filter_by(username="demo"))
        assert owner is not None
        for model in (Client, Project, Task):
            assert db.scalar(select(model).filter_by(user_id=owner.id)) is not None


def test_restart_preserves_deletions(guest):
    """Перезапуск не создаёт дубликаты и не восстанавливает удалённую задачу."""
    password = os.environ["DEMO_PASSWORD"]
    login(guest, "demo", password)
    before = guest.get("/api/tasks").json()
    ids = {task["id"] for task in before}
    removed = ids.pop()
    assert guest.delete(f"/api/tasks/{removed}").status_code == 204

    with TestClient(app) as restarted:
        login(restarted, "demo", password)
        after = restarted.get("/api/tasks").json()
        assert {task["id"] for task in after} == ids


def test_registration_has_private_examples(guest):
    login(guest, "demo", os.environ["DEMO_PASSWORD"])
    demo_tasks = guest.get("/api/tasks").json()
    signup(guest)
    own_tasks = guest.get("/api/tasks").json()
    assert own_tasks
    demo_ids = {task["id"] for task in demo_tasks}
    assert demo_ids.isdisjoint(task["id"] for task in own_tasks)