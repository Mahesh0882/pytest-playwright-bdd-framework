"""Config-driven login page object for onboarding new sites quickly."""

from __future__ import annotations

from pages.base_page import BasePage


class SiteLoginPage(BasePage):
    """Generic login page object driven by selector profile."""

    def __init__(
        self,
        page,
        username_selector: str,
        password_selector: str,
        submit_selector: str,
    ) -> None:
        super().__init__(page)
        self.username_selector = username_selector
        self.password_selector = password_selector
        self.submit_selector = submit_selector

    def login(self, username: str, password: str) -> None:
        self.fill(self.username_selector, username)
        self.fill(self.password_selector, password)
        self.click(self.submit_selector)
