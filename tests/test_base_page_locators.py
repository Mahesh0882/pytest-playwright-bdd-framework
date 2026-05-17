"""Regression coverage for config-driven locator parsing."""

from __future__ import annotations

import pytest

from pages.base_page import BasePage, LocatorToken


class EvalForbiddenPage:
    """Fake page that fails if JS locator handling tries to execute browser code."""

    def evaluate(self, *_args, **_kwargs):  # type: ignore[no-untyped-def]
        raise AssertionError("js= locator handling must not evaluate configured JavaScript")


def _materialize_js(value: str) -> LocatorToken:
    page = BasePage(EvalForbiddenPage())  # type: ignore[arg-type]
    return page._materialize_js_hook_if_needed(LocatorToken(strategy="js", value=value))


def test_js_query_selector_locator_becomes_css_without_evaluation() -> None:
    token = _materialize_js("""document.querySelector('button[data-action="login"]')""")

    assert token == LocatorToken(strategy="css", value='button[data-action="login"]')


def test_js_query_selector_all_locator_becomes_css_without_evaluation() -> None:
    token = _materialize_js('document.querySelectorAll("button.primary")[0]')

    assert token == LocatorToken(strategy="css", value="button.primary")


@pytest.mark.parametrize(
    "expression",
    [
        "document.body.dataset.pwned = '1'",
        "(() => document.querySelector('button'))()",
        "document.querySelector(getSelector())",
        "document.querySelectorAll('button')[1]",
    ],
)
def test_js_locator_rejects_executable_or_unsupported_javascript(expression: str) -> None:
    page = BasePage(EvalForbiddenPage())  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="without executable JavaScript"):
        page._materialize_js_hook_if_needed(LocatorToken(strategy="js", value=expression))
