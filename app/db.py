from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session

from .config import URL


class Base(DeclarativeBase):
    pass


engine = create_engine(URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def enable_keys(connection, record):
    connection.execute("PRAGMA foreign_keys=ON")


def database():
    with Session(engine) as db:
        yield db
