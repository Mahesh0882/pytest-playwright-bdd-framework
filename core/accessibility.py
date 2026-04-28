"""Lightweight accessibility checks for UI pages."""

from __future__ import annotations

from typing import Any

from playwright.sync_api import Page


def scan_accessibility(page: Page) -> dict[str, Any]:
    """Run basic DOM accessibility checks without external services."""
    script = """
(() => {
  const violations = [];
  const imgs = Array.from(document.querySelectorAll('img'));
  imgs.forEach((img, idx) => {
    const alt = img.getAttribute('alt');
    if (alt === null || alt.trim() === '') {
      violations.push({rule: 'img-alt', element: `img:nth-of-type(${idx + 1})`, message: 'Image missing non-empty alt text'});
    }
  });

  const inputs = Array.from(document.querySelectorAll('input, textarea, select'));
  inputs.forEach((el, idx) => {
    const id = el.getAttribute('id');
    const aria = el.getAttribute('aria-label') || el.getAttribute('aria-labelledby');
    let hasLabel = false;
    if (id) {
      hasLabel = !!document.querySelector(`label[for="${id}"]`);
    }
    if (!hasLabel && !aria) {
      violations.push({rule: 'form-label', element: `${el.tagName.toLowerCase()}:nth-of-type(${idx + 1})`, message: 'Form control missing associated label or aria-label'});
    }
  });

  const buttons = Array.from(document.querySelectorAll('button, [role="button"]'));
  buttons.forEach((btn, idx) => {
    const txt = (btn.textContent || '').trim();
    const aria = btn.getAttribute('aria-label') || btn.getAttribute('aria-labelledby');
    if (!txt && !aria) {
      violations.push({rule: 'button-name', element: `button:nth-of-type(${idx + 1})`, message: 'Button missing accessible name'});
    }
  });

  return {
    url: window.location.href,
    title: document.title,
    violation_count: violations.length,
    violations
  };
})();
"""
    return page.evaluate(script)
