from conftest import signup
from sqlalchemy import text

from app.db import engine


def test_guest(guest):
    assert guest.get("/tasks").url.path == "/login"
    assert guest.get("/api/tasks").status_code == 401
    assert guest.post("/api/tasks", json={}).status_code == 401
    for url in [
        "/docs",
        "/openapi.json",
        "/swagger/swagger-ui-bundle.js",
        "/swagger/swagger-ui.css",
    ]:
        assert guest.get(url).status_code == 200


def test_account(guest):
    data = signup(guest)
    with engine.connect() as conn:
        password_hash = conn.scalar(
            text("SELECT password_hash FROM users WHERE username = :name"),
            {"name": data["username"]},
        )
        assert password_hash.startswith("$argon2")
    token = guest.headers["X-CSRF-Token"]
    assert guest.post("/logout").status_code == 403
    assert guest.post("/logout", data={"csrf": token}).url.path == "/login"
    assert guest.get("/api/tasks").status_code == 401
    data["csrf"] = guest.get("/login").context["csrf"]
    assert "taken" in guest.post("/register", data=data).text
    assert "Wrong" in guest.post("/login", data=dict(data, password="incorrect")).text
    assert guest.post("/login", data=data).url.path == "/"


def test_csrf(client):
    client.headers.clear()
    assert client.post("/api/tasks", json={"title": "Test"}).status_code == 403
    assert client.post("/tasks/save", data={"title": "Test"}).status_code == 403
    assert client.post("/register").status_code == 403
