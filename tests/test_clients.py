def test_detach(client):
    assert client.delete("/api/clients/1").status_code == 204
    assert client.get("/api/projects/1").json()["client_id"] is None
