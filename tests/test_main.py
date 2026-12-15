import pytest

def test_get_health(client):
    """
    Test the /health endpoint.
    """
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_get_healthcheck(client):
    """
    Test the /healthcheck alias probed by the AppLink service mesh.
    """
    response = client.get("/healthcheck")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
