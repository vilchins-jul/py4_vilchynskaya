"""Операции с записями для HTML-форм и JSON API."""

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Client, Project, Task
from .schemas import ClientInput, ProjectInput, TaskInput

RESOURCES = {
    "tasks": (Task, TaskInput),
    "projects": (Project, ProjectInput),
    "clients": (Client, ClientInput),
}


def records(db: Session, model, uid: int):
    """Вернуть записи владельца начиная с самых новых."""
    return db.scalars(
        select(model).filter_by(user_id=uid).order_by(model.id.desc())
    ).all()


def owned(db: Session, model, uid: int, key: int):
    """Найти запись по ключу и владельцу, не раскрывая существование чужих записей."""
    row = db.scalar(select(model).filter_by(user_id=uid, id=key))
    if row is None:
        raise HTTPException(404, "Record not found")
    return row


def save(db: Session, model, uid: int, data: dict, key: int | None = None):
    """Проверить владельцев связанных объектов и сохранить только валидированные поля."""
    if key is None:
        row = model(user_id=uid)
    else:
        row = owned(db, model, uid, key)

    for field, parent in (("project_id", Project), ("client_id", Client)):
        if data.get(field) is not None:
            owned(db, parent, uid, data[field])
    for name, value in data.items():
        setattr(row, name, value)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def remove(db: Session, model, uid: int, key: int, confirmed: bool):
    """Удалить запись после проверки прав и подтверждения каскадного удаления."""
    row = owned(db, model, uid, key)
    if model is Project and not confirmed:
        raise HTTPException(422, "Confirm deletion of the project and its tasks")
    db.delete(row)
    db.commit()
