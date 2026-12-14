from unittest.mock import MagicMock, patch

# This is a complete, valid payload that matches the Pydantic model
VALID_REQUEST_DATA = {
    "events": [
        {
            "ActionDeveloperName": "test",
            "EventType": "test",
            "EventPrompt": "test",
            "SourceObjectDeveloperName": "test",
            "EventPublishDateTime": "2024-01-01T12:00:00Z",
            "PayloadCurrentValue": {"key": "value"},
        }
    ],
    "schemas": [{"schemaId": "test_schema"}],
}


def test_handle_data_cloud_change_event(client, monkeypatch):
    """
    Test the /handleDataCloudDataChangeEvent endpoint.
    """
    monkeypatch.delenv("DATA_CLOUD_ORG", raising=False)
    monkeypatch.delenv("DATA_CLOUD_QUERY", raising=False)

    with patch("app.routers.datacloud.get_authorization") as get_authorization:
        response = client.post("/handleDataCloudDataChangeEvent/", json=VALID_REQUEST_DATA)

    assert response.status_code == 204
    get_authorization.assert_not_called()


def test_handle_data_cloud_change_event_invalid_payload(client):
    """
    Test the /handleDataCloudDataChangeEvent endpoint with a malformed payload.
    """
    response = client.post("/handleDataCloudDataChangeEvent/", json={"events": []})

    assert response.status_code == 422


def test_handle_data_cloud_change_event_with_query(client, monkeypatch):
    """
    Test the /handleDataCloudDataChangeEvent endpoint when env vars are set.
    """
    monkeypatch.setenv("DATA_CLOUD_ORG", "my-dc-org")
    monkeypatch.setenv("DATA_CLOUD_QUERY", "SELECT Id FROM SomeObject")

    authorization = MagicMock()
    mock_sf = MagicMock()

    with patch("app.routers.datacloud.get_authorization", return_value=authorization) as get_authorization, \
         patch("app.routers.datacloud.salesforce_client", return_value=mock_sf) as salesforce_client:
        response = client.post("/handleDataCloudDataChangeEvent/", json=VALID_REQUEST_DATA)

    assert response.status_code == 204
    get_authorization.assert_called_once_with("my-dc-org")
    salesforce_client.assert_called_once_with(authorization)
    mock_sf.restful.assert_called_once_with(
        "ssot/query-sql", method="POST", json={"sql": "SELECT Id FROM SomeObject"}
    )
