# BENI Global 10

**Project page:** [research.glyphsmith.dev/beni-global-10](https://research.glyphsmith.dev/beni-global-10), part of [Glyphsmith](https://glyphsmith.dev/), the research and engineering practice of Ann Naser Nabil.

A multilingual economic narrative corpus spanning 10 languages across 7 language families and 5 economic regions of the Global South.

| Language | Code | Country | Articles | Keywords |
|----------|------|---------|----------|----------|
| Bangla | bn | Bangladesh | 99,164 | 32 |
| Hindi | hi | India | 11,463 | 28 |
| Turkish | tr | Turkey | 97,111 | 26 |
| Indonesian | id | Indonesia | 10,683 | 26 |
| Portuguese | pt | Brazil | 84,316 | 26 |
| Arabic | ar | Egypt | 96,355 | 25 |
| Vietnamese | vi | Vietnam | 100,000 | 26 |
| Filipino | tl | Philippines | 9,235 | 26 |
| Swahili | sw | Kenya | 7,223 | 26 |
| Urdu | ur | Pakistan | 6,847 | 27 |
| **Total** | | | **522,397** | |

## Dataset

**522,397 economically-relevant articles** filtered from 2.8M raw documents using 25–32 translated keywords per language.

- Per-language Parquet files with schema-normalized columns
- Cross-lingual temporal index (2018–2024, 74 month × language observations)
- Economic seed labels indicating which keywords matched each article
- Streaming + checkpoint-resume pipeline for low-resource environments

### Download

The complete dataset is available as a single 1.4 GB zip:

```bash
# Direct download
wget https://github.com/nabil0x/beni-multilingual/releases/download/v0.1/BENI_GLOBAL_10.zip

# Or using HuggingFace Datasets (coming soon)
# from datasets import load_dataset
# dataset = load_dataset("nabil0x/beni-global-10")
```

## Pipeline

The `pipeline/` directory contains a reproducible data processing pipeline:

```
pipeline/
├── config.py     — Language configuration and keyword lists
├── data.py       — Streaming data loaders for 10 languages
├── utils.py      — Checkpointer, dedup, date parsing
└── pipeline.py   — CLI orchestrator
```

Run with:
```bash
cd pipeline
python pipeline.py --lang bn        # Single language
python pipeline.py --lang all       # All 10 languages (26.7 min)
python pipeline.py --lang tr,id,vi  # Subset
```

Requires Python 3.10+ and packages in `requirements.txt`.

## Paper

The `paper/` directory contains the manuscript LaTeX source:

- `main.tex` — Full paper (ACL style, 11 pages)
- `paper.bib` — BibTeX bibliography
- `figures/` — Generated figures (heatmap, temporal, embedding similarity)
- `improvement_plan.md` — Roadmap from v0.1 to ACL submission

### arXiv

`arxiv_submission.zip` is ready for arXiv submission (self-contained, compiles with `pdflatex`).

```bash
cd arxiv_repo && pdflatex paper.tex
```

## Data Sources

| Language | Source | Type |
|----------|--------|------|
| Bangla | BENI v1 corpus (9 newspapers) | Local JSONL |
| Hindi | Varta (DailyHunt aggregator) | HuggingFace |
| Turkish | Havadis (11 newspapers) | HuggingFace |
| Indonesian | Indonesian News Datasets | HuggingFace |
| Portuguese | Brazilian News Articles | HuggingFace |
| Arabic | Arabic-news | HuggingFace |
| Vietnamese | BKAINewsCorpus | HuggingFace |
| Filipino | BalitaNLP (4 outlets) | HuggingFace |
| Swahili | Swahili News Corpus | HuggingFace |
| Urdu | Varta (DailyHunt aggregator) | HuggingFace |

## Citation

```bibtex
@misc{Nabil2026a,
  author       = {Ann Naser Nabil},
  title        = {{Nabil}'s {BENI} v1.0: A Harmonised {B}angla News Dataset
                  for Economic Narrative Measurement},
  howpublished = {Data file},
  year         = {2026},
}

@misc{Nabil2026b,
  author       = {Ann Naser Nabil},
  title        = {Economic Narrative Indices and Media-Based Sentiment
                  Measures: A Systematic Review of Methodologies,
                  Applications, and Research Gaps (2007--2025)},
  howpublished = {Preprint},
  year         = {2026},
}
```

## License

- Dataset: CC BY-NC-SA 4.0
- Code: MIT
