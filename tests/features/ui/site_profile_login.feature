@smoke @ui
Feature: Config-driven website login
  As an automation engineer
  I want to run login flows for different websites from config
  So that onboarding new websites requires minimal code changes

  Scenario Outline: Login succeeds for configured website profile
    Given the "<site_key>" website login page is open
    When the user logs in to "<site_key>" using configured credentials
    Then the "<site_key>" dashboard is displayed

    Examples:
      | site_key    |
      | demo_portal |
      | saucedemo   |
