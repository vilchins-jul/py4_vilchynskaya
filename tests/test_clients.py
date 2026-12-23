from conftest import create

def test_detach(client):
    """Удаление клиента сохраняет его проект без привязки."""
    customer = create(client, "clients", name="Alex")
    project = create(client, "projects", name="Identity", client_id=customer)

    assert client.delete(f"/api/clients/{customer}").status_code == 204
    response = client.get(f"/api/projects/{project}")
    assert response.status_code == 200
    assert response.json()["client_id"] is None