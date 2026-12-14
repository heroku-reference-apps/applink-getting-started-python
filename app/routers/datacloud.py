"""
This router handles the /handleDataCloudDataChangeEvent endpoint, which acts as a
webhook for Salesforce Data Cloud Data Action events.
"""
import logging
from fastapi import APIRouter
from heroku_applink import get_authorization
from pydantic import BaseModel
from typing import List, Dict, Any
import os

from ..salesforce import salesforce_client

logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["datacloud"],
)

class DataCloudEvent(BaseModel):
    ActionDeveloperName: str
    EventType: str
    EventPrompt: str
    SourceObjectDeveloperName: str
    EventPublishDateTime: str
    PayloadCurrentValue: Dict[str, Any]

class DataCloudSchema(BaseModel):
    schemaId: str

class DataCloudRequest(BaseModel):
    events: List[DataCloudEvent]
    schemas: List[DataCloudSchema]

@router.post("/handleDataCloudDataChangeEvent/", status_code=204)
def handle_data_cloud_change_event(request: DataCloudRequest) -> None:
    """
    Handle Data Cloud Data Action events.

    This endpoint is designed to be a webhook target for Data Cloud Data Actions.
    It parses the incoming event payload and, if environment variables are set,
    can query a connected Data Cloud org.

    :param request: The incoming Data Cloud event payload.
    :type request: DataCloudRequest
    :return: An empty response with a 204 status code.
    :rtype: None
    """
    logger.info(
        f"POST /dataCloudDataChangeEvent: {len(request.events)} events for schemas "
        f"{[s.schemaId for s in request.schemas] if request.schemas else 'n/a'}"
    )

    for evt in request.events:
        logger.info(
            f"Got action '{evt.ActionDeveloperName}', event type '{evt.EventType}' "
            f"triggered by {evt.EventPrompt} on object '{evt.SourceObjectDeveloperName}' "
            f"published on {evt.EventPublishDateTime}"
        )
        # In a real application, you would add logic here to handle
        # the changed object values from `evt.PayloadCurrentValue`.

    if os.environ.get("DATA_CLOUD_ORG") and os.environ.get("DATA_CLOUD_QUERY"):
        org_name = os.environ["DATA_CLOUD_ORG"]
        query = os.environ["DATA_CLOUD_QUERY"]

        logger.info(f"Getting '{org_name}' org connection from Heroku AppLink add-on...")
        authorization = get_authorization(org_name)
        sf = salesforce_client(authorization)

        logger.info(f"Querying org '{org_name}' ({authorization.org.id}): {query}")
        response = sf.restful("ssot/query-sql", method="POST", json={"sql": query})
        logger.info(f"Query response: {response}")

    return
