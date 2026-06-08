#!/usr/bin/env python3
"""Multilingual BENI Pipeline — Main Orchestrator.

Usage:
    python3 pipeline/pipeline.py                          # Run all 10 languages
    python3 pipeline/pipeline.py --languages hi tr vi     # Run specific languages
    python3 pipeline/pipeline.py --lang hi                # Single language
    python3 pipeline/pipeline.py --sample 50000           # 50K per language
    python3 pipeline/pipeline.py --dry-run                # Show what would run

Pipeline stages:
    1. For each language: stream → keyword filter → clean → save (checkpointed)
    2. Build temporally-synced cross-lingual index
    3. Export combined dataset + statistics
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

# Add parent to path so we can import pipeline modules
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import CONFIG, ALL_LANGUAGES, LanguageCode
from data import (
    build_temporal_index,
    generate_dataset_card,
    load_language,
)
from utils import (
    ensure_dirs,
    setup_logger,
    write_json,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="BENI Multilingual Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--languages", "-l",
        nargs="+",
        choices=list(ALL_LANGUAGES),
        default=None,
        help="Languages to process (default: all 10)",
    )
    parser.add_argument(
        "--lang",
        choices=list(ALL_LANGUAGES),
        default=None,
        help="Single language to process",
    )
    parser.add_argument(
        "--sample",
        type=int,
        default=CONFIG.sample_size,
        help=f"Articles per language (default: {CONFIG.sample_size})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be processed without running",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        default=True,
        help="Skip languages that already have output files (default: True)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-process all languages even if output exists",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Determine which languages to process
    if args.lang:
        languages = [args.lang]
    elif args.languages:
        languages = args.languages
    else:
        languages = list(ALL_LANGUAGES)

    # Update sample size
    CONFIG.sample_size = args.sample

    # Setup
    logger = setup_logger("pipeline", CONFIG.reports_dir / "logs/pipeline.log")
    ensure_dirs(CONFIG.processed_dir, CONFIG.reports_dir, CONFIG.checkpoint_dir)

    logger.info("=" * 60)
    logger.info("BENI Multilingual Pipeline v0.1")
    logger.info(f"Languages: {', '.join(languages)}")
    logger.info(f"Sample: {args.sample} articles per language")
    logger.info(f"Output: {CONFIG.processed_dir}")
    logger.info("=" * 60)

    if args.dry_run:
        logger.info("DRY RUN — would process:")
        for lang in languages:
            src = CONFIG.sources[lang]
            out = CONFIG.processed_dir / f"{lang}_economic.parquet"
            existing = " (EXISTS)" if out.exists() else ""
            logger.info(
                f"  {lang.upper():4} | {src.source_type:12} | "
                f"{src.hf_path or src.local_path} | → {out.name}{existing}"
            )
        return

    # ── Stage 1: Per-language processing ──────────────────────────────
    per_language = {}
    start_time = time.time()

    for lang in languages:
        out_path = CONFIG.processed_dir / f"{lang}_economic.parquet"

        if out_path.exists() and args.skip_existing and not args.force:
            logger.info(f"\n{'─'*60}")
            logger.info(f"{lang.upper()}: Output exists, loading cached (use --force to re-process)")
            per_language[lang] = pd.read_parquet(out_path)
            continue

        logger.info(f"\n{'─'*60}")
        logger.info(f"{lang.upper()}: Starting...")
        logger.info(f"{'─'*60}")

        try:
            df = load_language(lang)
            per_language[lang] = df
            logger.info(f"{lang.upper()}: ✓ {len(df)} economic articles")
        except Exception as e:
            logger.error(f"{lang.upper()}: ✗ FAILED — {e}")
            per_language[lang] = pd.DataFrame()
            continue

    elapsed = time.time() - start_time
    logger.info(f"\n{'='*60}")
    logger.info(f"Stage 1 complete: {elapsed:.1f}s ({elapsed/60:.1f}m)")

    # ── Stage 2: Temporal sync ────────────────────────────────────────
    logger.info(f"\n{'='*60}")
    logger.info("Stage 2: Building temporally-synced cross-lingual index...")
    logger.info(f"{'='*60}")

    temporal_index = build_temporal_index(per_language)
    if not temporal_index.empty:
        ti_path = CONFIG.processed_dir / "cross_lingual_index.parquet"
        temporal_index.to_parquet(ti_path, index=False)
        logger.info(f"  Temporal index: {len(temporal_index)} rows")
        logger.info(f"  Languages: {temporal_index['language'].nunique()}")
        logger.info(f"  Date range: {temporal_index['year_month'].min()} to {temporal_index['year_month'].max()}")
        logger.info(f"  Saved to: {ti_path}")

        # Also export CSV for easy inspection
        ti_csv = CONFIG.processed_dir / "cross_lingual_index.csv"
        temporal_index.to_csv(ti_csv, index=False)
        logger.info(f"  CSV: {ti_csv}")
    else:
        logger.warning("  Temporal index is empty — no data to combine")

    # ── Stage 3: Dataset card ──────────────────────────────────────────
    logger.info(f"\n{'='*60}")
    logger.info("Stage 3: Generating dataset card...")
    logger.info(f"{'='*60}")

    card = generate_dataset_card(per_language, temporal_index)
    card_path = CONFIG.reports_dir / "dataset_card.json"
    write_json(card, card_path)
    logger.info(f"  Dataset card: {card_path}")

    # Print summary
    logger.info(f"\n{'='*60}")
    logger.info("SUMMARY")
    logger.info(f"{'='*60}")
    total_articles = sum(len(df) for df in per_language.values())
    logger.info(f"  Total economic articles: {total_articles:,}")
    for lang, df in per_language.items():
        if not df.empty:
            logger.info(f"    {lang.upper()}: {len(df):>6,} articles")
        else:
            logger.info(f"    {lang.upper()}: --- (no data)")
    logger.info(f"  Pipeline time: {elapsed:.1f}s ({elapsed/60:.1f}m)")
    logger.info("Done.")


if __name__ == "__main__":
    main()
