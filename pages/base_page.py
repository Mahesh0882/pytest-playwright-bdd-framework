"""Base page object shared UI capabilities."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Callable

from playwright.sync_api import Locator
from playwright.sync_api import Page, expect

from core.constants import DEFAULT_TIMEOUT_MS


@dataclass(frozen=True)
class LocatorToken:
    """Normalized locator token after strategy parsing."""

    strategy: str
    value: str


class BasePage:
    """Base POM class with reusable browser actions."""

    _JS_STRING_LITERAL = r"""(?P<selector>'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*")"""
    _JS_QUERY_SELECTOR_RE = re.compile(
        rf"^document\s*\.\s*querySelector\s*\(\s*{_JS_STRING_LITERAL}\s*\)\s*$"
    )
    _JS_QUERY_SELECTOR_ALL_FIRST_RE = re.compile(
        rf"^document\s*\.\s*querySelectorAll\s*\(\s*{_JS_STRING_LITERAL}\s*\)\s*\[\s*0\s*\]\s*$"
    )

    def __init__(self, page: Page) -> None:
        self.page = page

    @staticmethod
    def _parse_locator_token(raw_token: str) -> LocatorToken:
        token = raw_token.strip()
        if not token:
            raise ValueError("Empty locator token is not allowed.")
        if "=" not in token:
            return LocatorToken(strategy="css", value=token)
        strategy, value = token.split("=", 1)
        strategy = strategy.strip().lower()
        value = value.strip()
        if not value:
            raise ValueError(f"Locator strategy '{strategy}' is missing a value.")
        if strategy not in {"css", "xpath", "text", "role", "label", "placeholder", "js", "frame", "shadow"}:
            return LocatorToken(strategy="css", value=token)
        return LocatorToken(strategy=strategy, value=value)

    @staticmethod
    def _parse_role_value(raw_value: str) -> tuple[str, dict[str, str]]:
        chunks = [part.strip() for part in raw_value.split("|") if part.strip()]
        role_name = chunks[0]
        options: dict[str, str] = {}
        for chunk in chunks[1:]:
            if "=" not in chunk:
                continue
            key, value = chunk.split("=", 1)
            options[key.strip().lower()] = value.strip()
        return role_name, options

    @staticmethod
    def _as_bool(raw: str | None, default: bool = False) -> bool:
        if raw is None:
            return default
        return raw.strip().lower() in {"1", "true", "yes", "y"}

    def _resolve_locator_candidate(self, token: LocatorToken) -> Locator:
        if token.strategy == "css":
            return self.page.locator(token.value)
        if token.strategy == "xpath":
            xpath = token.value if token.value.startswith("//") else f"//{token.value}"
            return self.page.locator(f"xpath={xpath}")
        if token.strategy == "text":
            return self.page.get_by_text(token.value, exact=False)
        if token.strategy == "label":
            return self.page.get_by_label(token.value, exact=False)
        if token.strategy == "placeholder":
            return self.page.get_by_placeholder(token.value, exact=False)
        if token.strategy == "role":
            role_name, options = self._parse_role_value(token.value)
            role = role_name if role_name else "button"
            kwargs = {}
            if "name" in options:
                kwargs["name"] = options["name"]
            kwargs["exact"] = self._as_bool(options.get("exact"), default=False)
            return self.page.get_by_role(role, **kwargs)
        if token.strategy == "frame":
            if "::" not in token.value:
                raise ValueError("Frame locator requires 'frame=<frame_selector>::<inner_selector>'.")
            frame_selector, inner_selector = token.value.split("::", 1)
            return self.page.frame_locator(frame_selector.strip()).locator(inner_selector.strip())
        if token.strategy == "shadow":
            if "::" not in token.value:
                raise ValueError("Shadow locator requires 'shadow=<host_selector>::<inner_selector>'.")
            host_selector, inner_selector = token.value.split("::", 1)
            return self.page.locator(host_selector.strip()).locator(inner_selector.strip())
        raise ValueError(f"Unsupported locator strategy '{token.strategy}'.")

    @staticmethod
    def _decode_js_string_literal(literal: str) -> str:
        quote = literal[0]
        if quote not in {"'", '"'} or literal[-1] != quote:
            raise ValueError("JS locator CSS selector must be a quoted string literal.")

        chars: list[str] = []
        index = 1
        end = len(literal) - 1
        while index < end:
            char = literal[index]
            if char != "\\":
                chars.append(char)
                index += 1
                continue

            index += 1
            if index >= end:
                raise ValueError("JS locator CSS selector has an incomplete escape sequence.")
            escaped = literal[index]
            if escaped in {"'", '"', "\\", "/"}:
                chars.append(escaped)
                index += 1
                continue
            if escaped == "n":
                chars.append("\n")
                index += 1
                continue
            if escaped == "r":
                chars.append("\r")
                index += 1
                continue
            if escaped == "t":
                chars.append("\t")
                index += 1
                continue
            if escaped == "b":
                chars.append("\b")
                index += 1
                continue
            if escaped == "f":
                chars.append("\f")
                index += 1
                continue
            if escaped in {"x", "u"}:
                width = 2 if escaped == "x" else 4
                value = literal[index + 1 : index + 1 + width]
                if len(value) != width or not all(ch in "0123456789abcdefABCDEF" for ch in value):
                    raise ValueError("JS locator CSS selector has an invalid hex escape sequence.")
                chars.append(chr(int(value, 16)))
                index += 1 + width
                continue

            chars.append(escaped)
            index += 1

        return "".join(chars)

    @classmethod
    def _parse_js_query_selector(cls, expression: str) -> str:
        for pattern in (cls._JS_QUERY_SELECTOR_RE, cls._JS_QUERY_SELECTOR_ALL_FIRST_RE):
            match = pattern.match(expression)
            if match:
                selector = cls._decode_js_string_literal(match.group("selector"))
                if not selector.strip():
                    raise ValueError("JS locator querySelector requires a non-empty CSS selector.")
                return selector
        raise ValueError(
            "JS locators only support document.querySelector('<css>') "
            "or document.querySelectorAll('<css>')[0]."
        )

    def _materialize_js_hook_if_needed(self, token: LocatorToken) -> LocatorToken:
        if token.strategy != "js":
            return token
        return LocatorToken(strategy="css", value=self._parse_js_query_selector(token.value))

    def _try_with_fallbacks(self, selector_expression: str, action: Callable[[Locator], None]) -> None:
        candidates = [part.strip() for part in selector_expression.split("||") if part.strip()]
        if not candidates:
            raise ValueError("No selector candidates provided.")

        errors: list[str] = []
        for candidate in candidates:
            try:
                token = self._parse_locator_token(candidate)
                token = self._materialize_js_hook_if_needed(token)
                locator = self._resolve_locator_candidate(token).first
                action(locator)
                return
            except Exception as exc:  # noqa: BLE001 - aggregate fallback attempts.
                errors.append(f"{candidate} -> {exc}")
        raise AssertionError(
            "Failed to resolve selector with all fallback strategies: "
            f"{selector_expression}. Attempt errors: {' | '.join(errors)}"
        )

    def navigate(self, url: str) -> None:
        self.page.goto(url, wait_until="domcontentloaded", timeout=DEFAULT_TIMEOUT_MS)

    def click(self, selector: str) -> None:
        self._try_with_fallbacks(selector, lambda loc: loc.click(timeout=DEFAULT_TIMEOUT_MS))

    def fill(self, selector: str, value: str) -> None:
        self._try_with_fallbacks(selector, lambda loc: loc.fill(value, timeout=DEFAULT_TIMEOUT_MS))

    def expect_visible(self, selector: str) -> None:
        self._try_with_fallbacks(selector, lambda loc: expect(loc).to_be_visible(timeout=DEFAULT_TIMEOUT_MS))

    def text_content(self, selector: str) -> str:
        text: dict[str, str] = {"value": ""}
        self._try_with_fallbacks(
            selector,
            lambda loc: text.__setitem__("value", loc.inner_text(timeout=DEFAULT_TIMEOUT_MS)),
        )
        return text["value"]

    def click_canvas_point(self, canvas_selector: str, x_offset: float, y_offset: float) -> None:
        """Click point within a canvas/WebGL area to support 3D apps."""
        self._try_with_fallbacks(
            canvas_selector,
            lambda loc: loc.click(
                timeout=DEFAULT_TIMEOUT_MS,
                position={"x": x_offset, "y": y_offset},
                force=True,
            ),
        )

    def expect_canvas_visible(self, canvas_selector: str) -> None:
        """Assert that canvas/WebGL surface is visible before interaction."""
        self.expect_visible(canvas_selector)
