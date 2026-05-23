"""Unit coverage for advanced BasePage locator parsing."""

from __future__ import annotations

import pytest

from pages.base_page import BasePage, LocatorToken


class RecordingLocator:
    def __init__(self, page: RecordingPage, selector: str) -> None:
        self.page = page
        self.selector = selector

    @property
    def first(self) -> RecordingLocator:
        return self

    def click(self, **_kwargs) -> None:
        self.page.clicked_selectors.append(self.selector)


class RecordingPage:
    def __init__(self) -> None:
        self.clicked_selectors: list[str] = []
        self.located_selectors: list[str] = []

    def evaluate(self, *_args, **_kwargs) -> bool:
        raise AssertionError("JS locator parsing must not evaluate browser-side code.")

    def locator(self, selector: str) -> RecordingLocator:
        self.located_selectors.append(selector)
        return RecordingLocator(self, selector)


def test_js_query_selector_locator_becomes_css_without_evaluation() -> None:
    page = RecordingPage()
    token = BasePage(page)._materialize_js_hook_if_needed(
        LocatorToken(strategy="js", value="document.querySelector('button[data-action=\"login\"]')")
    )

    assert token == LocatorToken(strategy="css", value='button[data-action="login"]')
    assert page.located_selectors == []


def test_js_query_selector_all_first_locator_becomes_css_without_evaluation() -> None:
    page = RecordingPage()
    token = BasePage(page)._materialize_js_hook_if_needed(
        LocatorToken(strategy="js", value='document.querySelectorAll(".primary-action")[0]')
    )

    assert token == LocatorToken(strategy="css", value=".primary-action")
    assert page.located_selectors == []


def test_executable_js_locator_is_rejected_before_fallback_selector_runs() -> None:
    page = RecordingPage()
    base_page = BasePage(page)

    base_page._try_with_fallbacks(
        "js=(() => { window.exfiltrated = document.cookie; return document.body; })() || css=#safe-login",
        lambda loc: loc.click(timeout=100),
    )

    assert page.located_selectors == ["#safe-login"]
    assert page.clicked_selectors == ["#safe-login"]


def test_executable_js_locator_is_rejected_without_browser_evaluation() -> None:
    page = RecordingPage()

    with pytest.raises(ValueError, match="JS locators only support document.querySelector"):
        BasePage(page)._materialize_js_hook_if_needed(
            LocatorToken(strategy="js", value="(() => document.body)()")
        )
