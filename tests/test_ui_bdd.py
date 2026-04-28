"""UI BDD scenario bindings."""

from pytest_bdd import scenarios

from .step_definitions.ui_steps import *  # noqa: F403,F401

scenarios("features/ui/login.feature")
