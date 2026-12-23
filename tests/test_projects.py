def test_cascade(client):
    assert client.delete("/api/projects/1").status_code == 422
    assert client.delete("/api/projects/1?confirm=true").status_code == 204
    assert client.get("/api/tasks/1").status_code == 404
    assert len(client.get("/api/tasks").json()) == 6
