"""Common helpers used across framework modules."""

from __future__ import annotations

import re
import time
import random
from functools import wraps
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])


def sanitize_filename(value: str) -> str:
    """Convert arbitrary text into filesystem-safe filename."""
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", value).strip("_")


def retry(
    attempts: int = 3,
    delay_seconds: float = 1.0,
    exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[F], F]:
    """Simple retry decorator for transient operations."""

    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_error: Exception | None = None
            for attempt in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as error:
                    last_error = error
                    if attempt == attempts:
                        break
                    time.sleep(delay_seconds)
            assert last_error is not None
            raise last_error

        return wrapper  # type: ignore[return-value]

    return decorator


def throttle_with_jitter(base_delay_seconds: float = 0.2, jitter_seconds: float = 0.15) -> None:
    """Rate-limit high-frequency UI/API actions to avoid anti-bot throttling."""
    sleep_for = max(0.0, base_delay_seconds + random.uniform(0.0, jitter_seconds))
    time.sleep(sleep_for)
