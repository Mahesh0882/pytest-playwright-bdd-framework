"""Playwright fixtures for browser, context and page lifecycle."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Generator

import pytest
from playwright.sync_api import Browser, BrowserContext, Error, Page, Playwright, sync_playwright

from core.constants import TRACES_DIR, VIDEOS_DIR
from core.config import RuntimeConfig


def _resolve_browser_name(browser_option: str | list[str] | None) -> str:
    """Normalize pytest-playwright's optional repeatable browser option."""
    if isinstance(browser_option, list):
        return browser_option[0] if browser_option else "chromium"
    return browser_option or "chromium"


@pytest.fixture(scope="session")
def playwright_instance() -> Generator[Playwright, None, None]:
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def browser(
    playwright_instance: Playwright,
    pytestconfig: pytest.Config,
    runtime_config: RuntimeConfig,
) -> Generator[Browser, None, None]:
    browser_option = pytestconfig.getoption("browser")
    browser_name = _resolve_browser_name(browser_option)
    headless = not pytestconfig.getoption("headed")
    logger = logging.getLogger(__name__)

    browser_factory = {
        "chromium": playwright_instance.chromium,
        "firefox": playwright_instance.firefox,
        "webkit": playwright_instance.webkit,
    }.get(browser_name)

    if browser_factory is None:
        raise ValueError(f"Unsupported browser: {browser_name}")

    enterprise_cfg = runtime_config.ui.get("enterprise", {})
    launch_kwargs = {"headless": headless}
    proxy_cfg = enterprise_cfg.get("proxy")
    if isinstance(proxy_cfg, dict) and proxy_cfg.get("server"):
        launch_kwargs["proxy"] = proxy_cfg
    slow_mo_ms = enterprise_cfg.get("slow_mo_ms")
    if isinstance(slow_mo_ms, int) and slow_mo_ms > 0:
        launch_kwargs["slow_mo"] = slow_mo_ms

    try:
        browser = browser_factory.launch(**launch_kwargs)
    except Error:
        if browser_name != "chromium":
            raise
        logger.exception("Chromium launch failed, falling back to Firefox")
        browser = playwright_instance.firefox.launch(**launch_kwargs)

    yield browser
    browser.close()


@pytest.fixture(scope="function")
def browser_context(
    browser: Browser,
    request: pytest.FixtureRequest,
    runtime_config: RuntimeConfig,
) -> Generator[BrowserContext, None, None]:
    node_name = request.node.nodeid.replace("/", "_").replace("::", "_")
    video_dir = Path(VIDEOS_DIR / node_name)
    trace_path = TRACES_DIR / f"{node_name}.zip"
    video_dir.mkdir(parents=True, exist_ok=True)
    TRACES_DIR.mkdir(parents=True, exist_ok=True)

    enterprise_cfg = runtime_config.ui.get("enterprise", {})
    context = browser.new_context(
        record_video_dir=str(video_dir),
        ignore_https_errors=bool(enterprise_cfg.get("ignore_https_errors", False)),
        locale=enterprise_cfg.get("locale", "en-US"),
        timezone_id=enterprise_cfg.get("timezone_id", "UTC"),
        extra_http_headers=enterprise_cfg.get("extra_http_headers", {}) or {},
    )
    context.tracing.start(screenshots=True, snapshots=True, sources=True)
    yield context
    context.tracing.stop(path=str(trace_path))
    context.close()


@pytest.fixture(scope="function")
def page(browser_context: BrowserContext) -> Generator[Page, None, None]:
    test_page = browser_context.new_page()
    yield test_page
    test_page.close()
