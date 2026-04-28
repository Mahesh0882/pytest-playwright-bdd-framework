"""Step definitions for API scenarios."""

from __future__ import annotations

import os
from pathlib import Path

from jsonschema import validate
from pytest_bdd import given, then, when

from api.api_client import APIClient
from api.contract_guard import check_contract_drift
from api.endpoints import POSTS

LIST_SCHEMA = {
    "type": "array",
    "items": {"type": "object"},
}

POST_SCHEMA = {
    "type": "object",
    "required": ["id", "title", "body", "userId"],
    "properties": {
        "id": {"type": "number"},
        "title": {"type": "string"},
        "body": {"type": "string"},
        "userId": {"type": "number"},
    },
}


@given("the posts endpoint is available")
def posts_endpoint_available() -> None:
    return None


@when("the client sends a GET request for posts", target_fixture="api_get_response")
def get_posts(api_client: APIClient):
    response = api_client.get(POSTS)
    APIClient.ensure_success(response)
    return response


@then("the response status is 200")
def validate_get_status(api_get_response) -> None:
    assert api_get_response.status_code == 200


@then("the response has a list schema")
def validate_get_schema(api_get_response) -> None:
    payload = api_get_response.json()
    validate(instance=payload, schema=LIST_SCHEMA)
    check_contract_drift(
        endpoint_key="get_posts",
        payload=payload,
        contracts_dir=Path("data/contracts"),
        mode=os.getenv("CONTRACT_MODE", "check"),
    )


@when("the client sends a POST request with valid payload", target_fixture="api_post_response")
def create_post(api_client: APIClient):
    payload = {"title": "SDET Post", "body": "Enterprise BDD", "userId": 10}
    response = api_client.post(POSTS, json_payload=payload)
    APIClient.ensure_success(response)
    return response


@then("the create response status is 201")
def validate_post_status(api_post_response) -> None:
    assert api_post_response.status_code == 201


@then("the created resource contains expected fields")
def validate_post_schema(api_post_response) -> None:
    payload = api_post_response.json()
    validate(instance=payload, schema=POST_SCHEMA)
    check_contract_drift(
        endpoint_key="post_posts",
        payload=payload,
        contracts_dir=Path("data/contracts"),
        mode=os.getenv("CONTRACT_MODE", "check"),
    )
