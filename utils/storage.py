"""Scan-history persistence (FR-H1 - FR-H5).

Only a 100-character snippet is stored, never the full body (NFR-D1), so the CSV
is safe to attach to a ticket or commit by accident.
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone

from config import HISTORY_MAX_ROWS, HISTORY_PATH, SNIPPET_CHARS

COLUMNS = ["timestamp", "mode", "snippet", "verdict", "confidence", "keywords", "run_id"]


def _ensure_file() -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not HISTORY_PATH.exists():
        with HISTORY_PATH.open("w", newline="", encoding="utf-8") as handle:
            csv.DictWriter(handle, fieldnames=COLUMNS).writeheader()


def append_scan(*, mode: str, text: str, verdict: str, confidence: float,
                keywords: list[str], run_id: str) -> dict:
    """Append one scan to the CSV and return the stored record."""
    _ensure_file()
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mode": mode,
        "snippet": " ".join(str(text).split())[:SNIPPET_CHARS],
        "verdict": verdict,
        "confidence": f"{confidence:.4f}",
        "keywords": ";".join(keywords),
        "run_id": run_id,
    }
    with HISTORY_PATH.open("a", newline="", encoding="utf-8") as handle:
        csv.DictWriter(handle, fieldnames=COLUMNS).writerow(record)
    return record


def read_history(limit: int | None = HISTORY_MAX_ROWS) -> list[dict]:
    """Newest-first list of scans; empty list when the file does not exist yet."""
    if not HISTORY_PATH.exists():
        return []
    with HISTORY_PATH.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    rows.reverse()
    return rows[:limit] if limit else rows


def clear_history() -> None:
    """Delete and recreate the CSV with just the header."""
    if HISTORY_PATH.exists():
        HISTORY_PATH.unlink()
    _ensure_file()
