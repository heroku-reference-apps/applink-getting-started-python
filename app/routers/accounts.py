"""
This router handles the /accounts endpoint.
"""
import logging
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from simple_salesforce import Salesforce
from typing import List

from ..salesforce import get_salesforce

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["accounts"],
)

class Account(BaseModel):
    id: str
    name: str

@router.get("/", response_model=List[Account])
def get_accounts(sf: Salesforce = Depends(get_salesforce)) -> List[Account]:
    """
    Queries for and then returns all Accounts in the invoking org.

    This endpoint demonstrates how to use the invocation context from the
    Heroku AppLink SDK with simple-salesforce to perform a SOQL query against
    the invoking Salesforce organization.

    :return: A list of Account objects.
    :rtype: List[Account]
    """
    result = sf.query_all("SELECT Id, Name FROM Account")
    logger.debug("Queried %d accounts", result["totalSize"])

    return [
        Account(id=record["Id"], name=record["Name"])
        for record in result["records"]
    ]
