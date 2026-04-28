"""Structured logging setup with per-test file support."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from core.constants import LOGS_DIR


class JsonFormatter(logging.Formatter):
    """JSON formatter for machine-readable logs."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "funcName": record.funcName,
            "lineno": record.lineno,
            "time": self.formatTime(record, self.datefmt),
        }
        return json.dumps(payload, ensure_ascii=True)


def setup_root_logger(level: int = logging.INFO) -> None:
    """Initialize root logger once."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger()
    if logger.handlers:
        return

    logger.setLevel(level)
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    logger.addHandler(stream_handler)


def get_test_logger(name: str, file_path: Path) -> logging.Logger:
    """Create/reuse logger with dedicated file output for a test."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    if not any(isinstance(h, logging.FileHandler) and h.baseFilename == str(file_path) for h in logger.handlers):
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(file_path, encoding="utf-8")
        file_handler.setFormatter(JsonFormatter())
        logger.addHandler(file_handler)

    return logger
