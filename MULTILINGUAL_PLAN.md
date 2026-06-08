# BENI Multilingual Extension: Plan

## Data Paper: "Building Cross-Lingual Economic Narrative Indices from 10 Emerging Economies"

### Thesis

> Economic narrative indices work in one language (Bangla/BENI). We show they work in **10 languages** across **5 language families** — and provide the first temporally-synced, cross-lingual economic news dataset.

### Contribution

| Layer | Contribution | Evidence |
|-------|-------------|----------|
| **T1: Resource** | Temporally-synced economic news corpus across 10 languages spanning 2010–2026 | ~500K filtered economic articles per language, aligned by year-month |
| **T2: Benchmark** | Cross-lingual economic relevance classification benchmark | Same model evaluated across 10 languages with language-specific keywords |
| **T3: Methodology** | Replicable pipeline for low-resource language economic data | Streaming + checkpointing + keyword translation workflow (works on any laptop) |
| **T4: Analysis** | Cross-country comparison of economic narrative structure | When do countries talk about inflation? Seasonality, event-driven vs. chronic |

### Country Set (5 Regional + 5 Low-Resource)

| # | Country | Language | Family | Speakers | GDP Rank | Dataset | License |
|---|---------|----------|--------|----------|----------|---------|---------|
| 1 | Bangladesh | Bangla | Indo-Aryan | 265M | 33 | Potrika + BENI | CC BY 4.0 |
| 2 | India | Hindi | Indo-Aryan | 600M | 5 | Varta | CC BY 4.0 |
| 3 | Turkey | Turkish | Turkic | 85M | 17 | Havadis | CC BY-SA 4.0 |
| 4 | Indonesia | Indonesian | Austronesian | 275M | 16 | ID News 2018 | CC BY-SA 4.0 |
| 5 | Brazil | Portuguese | Romance | 215M | 9 | Folha + G1 | CC BY 4.0 |
| 6 | Egypt | Arabic | Semitic | 110M | 33 | AraNPCC subset | Research |
| 7 | Vietnam | Vietnamese | Austroasiatic | 100M | 35 | BinhvQ News | MIT |
| 8 | Philippines | Filipino | Austronesian | 90M | 32 | BalitaNLP | Research |
| 9 | Kenya | Swahili | Niger-Congo | 65M | 66 | Swahili Corpus | Research |
| 10 | Pakistan | Urdu | Indo-Aryan | 230M | 42 | Varta (Urdu) | CC BY 4.0 |

### Language Families Represented

```
Indo-Aryan    (Bangla, Hindi, Urdu)      ← 3 languages, 3 countries
Austronesian  (Indonesian, Filipino)     ← 2 languages, 2 countries
Turkic        (Turkish)                  ← 1 language
Romance       (Portuguese)               ← 1 language
Semitic       (Arabic)                   ← 1 language
Austroasiatic (Vietnamese)               ← 1 language
Niger-Congo   (Swahili)                  ← 1 language
```

### Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                   10-LANGUAGE BENI PIPELINE                         │
└─────────────────────────────────────────────────────────────────────┘
                                    │
     ┌──────────────────────────────┼──────────────────────────────┐
     │         │         │         │         │         │         │
     ▼         ▼         ▼         ▼         ▼         ▼         ▼
   Bangla    Hindi    Turkish  Indonesian Portuguese  Arabic   ... (10)
     │         │         │         │         │         │
     │   Stream / Load with checkpoint & resume                    │
     │                                                             │
     ▼                                                             ▼
  ┌─────────────────────────────────────────────────────────────────┐
  │  Stage 1: Fast Keyword Filter                                  │
  │  ───────────────────────────                                    │
  │  Per-language keyword list (translated from BENI keywords)      │
  │  → label: economic_relevance (binary)                          │
  │  → retains: headline, text, date, source                       │
  │  → checkpoint: every 5,000 articles                            │
  └─────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
  ┌─────────────────────────────────────────────────────────────────┐
  │  Stage 2: Clean & Normalize                                    │
  │  ───────────────────────────                                    │
  │  → Deduplicate by text hash                                    │
  │  → Parse dates to ISO format                                   │
  │  → Normalize whitespace / encoding                             │
  │  → Add language_iso, country, language_family                  │
  └─────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
  ┌─────────────────────────────────────────────────────────────────┐
  │  Stage 3: Temporal Sync                                         │
  │  ────────────────────                                           │
  │  → Extract year_month from publication_date                     │
  │  → Group by language × year_month                               │
  │  → Count: N_articles, N_economic, share_economic                │
  │  → Fill missing months with 0                                   │
  │  → Align all languages to common date grid                     │
  └─────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
  ┌─────────────────────────────────────────────────────────────────┐
  │  Stage 4: Combine & Export                                      │
  │  ──────────────────────                                         │
  │  Output files:                                                  │
  │  ├── data/processed/{lang}_economic.parquet       (per language) │
  │  ├── data/processed/cross_lingual_index.parquet   (combined)    │
  │  ├── data/processed/cross_lingual_index.csv       (human readable)│
  │  └── data/reports/dataset_card.json               (paper stats)  │
  └─────────────────────────────────────────────────────────────────┘
