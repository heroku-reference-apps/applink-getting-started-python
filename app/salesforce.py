"""
FastAPI dependencies that provide the Heroku AppLink invocation context and a
Salesforce API client to route handlers.

Version 2 of the Heroku AppLink SDK only decodes the invocation context and
looks up stored authorizations. Salesforce API calls are made with
simple-salesforce, using the org and credentials the SDK returns.
"""
from fastapi import Depends, HTTPException, Request
from heroku_applink import (
    AppLinkContext,
    InvalidInboundDataError,
    InvocationAppLinkContext,
    parse_invocation_context,
)
from simple_salesforce import Salesforce


def get_invocation_context(request: Request) -> InvocationAppLinkContext:
    """
    Decodes the ``x-client-context`` header that AppLink adds to requests
    invoked from Salesforce.

    :raises HTTPException: 400 if the header is missing or malformed.
    """
    try:
        return parse_invocation_context(request.headers.get)
    except InvalidInboundDataError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


def salesforce_client(context: AppLinkContext) -> Salesforce:
    """
    Creates a simple-salesforce client for the org and credentials in an
    AppLink context (either an invocation or a stored authorization).
    """
    return Salesforce(
        instance_url=context.org.domain_url,
        session_id=context.credentials.access_token,
        version=context.org.api_version,
    )


def get_salesforce(
    context: InvocationAppLinkContext = Depends(get_invocation_context),
) -> Salesforce:
    """
    Provides a Salesforce client that acts as the invoking user.

    :raises HTTPException: 401 if the invocation carries no access token.
    """
    if context.credentials is None:
        raise HTTPException(
            status_code=401, detail="The invocation carries no access token."
        )
    return salesforce_client(context)
