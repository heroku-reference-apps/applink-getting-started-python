import base64
import json
import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from app.main import app, sf_app
from app.salesforce import get_salesforce


def make_client_context_header(access_token="TOKEN_123"):
    """
    Builds an x-client-context header like the one AppLink adds to invocations
    from Salesforce.
    """
    context = {
        "version": "1.0",
        "requestId": "00DJS0000000123ABC-request",
        "accessToken": access_token,
        "apiVersion": "62.0",
        "namespace": "",
        "orgId": "00DJS0000000123ABC",
        "orgDomainUrl": "https://example.my.salesforce.com",
        "userContext": {
            "userId": "005JS000000H123",
            "username": "user@example.com",
        },
    }
    if access_token is None:
        del context["accessToken"]
    return base64.b64encode(json.dumps(context).encode()).decode()


@pytest.fixture
def sf():
    """
    A mock simple-salesforce client, injected into every route that depends
    on `get_salesforce`.
    """
    mock_sf = MagicMock()
    mock_sf.sf_version = "62.0"
    mock_sf.headers = {"Authorization": "Bearer TOKEN_123"}
    sf_app.dependency_overrides[get_salesforce] = lambda: mock_sf
    yield mock_sf
    sf_app.dependency_overrides.clear()


@pytest.fixture
def client():
    """
    A test client for the app. Requests carry a valid x-client-context header
    by default.
    """
    with TestClient(app, headers={"x-client-context": make_client_context_header()}) as c:
        yield c
