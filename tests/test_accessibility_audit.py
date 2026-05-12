"""Unit coverage for accessibility audit fixture ordering."""

from __future__ import annotations

from collections.abc import Generator
from typing import Any

from tests import conftest


class FakePage:
    def __init__(self) -> None:
        self._closed = False

    def is_closed(self) -> bool:
        return self._closed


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


def _run_accessibility_fixture(request: FakeRequest) -> Generator[None, None, None]:
    return conftest.accessibility_audit.__pytest_wrapped__.obj(request)


def test_accessibility_audit_resolves_page_before_yield(monkeypatch) -> None:
    page = FakePage()
    request = FakeRequest(fixturenames=["page"], page=page)
    scanned_closed_states: list[bool] = []

    def fake_scan_accessibility(page_obj: FakePage) -> dict[str, Any]:
        scanned_closed_states.append(page_obj.is_closed())
        return {"violation_count": 0}

    monkeypatch.setenv("ENABLE_A11Y_SCAN", "true")
    monkeypatch.setattr(conftest, "scan_accessibility", fake_scan_accessibility)

    fixture = _run_accessibility_fixture(request)
    next(fixture)

    assert request.requested_fixtures == ["page"]

    try:
        next(fixture)
    except StopIteration:
        pass

    assert scanned_closed_states == [False]
    assert request.config._a11y_results[0]["nodeid"] == request.node.nodeid


def test_accessibility_audit_does_not_request_page_when_disabled(monkeypatch) -> None:
    page = FakePage()
    request = FakeRequest(fixturenames=["page"], page=page)

    monkeypatch.setenv("ENABLE_A11Y_SCAN", "false")

    fixture = _run_accessibility_fixture(request)
    next(fixture)

    try:
        next(fixture)
    except StopIteration:
        pass

    assert request.requested_fixtures == []
    assert not hasattr(request.config, "_a11y_results")
