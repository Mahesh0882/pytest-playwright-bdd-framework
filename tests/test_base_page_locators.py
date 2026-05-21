"""Unit coverage for advanced locator normalization."""

from __future__ import annotations

from unittest.mock import Mock

import pytest

from pages.base_page import BasePage, LocatorToken


def test_js_query_selector_maps_to_css_without_evaluation() -> None:
    page = Mock()

    token = BasePage(page)._materialize_js_hook_if_needed(
        LocatorToken("js", "document.querySelector('button[data-action=\"login\"]')")
    )

    assert token == LocatorToken("css", 'button[data-action="login"]')
    page.evaluate.assert_not_called()


def test_js_query_selector_all_first_maps_to_css_without_evaluation() -> None:
    page = Mock()

    token = BasePage(page)._materialize_js_hook_if_needed(
        LocatorToken("js", 'document.querySelectorAll("[data-row]")[0]')
    )

    assert token == LocatorToken("css", "[data-row]")
    page.evaluate.assert_not_called()


def test_js_locator_rejects_executable_javascript() -> None:
    page = Mock()

    with pytest.raises(ValueError, match="JS locator only supports"):
        BasePage(page)._materialize_js_hook_if_needed(
            LocatorToken("js", "fetch('/admin/delete-all'); document.querySelector('#login')")
        )

    page.evaluate.assert_not_called()


def test_try_with_fallbacks_uses_css_locator_for_document_query_selector() -> None:
    page = Mock()
    locator = Mock()
    page.locator.return_value.first = locator

    BasePage(page)._try_with_fallbacks(
        "js=document.querySelector('#submit')",
        lambda resolved: resolved.click(),
    )

    page.locator.assert_called_once_with("#submit")
    page.evaluate.assert_not_called()
    locator.click.assert_called_once_with()
