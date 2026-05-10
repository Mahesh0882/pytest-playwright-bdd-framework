"""Focused tests for shared page locator helpers."""

from __future__ import annotations

import pytest

from pages.base_page import BasePage, LocatorToken


class FakePage:
    """Minimal page double for testing JS locator materialization."""

    def __init__(self, *, evaluate_result: bool = True) -> None:
        self.evaluate_result = evaluate_result
        self.script = ""
        self.payload: dict[str, str] = {}

    def evaluate(self, script: str, payload: dict[str, str]) -> bool:
        self.script = script
        self.payload = payload
        return self.evaluate_result


def test_js_locator_materializes_supported_query_selector() -> None:
    page = FakePage()
    base_page = BasePage(page)  # type: ignore[arg-type]

    token = base_page._materialize_js_hook_if_needed(
        LocatorToken(strategy="js", value="document.querySelector('button[data-action=\"login\"]')")
    )

    assert token.strategy == "css"
    assert token.value.startswith("[data-js-hook-id='")
    assert page.payload["selector"] == 'button[data-action="login"]'
    assert page.payload["hookId"] in token.value
    assert "eval(" not in page.script


def test_js_locator_materializes_supported_query_selector_all() -> None:
    page = FakePage()
    base_page = BasePage(page)  # type: ignore[arg-type]

    token = base_page._materialize_js_hook_if_needed(
        LocatorToken(strategy="js", value='document.querySelectorAll("button.primary")')
    )

    assert token.strategy == "css"
    assert page.payload["selector"] == "button.primary"
    assert "eval(" not in page.script


def test_js_locator_rejects_arbitrary_javascript_without_evaluating() -> None:
    page = FakePage()
    base_page = BasePage(page)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="JS locator only supports document.querySelector"):
        base_page._materialize_js_hook_if_needed(
            LocatorToken(strategy="js", value="document.body.innerHTML = ''; document.querySelector('button')")
        )

    assert page.script == ""
    assert page.payload == {}
