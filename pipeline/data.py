"""Data loaders for 10-language economic news datasets.

Each language has a loader that:
1. Connects to the data source (HuggingFace streaming, local files)
2. Filters by economic keywords (fast pre-filter)
3. Cleans and normalizes text
4. Adds metadata (language, country, family, region)
5. Saves progress with checkpoint/resume support

Supports diverse schemas: Wikipedia, Havadis, BKAINewsCorpus,
Indonesian news, Arabic news, Swahili, and Bangla JSONL.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Generator

import pandas as pd

from config import (
    CONFIG,
    ECONOMIC_KEYWORDS,
    ALL_LANGUAGES,
    DatasetSource,
    LanguageCode,
)
from utils import (
    Checkpointer,
    ProgressTracker,
    deduplicate_by_hash,
    ensure_dirs,
    extract_year_month,
    match_keywords,
    parse_date_flexible,
    setup_logger,
    text_hash,
)


# ── Main loader dispatch ───────────────────────────────────────────────

def load_language(
    lang: LanguageCode,
    cfg=CONFIG,
) -> pd.DataFrame:
    """Load, filter, and save economic articles for one language.

    This is the main entry point. Called once per language by pipeline.py.
    Supports checkpoint/resume for unstable internet connections.
    """
    source = cfg.sources[lang]
    logger = setup_logger(
        f"loader_{lang}",
        cfg.reports_dir / f"logs/{lang}_load.log",
    )

    cp = Checkpointer(cfg.checkpoint_dir / f"{lang}_progress.json")

    # Resume from last checkpoint
    start_from = cp.resume()
    if start_from >= source.max_articles:
        logger.info(f"{lang.upper()}: Already completed ({start_from} articles). Skipping.")
        return _load_existing(lang, cfg)

    logger.info(
        f"Loading {lang.upper()} | "
        f"source={source.source_type} | "
        f"target={source.max_articles} articles | "
        f"resuming from index={start_from}"
    )

    # Route to appropriate loader
    if source.source_type == "huggingface":
        articles = _load_huggingface_stream(source, start_from)
    elif source.source_type == "varta_json":
        articles = _load_varta_raw(source, start_from)
    elif source.source_type == "local_jsonl":
        articles = _load_local_jsonl(source, start_from)
    else:
        raise ValueError(f"Unknown source type: {source.source_type}")

    # Process articles: filter → clean → collect
    keywords = ECONOMIC_KEYWORDS.get(lang, [])
    logger.info(f"{lang.upper()}: Economic keywords configured: {len(keywords)}")

    records = []
    tracker = ProgressTracker(source.max_articles, desc=lang.upper())

    for i, article in enumerate(articles):
        if i < start_from:
            continue
        if len(records) >= source.max_articles:
            break

        tracker.step()

        # Extract fields with schema-aware fallbacks
        text = _get_text(article, source.text_columns)
        headline = _get_field(article, source.headline_column, optional=True)
        date_raw = _get_field(article, source.date_column, optional=True)
        category = _get_field(article, source.category_column, optional=True)

        if not text or len(text.strip()) < 20:
            continue  # skip empty/too-short articles

        # Keyword filter
        is_econ, matched_kws = match_keywords(text, keywords, headline)
        if not is_econ:
            continue

        # Parse date (handle Bangla script dates specially)
        date = _parse_date(date_raw, lang, source.date_format)

        # Build record
        record = {
            "article_id": f"{lang}_{text_hash(text)}",
            "dataset_source": source.hf_path or str(source.local_path),
            "headline": (headline or "").strip(),
            "text": text.strip(),
            "text_hash": text_hash(text),
            "publication_date": date.isoformat() if date and not pd.isna(date) else "",
            "year_month": extract_year_month(date),
            "category_original": (category or "").strip() if category else "",
            "category_harmonised": "",
            "language": lang,
            "language_iso": lang,
            "country": source.country,
            "language_family": source.language_family,
            "economic_region": source.economic_region,
            "economic_relevance": 1,
            "economic_seed_labels": json.dumps(matched_kws, ensure_ascii=False),
        }
        records.append(record)

        # Checkpoint
        if len(records) % cfg.checkpoint_interval == 0:
            cp.save(start_from + len(records), {"records_collected": len(records)})
            logger.info(f"  checkpoint: {len(records)} economic articles collected")

    # Done
    cp.clear()
    scanned = tracker.current
    logger.info(
        f"{lang.upper()}: Done — {len(records)} economic articles "
        f"from {scanned} scanned ({len(records)/max(scanned,1)*100:.1f}%)"
    )

    if not records:
        logger.warning(f"{lang.upper()}: No economic articles found!")
        return pd.DataFrame()

    df = pd.DataFrame(records)

    # Deduplicate
    df, dupes = deduplicate_by_hash(df)
    if dupes:
        logger.info(f"{lang.upper()}: Removed {dupes} duplicates ({len(df)} remaining)")

    # Save per-language output
    output_path = cfg.processed_dir / f"{lang}_economic.parquet"
    ensure_dirs(output_path.parent)
    df.to_parquet(output_path, index=False)
    logger.info(f"{lang.upper()}: Saved {len(df)} articles to {output_path}")

    return df


# ── HuggingFace streaming loader ───────────────────────────────────────

def _load_huggingface_stream(
    source: DatasetSource,
    skip: int = 0,
) -> Generator[dict[str, Any], None, None]:
    """Stream articles from HuggingFace datasets library.

    Special-cases rahular/varta which requires raw JSON loading
    (the datasets library fails on its nested ``reactions`` column).
    """
    # ── Varta: raw JSON shard loading ──
    if source.hf_path == "rahular/varta":
        yield from _load_varta_raw(source, skip)
        return

    # ── Standard HuggingFace datasets streaming ──
    try:
        from datasets import load_dataset
    except ImportError:
        raise ImportError(
            "datasets library required for HuggingFace streaming. "
            "Install: pip install datasets"
        )

    config = source.hf_config or None  # pass None for datasets without configs
    ds = load_dataset(
        source.hf_path,
        config,
        split=source.hf_split,
        streaming=True,
    )

    for i, item in enumerate(ds):
        if i < skip:
            continue
        yield dict(item)


# ── Varta raw JSON shard loader ──────────────────────────────────────

_VARTA_LANG_MAP: dict[str, str] = {
    "hi": "hi",
    "ur": "ur",
}


def _load_varta_raw(
    source: DatasetSource,
    skip: int = 0,
) -> Generator[dict[str, Any], None, None]:
    """Stream Varta articles from raw JSON shards on HuggingFace Hub.

    Loads line-delimited JSON files from the ``resolve`` endpoint
    (bypasses the Git LFS pointer issue with ``raw``).

    Shard naming: ``{split}_{lang}_shard_{NN}.json``
    Example: ``train_hi_shard_01.json`` (Hindi has 15 shards, Urdu has 1).

    Each article is filtered by ``langCode`` to ensure language purity.
    """
    import requests

    varta_lang = _VARTA_LANG_MAP.get(source.lang, source.lang)

    idx = 0
    base_url = (
        "https://huggingface.co/datasets/rahular/varta/resolve/main"
        f"/{source.hf_split}"
    )

    for shard_num in range(1, 51):  # probe up to 50 shards
        shard_name = f"{source.hf_split}_{varta_lang}_shard_{shard_num:02d}.json"
        url = f"{base_url}/{shard_name}"

        try:
            resp = requests.get(url, stream=True, timeout=30)
        except Exception:
            break  # network error -> stop probing

        if resp.status_code == 404:
            break  # no more shards
        if resp.status_code != 200:
            continue  # skip this shard

        for line_bytes in resp.iter_lines(decode_unicode=True):
            if not line_bytes:
                continue
            line = line_bytes.strip()
            if not line:
                continue
            try:
                article = json.loads(line)
            except json.JSONDecodeError:
                continue

            # Safety filter: Varta sometimes mixes languages per shard
            if article.get("langCode") != varta_lang:
                continue

            if idx < skip:
                idx += 1
                continue
            idx += 1
            yield article

    if idx == 0 and skip == 0:
        import logging
        logging.getLogger(f"loader_{source.lang}").warning(
            f"No Varta shards found for {source.lang} at {base_url}/"
        )


# ── Local JSONL loader ────────────────────────────────────────────────

def _load_local_jsonl(
    source: DatasetSource,
    skip: int = 0,
) -> Generator[dict[str, Any], None, None]:
    """Load articles from local JSONL files (e.g., existing Bangla corpus)."""
    path = Path(source.local_path)
    if not path.exists():
        raise FileNotFoundError(f"Local path not found: {path}")

    # Collect all .jsonl files
    jsonl_files = sorted(path.glob("*.jsonl"))
    if not jsonl_files:
        raise FileNotFoundError(f"No JSONL files found in {path}")

    idx = 0
    for filepath in jsonl_files:
        with open(filepath, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    article = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if idx < skip:
                    idx += 1
                    continue
                idx += 1
                yield article


# ── Field extraction helpers ────────────────────────────────────────────

def _get_text(article: dict[str, Any], columns: tuple[str, ...]) -> str:
    """Try multiple column names to find article text.

    Handles both string columns and list-of-strings columns
    (e.g. BalitaNLP stores paragraphs as ``list[string]``).
    """
    for col in columns:
        val = article.get(col)
        if val is None:
            continue
        # List-of-strings (e.g. BalitaNLP ``body``)
        if isinstance(val, list):
            joined = " ".join(str(s) for s in val if s).strip()
            if len(joined) > 10:
                return joined
        # Regular string
        if isinstance(val, str) and len(val.strip()) > 10:
            return val
    # Fallback: join longest string values
    parts = []
    for v in article.values():
        if isinstance(v, str) and len(v) > 50:
            parts.append(v)
        elif isinstance(v, list):
            joined = " ".join(str(s) for s in v if s)
            if len(joined) > 50:
                parts.append(joined)
    return " ".join(parts) if parts else ""


def _get_field(article: dict[str, Any], column: str, optional: bool = False) -> str:
    """Get a field from article dict by column name, with fallback.

    Handles list values (e.g. Varta ``tags`` is ``list[str]``)
    by joining with ``", "``.
    """
    if not column:
        return ""
    val = article.get(column)
    if val is None:
        return ""
    if isinstance(val, list):
        return ", ".join(str(s) for s in val if s)
    return str(val)


# ── Date parsing with Bangla script support ────────────────────────────

# Bangla month names and digits mapping
BANGLA_MONTHS = {
    "জানুয়ারি": "01", "ফেব্রুয়ারি": "02", "মার্চ": "03",
    "এপ্রিল": "04", "মে": "05", "জুন": "06",
    "জুলাই": "07", "আগস্ট": "08", "সেপ্টেম্বর": "09",
    "অক্টোবর": "10", "নভেম্বর": "11", "ডিসেম্বর": "12",
}

BANGLA_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _parse_date(date_raw: str | int | float, lang: str, date_format: str = "auto") -> pd.Timestamp | None:
    """Parse date string, with special handling for Bangla script dates and Unix ms.

    Args:
        date_raw: Raw date value (string, or int/float for Unix ms timestamps).
        lang: Language code (for Bangla script special handling).
        date_format: ``"auto"`` for flexible parsing, ``"unix_ms"`` for
                     Unix millisecond timestamps (``int64`` / ``float``).
    """
    if date_raw is None or (isinstance(date_raw, str) and not date_raw.strip()):
        return None

    # Unix milliseconds (Varta: publication_date is int64)
    if date_format == "unix_ms" or isinstance(date_raw, (int, float)):
        try:
            val = int(date_raw) if not isinstance(date_raw, (int, float)) else date_raw
            return pd.Timestamp(val, unit='ms')
        except (ValueError, TypeError, OverflowError):
            pass  # fall through to string parsing

    # Ensure string for remaining parsers
    if not isinstance(date_raw, str):
        date_raw = str(date_raw)
    date_raw = date_raw.strip()
    if not date_raw:
        return None

    # Handle Bangla date format: text in Bengali script
    if lang == "bn" and re.search(r'[\u0980-\u09FF]', date_raw):
        return _parse_bangla_date(date_raw)

    # Standard parsing
    return parse_date_flexible(date_raw)


def _parse_bangla_date(date_str: str) -> pd.Timestamp | None:
    """Parse Bangla script dates from 9 Bangla newspapers with diverse formats.

    Handles:
      - "প্রকাশ : ১৮ মার্চ ২০২১, ২০:৩৫"          (time last)
      - "২৫ নভেম্বর ২০১৫, ১৮:৪১"                    (no prefix)
      - "১২ ফেব্রুয়ারি ২০২৩, ০৭:১৯ এএম | ..."      (AM/PM + update)
      - "প্রকাশিত: ১৬:০০, ২৪ এপ্রিল ২০২২"          (time first)
      - "(১ বছর আগে) ১৬ এপ্রিল ২০২২, শনিবার ..."    (relative prefix)
      - "প্রকাশ: ৩০ সেপ্টেম্বর ২০১৯ | ১২:১০"        (pipe separator)
      - "১৯ এপ্রিল ২০২২, মঙ্গলবার"                  (weekday, no time)
    """
    # Strip relative time prefix like "(১ বছর আগে)"
    date_str = re.sub(r'^\([^)]*\)\s*', '', date_str).strip()

    # Strip known Bangla text prefixes (NOT general text-before-colon, which breaks times)
    date_str = re.sub(r'^(প্রকাশ\s*[:.]*\s*|প্রকাশিত\s*[:.]*\s*)', '', date_str).strip()

    # Remove update suffix: "| আপডেট: ..." or "আপডেট: ..."
    date_str = re.split(r'আপডেট', date_str.split("|")[0].strip())[0].strip()

    # Remove AM/PM markers
    date_str = re.sub(r'(এএম|পিএম|AM|PM)', '', date_str, flags=re.IGNORECASE).strip()

    # Replace Bangla digits with Arabic digits
    date_str = date_str.translate(BANGLA_DIGITS)

    # Try to find which part contains a Bangla month name (the real date part)
    date_part = date_str
    has_month = any(bn_m in date_str for bn_m in BANGLA_MONTHS)

    if has_month:
        # The date part is the one with the month name
        # Split by comma and find the segment with a month name
        segments = [s.strip() for s in date_str.split(",")]
        month_segments = [s for s in segments if any(bn_m in s for bn_m in BANGLA_MONTHS)]
        if month_segments:
            date_part = month_segments[0]
        # Also check pipe-separated parts
        if "|" in date_part:
            pipe_parts = [s.strip() for s in date_part.split("|")]
            month_pipe = [s for s in pipe_parts if any(bn_m in s for bn_m in BANGLA_MONTHS)]
            if month_pipe:
                date_part = month_pipe[0]
    else:
        # No Bangla month — try ISO date parsing via standard parser
        return parse_date_flexible(date_part)

    # Replace Bangla month name with numeric month
    for bn_month, en_month in BANGLA_MONTHS.items():
        if bn_month in date_part:
            date_part = date_part.replace(bn_month, en_month)
            break

    # Remove any remaining non-date text (like weekdays: মঙ্গলবার, শনিবার)
    date_part = re.sub(r'[^\d\s/-]', '', date_part).strip()

    # Now date_part should be like "18 04 2022" or "18/04/2022"
    # Try various orderings
    patterns = [
        r'(\d{1,2})\s+(\d{1,2})\s+(\d{4})',  # DD MM YYYY
        r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})',  # DD/MM/YYYY or D-M-Y
        r'(\d{4})\s+(\d{1,2})\s+(\d{1,2})',   # YYYY MM DD
    ]
    for pat in patterns:
        m = re.search(pat, date_part.strip())
        if m:
            groups = m.groups()
            if len(groups[0]) == 4:
                # YYYY MM DD
                y, mo, d = groups
            else:
                # DD MM YYYY — Bangla dates are DD MM YYYY
                d, mo, y = groups
            try:
                return pd.Timestamp(f"{y}-{mo}-{d}")
            except (ValueError, TypeError):
                pass

    # Final fallback to flexible parser
    return parse_date_flexible(date_part)


# ── Load existing output ───────────────────────────────────────────────

def _load_existing(lang: LanguageCode, cfg=CONFIG) -> pd.DataFrame:
    """Load previously saved parquet file if it exists."""
    path = cfg.processed_dir / f"{lang}_economic.parquet"
    if path.exists():
        try:
            return pd.read_parquet(path)
        except Exception:
            return pd.DataFrame()
    return pd.DataFrame()


# ── Temporal sync ──────────────────────────────────────────────────────

def build_temporal_index(
    dataframes: dict[LanguageCode, pd.DataFrame],
    cfg=CONFIG,
) -> pd.DataFrame:
    """Combine per-language data into a temporally-synced cross-lingual index.

    Each row = one language × one year_month.
    Columns: language, year_month, n_articles, share_economic, ...
    """
    records = []

    for lang, df in dataframes.items():
        if df.empty:
            continue

        # Ensure year_month column
        if "year_month" not in df.columns:
            df["year_month"] = df["publication_date"].apply(
                lambda d: extract_year_month(parse_date_flexible(d))
            )

        # Filter out unknown dates
        df_known = df[df["year_month"] != "unknown"].copy()
        if df_known.empty:
            continue

        # Group by year_month
        grouped = df_known.groupby("year_month").agg(
            n_articles=("text", "count"),
            n_economic=("economic_relevance", "sum"),
        ).reset_index()

        grouped["language"] = lang
        grouped["country"] = cfg.sources[lang].country
        grouped["language_family"] = cfg.sources[lang].language_family
        grouped["economic_region"] = cfg.sources[lang].economic_region
        grouped["share_economic"] = grouped["n_economic"] / grouped["n_articles"]

        records.append(grouped)

    if not records:
        return pd.DataFrame()

    combined = pd.concat(records, ignore_index=True, sort=False)
    combined = combined.sort_values(["year_month", "language"]).reset_index(drop=True)

    # Filter low-count months
    combined = combined[combined["n_articles"] >= cfg.min_articles_per_month]

    return combined


# ── Dataset card generation ────────────────────────────────────────────

def generate_dataset_card(
    per_language: dict[LanguageCode, pd.DataFrame],
    temporal_index: pd.DataFrame,
    cfg=CONFIG,
) -> dict[str, Any]:
    """Generate statistics for the dataset paper."""
    card = {
        "pipeline_version": "beni-multilingual-v0.1",
        "generated_at": pd.Timestamp.utcnow().isoformat(),
        "total_languages": len(per_language),
        "languages_processed": [
            {
                "lang": lang,
                "country": cfg.sources[lang].country,
                "language_family": cfg.sources[lang].language_family,
                "economic_region": cfg.sources[lang].economic_region,
                "n_total": len(df),
                "n_economic": int(df["economic_relevance"].sum()) if "economic_relevance" in df.columns else 0,
                "temporal_range": (
                    f"{df['year_month'].min()} to {df['year_month'].max()}"
                    if "year_month" in df.columns and not df.empty
                    else "N/A"
                ),
                "duplicates_removed": 0,
            }
            for lang, df in per_language.items() if not df.empty
        ],
        "temporal_index": {
            "n_rows": len(temporal_index),
            "n_languages": temporal_index["language"].nunique() if not temporal_index.empty else 0,
            "date_range": (
                f"{temporal_index['year_month'].min()} to {temporal_index['year_month'].max()}"
                if not temporal_index.empty
                else "N/A"
            ),
            "total_article_observations": int(temporal_index["n_articles"].sum()) if not temporal_index.empty else 0,
        },
        "economic_keywords_per_language": {
            lang: len(ECONOMIC_KEYWORDS.get(lang, []))
            for lang in ALL_LANGUAGES
        },
    }
    return card
