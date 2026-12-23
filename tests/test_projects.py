from conftest import create

def test_cascade(client):
    """При подтверждении удаляются только задачи выбранного проекта."""
    project = create(client, "projects", name="Identity")
    linked = create(client, "tasks", title="Logo", project_id=project)
    standalone = create(client, "tasks", title="Portfolio")
    url = f"/api/projects/{project}"

    assert client.delete(url).status_code == 422
    assert client.get(f"/api/tasks/{linked}").status_code == 200
    assert client.delete(url, params={"confirm": True}).status_code == 204
    assert client.get(f"/api/tasks/{linked}").status_code == 404
    assert client.get(f"/api/tasks/{standalone}").status_code == 200