import pytest
from conftest import signup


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
    ids = {
        kind: client.get("/api/" + kind).json()[0]["id"]
        for kind in ("projects", "clients", "tasks")
    }
    signup(client, "second")
    for kind, key in ids.items():
        url = f"/api/{kind}/{key}"
        assert client.get(url).status_code == 404
        assert client.patch(url, json={}).status_code == 404
        assert client.delete(url + "?confirm=true").status_code == 404
        assert client.get(f"/{kind}/{key}/edit").status_code == 404
    for kind, body in [
        ("projects", dict(name="Test", client_id=ids["clients"])),
        ("tasks", dict(title="Test", project_id=ids["projects"])),
    ]:
        root = "/api/" + kind
        assert client.post(root, json=body).status_code == 404
        assert (
            client.patch(
                root + "/" + str(client.get(root).json()[0]["id"]), json=body
            ).status_code
            == 404
        )


@pytest.mark.parametrize(
    "kind,field", [("tasks", "title"), ("clients", "name"), ("projects", "name")]
)
def test_forms(client, kind, field):
    token = client.headers["X-CSRF-Token"]
    root = "/" + kind
    assert client.get(root + "/form/new").status_code == 200
    data = {"csrf": token, field: "Test item"}
    assert client.post(root + "/save", data=data).status_code == 200
    key = client.get("/api" + root).json()[0]["id"]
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
    for url in ["/", "/analytics", "/projects/1", "/projects", "/tasks", "/clients"]:
        assert client.get(url).status_code == 200
    html = client.get(
        "/tasks?q=sketch&status=in_progress&priority=high&project_id=1"
    ).text
    assert "Sketch wordmark" in html and "Prepare brand guide" not in html
    assert "22%" in client.get("/analytics").text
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
