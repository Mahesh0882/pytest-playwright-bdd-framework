"""Regression tests for advanced BasePage locator handling."""

from __future__ import annotations

import pytest

from pages.base_page import BasePage, LocatorToken


class FakeLocator:
    def __init__(self) -> None:
        self.clicked = False

    @property
    def first(self) -> "FakeLocator":
        return self

    def click(self, **kwargs) -> None:  # noqa: ANN003 - mirrors Playwright's flexible API.
        self.clicked = True


class FakePage:
    def __init__(self) -> None:
        self.locator_selectors: list[str] = []
        self.evaluate_calls: list[tuple] = []
        self.fake_locator = FakeLocator()

    def locator(self, selector: str) -> FakeLocator:
        self.locator_selectors.append(selector)
        return self.fake_locator

    def evaluate(self, *args) -> None:  # noqa: ANN002 - mirrors Playwright's flexible API.
        self.evaluate_calls.append(args)
        raise AssertionError("JS locator handling must not evaluate browser-side code.")


def test_js_locator_uses_css_selector_without_browser_eval() -> None:
    page = FakePage()

    BasePage(page).click("js=document.querySelector('button[data-action=\"login\"]')")

    assert page.locator_selectors == ['button[data-action="login"]']
    assert page.evaluate_calls == []
    assert page.fake_locator.clicked


def test_js_locator_supports_query_selector_all_first_element() -> None:
    page = BasePage(FakePage())

    token = page._materialize_js_hook_if_needed(  # noqa: SLF001 - intentional parser coverage.
        LocatorToken(strategy="js", value='document.querySelectorAll("button.primary")[0]')
    )

    assert token == LocatorToken(strategy="css", value="button.primary")


@pytest.mark.parametrize(
    "expression",
    [
        "document.querySelector('button'); window.localStorage.clear()",
        "document.querySelectorAll('button')",
    ],
)
def test_js_locator_rejects_executable_or_ambiguous_expression_before_browser_eval(expression: str) -> None:
    page = FakePage()

    with pytest.raises(AssertionError):
        BasePage(page).click(f"js={expression}")

    assert page.evaluate_calls == []
    assert page.locator_selectors == []
