"""Unit coverage for config-driven locator parsing."""

from __future__ import annotations

import pytest

from pages.base_page import BasePage, LocatorToken


class FakeLocator:
    def __init__(self, page: FakePage, selector: str) -> None:
        self.page = page
        self.selector = selector
        self.first = self

    def click(self, timeout: int) -> None:
        self.page.clicked_selectors.append(self.selector)


class FakePage:
    def __init__(self) -> None:
        self.clicked_selectors: list[str] = []
        self.locator_selectors: list[str] = []

    def locator(self, selector: str) -> FakeLocator:
        self.locator_selectors.append(selector)
        return FakeLocator(self, selector)

    def evaluate(self, *args, **kwargs) -> None:
        raise AssertionError("js= locators must not execute page JavaScript")


def test_js_query_selector_resolves_to_css_without_evaluate() -> None:
    page = FakePage()
    base_page = BasePage(page)

    token = base_page._materialize_js_hook_if_needed(
        LocatorToken(strategy="js", value="document.querySelector('button[data-action=\"login\"]')")
    )

    assert token == LocatorToken(strategy="css", value='button[data-action="login"]')


def test_js_query_selector_all_resolves_escaped_selector() -> None:
    page = FakePage()
    base_page = BasePage(page)

    token = base_page._materialize_js_hook_if_needed(
        LocatorToken(strategy="js", value="document.querySelectorAll('#user\\\\:name')")
    )

    assert token == LocatorToken(strategy="css", value="#user\\:name")


def test_js_locator_rejects_executable_expression_without_evaluate() -> None:
    page = FakePage()
    base_page = BasePage(page)

    with pytest.raises(ValueError, match="document\\.querySelector"):
        base_page._materialize_js_hook_if_needed(
            LocatorToken(strategy="js", value="globalThis.pwned = true")
        )


def test_invalid_js_locator_can_fall_back_to_safe_css() -> None:
    page = FakePage()
    base_page = BasePage(page)

    base_page.click("js=globalThis.pwned = true || css=button.safe")

    assert page.clicked_selectors == ["button.safe"]
