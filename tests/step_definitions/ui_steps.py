"""Step definitions for UI feature flows."""

from __future__ import annotations

from pytest_bdd import given, then, when

from core.config import RuntimeConfig
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage


@given("the login page is open")
def open_login_page(page, runtime_config: RuntimeConfig) -> None:
    LoginPage(page).navigate(runtime_config.ui["base_url"])
    # Demo app route used by this sample framework.
    page.set_content(
        """
        <html><body>
        <input data-test-id='username' />
        <input data-test-id='password' />
        <button data-test-id='login' onclick="document.body.innerHTML='<h1 data-test-id=\\'dashboard-title\\'>Dashboard</h1>'">Login</button>
        </body></html>
        """
    )


@when("the user logs in with valid credentials")
def login_with_valid_credentials(page, runtime_config: RuntimeConfig) -> None:
    user = runtime_config.users["valid_user"]
    LoginPage(page).login(user["username"], user["password"])


@then("the dashboard is displayed")
def verify_dashboard(page) -> None:
    DashboardPage(page).verify_loaded()
