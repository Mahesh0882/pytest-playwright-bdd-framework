"""Step definitions for config-driven website onboarding flow."""

from __future__ import annotations

from pytest_bdd import given, parsers, then, when

from core.config import RuntimeConfig
from pages.site_dashboard_page import SiteDashboardPage
from pages.site_login_page import SiteLoginPage


def _get_site(runtime_config: RuntimeConfig, site_key: str) -> dict:
    site = runtime_config.ui_sites.get(site_key)
    if not site:
        raise KeyError(f"UI site profile '{site_key}' is not configured")
    return site


@given(parsers.parse('the "{site_key}" website login page is open'))
def open_site_login_page(page, runtime_config: RuntimeConfig, site_key: str) -> None:
    site = _get_site(runtime_config, site_key)
    if site.get("mock_mode", False):
        page.set_content(
            f"""
            <html><body>
            <input id='user-name' data-test-id='username' />
            <input id='password' data-test-id='password' />
            <button id='login-button' data-test-id='login'
              onclick="document.body.innerHTML='<h1 class=\\'app_logo\\' data-test-id=\\'dashboard-title\\'>{site['expected_dashboard_text']}</h1>'">
              Login
            </button>
            </body></html>
            """
        )
        return

    SiteLoginPage(
        page=page,
        username_selector=site["username_selector"],
        password_selector=site["password_selector"],
        submit_selector=site["submit_selector"],
    ).navigate(site["base_url"])


@when(parsers.parse('the user logs in to "{site_key}" using configured credentials'))
def login_using_site_profile(page, runtime_config: RuntimeConfig, site_key: str) -> None:
    site = _get_site(runtime_config, site_key)
    SiteLoginPage(
        page=page,
        username_selector=site["username_selector"],
        password_selector=site["password_selector"],
        submit_selector=site["submit_selector"],
    ).login(site["username"], site["password"])


@then(parsers.parse('the "{site_key}" dashboard is displayed'))
def verify_site_dashboard(page, runtime_config: RuntimeConfig, site_key: str) -> None:
    site = _get_site(runtime_config, site_key)
    SiteDashboardPage(page=page, dashboard_selector=site["dashboard_selector"]).verify_loaded(
        site["expected_dashboard_text"]
    )
