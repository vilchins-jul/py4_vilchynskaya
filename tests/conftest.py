"""Изолированное окружение и вспомогательные функции для тестов."""

import os
import secrets
import tempfile

import pytest
from fastapi.testclient import TestClient

from sqlalchemy.orm import Session

# Настройки должны быть заданы до импорта app.config.

folder = tempfile.TemporaryDirectory()

test_url = f"sqlite:///{folder.name}/tests.db"

os.environ.update(
    SESSION_SECRET=secrets.token_urlsafe(),
    DATABASE_URL=test_url,
    DEMO_PASSWORD=secrets.token_urlsafe(),
    COOKIE_SECURE="false",
)
from app.auth import passwords
from app.db import Base, engine
from app.main import app
from app.models import User


@pytest.fixture
def guest():
    """Запускать приложение с пустыми таблицами во временном файле."""
    if str(engine.url) != test_url:
        raise RuntimeError("Unexpected database for tests")
    assert str(engine.url) == f"sqlite:///{folder.name}/tests.db"
    Base.metadata.drop_all(engine)
    with TestClient(app) as browser:
        yield browser


def signup(browser, name="designer"):
    """Пройти настоящую регистрацию, включая выдачу примеров."""
    token = browser.get("/register").context["csrf"]
    data = {"username": name, "password": secrets.token_urlsafe(), "csrf": token}
    response = browser.post("/register", data=data, follow_redirects=False)
    assert response.status_code == 303
    browser.headers["X-CSRF-Token"] = browser.get("/api/csrf").json()["token"]
    return data

def login(browser, username, password):
    """Войти через HTML-форму и сохранить новый токен для API."""
    token = browser.get("/login").context["csrf"]
    data = {"username": username, "password": password, "csrf": token}
    response = browser.post("/login", data=data, follow_redirects=False)
    assert response.status_code == 303
    browser.headers["X-CSRF-Token"] = browser.get("/api/csrf").json()["token"]


def empty_account(browser, name):
    """Подготовить пользователя без примеров и войти от его имени."""
    password = secrets.token_urlsafe()
    with Session(engine) as db, db.begin():
        db.add(User(username=name, password_hash=passwords.hash(password)))
    login(browser, name, password)

@pytest.fixture
def client(guest):
    """Предоставить пустой личный кабинет."""
    empty_account(guest, "designer")
    return guest

def create(browser, resource, **fields):
    """Создать объект через API и вернуть выданный базой идентификатор."""
    response = browser.post(f"/api/{resource}", json=fields)
    assert response.status_code == 201, response.text
    return response.json()["id"]