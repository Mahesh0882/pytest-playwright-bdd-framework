"""Unit coverage for accessibility audit fixture ordering."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

import pytest

from tests import conftest

SCAN_CLOSED_STATES: list[bool] = []


class FakePage:
    def __init__(self) -> None:
        self._closed = False

    def is_closed(self) -> bool:
        return self._closed

    def close(self) -> None:
        self._closed = True

    def evaluate(self, script: str) -> dict[str, Any]:
        SCAN_CLOSED_STATES.append(self._closed)
        return {"url": "about:blank", "title": "", "violation_count": 0, "violations": []}


@pytest.fixture
def page() -> Generator[FakePage, None, None]:
    fake_page = FakePage()
    yield fake_page
    fake_page.close()


class FakeNode:
    nodeid = "tests/test_example.py::test_uses_page"

    def __init__(self) -> None:
        self.funcargs: dict[str, Any] = {}


class FakeConfig:
    pass


class FakeRequest:
    def __init__(self, *, fixturenames: list[str], page: FakePage) -> None:
        self.fixturenames = fixturenames
        self.page = page
        self.node = FakeNode()
        self.config = FakeConfig()
        self.requested_fixtures: list[str] = []

    def getfixturevalue(self, name: str) -> Any:
        self.requested_fixtures.append(name)
        if name != "page":
            raise KeyError(name)
        self.node.funcargs["page"] = self.page
        return self.page


def test_accessibility_audit_resolves_page_before_yield(monkeypatch) -> None:
    page = FakePage()
    request = FakeRequest(fixturenames=["page"], page=page)
    scanned_closed_states: list[bool] = []

    def fake_scan_accessibility(page_obj: FakePage) -> dict[str, Any]:
        scanned_closed_states.append(page_obj.is_closed())
        return {"violation_count": 0}

    monkeypatch.setenv("ENABLE_A11Y_SCAN", "true")
    monkeypatch.setattr(conftest, "scan_accessibility", fake_scan_accessibility)

    page_obj = conftest._get_page_for_accessibility_audit(request)

    assert request.requested_fixtures == ["page"]

    conftest._record_accessibility_audit(request, page_obj)

    assert scanned_closed_states == [False]
    assert request.config._a11y_results[0]["nodeid"] == request.node.nodeid


def test_accessibility_audit_does_not_request_page_when_disabled(monkeypatch) -> None:
    page = FakePage()
    request = FakeRequest(fixturenames=["page"], page=page)

    monkeypatch.setenv("ENABLE_A11Y_SCAN", "false")

    page_obj = conftest._get_page_for_accessibility_audit(request)
    conftest._record_accessibility_audit(request, page_obj)

    assert request.requested_fixtures == []
    assert not hasattr(request.config, "_a11y_results")


def test_accessibility_audit_uses_page_fixture_before_teardown(page: FakePage) -> None:
    assert not page.is_closed()


def test_accessibility_audit_scanned_page_before_fixture_closed() -> None:
    assert SCAN_CLOSED_STATES == [False]
