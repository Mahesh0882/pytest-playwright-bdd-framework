@hardware @regression @REQ-HW-001
Feature: Device command handling
  As a control system
  I want deterministic device responses
  So that hardware-software communication is validated

  Scenario: Device responds to ping
    Given the simulated device is connected
    When a "PING" command is sent to the device
    Then the device response should be "PONG"
