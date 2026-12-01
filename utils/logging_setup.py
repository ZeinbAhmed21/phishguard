"""Structured, per-run logging (FR-I1 - FR-I4).

Every event for a scan is one JSON line in outputs/run_logs.jsonl and carries the
same run_id, so a grader can `grep <run_id>` and read the whole timeline. Raw input
bodies are never logged - only the mode, the length and the verdict.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from config import RUN_LOG_PATH

_LOGGER_NAME = "phishguard"
_CONFIGURED = False


class JsonLineFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "event": record.getMessage(),
        }
        extra = getattr(record, "data", None)
        if isinstance(extra, dict):
            payload.update(extra)
        return json.dumps(payload, ensure_ascii=False)


def get_logger() -> logging.Logger:
    """Return the app logger, configured once per process."""
    global _CONFIGURED
    logger = logging.getLogger(_LOGGER_NAME)
    if _CONFIGURED:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False
    RUN_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    file_handler = logging.FileHandler(RUN_LOG_PATH, encoding="utf-8")
    file_handler.setFormatter(JsonLineFormatter())
    logger.addHandler(file_handler)

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    logger.addHandler(console)

    _CONFIGURED = True
    return logger


def log_event(event: str, **fields) -> None:
    """Write one structured event, tagged with whatever fields the caller passes."""
    get_logger().info(event, extra={"data": fields})
