"""Unit coverage for browser fixture helpers."""

from fixtures.browser import _resolve_browser_name


def test_resolve_browser_name_defaults_to_chromium_when_option_missing() -> None:
    assert _resolve_browser_name(None) == "chromium"
    assert _resolve_browser_name([]) == "chromium"


def test_resolve_browser_name_preserves_explicit_selection() -> None:
    assert _resolve_browser_name("firefox") == "firefox"
    assert _resolve_browser_name(["webkit"]) == "webkit"
