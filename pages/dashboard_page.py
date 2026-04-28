"""Dashboard page object."""

from __future__ import annotations

from pages.base_page import BasePage


class DashboardPage(BasePage):
    """Model for dashboard assertions."""

    DASHBOARD_HEADER = "[data-test-id='dashboard-title']"

    def verify_loaded(self) -> None:
        self.expect_visible(self.DASHBOARD_HEADER)
