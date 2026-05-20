"""Unit coverage for BasePage locator parsing."""

from __future__ import annotations

import pytest

from pages.base_page import BasePage, LocatorToken


class NoEvaluatePage:
    """Fail the test if a JS locator attempts browser-side evaluation."""

    def evaluate(self, *_args, **_kwargs):  # noqa: ANN002, ANN003, ANN201
        raise AssertionError("JS locator must not evaluate arbitrary browser code")


def materialize_js_locator(expression: str) -> LocatorToken:
    page = BasePage(NoEvaluatePage())  # type: ignore[arg-type]
    return page._materialize_js_hook_if_needed(LocatorToken(strategy="js", value=expression))


def test_js_locator_maps_document_query_selector_to_css_locator() -> None:
    token = materialize_js_locator("""document.querySelector('button[data-action=\\"login\\"]')""")

    assert token == LocatorToken(strategy="css", value='button[data-action="login"]')


def test_js_locator_maps_first_query_selector_all_result_to_css_locator() -> None:
    token = materialize_js_locator('document.querySelectorAll(".primary-action")[0]')

    assert token == LocatorToken(strategy="css", value=".primary-action")


def test_js_locator_rejects_executable_javascript() -> None:
    with pytest.raises(ValueError, match="JS locator only supports"):
        materialize_js_locator("fetch('/api/session', { credentials: 'include' })")


def test_js_locator_rejects_query_selector_all_without_first_index() -> None:
    with pytest.raises(ValueError, match="JS locator only supports"):
        materialize_js_locator("document.querySelectorAll('.primary-action')")
