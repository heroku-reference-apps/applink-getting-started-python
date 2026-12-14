from unittest.mock import patch

from tests.conftest import make_client_context_header


def test_get_accounts(client, sf):
    """
    Test the /accounts endpoint.
    """
    sf.query_all.return_value = {
        "totalSize": 1,
        "done": True,
        "records": [{"attributes": {"type": "Account"}, "Id": "123", "Name": "Test Account"}],
    }

    response = client.get("/api/accounts/")

    assert response.status_code == 200
    assert response.json() == [{"id": "123", "name": "Test Account"}]
    sf.query_all.assert_called_once_with("SELECT Id, Name FROM Account")


def test_get_accounts_uses_invocation_context():
    """
    The Salesforce client is built from the org and credentials in the
    x-client-context header.
    """
    from fastapi.testclient import TestClient
    from app.main import app

    with patch("app.salesforce.Salesforce") as salesforce_cls:
        salesforce_cls.return_value.query_all.return_value = {"totalSize": 0, "records": []}
        with TestClient(app) as c:
            response = c.get(
                "/api/accounts/",
                headers={"x-client-context": make_client_context_header()},
            )

    assert response.status_code == 200
    salesforce_cls.assert_called_once_with(
        instance_url="https://example.my.salesforce.com",
        session_id="TOKEN_123",
        version="62.0",
    )


def test_get_accounts_without_client_context(client):
    """
    Requests without the x-client-context header are rejected.
    """
    response = client.get("/api/accounts/", headers={"x-client-context": ""})

    assert response.status_code == 400
    assert "x-client-context" in response.json()["detail"]


def test_get_accounts_without_access_token(client):
    """
    Invocations that carry no access token are rejected.
    """
    response = client.get(
        "/api/accounts/",
        headers={"x-client-context": make_client_context_header(access_token=None)},
    )

    assert response.status_code == 401
