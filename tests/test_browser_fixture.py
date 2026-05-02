"""Unit coverage for browser fixture helpers."""

from fixtures.browser import _resolve_browser_name
from tests.step_definitions.ui_steps import open_login_page


def test_resolve_browser_name_defaults_to_chromium_when_option_missing() -> None:
    assert _resolve_browser_name(None) == "chromium"
    assert _resolve_browser_name([]) == "chromium"


def test_resolve_browser_name_preserves_explicit_selection() -> None:
    assert _resolve_browser_name("firefox") == "firefox"
    assert _resolve_browser_name(["webkit"]) == "webkit"


def test_open_login_page_uses_offline_demo_content() -> None:
    class PageSpy:
        content = ""
        navigated_to = None

        def goto(self, url: str, **kwargs: object) -> None:
            self.navigated_to = url

        def set_content(self, content: str) -> None:
            self.content = content

    page = PageSpy()

    open_login_page(page, runtime_config=None)  # type: ignore[arg-type]

    assert page.navigated_to is None
    assert "data-test-id='username'" in page.content
    assert "dashboard-title" in page.content
