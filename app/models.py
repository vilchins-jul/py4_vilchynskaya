"""Таблицы SQLite и правила удаления связанных записей."""

from datetime import date, datetime

from sqlalchemy import ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Record:
    id: Mapped[int] = mapped_column(primary_key=True)


class Timestamp:
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.current_timestamp()
    )


class User(Record, Timestamp, Base):
    __tablename__ = "users"
    username: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]


class Owned(Record):
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )


class Client(Owned, Base):
    __tablename__ = "clients"
    name: Mapped[str]
    email: Mapped[str | None]
    company: Mapped[str | None]


class Work(Owned, Timestamp):
    description: Mapped[str]
    status: Mapped[str]
    deadline: Mapped[date | None]


class Project(Work, Base):
    __tablename__ = "projects"
    client_id: Mapped[int | None] = mapped_column(
        ForeignKey("clients.id", ondelete="SET NULL")
    )
    name: Mapped[str]


class Task(Work, Base):
    __tablename__ = "tasks"
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    title: Mapped[str]
    priority: Mapped[str]