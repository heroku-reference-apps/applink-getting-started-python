"""
This router handles the /unitofwork endpoint, demonstrating how to create
multiple related records in Salesforce in a single transaction.
"""
import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from simple_salesforce import Salesforce
from typing import Any, Dict, List, Optional

from ..salesforce import get_salesforce

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["unitofwork"],
)

class UnitOfWorkData(BaseModel):
    accountName: str = Field(json_schema_extra={"example": "Test Account"})
    lastName: str = Field(json_schema_extra={"example": "Test"})
    subject: str = Field(json_schema_extra={"example": "Test Case"})
    firstName: Optional[str] = Field(None, json_schema_extra={"example": "First"})
    description: Optional[str] = Field(None, json_schema_extra={"example": "This is a test case."})
    callbackUrl: Optional[str] = Field(None, json_schema_extra={"example": "http://localhost/callback"})

class UnitOfWorkRequest(BaseModel):
    data: UnitOfWorkData

class UnitOfWorkResponse(BaseModel):
    success: bool


def _create(sf: Salesforce, reference_id: str, sobject: str, fields: Dict[str, Any]) -> Dict[str, Any]:
    """Builds a Composite API subrequest that creates a record."""
    return {
        "method": "POST",
        "url": f"/services/data/v{sf.sf_version}/sobjects/{sobject}",
        "referenceId": reference_id,
        "body": fields,
    }


def _build_composite_request(sf: Salesforce, data: UnitOfWorkData) -> Dict[str, Any]:
    """
    Builds a Composite API request that creates an Account, a Contact, and two
    related Cases. Later subrequests reference the IDs of earlier ones with
    ``@{referenceId.id}``, and ``allOrNone`` rolls back every record if any
    subrequest fails.
    """
    return {
        "allOrNone": True,
        "compositeRequest": [
            _create(sf, "account", "Account", {"Name": data.accountName}),
            _create(sf, "contact", "Contact", {
                "FirstName": data.firstName,
                "LastName": data.lastName,
                "AccountId": "@{account.id}",
            }),
            _create(sf, "serviceCase", "Case", {
                "Subject": data.subject,
                "Description": data.description,
                "Origin": "Web", "Status": "New",
                "AccountId": "@{account.id}", "ContactId": "@{contact.id}",
            }),
            _create(sf, "followupCase", "Case", {
                "ParentId": "@{serviceCase.id}",
                "Subject": "Follow Up", "Description": "Follow up with Customer",
                "Origin": "Web", "Status": "New",
                "AccountId": "@{account.id}", "ContactId": "@{contact.id}",
            }),
        ],
    }


def _created_ids(composite_response: List[Dict[str, Any]]) -> Dict[str, str]:
    """
    Maps each subrequest's reference ID to the ID of the record it created.

    :raises RuntimeError: If any subrequest failed.
    """
    errors = [r["body"] for r in composite_response if not 200 <= r["httpStatusCode"] <= 299]
    if errors:
        raise RuntimeError(errors)
    return {r["referenceId"]: r["body"]["id"] for r in composite_response}


@router.post("/", response_model=UnitOfWorkResponse, status_code=201)
def create_unit_of_work(
    request: UnitOfWorkRequest, sf: Salesforce = Depends(get_salesforce)
) -> UnitOfWorkResponse:
    """
    API that creates a new Account, Contact, and two related Cases in the
    invoking Salesforce org in a single transaction.

    This demonstrates using the Salesforce Composite API through
    simple-salesforce for complex, multi-object transactions that either
    succeed or fail as a single unit.

    :param request: The request body containing the data for the new records.
    :type request: UnitOfWorkRequest
    :raises HTTPException: If the commit to Salesforce fails.
    :return: A confirmation of success.
    :rtype: UnitOfWorkResponse
    """
    logger.info(f"POST /unitofwork {request.data}")

    try:
        result = sf.restful(
            "composite", method="POST", json=_build_composite_request(sf, request.data)
        )
        ids = _created_ids(result["compositeResponse"])

        callback_response_body = {
            "accountId": ids["account"],
            "contactId": ids["contact"],
            "cases": {
                "serviceCaseId": ids["serviceCase"],
                "followupCaseId": ids["followupCase"],
            },
        }

        if request.data.callbackUrl:
            # The callback is made with the invoking user's credentials.
            callback_response = sf.session.post(
                request.data.callbackUrl,
                json=callback_response_body,
                headers=sf.headers,
            )
            logger.info(callback_response)

    except Exception as e:
        error_message = f"Failed to insert record. Root Cause: {e}"
        logger.error(error_message)
        raise HTTPException(status_code=500, detail=error_message) from e

    return UnitOfWorkResponse(success=True)
