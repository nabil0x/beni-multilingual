# BENI Global 10: Further Improvement Plan

## 1. Current State Assessment (v0.1)

### 1.1 Dataset Summary

The BENI Global 10 v0.1 dataset was generated on 2026-06-08/09 via a streaming keyword-filter pipeline. It samples up to 100,000 articles per language from publicly available news corpora, filters for economic relevance using translated keyword lists, deduplicates by text hash, and exports per-language Parquet files plus a combined temporal index.

| Metric | Value |
|--------|-------|
| Total economic articles | 522,397 |
| Languages | 10 (5 language families, 7 economic regions) |
| Pipeline runtime | 26.7 minutes (CPU-only, streaming) |
| Storage | ~1.6 GB (Parquet), ~1.4 GB (zip) |
| Keyword lists | 25-32 per language |
| Deduplication | SHA-256 text hash per language |

### 1.2 Per-Language Breakdown

| Lang | Country | Source | Articles | Match Rate | Source Size | Dates? | Source Type |
|------|---------|--------|----------|------------|-------------|--------|-------------|
| bn | Bangladesh | Local JSONL (BENI v1 corpus, 9 newspapers) | 99,164 | 14.1% (709K scanned) | 2.2M raw | 58K dated (2018-05 to 2024) | News (BENI v1) |
| hi | India | Varta (DailyHunt aggregator) | 11,463 | ~5.7% (200K scanned) | ~3-5M | None parsed | Wikipedia |
| tr | Turkey | Havadis (11 newspapers) | 97,111 | 37.9% (264K scanned) | 744K total | None parsed | News |
| id | Indonesia | Indonesian News Datasets (CNN, Tempo, etc.) | 10,683 | ~10.7% (100K scanned) | ~500K | 10K dated (2023-03 to 2023-04) | News |
| pt | Brazil | Brazilian News Articles (Folha de S.Paulo) | 84,316 | ~84.3% (100K scanned) | 352K | None parsed | Wikipedia |
| ar | Egypt | Arabic-news | 96,355 | ~96.4% (100K scanned) | 589K | None parsed | News |
| vi | Vietnam | BKAINewsCorpus | 100,000 | 100% (100K scanned) | 16.8M | None parsed | News |
| tl | Philippines | BalitaNLP (4 major outlets) | 9,235 | ~9.2% (100K scanned) | 352K | None parsed | Wikipedia |
| sw | Kenya | Swahili News Corpus | 7,223 | ~7.2% (100K scanned) | ~500K | None parsed | News |
| ur | Pakistan | Varta (DailyHunt aggregator) | 6,847 | 3.4% (200K scanned) | ~1M | None parsed | Wikipedia |

### 1.3 Temporal Coverage

The temporal index currently contains only **2 languages** with parseable dates:

| Language | Dated Articles | Date Range | Temporal Resolution |
|----------|---------------|------------|-------------------|
| Bangla (bn) | ~58,000 | 2018-05 to 2024 | Monthly (has gaps) |
| Indonesian (id) | ~10,683 | 2023-03 to 2023-04 | Only 2 months |

The temporal index has 74 rows (language-month observations) covering 68,994 article-month counts. All 8 other languages produce `publication_date=""` and `year_month="unknown"` for every article, making them invisible to the temporal index.

### 1.4 Keyword Filtering

Keyword lists range from 25 (Arabic) to 32 (Bangla) terms. They were translated from the original BENI v1 Bangla economic keyword list using native speakers and bilingual dictionaries. The lists cover 10 semantic categories: inflation, currency, reserves, central bank, interest rates, banking, investment, trade/fiscal, GDP/employment, and financial markets.

Match rates vary dramatically:
- **High match** (37.9-100%): tr (37.9%), vi (100%), ar (96.4%), pt (84.3%)
  - These likely include many false positives. A 100% match rate (VI) means either the corpus is pre-filtered to news and the keywords are extremely broad, or the keyword set is too permissive for Vietnamese.
- **Medium match** (9-15%): bn (14.1%), id (10.7%), tl (9.2%)
  - These look reasonable for news corpora with general keyword filtering.
- **Low match** (3.4-7.2%): hi (5.7%), sw (7.2%), ur (3.4%)
  - These suggest the keyword lists may not cover domain-specific terms well, or the source corpora are heavily skewed toward non-economic content.

### 1.5 Pipeline Maturity

The pipeline (v0.1) implements:
- Streaming HuggingFace dataset loading with checkpoint/resume
- Keyword-based economic relevance filtering (CPU-only)
- Flexible date parsing with Bangla-script support
- Deduplication via text hashing
- Temporal index construction (year-month aggregation)
- Dataset card generation

The pipeline does **not** yet implement:
- Precision/recall validation of keyword filtering
- LLM-based economic relevance classification
- Cross-lingual model transfer
- Inter-annotator agreement measurement
- Any form of temporal analysis

---

## 2. Critical Gaps (Must Fix for ACL)

### 2.1 Date Coverage (Priority: HIGH)

**Current problem:** 8 of 10 languages have NO usable date metadata. Even for the 2 that do:
- Bangla: Only ~58K of 99K dated articles (some sources within the Bangla News Database lack Time column data)
- Indonesian: Only 2 months of coverage (March-April 2023), insufficient for any meaningful time-series analysis

The remaining 8 languages have date columns either unconfigured or unpresent in their source datasets:
- **Havadis (tr):** Date column not specified in pipeline config. Articles may have publication dates embedded in metadata fields not currently mapped. The Havadis dataset documentation should be checked for date fields.
- **Arabic-news (ar):** No date column configured. Dataset may have no dates at all.
- **BKAINewsCorpus (vi):** Has a `publish` column configured but temporal_range shows "unknown". Need to investigate whether the date format is incompatible with the parser.
- **Swahili News (sw):** No date column. The swahili_news HF dataset is a mixed-domain text corpus without temporal metadata.
- **Brazilian News (pt):** Has a `date` column configured but parsing fails. Portuguese date formats (e.g., "10 de janeiro de 2023") may need specialized handling.
- **BalitaNLP (tl):** Has a `date` column configured but parsing fails. Similarly needs format investigation.
- **Varta (hi, ur):** Has `publication_date` column mapped with `date_format="unix_ms"`. Likely a parsing issue with the unix timestamp conversion.

