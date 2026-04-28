"""Login page object."""

from __future__ import annotations

from pages.base_page import BasePage


class LoginPage(BasePage):
    """Model for login page interactions."""

    USERNAME_INPUT = "[data-test-id='username']"
    PASSWORD_INPUT = "[data-test-id='password']"
    LOGIN_BUTTON = "[data-test-id='login']"

    def login(self, username: str, password: str) -> None:
        self.fill(self.USERNAME_INPUT, username)
        self.fill(self.PASSWORD_INPUT, password)
        self.click(self.LOGIN_BUTTON)