```

### Minimal Hardware Requirements

The pipeline is designed for a laptop with unstable internet:

| Resource | Requirement | Why |
|----------|------------|-----|
| **RAM** | 4 GB minimum | Streaming processes one article at a time |
| **Disk** | 5 GB minimum | Only stores the final filtered dataset (~5.8 KB/article) |
| **Internet** | Any connection | Checkpointing means interrupted downloads resume at the last saved article |
| **GPU** | Not required | Keyword filtering is CPU-only; optional LLM classification needs GPU |

### Economic Keywords (Per Language)

The BENI v1 Bangla keyword list (30 terms covering: inflation, currency, reserves, central bank, interest rates, trade, remittances, GDP, employment) is translated into each language:

```python
# Example pattern — applied to all 10 languages
ECONOMIC_KEYWORDS = {
    "bn": ["অর্থনীতি", "মুদ্রাস্ফীতি", "ডলার", "বাংলাদেশ ব্যাংক", ...],  # Bangla (existing)
    "hi": ["अर्थव्यवस्था", "मुद्रास्फीति", "डॉलर", "भारतीय रिज़र्व बैंक", ...],  # Hindi
    "tr": ["ekonomi", "enflasyon", "dolar", "merkez bankası", ...],  # Turkish
    "id": ["ekonomi", "inflasi", "dolar", "bank sentral", ...],  # Indonesian
    "pt": ["economia", "inflação", "dólar", "banco central", ...],  # Portuguese
    "ar": ["اقتصاد", "تضخم", "دولار", "البنك المركزي", ...],  # Arabic
    "vi": ["kinh tế", "lạm phát", "đô la", "ngân hàng trung ương", ...],  # Vietnamese
    "tl": ["ekonomiya", "implasyon", "dolyar", "bangko sentral", ...],  # Filipino
    "sw": ["uchumi", "mfumuko wa bei", "dola", "benki kuu", ...],  # Swahili
    "ur": ["معیشت", "افراط زر", "ڈالر", "سٹیٹ بینک", ...],  # Urdu
}
```

### Data Sourcing Strategy

| Language | Access Method | Streaming | Download Size (filtered) |
|----------|--------------|-----------|--------------------------|
| Bangla | Local files (existing) | N/A | Already processed |
| Hindi | HuggingFace `rahular/varta` | ✅ Yes | ~800 MB (100K filtered) |
| Turkish | HuggingFace `turkish-nlp-suite/Havadis` | ✅ Yes | ~500 MB |
| Indonesian | HuggingFace `indonesian-nlp/id_newspapers_2018` | ⚠️ Needs local download | ~400 MB |
| Portuguese | HuggingFace + Kaggle datasets | ✅ Yes (some) | ~500 MB |
| Arabic | HuggingFace + GitHub | ❌ Git clone | ~300 MB (Egypt subset) |
| Vietnamese | HuggingFace `bkai-foundation-models/BKAINewsCorpus` | ✅ Yes | ~800 MB |
| Filipino | HuggingFace `LanceBunag/BalitaNLP` | ✅ Yes | ~200 MB |
| Swahili | HuggingFace `ngusadeep/Swahili-Corpus-Dataset` | ✅ Yes | ~500 MB |
| Urdu | HuggingFace `rahular/varta` | ✅ Yes | ~200 MB |

### Dataset Schema (Extended from BENI v1)

```yaml
article_id: str              # unique: {lang}_{source}_{hash[:12]}
dataset_source: str          # "varta", "havadis", "id_newspapers_2018", ...
source_file: str             # original file path
newspaper: str               # newspaper name (where available)
publication_date: date       # ISO date
year_month: str              # "2014-06" — alignment key
category_original: str       # original category label from source
category_harmonised: str     # mapped to common taxonomy if available
headline: str                # article headline
text: str                    # full article text
text_clean: str              # normalized text
language: str                # language name
language_iso: str            # ISO 639-1 code (bn, hi, tr, id, pt, ar, vi, tl, sw, ur)
country: str                 # ISO 3166-1 alpha-2
language_family: str         # "Indo-Aryan", "Turkic", etc.
economic_region: str         # "South Asia", "LATAM", "SE Asia", "MENA", "Africa"
economic_relevance: int      # 0/1 from keyword filter
text_hash: str               # SHA-256 for dedup
economic_seed_labels: str    # which keywords matched (JSON list)
model_version: str           # pipeline version tag
```

### Paper Structure

| Section | Content | Est. Pages |
|---------|---------|------------|
| 1. Introduction | Text-as-data gap in non-English, 10-country motivation, preview | 2 |
| 2. Related Work | Cross-lingual NLP, economic narrative indices, multilingual benchmarks | 1.5 |
| 3. Country & Language Selection | GDP, population, language family diversity, data availability | 1.5 |
| 4. Data Acquisition | Per-language dataset details, licensing, size, temporal coverage | 2 |
| 5. Pipeline | Architecture, streaming, keyword translation, filtering, temporal sync | 2 |
| 6. Dataset Description | Schema, statistics, temporal coverage, language-wise breakdown | 2 |
| 7. Cross-Lingual Analysis | Economic narrative patterns across languages, seasonality, event correlation | 2.5 |
| 8. Benchmarks | Keyword precision/recall, cross-lingual model transfer experiments | 2 |
| 9. Limitations & Ethics | Coverage gaps (Nigeria), bias, use cases | 1 |
| 10. Conclusion | — | 0.5 |

### Target Venues

| Venue | Fit | Notes |
|-------|-----|-------|
| **Language Resources and Evaluation** | Best match for dataset paper | Springer, good reputation |
| **PLOS ONE** | Interdisciplinary, open access | Good fallback |
| **Scientific Data (Nature)** | High-impact dataset paper | Long-shot but ideal |
| **ACL / LREC** | NLP conference dataset track | Fast review cycle |

### Timeline (4 Weeks)

| Week | Tasks |
|------|-------|
| **W1** | Set up pipeline, translate keywords, test streaming on 2-3 languages |
| **W2** | Run all 10 languages, verify filtering quality, fix date issues |
| **W3** | Build temporal sync, run cross-lingual analysis, generate figures |
| **W4** | Write paper, format, submit |

### Key Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Dataset not on HuggingFace | Must download manually without streaming | Use aria2c with resume; all datasets are available publicly |
| Dates not parsed | Temporal sync fails | Multi-format date parser with fallback strategies |
| Keyword quality varies by language | Uneven filtering | Human review of 50 random articles per language for precision |
| Swahili corpus is mixed domain | Low economic article yield | Accept lower yield; report dataset statistics honestly |