**Impact:** Without dates you cannot:
- Perform temporal analysis (time series, trends)
- Run lead-lag studies or Granger causality
- Align economic narratives with macroeconomic indicators
- Demonstrate cross-lingual synchronization of narrative spikes
- Publish a dataset paper claiming "temporally-synced" data (as the plan promises)
- Meet ACL expectations for temporal corpus description

**Fix options (in priority order):**

**(a) Fix date parsing for existing columns (Weeks 1-2)**
Most sources already have date columns; the parsing layer needs debugging. For each language:
- Inspect a sample of raw date values to understand format
- Add support for: Portuguese textual dates ("10 de janeiro de 2023"), Unix millisecond timestamps (Varta), Arabic/Hijri dates, Vietnamese date formats
- Add a date-parsing test suite with known-valid samples
- Log parsing failure rates per language
- **Expected recovery:** 6 languages (hi, pt, vi, tl, ur, id) should become date-parseable. TR and AR may need deeper source investigation.

**(b) Find alternative dated sources for undatables (Weeks 2-4)**
For languages where date columns genuinely do not exist:
- **Turkish:** Havadis has ~744K articles. Check if article URLs contain date patterns. The dataset may have publication timestamps in fields not currently mapped (e.g., `metadata`, `timestamp`, `created_at`). Investigate the full HF dataset schema.
- **Arabic:** Search for date-stamped Arabic news corpora. Al Jazeera API, news-please scraped archives.
- **Swahili:** Mwananchi Digital Archive, The Citizen Tanzania. These may have dates in URL structure or metadata.
- **Fallback:** Accept temporal limitation for these 2-3 languages, frame paper as cross-sectional + the 7-8 languages that have dates.

**(c) Use publication year from URLs (Fallback)**
As a last resort, extract year from URL patterns for news sites that embed dates in paths (e.g., `/2023/05/15/article-title`). This gives year-level granularity at best.

**Recommended approach:** Fix (a) first, then (b) for remaining gaps, with (c) as documented fallback.

### 2.2 News vs Encyclopedia Source Quality (Priority: HIGH)

**Current problem:** From the current v0.1 data, 4 languages show source quality issues that need investigation:

| Language | Source | Concern | Action Needed |
|----------|--------|---------|---------------|
| Hindi (hi) | Varta | Dataset_card shows "unknown to unknown" for dates. Source documentation describes it as news aggregator but some splits may include Wikipedia. Verify content quality. | Sample 100 articles, classify as news vs encyclopedia |
| Portuguese (pt) | Brazilian News Articles | Similarly shows no dates despite date column existing. Verify if this is truly news or includes encyclopedia content. | Sample 100 articles, check content type |
| Filipino (tl) | BalitaNLP | Shows no dates. BalitaNLP is described as 4 major news outlets, so likely news. Fix date parsing. | Debug date parsing, verify content |
| Urdu (ur) | Varta | 3.4% match rate is very low. Source might be too broad (news + general web content). | Sample 100 non-matching articles to understand why yield is low |

**Why this matters for ACL:**
- Economic narratives in encyclopedia text are retrospective, not forward-looking. They describe what happened historically rather than reporting on current economic conditions.
- A dataset paper must transparently describe what the corpus contains. Mixing encyclopedia and news without documenting it is a methodological flaw.
- ACL reviewers will check: "Are these actually news articles from the target country?"

**Investigation protocol (Week 1):**
1. Sample 100 articles per language from the 4 flagged sources
2. Manually classify each as: (a) news reporting, (b) encyclopedia/reference, (c) opinion/editorial, (d) other
3. If >20% are non-news, identify alternative news sources

**Alternative sources for each language if needed:**

- **Hindi:** BBC Hindi RSS feed (`bbc.com/hindi`), Dainik Jagran (`jagran.com`), Dainik Bhaskar (`bhaskar.com`), Amar Ujala (`amarujala.com`). Most Hindi news sites have public RSS feeds. News-please or custom scrapers could build a focused corpus.
- **Portuguese:** Folha de S.Paulo API (`folha.uol.com.br`), O Globo (`oglobo.globo.com`), G1 portal (`g1.globo.com`). The current source (iara-project/news-articles-ptbr-dataset) should be verified first.
- **Filipino:** Rappler API (`rappler.com`), Philippine Daily Inquirer (`inquirer.net`), Manila Bulletin (`mb.com.ph`). Check if BalitaNLP already covers these.
- **Urdu:** BBC Urdu (`bbc.com/urdu`), Jang (`jang.com.pk`), Dawn News (`dawnnews.tv`). Urdu news is harder to find in ready-made NLP datasets.

### 2.3 Inter-Annotator Agreement (Priority: HIGH)

**Current state:** v0.1 has NO human annotation whatsoever. Economic relevance is determined solely by keyword matching, with no validated ground truth.

