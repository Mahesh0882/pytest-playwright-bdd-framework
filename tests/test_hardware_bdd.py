"""Hardware BDD scenario bindings."""

from pytest_bdd import scenarios

from .step_definitions.hardware_steps import *  # noqa: F403,F401

scenarios("features/hardware/sample_device.feature")
