"""Config-driven dashboard verification page object."""

from __future__ import annotations

from pages.base_page import BasePage


class SiteDashboardPage(BasePage):
    """Generic dashboard assertions using selector and expected text."""

    def __init__(self, page, dashboard_selector: str) -> None:
        super().__init__(page)
        self.dashboard_selector = dashboard_selector

    def verify_loaded(self, expected_text: str) -> None:
        self.expect_visible(self.dashboard_selector)
        assert expected_text in self.text_content(self.dashboard_selector)