**ACL requirement:** A dataset paper needs evidence that the labels are meaningful. For a 10-language dataset, the minimum bar is:
- Inter-annotator agreement (Cohen's kappa) on economic relevance
- Demonstrated agreement on at least a subset of languages
- Clear documentation of annotation guidelines and disagreement patterns

**Proposed annotation plan:**

| Component | Detail |
|-----------|--------|
| Languages | All 10 |
| Articles per language | 500 |
| Annotators per language | 2 (bilingual native speakers) |
| Total annotations | 10 languages x 500 docs x 2 annotators = 10,000 |
| Budget | ~$10,000 USD ($1/article average) |
| Task | Binary: Is this article economically relevant? |
| Platform | LabelStudio (self-hosted, free) |
| Timeline | 2-3 weeks with 2-3 annotators per language |

**Annotation protocol:**
1. Define economic relevance: "Article primarily discusses economic topics including inflation, currency, trade, fiscal policy, employment, banking, markets, or industry. Does NOT include: sports, entertainment, crime (unless directly related to economic policy), celebrity news, general politics without economic dimension."
2. Each article labeled by 2 independent annotators
3. Calculate Cohen's kappa per language
4. Flag disagreements for third-annotator adjudication
5. Report per-language kappa, agreement rate, and adjudication outcomes

**Expected kappa targets:**
- κ > 0.80: Excellent (goal for high-resource languages like bn, tr, id)
- κ > 0.70: Acceptable (goal for all languages)
- κ < 0.65: Needs protocol revision, retraining, or expanded keyword lists

**Budget breakdown:**
- 10 languages x $1,000 = $10,000
- This assumes crowdsourcing platforms or part-time annotators at ~$10-20/hour
- If using professional linguists, budget increases to $30,000-50,000

**Risk:** If κ < 0.65 for multiple languages, the paper must pivot to a "challenges of cross-lingual annotation" framing rather than "validated dataset."

### 2.4 Filtering Accuracy (Priority: MEDIUM)

**Current problem:** Keyword matching is unvalidated. Match rates vary from 3.4% (Urdu) to 100% (Vietnamese). A 100% match rate is suspicious and likely means either:
- The corpus is pre-filtered to news articles, many of which contain economic keywords incidentally
- The keyword set is too broad, catching non-economic articles that happen to mention "bank" or "market"
- There are data quality issues (e.g., short texts that always match)

**Precision/recall analysis plan:**
1. Sample 200 random articles per language (2,000 total)
2. Have annotators label them (same pool as Section 2.3)
3. Compare keyword filter output vs human label
4. Calculate precision, recall, and F1 per language
5. Identify systematic error patterns (e.g., false negatives for fiscal policy, false positives for banking)

**Expected findings:**
- High match rate languages (vi, ar, pt, tr) likely have high recall but low precision
- Low match rate languages (ur, sw, hi) likely have high precision but low recall
- The optimal threshold may vary by language

**Keyword expansion for low-recall languages:**
Languages with <10% match rate (ur, sw, hi, tl, id) may need expanded keyword lists:
- Add domain-specific terms: "FDI," "repo rate," "quantitative easing," "stimulus package," "tariff," "sanction," "subsidy"
- Add event-specific terms: "budget session," "monetary policy committee," "central bank governor"
- Check for missing translations or overly formal register

---

## 3. Dataset Expansion

### 3.1 Beyond 100K Sampling

Current v0.1 samples 100K articles per language, but several sources have much more:

| Language | Source | Total Available | Currently Sampled | Untapped |
|----------|--------|-----------------|-------------------|----------|
| bn | Local JSONL | 2,200,000 | 100,000 (14.1% matched = 99K) | ~210K more economic |
| tr | Havadis | 744,000 | 100,000 (37.9% matched) | ~282K more |
| vi | BKAINewsCorpus | 16,800,000 | 100,000 | 16.7M more |
| ar | Arabic-news | 589,000 | 100,000 | ~489K more |
| pt | Brazilian News | 352,000 | 100,000 | ~252K more |
| hi | Varta | ~3,000,000 | 100,000 (5.7% matched) | ~11K more economic |
| id | Indonesian News | ~500,000 | 100,000 (10.7% matched) | ~11K more |
| tl | BalitaNLP | 352,000 | 100,000 (9.2% matched) | ~9K more |
| sw | Swahili News | ~500,000 | 100,000 (7.2% matched) | ~7K more |
| ur | Varta (Urdu) | ~1,000,000 | 100,000 (3.4% matched) | ~6K more |

**Priority expansion candidates:**
1. **Turkish (tr):** Process all 744K articles. At 37.9% match rate, this yields ~282K economic articles. Havadis is high-quality news with good coverage.
2. **Vietnamese (vi):** Process 500K-1M articles. 16.8M total available means sampling is barely scratching the surface. But investigate the 100% match rate first - something may be off.
3. **Arabic (ar):** Process all 589K. At current ~96% rate, this is suspiciously high. Verify quality first.
4. **Bangla (bn):** Already has 99K economic from 709K scanned. Could expand to full 2.2M corpus to recover additional economic articles (~300K+).

**Pipeline modification needed:**
- Remove the 100K hard cap (`max_articles`) for high-quality sources
- Add memory-efficient streaming for very large corpora (16.8M VI)
- Add source-balanced sampling to avoid language imbalance in the final dataset

### 3.2 Date Recovery (Systematic Investigation)

For each language with date parsing issues:

| Language | Date Column | Suspected Issue | Fix | Effort |
|----------|-------------|-----------------|-----|--------|
| hi | `publication_date` (unix_ms) | Unix timestamp in milliseconds not converted correctly | Fix `date_format="unix_ms"` handler in `parse_date_flexible` | Low |
| ur | `publication_date` (unix_ms) | Same as hi | Same fix | Low |
| pt | `date` (auto) | Portuguese textual dates "10 de janeiro de 2023" | Add Portuguese month name mapping to date parser | Low |
| tl | `date` (auto) | Filipino date format, possibly with time components | Add Filipino month names, debug format | Low |
| vi | `publish` (auto) | Format unknown, dates stored as integers or timestamps | Inspect 10 raw samples, add parser rule | Low |
| tr | (none) | No date column mapped | Inspect raw Havadis schema for date-like fields | Medium |
| ar | (none) | No date column in Arabic-news | Source likely has no dates; find alternative | High |
| sw | (none) | No date column in swahili_news | Source lacks temporal metadata; find alternative | High |

**Systematic approach:**
1. For each language, save 10 raw article samples to a debug file
2. Run a schema inspector that lists all available columns and their value types
3. For columns that look date-like (contain "date", "time", "publish", "created", "timestamp"), extract and display the first 5 values
4. Build parser rules incrementally, testing against known-valid dates
5. Add per-language test cases for date parsing

**Expected outcome after date recovery:**
- 8 languages with parseable dates (hi, ur, pt, tl, vi from column fixes; tr from schema investigation; bn, id already working)
- 2 languages without dates (ar, sw) need alternative sources or acknowledged limitation

### 3.3 Better Source Discovery

For languages where current sources are inadequate:

**Arabic (ar): Options for date-stamped alternatives:**
- **Al Jazeera Arabic corpus:** News-please scraper of `aljazeera.net`. Articles have embedded publication dates.
- **Arabic Gigaword:** LDC catalog (requires license, but comprehensive with dates).
- **AraNews:** ~5M Arabic news articles with timestamps (HuggingFace: `arbml/AraNews`).
- **Multilingual News on HF:** Check `bigbio/multilingual_news` for Arabic splits.

**Swahili (sw): Search for genuine news sources:**
- **Mwananchi Digital:** `mwananchi.co.tz` - Tanzanian newspaper with article archives.
- **The Citizen Tanzania:** `thecitizen.co.tz` - English/Swahili news.
- **BBC Swahili:** `bbc.com/swahili` - RSS feed available, easy to scrape.
- **Jambo News Bot HF datasets:** Several Swahili news datasets exist but may need manual review.

**Turkish (tr): Expand beyond Havadis:**
- **Hürriyet:** One of Turkey's largest newspapers. API or RSS available.
- **Sabah:** Another major Turkish daily. Web-scrapeable.
- **TRT Haber:** State broadcaster, RSS feeds.

**Vietnamese (vi): Add diversity:**
- **VNExpress:** Vietnam's largest online newspaper (~30M unique visitors/month). Has API.
- **Tuoi Tre:** Major youth-oriented newspaper.
- **Nhan Dan:** Party newspaper (state economic policy coverage).

**Filipino (tl): Improve source quality:**
- **Rappler API:** `rappler.com` has a public API.
- **Philippine News Agency:** Official news agency with RSS feeds.
- **BusinessWorld:** Business/economics focused Filipino newspaper.

### 3.4 Wikipedia Substitution (Priority: HIGH for HI, PT, TL, UR)

If investigation confirms that current sources for Hindi, Portuguese, Filipino, or Urdu contain >20% Wikipedia content or non-news material:

**Hindi alternatives (in order of accessibility):**
1. **BBC Hindi RSS:** `https://www.bbc.com/hindi/index.xml` - Free, structured, real news
2. **Amar Ujala RSS:** `https://www.amarujala.com/rss/` - Major Hindi daily
3. **Dainik Bhaskar RSS:** `https://www.bhaskar.com/rss/` - Largest Hindi newspaper
4. **India Today Hindi:** `https://www.indiatoday.in/hindi/rss`
5. **Custom news-please scraper:** Run news-please on 5-10 Hindi news sites for 6-12 months of archives. This yields a high-quality, date-stamped Hindi news corpus at the cost of compute time.

**Portuguese alternatives:**
1. **Folha de S.Paulo RSS:** `https://feeds.folha.uol.com.br/folha/emcimadahora/rss091.xml`
2. **O Globo RSS:** `https://oglobo.globo.com/rss/`
3. **G1 RSS:** `https://g1.globo.com/rss/g1/`
4. **Custom news-please corpus:** Run on 5-10 Brazilian news sites. Expected yield: 200K-500K articles after a few months of scraping.

**Filipino alternatives:**
1. **Rappler RSS:** `https://www.rappler.com/rss`
2. **Philippine Daily Inquirer:** Sections available via RSS
3. **Manila Bulletin:** RSS available
4. **Custom scraper:** Target business/economics sections specifically

**Urdu alternatives:**
1. **BBC Urdu RSS:** `https://www.bbc.com/urdu/topics/rss`
2. **Dawn News Urdu:** `https://www.dawnnews.tv/feed/`
3. **News-please corpus:** Urdu news is scarce in ready-made NLP datasets. A focused web scrape may be necessary.

---

## 4. Methodological Improvements

### 4.1 LLM-Based Economic Relevance Classification

**Current approach:** Keyword matching (fast, CPU-only, limited semantic understanding).

**Planned improvement:** Two-stage filtering: keyword pre-filter (recall-oriented) + LLM classifier (precision-oriented).

**Stage 1: Keyword Pre-filter (already implemented)**
- High recall: catch all articles containing economic terms
- Generous thresholds: match any keyword in headline or body
- Output: candidate economic article pool (~10-40% of total, depending on language)

**Stage 2: LLM Classifier (to be built)**
- Input: article text, headline
- Output: binary economic relevance (0/1) with confidence score
- Model options:

| Model | Language Coverage | Pros | Cons |
|-------|-------------------|------|------|
| XLM-RoBERTa (XLM-R) | 100 languages | Trained on 100 languages, fine-tunable on small data | Medium accuracy for distant languages |
| Llama 3 / Mistral (prompted) | 10 languages | Zero-shot, no training needed | Costly API calls, rate limits |
| Gemini 1.5 Pro | 10+ languages | Large context window, free tier | Slower, API dependency |
| mT5 / mBERT | 100+ languages | Open source, fine-tunable | Lower accuracy than XLM-R |

**Recommended approach:** XLM-R fine-tuning (academic standard, reproducible, no API costs).

**Data for training:**
- **Silver labels:** Keyword filter outputs on ~100K articles per language (already have this)
- **Gold labels:** Human annotations from Section 2.3 (500 articles x 2 annotators x 10 languages)
- **Method:** Train XLM-R on silver labels, fine-tune on gold labels, evaluate on held-out test set

**Expected performance:**
- Keyword filter: ~85-95% recall, ~30-60% precision (varies by language)
- XLM-R after fine-tuning: ~90-95% recall, ~80-90% precision
- Net improvement: 2-3x precision improvement with minimal recall loss

**Timeline:** 2 weeks (after annotation data is available)

### 4.2 Cross-Lingual Keyword Expansion

**Current state:** 25-32 keywords per language, hand-translated from Bangla. Covers 10 semantic categories.

**Gaps identified:**
- Low match rate languages (ur 3.4%, sw 7.2%, hi 5.7%) may have insufficient keyword coverage
- All languages missing: financial crisis terminology, policy jargon, commodity prices, supply chain terms
- No multi-word economic expressions (e.g., "cost of living," "purchasing manager index," "sovereign debt")

**Expansion plan:**
1. **Native speaker audit:** For each language, have a native speaker review the existing keyword list for:
   - Missing common economic terms
   - Alternative spellings/orthographies
   - Colloquial vs formal register issues
2. **Cross-lingual augmentation:** Use bilingual dictionaries + word embeddings to find synonyms
3. **Domain-specific expansion:** Add terms for:
   - Monetary policy (QE, rate hike, tightening)
   - Fiscal policy (stimulus, austerity, deficit)
   - Trade (tariff, quota, sanction, embargo)
   - Commodities (oil price, gold price, food price)
   - Financial markets (stock index, bond yield, credit rating)
   - Labor (minimum wage, unemployment benefits, labor strike)
4. **Per-language verification:** Each expanded keyword must be verified by a native speaker before inclusion

**Target:** 40-50 keywords per language after expansion.

### 4.3 Economic Entity Extraction

Beyond relevance classification, the dataset should include economic entity annotations:

| Entity Type | Examples | Use Case |
|-------------|----------|----------|
| Central bank names | Bangladesh Bank, RBI, TCMB, BI | Policy event detection |
| Policy instruments | Repo rate, reserve ratio, policy rate | Monetary policy tracking |
| Economic indicators | CPI, GDP growth, inflation rate | Cross-referencing |
| Government bodies | Ministry of Finance, Planning Commission | Fiscal policy tracking |
| International orgs | IMF, World Bank, ADB | External influence detection |
| Currency names | Taka, Rupiah, Lira, Peso | Exchange rate narratives |
| Commodities | Crude oil, rice, wheat, gold | Price shock detection |

**Approach:** Use SpaCy plus per-language NER models or rule-based gazetteers. Start with a multilingual NER system (e.g., XLM-R + NER fine-tuned on MultiNERD or WikiANN) and add economic-specific rules.

**Deliverable:** An additional column per article listing detected economic entities with their types.

### 4.4 Narrative Category Classification

The current binary relevance label should be expanded to multi-category narrative types:

| Category | Description | Sample Keywords |
|----------|-------------|-----------------|
| Inflation/Price | Price changes, cost of living | Inflation, CPI, food prices |
| Monetary Policy | Central bank actions | Interest rate, repo, policy rate |
| Fiscal Policy | Government budget/tax | Budget, tax, deficit, spending |
| Trade/External | International trade | Export, import, tariff, deficit |
| Currency/FX | Exchange rates | Dollar rate, forex, devaluation |
| Employment | Jobs, wages, labor market | Unemployment, salary, hiring |
| Financial Markets | Stocks, bonds, banking | Stock market, index, banking |
| Energy/Commodities | Oil, gas, raw materials | Oil price, fuel, commodity |
| Industry/Sector | Specific sectors | Garments, agriculture, tech |
| General Economic | Other economic content | Economy, GDP, growth |

**Approach:** 
1. Create keyword patterns for each category per language
2. Use LLM to pre-label 50 articles per category per language (for evaluation)
3. Evaluate keyword category assignment vs LLM labels
4. Report per-category precision and recall

---

## 5. Empirical Validation (Tier 3 Analysis)

### 5.1 Inflation Forecasting (Bangladesh + Indonesia)

Once dates are recovered for more languages, run forecasting benchmarks:

**Bangladesh (bn):**
- 58K dated articles across 2018-2024
- Monthly BENI index with inflation sub-index
- Target: CPI inflation, food inflation
- Baseline: ARIMA, Random Walk
- Model: ARIMA + BENI sentiment
- Horizon: h=0 (nowcast), h=1 (1-month), h=3 (quarterly)
- Test: Diebold-Mariano

**Indonesia (id):**
- 10K dated articles from March-April 2023
- Currently too narrow for time series
- Expand to more articles with dates first

**Required timeline:** After date recovery for both countries. Expected monthly index: 60+ months for Bangladesh, 12+ months for Indonesia.

### 5.2 Narrative Prevalence Analysis

**Research questions:**
1. Do Global South economic narratives differ systematically from Western ones?
2. Which topics dominate each language's economic discourse?
3. Do inflation narratives spike simultaneously across countries?

**Method:**
1. Compute keyword category frequencies per language (narrative prevalence)
2. Normalize by total economic articles per language
3. Chi-square test for cross-lingual differences in category distribution
4. Compare with US/UK economic news baseline (NYT, Guardian economic sections)

**Expected contributions:**
- First large-scale comparison of economic narrative structure across 10 Global South languages
- Evidence for/against "global economic narrative convergence" hypothesis
- Identification of country-specific narrative patterns (e.g., remittances dominate Bangla narratives but not Turkish)

### 5.3 Lead-Lag Analysis

**Research questions:**
1. Does economic narrative sentiment lead macroeconomic indicators in developing economies?
2. Is the lead shorter for high-frequency indicators (FX) than low-frequency (GDP)?
3. Do external vs domestic narratives have different lead structures?

**Method:**
- Granger causality tests between narrative indices and macro indicators
- Cross-correlation at lags -6 to +6 months
- Subperiod stability: pre-COVID, COVID, post-COVID

**Limitations:** Requires at least 36-48 months of continuous data per language. Currently only Bangladesh has sufficient coverage. Date recovery is prerequisite.

---

## 6. Benchmark Experiments

### 6.1 Cross-Lingual Model Transfer

Test whether a model trained on one language transfers to others:

| Experiment | Train Language | Test Languages | Expected Insight |
|------------|---------------|----------------|------------------|
| In-language | bn | bn | Baseline performance |
| Cross-lingual (related) | bn | hi, ur | Indo-Aryan transfer |
| Cross-lingual (distant) | bn | tr, sw | Language family boundaries |
| Multi-lingual | All 10 | Each language | Benefit of multi-source training |
| Zero-shot XLM-R | Pre-trained only | All 10 | How well does XLM-R generalize? |

**Metrics:** Accuracy, precision, recall, F1 per language.

**Expected findings:**
- Related languages (bn, hi, ur) show positive transfer
- Distant languages (sw: Niger-Congo) show little transfer
- Multi-lingual training improves low-resource languages (ur, sw) more than high-resource (bn, tr)
- Zero-shot XLM-R underperforms keyword matching (surprising finding worth reporting)

### 6.2 LLM Label-Cost Curve

Replicate the BENI v1 label-cost curve analysis across all 10 languages:

1. Take 300 articles per language
2. Label with an LLM (Gemini or Claude) using the same economic relevance schema
3. Train classifiers at k = {50, 100, 150, 200, 250, 300} LLM labels
4. Measure performance vs labeling cost
5. Report whether 150 LLM labels reach near-300-label performance
6. Compare cost curves across languages

**Expected finding:** LLM labels are most valuable for low-match-rate languages (ur, sw, hi) where keyword filtering is weakest.

---

## 7. Data Quality and Documentation

### 7.1 Dataset Card (Extend Existing)

Current dataset card needs significant expansion for ACL submission:

**Required additions:**
- [ ] Per-language temporal coverage histograms
- [ ] Source provenance statements for each language
- [ ] Licensing information for each sub-corpus
- [ ] Annotation protocol document (linked)
- [ ] Inter-annotator agreement scores
- [ ] Keyword filtering precision/recall estimates
- [ ] Deduplication details (cross-lingual dedup? within-language only?)
- [ ] Bias and fairness considerations
- [ ] Intended use cases and limitations
- [ ] Maintenance and update policy

### 7.2 Reproducibility Package

- [ ] Frozen pipeline version (v0.2)
- [ ] Requirements.txt with pinned dependencies
- [ ] Docker image for full reproduction
- [ ] Script for downloading all source datasets
- [ ] Checkpoint files for interrupted-download recovery
- [ ] Test suite for date parsing across all languages
- [ ] Validation script comparing output against expected statistics

### 7.3 Ethical Considerations Statement

Following ACL ethics guidelines:

- **Geographic representation:** 10 countries across Asia, Africa, LATAM, MENA. No African language from West Africa (e.g., Hausa, Yoruba). No South American language from smaller economies (e.g., Bolivia, Peru). Acknowledge gaps.
- **Language bias:** 5 language families represented, but 7 are Indo-European/Austronesian. Niger-Congo and Afro-Asiatic underrepresented. Acknowledge.
- **Economic perspective:** News from Global South countries, but digital access bias means urban/elite perspectives are overrepresented. Rural economic narratives are systematically excluded.
- **Source bias:** News aggregators and major newspapers tend toward center-left/center-right urban viewpoints. Tabloid and regional press underrepresented.
- **Temporal bias:** Recent years (2020-2024) are overrepresented due to dataset availability. Historical economic narratives are not captured.
- **Use case restrictions:** The dataset should NOT be used for: (a) automated lending decisions, (b) surveillance of economic journalists, (c) cross-country rankings of "economic sentiment" without careful normalization.

---

## 8. Paper Writing Strategy

### 8.1 Dataset Paper Structure (ACL 2025 Template)

| Section | Content | Est. Pages |
|---------|---------|------------|
| 1. Introduction | Gap: 84% English text-as-data, zero multi-Global-South resources, motivation | 1.5 |
| 2. Related Work | Cross-lingual NLP resources, economic narrative indices, multilingual benchmarks | 1.5 |
| 3. Language & Source Selection | 10 languages, 5 families, source criteria, licensing | 1.5 |
| 4. Pipeline | Architecture, keyword translation, streaming, date parsing, dedup | 2 |
| 5. Dataset Description | Per-language stats, temporal coverage, keyword match analysis, quality metrics | 2.5 |
| 6. Annotation & Validation | Inter-annotator agreement, precision/recall, LLM benchmark | 2 |
| 7. Cross-Lingual Analysis | Narrative prevalence comparison, temporal patterns, case studies | 2.5 |
| 8. Limitations & Ethics | Coverage gaps, bias, intended use | 1 |
| 9. Conclusion | Contribution summary, release plan | 0.5 |

**Total:** ~15 pages (ACL allows 8 pages + unlimited references + appendix)

### 8.2 Contribution Targeting

The paper's contribution should be positioned as:

> **T1: Resource.** BENI Global 10: the first temporally-synced, multilingual economic news dataset spanning 10 Global South languages and 5 language families, with human-validated relevance labels.

> **T2: Methodology.** A replicable streaming pipeline for building economic narrative datasets in any language, requiring only a keyword list and a text corpus.

> **T3: Analysis.** The first cross-lingual comparison of economic narrative prevalence across developing economies, showing that inflation and currency dominate in high-inflation countries while trade and investment dominate in export-oriented ones.

### 8.3 Compelling Figures (Must-Have)

| Figure | Description | Type |
|--------|-------------|------|
| F1 | World map with 10 languages highlighted, size proportional to articles | Geographic |
| F2 | Pipeline architecture diagram | Flowchart |
| F3 | Per-language temporal coverage (horizontal bars) | Timeline |
| F4 | Keyword category prevalence across 10 languages (grouped bar chart) | Comparison |
| F5 | Inter-annotator agreement scores per language (dot plot with CI) | Validation |
| F6 | Precision-recall curves per language | Model eval |
| F7 | Narrative spike alignment: inflation keyword frequency across 5 countries during 2022 global inflation | Time series |
| F8 | Dataset card summary table | Table |

### 8.4 Target Venues

| Venue | Type | Fit | Deadline (approx) |
|-------|------|-----|-------------------|
| **ACL ARR 2025 December** | Conference | Dataset + resource paper | December 15, 2025 |
| **LREC-COLING 2026** | Conference | Language resources focus | ~January 2026 |
| **Scientific Data (Nature)** | Journal | High-impact dataset paper | Rolling |
| **Language Resources & Evaluation** | Journal | Dataset methodology | Rolling |

**Recommendation:** Target ACL ARR December 2025 cycle. If rejected, submit to LREC-COLING 2026. The dataset resource contribution is strongest at LREC.

---

## 9. Resource Requirements

### 9.1 Personnel

| Role | Count | Time | Cost (est.) |
|------|-------|------|-------------|
| Bilingual annotators (bn) | 2-3 | 2 weeks | $500-1,000 |
| Bilingual annotators (hi) | 2-3 | 2 weeks | $500-1,000 |
| Bilingual annotators (tr) | 2-3 | 2 weeks | $500-1,000 |
| Bilingual annotators (id) | 2-3 | 2 weeks | $500-1,000 |
| Bilingual annotators (pt) | 2-3 | 2 weeks | $500-1,000 |
| Bilingual annotators (ar) | 2-3 | 2 weeks | $500-1,000 |
| Bilingual annotators (vi) | 2-3 | 2 weeks | $500-1,000 |
| Bilingual annotators (tl) | 2-3 | 2 weeks | $500-1,000 |
| Bilingual annotators (sw) | 2-3 | 2 weeks | $500-1,000 |
| Bilingual annotators (ur) | 2-3 | 2 weeks | $500-1,000 |
| NLP researcher | 1 | 8 weeks (part-time) | $2,000-4,000 |
| Economist advisor | 1 | 4 hours review | $500 |

**Total annotation budget:** ~$10,000 USD (ProZ/Upwork rates for 500 articles x 2 annotators x 10 languages at ~$0.10/article)

### 9.2 Compute

| Task | Hardware | Time | Cost |
|------|----------|------|------|
| Keyword filtering | CPU (any) | 30 min | Free |
| XLM-R fine-tuning | 1 GPU (16GB+) | 2-4 hours | $10-20 (spot) |
| LLM annotation (300 docs x 10 langs) | API calls | Varies | $50-150 |
| Cross-lingual model transfer | 1 GPU | 8-12 hours | $30-50 |
| Full pipeline (all 10 langs, no sampling) | CPU + 50GB disk | 2-3 hours | Free |

**Total compute budget:** ~$250 (spot instances, API credits)

### 9.3 Total Estimated Budget

| Category | Cost |
|----------|------|
| Annotation (10 languages x 2 annotators x 500 docs) | $10,000 |
| Compute (GPU spot + API credits) | $250 |
| Personnel (NLP researcher, 8 weeks part-time) | $3,000 |
| Contingency (20%) | $2,650 |
| **Total** | **~$15,900** |

If using unpaid PhD student labor and existing university compute, the out-of-pocket cost drops to ~$10,000 (primarily annotation).

---

## 10. Timeline

### Phase 0: Diagnose and Fix Dates (2 weeks)
| Week | Tasks | Deliverable |
|------|-------|-------------|
| W1 | Debug date parsing for hi, ur, pt, tl, vi | Date parsing test suite; 5 languages recover dates |
| W2 | Investigate tr, ar, sw schemas; find alternatives if needed | Date recovery report; decision on temporal coverage |

### Phase 1: Source Quality Validation (2 weeks, parallel with Phase 0)
| Week | Tasks | Deliverable |
|------|-------|-------------|
| W1 | Sample 100 articles per language; classify news vs non-news | Source quality report |
| W2 | For flagged sources, identify and test alternatives | Updated source configuration; new Parquet files |

### Phase 2: Annotation Study (3 weeks, starts after Phase 0-1)
| Week | Tasks | Deliverable |
|------|-------|-------------|
| W1-2 | Annotate 500 articles per language (2 annotators) | Raw annotations |
| W2-3 | Calculate kappa, adjudicate disagreements | Per-language Cohen's kappa, adjudicated labels |

### Phase 3: Dataset Expansion (2 weeks, parallel with Phase 2)
| Week | Tasks | Deliverable |
|------|-------|-------------|
| W1 | Process full Havadis (744K), expand BKAINewsCorpus (500K) | Expanded tr, vi parquets |
| W2 | Process full Arabic-news (589K), expand Bangla corpus (300K+) | Expanded ar, bn parquets |

### Phase 4: Benchmark Experiments (3 weeks)
| Week | Tasks | Deliverable |
|------|-------|-------------|
| W1 | XLM-R fine-tuning on keyword labels | In-language classification results |
| W2 | Cross-lingual transfer experiments | Transfer matrix |
| W3 | LLM label-cost curve, precision/recall analysis | Benchmark tables |

### Phase 5: Cross-Lingual Analysis (2 weeks)
| Week | Tasks | Deliverable |
|------|-------|-------------|
| W1 | Narrative prevalence analysis; chi-square tests | Analysis figures |
| W2 | Temporal analysis for date-recovered languages; case studies | Temporal figures |

### Phase 6: Paper Writing (4 weeks)
| Week | Tasks | Deliverable |
|------|-------|-------------|
| W1 | Write introduction, related work, data sections | Draft sections 1-4 |
| W2 | Write pipeline, annotation, benchmarks | Draft sections 5-7 |
| W3 | Write analysis, limitations, conclusion; generate figures | Full draft |
| W4 | Polish, format, supplement, submit | arXiv preprint + ACL submission |

### Total: ~14 weeks (3.5 months)

### Critical Path
```
Date Recovery ──┐
                ├──► Annotation ──► Benchmark ──► Paper Writing
Source Quality ─┘        │
                         └──► Analysis ──►
```

---

## 11. Risk Mitigation

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Can't recover dates for >4 languages | High | Critical | Pivot to cross-sectional analysis; frame as "temporal coverage is a known limitation for 3 languages"; emphasize other contributions |
| Source quality is low for 3+ languages | Medium | High | Replace with news-please scraped corpora (feasible in 2-3 weeks); document replacement transparently |
| Inter-annotator agreement below 0.65 for multiple languages | Medium | High | Add third annotator, refine guidelines, report majority vote; frame as "annotation difficulty varies by language" |
| Low match rates limit dataset size for some languages | High | Medium | Accept smaller counts for ur, sw, hi, tl; document as "keyword density varies by language" |
| Weak forecasting signal even after date recovery | Medium | Medium | Report null results transparently; focus paper on resource + methodology contributions |
| LLM labeling costs exceed budget | Low | Medium | Use open-source models (Llama 3, Gemma) for local inference; limit LLM labels to 100 per language |
| ACL reviewer questions Global South framing | Medium | Medium | Prepare response: "We do not claim to represent all Global South experiences. We provide the first step." |
| Reviewer says "just a data dump" | Low | High | Emphasize cross-lingual methodology, annotation validation, comparative analysis. The paper does more than release data. |

---

## 12. Success Criteria

### Minimum Viable Paper (arXiv, v0.2 dataset)

| Criterion | Threshold | Status (v0.1) |
|-----------|-----------|---------------|
| All 10 languages represented | ✓ Yes | Done |
| Article counts documented | ✓ Yes | Done |
| Dataset card with basic stats | ✓ Yes | Needs expansion |
| Source licenses documented | Partial | Some sources need clarification |
| Reproducible pipeline | ✓ Yes | Needs freeze + Docker |
| **TOTAL** | **4/5** | |

### Acceptable Paper (ACL Workshop / LREC)

All arXiv criteria PLUS:

| Criterion | Threshold | Timeline |
|-----------|-----------|----------|
| Inter-annotator agreement | κ > 0.65 for 8/10 languages | Phase 2 |
| Date coverage | 6/10 languages with usable dates | Phase 0 |
| Filtering accuracy | Precision/recall reported for all 10 | Phase 4 |
| Economic keyword audit | Native speaker review documented | Phase 1 |
| Source quality validation | News vs non-news classification for all sources | Phase 1 |
| Cross-lingual narrative analysis | At least 2 comparative figures | Phase 5 |
| **TOTAL** | **6/6** | |

### Competitive Paper (ACL Main Conference)

All Acceptable criteria PLUS:

| Criterion | Threshold | Timeline |
|-----------|-----------|----------|
| Inter-annotator agreement | κ > 0.70 for all 10 languages | Phase 2 |
| Date coverage | 8/10 languages with temporal coverage spanning 24+ months | Phase 0 + 3 |
| LLM benchmark | XLM-R + keyword baseline comparison across all 10 | Phase 4 |
| Cross-lingual transfer | Systematic transfer matrix with analysis | Phase 4 |
| Narrative prevalence analysis | Statistical tests with interpretation | Phase 5 |
| Inflation forecasting | At least 2 languages with meaningful results | Phase 5 |
| Comprehensive data statement | Following ACL data statement guidelines | Phase 6 |
| All data on HuggingFace | With dataset card, metadata, and usage examples | Phase 6 |
| **TOTAL** | **8/8** | |

---

## 13. Immediate Next Actions (This Week)

1. **Date diagnostic:** For each language with a date column, save 10 raw date values for inspection
2. **Schema inspection:** For TR, AR, SW without date columns, run `datasets.get_dataset_config_names()` and inspect available fields
3. **Source sample:** Take 10 articles from each of the 4 flagged languages, skim them, classify as news or encyclopedia
4. **Fix Portuguese dates:** Add month name mapping for Portuguese ("janeiro", "fevereiro", etc.) to `parse_date_flexible`
5. **Fix Varta dates:** Debug unix_ms timestamp conversion for Hindi and Urdu
6. **Check BKAINewsCorpus dates:** Inspect the `publish` column format and add parser support
7. **Pipeline freeze:** Tag the current pipeline as `v0.1` in git and create a `v0.2-dev` branch for improvement work

---

## 14. Appendices

### A. Per-Language Source Details

| Language | HF Dataset | Config | Split | Rows Available | License |
|----------|-----------|--------|-------|----------------|---------|
| bn | (local) | — | — | ~2.2M | CC BY 4.0 |
| hi | rahular/varta | default | train | ~3-5M | CC BY 4.0 |
| tr | turkish-nlp-suite/Havadis | default | train | 744,000 | CC BY-SA 4.0 |
| id | iqballx/indonesian_news_datasets | default | train | ~500K | CC BY-SA 4.0 |
| pt | iara-project/news-articles-ptbr-dataset | default | train | 352,000 | CC BY 4.0 |
| ar | YoussefAnwar/Arabic-news | default | train | 589,000 | Research |
| vi | bkai-foundation-models/BKAINewsCorpus | default | train | 16,800,000 | MIT |
| tl | LanceBunag/BalitaNLP | no-image | train | 352,000 | Research |
| sw | swahili_news | swahili_news | train | ~500K | Research |
| ur | rahular/varta | default | train | ~1M | CC BY 4.0 |

### B. Economic Keywords by Language (Full List)

See `pipeline/config.py` for the complete keyword lists. Each language has 25-32 keywords covering 10 semantic categories. Expansion targets post-audit: 40-50 keywords per language.

### C. Date Parsing Test Suite

A `test_dates.py` script should be created with known-valid date strings for each language:

```python
# Example test cases needed
TEST_DATES = {
    "bn": "প্রকাশ : ১৮ মার্চ ২০২১, ২০:৩৫",
    "pt": "10 de janeiro de 2023",
    "id": "2023-03-15 10:30:00",
    "vi": "15/05/2023 08:00",
    "tl": "January 15, 2023",
    "hi": "1672531200000",  # unix ms
    "ur": "1672531200000",  # unix ms
}
```

### D. Review Checklist for ACL Submission

**Dataset readiness:**
- [ ] All 10 languages have date-parsed Parquet files
- [ ] At least 8 languages have >=50% articles with dates
- [ ] Per-language temporal histograms generated
- [ ] Per-language article count >=5,000
- [ ] Cross-lingual temporal index covers >=12 months for 6+ languages

**Annotation readiness:**
- [ ] 500 articles per language annotated by 2 annotators
- [ ] Cohen's kappa reported for all 10 languages
- [ ] Kappa >=0.65 for all languages
- [ ] Annotation guidelines published
- [ ] Disagreement analysis documented

**Pipeline readiness:**
- [ ] Pipeline version frozen (v0.2)
- [ ] Docker image available
- [ ] All source dataset URLs documented
- [ ] Reproducibility verification script passes
- [ ] Date parsing test suite passes for all languages

**Paper readiness:**
- [ ] All figures generated and captioned
- [ ] All tables filled with final numbers
- [ ] Data statement appended
- [ ] Ethics statement included
- [ ] Supplementary material packaged
- [ ] arXiv preprint formatted and uploaded
- [ ] ACL 2025 template compliance verified
