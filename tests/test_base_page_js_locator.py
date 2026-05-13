"""Regression coverage for safe config-driven JS locators."""

from __future__ import annotations

import pytest

from pages.base_page import BasePage, LocatorToken


class FakePage:
    def __init__(self, ok: bool = True) -> None:
        self.ok = ok
        self.evaluate_calls: list[tuple[str, dict[str, str]]] = []

    def evaluate(self, script: str, payload: dict[str, str]) -> bool:
        self.evaluate_calls.append((script, payload))
        return self.ok


def test_js_locator_uses_fixed_query_script_without_eval() -> None:
    page = FakePage()
    base_page = BasePage(page)  # type: ignore[arg-type]

    token = base_page._materialize_js_hook_if_needed(
        LocatorToken(strategy="js", value="document.querySelector('button[data-action=\"login\"]')")
    )

    assert token.strategy == "css"
    assert token.value.startswith("[data-js-hook-id='")
    assert len(page.evaluate_calls) == 1
    script, payload = page.evaluate_calls[0]
    assert "eval" not in script
    assert payload == {
        "selector": 'button[data-action="login"]',
        "hookId": token.value.removeprefix("[data-js-hook-id='").removesuffix("']"),
    }


def test_js_locator_supports_query_selector_all_by_selecting_first_match() -> None:
    page = FakePage()
    base_page = BasePage(page)  # type: ignore[arg-type]

    base_page._materialize_js_hook_if_needed(
        LocatorToken(strategy="js", value='document.querySelectorAll(".primary-action")')
    )

    _, payload = page.evaluate_calls[0]
    assert payload["selector"] == ".primary-action"


def test_js_locator_rejects_executable_payloads_before_browser_evaluation() -> None:
    page = FakePage()
    base_page = BasePage(page)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="only support document.querySelector"):
        base_page._materialize_js_hook_if_needed(
            LocatorToken(strategy="js", value="fetch('/session').then(r => r.text())")
        )

    assert page.evaluate_calls == []
