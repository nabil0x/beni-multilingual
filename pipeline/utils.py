"""Utilities for the multilingual BENI pipeline.

Checkpointing, date parsing, deduplication, logging.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


# ── Logging ────────────────────────────────────────────────────────────

def setup_logger(name: str, log_path: Path | None = None) -> logging.Logger:
    """Configure logger that writes to file and stdout."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Stdout handler
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.INFO)
    console.setFormatter(fmt)
    logger.addHandler(console)

    # File handler
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setLevel(logging.INFO)
        fh.setFormatter(fmt)
        logger.addHandler(fh)

    return logger


# ── Checkpoint / Resume ────────────────────────────────────────────────

class Checkpointer:
    """Saves and resumes progress for unreliable connections.

    Usage:
        cp = Checkpointer(checkpoint_dir / "hi_progress.json")
        start_from = cp.resume()  # returns last processed index
        for i, article in enumerate(ds):
            if i < start_from:
                continue
            ... process ...
            if i % 5000 == 0:
                cp.save(i)
    """

    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def resume(self) -> int:
        """Return the last checkpointed index, or 0 if none."""
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                idx = data.get("last_index", 0)
                return idx
            except (json.JSONDecodeError, KeyError):
                return 0
        return 0

    def save(self, index: int, extra: dict[str, Any] | None = None) -> None:
        """Save checkpoint with current index and optional metadata."""
        data = {"last_index": index, "timestamp": datetime.utcnow().isoformat()}
        if extra:
            data.update(extra)
        self.path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def clear(self) -> None:
        """Remove checkpoint file (call on successful completion)."""
        if self.path.exists():
            self.path.unlink()


# ── Date parsing ───────────────────────────────────────────────────────

DATE_FORMATS = [
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%m-%d-%Y",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M:%S.%f",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%d %B %Y",
    "%d %b %Y",
    "%B %d, %Y",
    "%b %d, %Y",
    "%d %B %Y %H:%M:%S",
    "%Y%m%d",
    "%d.%m.%Y",
]


def parse_date_flexible(date_val: Any) -> pd.Timestamp | None:
    """Try multiple date formats and return pd.NaT on failure.

    Supports:
    - ISO strings ("2023-01-15", "2023-01-15 10:30:00")
    - Unix timestamps in milliseconds (int or float: 1656555107000)
    - Common date formats (see DATE_FORMATS list)
    - pd.Timestamp, datetime objects
    """
    if date_val is None:
        return None
    if isinstance(date_val, pd.Timestamp):
        return date_val
    if isinstance(date_val, datetime):
        return pd.Timestamp(date_val)

    # Handle Unix timestamps in milliseconds (int from Varta, float from JSON)
    if isinstance(date_val, (int, float)):
        # If it looks like a Unix timestamp in ms (10-13 digits)
        if date_val > 1_000_000_000_000:  # year 2001+ in ms
            return pd.to_datetime(date_val, unit="ms")
        elif date_val > 1_000_000_000:  # seconds since 2001
            return pd.to_datetime(date_val, unit="s")
        # Otherwise, treat as year or invalid

    date_str = str(date_val).strip()
    if not date_str:
        return None

    # Try pandas' built-in parser first (handles most formats)
    try:
        return pd.Timestamp(date_str)
    except (ValueError, TypeError):
        pass

    # Fallback: try explicit formats
    for fmt in DATE_FORMATS:
        try:
            return pd.Timestamp(datetime.strptime(date_str, fmt))
        except (ValueError, TypeError):
            continue

    return None
    if isinstance(date_str, pd.Timestamp):
        return date_str
    if isinstance(date_str, datetime):
        return pd.Timestamp(date_str)

    # Handle Unix milliseconds timestamps (int64, float, or numeric string)
    if isinstance(date_str, (int, float)):
        # int/float → interpret as Unix milliseconds
        try:
            return pd.Timestamp(date_str, unit='ms')
        except (ValueError, TypeError):
            pass
    elif isinstance(date_str, str) and date_str.strip().isdigit():
        # Numeric string → could be Unix ms (e.g. "1656555107000")
        try:
            return pd.Timestamp(int(date_str.strip()), unit='ms')
        except (ValueError, TypeError):
            pass
    
    # If an int/float value wasn't a valid timestamp, don't try string parsing
    if isinstance(date_str, (int, float)):
        return None

    date_str = str(date_str).strip()
    if not date_str:
        return None

    # Try pandas' built-in parser first (handles most formats)
    try:
        return pd.Timestamp(date_str)
    except (ValueError, TypeError):
        pass

    # Fallback: try explicit formats
    for fmt in DATE_FORMATS:
        try:
            return pd.Timestamp(datetime.strptime(date_str, fmt))
        except (ValueError, TypeError):
            continue

    return None


def extract_year_month(date: pd.Timestamp | None) -> str:
    """Convert date to 'YYYY-MM' string."""
    if date is None or pd.isna(date):
        return "unknown"
    return date.strftime("%Y-%m")


# ── Text hashing & deduplication ───────────────────────────────────────

def text_hash(text: str) -> str:
    """SHA-256 hash of normalized text for deduplication."""
    return hashlib.sha256(text.encode("utf-8").strip().lower()).hexdigest()[:16]


def deduplicate_by_hash(
    df: pd.DataFrame,
    hash_col: str = "text_hash",
) -> pd.DataFrame:
    """Remove duplicate rows based on text hash, keeping first occurrence."""
    before = len(df)
    df = df.drop_duplicates(subset=[hash_col], keep="first")
    after = len(df)
    return df, before - after


# ── Keyword matching ───────────────────────────────────────────────────

def match_keywords(
    text: str,
    keywords: list[str],
    headline: str = "",
) -> tuple[bool, list[str]]:
    """Check if text contains any economic keywords. Returns (matched, matched_keywords)."""
    text_lower = text.lower()
    matched = []
    for kw in keywords:
        if kw.lower() in text_lower:
            matched.append(kw)
    # Also check headline if provided
    if headline:
        headline_lower = headline.lower()
        for kw in keywords:
            if kw.lower() in headline_lower and kw not in matched:
                matched.append(kw)
    return len(matched) > 0, matched


# ── Progress tracking ──────────────────────────────────────────────────

class ProgressTracker:
    """Simple progress tracker for pipeline stages."""

    def __init__(self, total: int, desc: str = ""):
        self.total = total
        self.desc = desc
        self.current = 0
        self.econ_found = 0

    def step(self, is_economic: bool = False) -> None:
        self.current += 1
        if is_economic:
            self.econ_found += 1

    @property
    def pct(self) -> float:
        if self.total == 0:
            return 0.0
        return self.current / self.total * 100

    def summary(self) -> str:
        return (
            f"{self.desc}: {self.current}/{self.total} ({self.pct:.1f}%) | "
            f"economic: {self.econ_found} ({self.econ_found/max(self.current,1)*100:.1f}%)"
        )


# ── File helpers ───────────────────────────────────────────────────────

def ensure_dirs(*paths: Path) -> None:
    for p in paths:
        p.mkdir(parents=True, exist_ok=True)


def write_json(data: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
