"""API BDD scenario bindings."""

from pytest_bdd import scenarios

from .step_definitions.api_steps import *  # noqa: F403,F401

scenarios("features/api/api.feature")
