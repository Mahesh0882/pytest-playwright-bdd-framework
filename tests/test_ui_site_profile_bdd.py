"""Config-driven UI BDD scenario bindings."""

from pytest_bdd import scenarios

from .step_definitions.ui_site_profile_steps import *  # noqa: F403,F401

scenarios("features/ui/site_profile_login.feature")
