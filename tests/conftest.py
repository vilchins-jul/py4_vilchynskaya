import os
import secrets
import tempfile

import pytest
from fastapi.testclient import TestClient

folder = tempfile.TemporaryDirectory()
os.environ.update(
    SESSION_SECRET=secrets.token_urlsafe(),
    DATABASE_URL=f"sqlite:///{folder.name}/tests.db",
    COOKIE_SECURE="false",
)
from app.db import Base, engine
from app.main import app


@pytest.fixture
def guest():
    assert str(engine.url) == f"sqlite:///{folder.name}/tests.db"
    Base.metadata.drop_all(engine)
    with TestClient(app) as client:
        yield client


def signup(client, name="designer"):
    token = client.get("/register").context["csrf"]
    data = dict(username=name, password=secrets.token_urlsafe(), csrf=token)
    assert (
        client.post("/register", data=data, follow_redirects=False).status_code == 303
    )
    client.headers["X-CSRF-Token"] = client.get("/api/csrf").json()["token"]
    return data


@pytest.fixture
def client(guest):
    signup(guest)
    return guest
