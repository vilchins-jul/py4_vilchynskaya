from datetime import date, timedelta

from sqlalchemy.orm import Session

from .models import Client, Project, Task


def seed(db: Session, uid: int):
    today = date.today()
    for i, (studio, name, person, brief, titles) in enumerate(
        [
            (
                "Forma",
                "Forma identity",
                "Alex Reed",
                "Brand system for a furniture studio.",
                ["Research materials", "Sketch wordmark", "Prepare brand guide"],
            ),
            (
                "Lumen",
                "Lumen website",
                "Sam Bell",
                "Portfolio for a lighting practice.",
                ["Map user journeys", "Design home page", "Review mobile layouts"],
            ),
            (
                "Field",
                "Field journal",
                "Jo Park",
                "Editorial design for a summer issue.",
                ["Select cover photo", "Plan page grid"],
            ),
        ]
    ):
        client = Client(user_id=uid, name=person, company=studio)
        db.add(client)
        db.flush()
        project = Project(
            user_id=uid,
            name=name,
            client_id=client.id,
            description=brief,
            status="active" if i < 2 else "planned",
            deadline=today + timedelta(days=7 + i * 5),
        )
        db.add(project)
        db.flush()
        for j, title in enumerate(titles):
            db.add(
                Task(
                    user_id=uid,
                    title=title,
                    description="",
                    project_id=project.id,
                    status=["done", "in_progress", "todo"][j] if i < 2 else "todo",
                    priority=["low", "high", "medium"][j],
                    deadline=today + timedelta(days=i * 4 + j - 2),
                )
            )
    db.add(
        Task(
            user_id=uid,
            title="Update portfolio",
            status="todo",
            priority="low",
            description="",
        )
    )
