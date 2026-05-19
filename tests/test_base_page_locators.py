"""Unit tests for advanced BasePage locator strategies."""

from __future__ import annotations

import pytest

from pages.base_page import BasePage, LocatorToken


class FakeLocator:
    def __init__(self, selector: str) -> None:
        self.selector = selector

    @property
    def first(self) -> "FakeLocator":
        return self


class FakePage:
    def __init__(self) -> None:
        self.evaluated = False
        self.selectors: list[str] = []

    def evaluate(self, *_args, **_kwargs) -> None:
        self.evaluated = True
        raise AssertionError("JS locators must not evaluate browser-side expressions")

    def locator(self, selector: str) -> FakeLocator:
        self.selectors.append(selector)
        return FakeLocator(selector)


def test_js_query_selector_is_converted_to_css_without_evaluation() -> None:
    page = FakePage()
    base_page = BasePage(page)  # type: ignore[arg-type]

    resolved: list[str] = []
    base_page._try_with_fallbacks(
        "js=document.querySelector('button[data-action=\"login\"]')",
        lambda locator: resolved.append(locator.selector),
    )

    assert resolved == ['button[data-action="login"]']
    assert page.selectors == ['button[data-action="login"]']
    assert page.evaluated is False


def test_js_query_selector_all_requires_single_element_index() -> None:
    page = FakePage()
    base_page = BasePage(page)  # type: ignore[arg-type]

    token = LocatorToken(strategy="js", value='document.querySelectorAll(".primary")[0]')

    assert base_page._materialize_js_hook_if_needed(token) == LocatorToken(strategy="css", value=".primary")
    assert page.evaluated is False


@pytest.mark.parametrize(
    "expression",
    [
        "window.localStorage.clear()",
        "document.cookie",
        "document.querySelectorAll('.primary')",
        "document.querySelector('.primary')[0]",
    ],
)
def test_js_locator_rejects_executable_expressions_before_browser_evaluation(expression: str) -> None:
    page = FakePage()
    base_page = BasePage(page)  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        base_page._materialize_js_hook_if_needed(LocatorToken(strategy="js", value=expression))

    assert page.evaluated is False
    assert page.selectors == []
