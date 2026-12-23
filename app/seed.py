"""Демонстрационные записи для новой базы и личных кабинетов."""

import os
import secrets
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import passwords
from .models import Client, Project, Task, User


def initialize_demo(db: Session) -> None:
    """Создать демо-аккаунт до первого запроса, только если пользователей ещё нет."""
    if db.scalar(select(User.id).limit(1)) is not None:
        return

    password = os.getenv("DEMO_PASSWORD") or secrets.token_urlsafe(32)
    if not 8 <= len(password) <= 128:
        raise RuntimeError("DEMO_PASSWORD must contain 8 to 128 characters")

    owner = User(username="demo", password_hash=passwords.hash(password))
    db.add(owner)
    db.flush()
    seed(db, owner.id)


def seed(db: Session, uid: int) -> None:
    """Добавить примеры в текущую транзакцию регистрации пользователя."""
    today = date.today()

    def add_project(person, studio, name, brief, status, days):
        """Создать клиента и вернуть идентификатор связанного проекта."""
        client = Client(user_id=uid, name=person, company=studio)
        db.add(client)
        db.flush()
        project = Project(
            user_id=uid,
            name=name,
            client_id=client.id,
            description=brief,
            status=status,
            deadline=today + timedelta(days=days),
        )
        db.add(project)
        db.flush()
        return project.id

    def add_task(project_id, title, status, priority, days):
        """Задать срок относительно даты создания примеров."""
        deadline = today + timedelta(days=days) if days is not None else None
        db.add(
            Task(
                user_id=uid,
                title=title,
                description="",
                project_id=project_id,
                status=status,
                priority=priority,
                deadline=deadline,
            )
        )

    forma = add_project(
        "Alex Reed",
        "Forma",
        "Forma identity",
        "Brand system for a furniture studio.",
        "active",
        7,
    )
    add_task(forma, "Research materials", "done", "low", -2)
    add_task(forma, "Sketch wordmark", "in_progress", "high", -1)
    add_task(forma, "Prepare brand guide", "todo", "medium", 0)

    lumen = add_project(
        "Sam Bell",
        "Lumen",
        "Lumen website",
        "Portfolio for a lighting practice.",
        "active",
        12,
    )
    add_task(lumen, "Map user journeys", "done", "low", 2)
    add_task(lumen, "Design home page", "in_progress", "high", 3)
    add_task(lumen, "Review mobile layouts", "todo", "medium", 4)

    field = add_project(
        "Jo Park",
        "Field",
        "Field journal",
        "Editorial design for a summer issue.",
        "planned",
        17,
    )
    add_task(field, "Select cover photo", "todo", "low", 6)
    add_task(field, "Plan page grid", "todo", "high", 7)
    add_task(None, "Update portfolio", "todo", "low", None)