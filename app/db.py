"""Подключение к SQLite и управление сессиями SQLAlchemy."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session

from .config import URL


class Base(DeclarativeBase):
    pass


engine = create_engine(URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def enable_keys(connection, record):
    """Включить внешние ключи для каждого нового соединения SQLite."""
    connection.execute("PRAGMA foreign_keys=ON")


def database():
    """Открыть сессию на время одного запроса."""
    with Session(engine) as db:
        yield db
