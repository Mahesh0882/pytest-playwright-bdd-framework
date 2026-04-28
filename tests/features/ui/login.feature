@smoke @ui @REQ-AUTH-001
Feature: User authentication
  As an authorized user
  I want to log into the application
  So that I can access my dashboard

  Scenario: Successful login redirects to dashboard
    Given the login page is open
    When the user logs in with valid credentials
    Then the dashboard is displayed
