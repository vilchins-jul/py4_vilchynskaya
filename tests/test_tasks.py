from datetime import date, timedelta

import pytest
from conftest import create, empty_account


@pytest.mark.parametrize(
    "kind,field", [("tasks", "title"), ("projects", "name"), ("clients", "name")]
)
def test_crud(client, kind, field):
    root = "/api/" + kind
    res = client.post(root, json={field: "Alpha"})
    assert res.status_code == 201
    url = root + "/" + str(res.json()["id"])
    assert client.get(url).json()[field] == "Alpha"
    assert client.patch(url, json={field: "Beta"}).json()[field] == "Beta"
    assert client.patch(url, json={field: " "}).status_code == 422
    assert client.delete(url + "?confirm=true").status_code == 204
    assert client.get(url).status_code == 404


def test_validation(client):
    for body in [
        {"title": " "},
        {"title": "x", "priority": "urgent"},
        {"title": "x", "user_id": 99},
    ]:
        assert client.post("/api/tasks", json=body).status_code == 422


def test_isolation(client):
    customer = create(client, "clients", name="First client")
    project = create(client, "projects", name="Brand", client_id=customer)
    task = create(client, "tasks", title="Sketch", project_id=project)

    empty_account(client, "second")
    for kind, key in [("clients", customer), ("projects", project), ("tasks", task)]:
        url = f"/api/{kind}/{key}"
        assert client.get(url).status_code == 404
        assert client.patch(url, json={}).status_code == 404
        assert client.delete(url + "?confirm=true").status_code == 404
        assert client.get(f"/{kind}/{key}/edit").status_code == 404
    for kind, fields, foreign_link in [
        ("projects", {"name": "Own project"}, {"client_id": customer}),
        ("tasks", {"title": "Own task"}, {"project_id": project}),
    ]:
        root = f"/api/{kind}"
        own_id = create(client, kind, **fields)
        assert client.post(root, json=fields | foreign_link).status_code == 404
        assert client.patch(f"{root}/{own_id}", json=foreign_link).status_code == 404


@pytest.mark.parametrize(
    "kind,field", [("tasks", "title"), ("clients", "name"), ("projects", "name")]
)
def test_forms(client, kind, field):
    token = client.headers["X-CSRF-Token"]
    root = "/" + kind
    assert client.get(root + "/form/new").status_code == 200
    data = {"csrf": token, field: "Test item"}
    assert client.post(root + "/save", data=data).status_code == 200
    rows = client.get("/api" + root).json()
    key = next(row["id"] for row in rows if row[field] == data[field])
    assert "Test item" in client.get(f"{root}/{key}/edit").text
    data[field] = "Updated"
    assert "Updated" in client.post(f"{root}/save?id={key}", data=data).text
    assert (
        client.post(
            f"{root}/{key}/delete",
            data={"csrf": token, "confirm": "yes"},
            follow_redirects=False,
        ).status_code
        == 303
    )


def test_pages(client):
    project = create(client, "projects", name="Poster")
    for url in [
        "/",
        "/analytics",
        f"/projects/{project}",
        "/projects",
        "/tasks",
        "/clients",
    ]:
        assert client.get(url).status_code == 200
def test_task_filters(client):
    project = create(client, "projects", name="Website")
    filters = {"project_id": project, "status": "in_progress", "priority": "high"}
    create(client, "tasks", title="Sketch layout", **filters)
    for title, changes in [
        ("Sketch cover", {"project_id": None}),
        ("Sketch logo", {"status": "done"}),
        ("Sketch menu", {"priority": "low"}),
        ("Print layout", {}),
    ]:
        create(client, "tasks", title=title, **(filters | changes))

    html = client.get("/tasks", params={"q": "sketch", **filters}).text
    assert "Sketch layout" in html
    for excluded in ("Sketch cover", "Sketch logo", "Sketch menu", "Print layout"):
        assert excluded not in html


def test_progress_and_deadlines(client):
    today = date.today()
    yesterday = (today - timedelta(days=1)).isoformat()
    create(client, "tasks", title="Late", deadline=yesterday)
    create(client, "tasks", title="Finished", deadline=yesterday, status="done")
    create(client, "tasks", title="Today", deadline=today.isoformat())
    assert "33%" in client.get("/analytics").text
    assert "Overdue · 1" in client.get("/").text


def test_form_error_and_escape(client):
    data = {
        "csrf": client.headers["X-CSRF-Token"],
        "title": "<b>Sketch</b>",
        "priority": "unknown",
    }
    page = client.post("/tasks/save", data=data)
    assert page.status_code == 422
    assert "&lt;b&gt;Sketch&lt;/b&gt;" in page.text
    data["priority"] = "low"
    assert "&lt;b&gt;Sketch&lt;/b&gt;" in client.post("/tasks/save", data=data).text


def test_empty_project(client):
    project = client.post("/api/projects", json={"name": "New"}).json()
    assert 'value="0"' in client.get(f"/projects/{project['id']}").text
    task = client.post(
        "/api/tasks",
        json={"title": "First", "project_id": project["id"], "status": "done"},
    ).json()
    assert "100%" in client.get(f"/projects/{project['id']}").text
    assert (
        client.patch(f"/api/tasks/{task['id']}", json={"project_id": None}).json()[
            "project_id"
        ]
        is None
    )
