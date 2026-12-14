def _composite_success():
    return {
        "compositeResponse": [
            {"referenceId": "account", "httpStatusCode": 201, "body": {"id": "acc1", "success": True}},
            {"referenceId": "contact", "httpStatusCode": 201, "body": {"id": "con1", "success": True}},
            {"referenceId": "serviceCase", "httpStatusCode": 201, "body": {"id": "case1", "success": True}},
            {"referenceId": "followupCase", "httpStatusCode": 201, "body": {"id": "case2", "success": True}},
        ]
    }


def test_create_unit_of_work(client, sf):
    """
    Test the /unitofwork endpoint.
    """
    sf.restful.return_value = _composite_success()

    request_data = {
        "data": {
            "accountName": "Test Account", "lastName": "Test",
            "subject": "Test Case", "callbackUrl": "http://localhost/callback"
        }
    }

    response = client.post("/api/unitofwork/", json=request_data)

    assert response.status_code == 201
    assert response.json() == {"success": True}

    sf.restful.assert_called_once()
    args, kwargs = sf.restful.call_args
    assert args == ("composite",)
    assert kwargs["method"] == "POST"
    body = kwargs["json"]
    assert body["allOrNone"] is True
    subrequests = body["compositeRequest"]
    assert [r["referenceId"] for r in subrequests] == ["account", "contact", "serviceCase", "followupCase"]
    assert subrequests[0]["url"] == "/services/data/v62.0/sobjects/Account"
    assert subrequests[0]["body"] == {"Name": "Test Account"}
    assert subrequests[1]["body"]["AccountId"] == "@{account.id}"
    assert subrequests[3]["body"]["ParentId"] == "@{serviceCase.id}"

    sf.session.post.assert_called_once_with(
        "http://localhost/callback",
        json={
            "accountId": "acc1",
            "contactId": "con1",
            "cases": {"serviceCaseId": "case1", "followupCaseId": "case2"},
        },
        headers=sf.headers,
    )


def test_create_unit_of_work_no_callback(client, sf):
    """
    Test the /unitofwork endpoint when no callbackUrl is provided.
    """
    sf.restful.return_value = _composite_success()

    request_data = {
        "data": {
            "accountName": "Test Account", "lastName": "Test",
            "subject": "Test Case"
        }
    }

    response = client.post("/api/unitofwork/", json=request_data)

    assert response.status_code == 201
    assert response.json() == {"success": True}
    sf.session.post.assert_not_called()


def test_create_unit_of_work_commit_fails(client, sf):
    """
    Test the /unitofwork endpoint when the request to Salesforce fails.
    """
    sf.restful.side_effect = Exception("Commit failed!")

    request_data = {
        "data": {
            "accountName": "Test Account", "lastName": "Test",
            "subject": "Test Case"
        }
    }

    response = client.post("/api/unitofwork/", json=request_data)

    assert response.status_code == 500
    assert "Commit failed!" in response.json()["detail"]


def test_create_unit_of_work_subrequest_fails(client, sf):
    """
    Test the /unitofwork endpoint when a subrequest fails and the transaction
    is rolled back.
    """
    sf.restful.return_value = {
        "compositeResponse": [
            {
                "referenceId": "account",
                "httpStatusCode": 400,
                "body": [{"errorCode": "PROCESSING_HALTED", "message": "Rolled back"}],
            },
            {
                "referenceId": "contact",
                "httpStatusCode": 400,
                "body": [{"errorCode": "REQUIRED_FIELD_MISSING", "message": "Required fields are missing: [LastName]"}],
            },
        ]
    }

    request_data = {
        "data": {
            "accountName": "Test Account", "lastName": "Test",
            "subject": "Test Case", "callbackUrl": "http://localhost/callback"
        }
    }

    response = client.post("/api/unitofwork/", json=request_data)

    assert response.status_code == 500
    assert "REQUIRED_FIELD_MISSING" in response.json()["detail"]
    sf.session.post.assert_not_called()
