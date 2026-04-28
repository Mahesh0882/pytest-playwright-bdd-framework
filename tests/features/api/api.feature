@regression @api @REQ-API-001 @REQ-API-002
Feature: Posts API contract
  As a client application
  I want reliable API responses
  So that integrations remain stable

  Scenario: Retrieve all posts
    Given the posts endpoint is available
    When the client sends a GET request for posts
    Then the response status is 200
    And the response has a list schema

  Scenario: Create a post
    Given the posts endpoint is available
    When the client sends a POST request with valid payload
    Then the create response status is 201
    And the created resource contains expected fields
