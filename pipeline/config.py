"""Multilingual BENI pipeline configuration.

10 languages × economic keyword lists × verified dataset sources.
Extends BENI v1 patterns to cross-lingual setting.

Each source has been tested against HuggingFace datasets library.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal


# ── Project root ──────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parents[1]
BENI_V1_ROOT = ROOT.parent / "economic narrative indices" / "beni"


# ── Available languages ───────────────────────────────────────────────
LanguageCode = Literal[
    "bn", "hi", "tr", "id", "pt",
    "ar", "vi", "tl", "sw", "ur",
]

ALL_LANGUAGES: list[LanguageCode] = [
    "bn",  # Bangla     — Bangladesh (existing BENI v1 corpus)
    "hi",  # Hindi      — India
    "tr",  # Turkish    — Turkey
    "id",  # Indonesian — Indonesia
    "pt",  # Portuguese — Brazil
    "ar",  # Arabic     — Egypt
    "vi",  # Vietnamese — Vietnam
    "tl",  # Filipino   — Philippines
    "sw",  # Swahili    — Kenya
    "ur",  # Urdu       — Pakistan
]


# ── Economic keywords (translated from BENI v1 Bangla list) ───────────
# Covers: inflation, currency, reserves, central bank, interest rates,
#         banking, investment, trade, remittances, fiscal, GDP, employment
ECONOMIC_KEYWORDS: dict[str, list[str]] = {
    "bn": [  # Bangla — from BENI v1, verified
        "অর্থনীতি", "অর্থনৈতিক", "মুদ্রাস্ফীতি", "মূল্যস্ফীতি",
        "ভোক্তা মূল্য", "খাদ্য মূল্য", "ডলার", "বৈদেশিক মুদ্রা",
        "রিজার্ভ", "বাংলাদেশ ব্যাংক", "কেন্দ্রীয় ব্যাংক", "কেন্দ্রীয় ব্যাংক",
        "সুদের হার", "ব্যাংক ঋণ", "বিনিয়োগ", "বিনিয়োগ",
        "রপ্তানি", "আমদানি", "রেমিট্যান্স", "রাজস্ব",
        "জাতীয় বাজেট", "জাতীয় বাজেট", "জিডিপি", "মোট দেশজ উৎপাদন",
        "পুঁজিবাজার", "শেয়ারবাজার", "শেয়ারবাজার", "বাণিজ্য ঘাটতি",
        "চলতি হিসাব", "মজুরি", "কর্মসংস্থান", "বেকারত্ব",
    ],
    "hi": [  # Hindi
        "अर्थव्यवस्था", "आर्थिक", "मुद्रास्फीति", "महंगाई",
        "उपभोक्ता मूल्य", "खाद्य मूल्य", "डॉलर", "विदेशी मुद्रा",
        "भंडार", "भारतीय रिज़र्व बैंक", "केंद्रीय बैंक",
        "ब्याज दर", "बैंक ऋण", "निवेश",
        "निर्यात", "आयात", "प्रेषण", "राजस्व",
        "राष्ट्रीय बजट", "सकल घरेलू उत्पाद", "जीडीपी",
        "पूंजी बाजार", "शेयर बाजार", "व्यापार घाटा",
        "चालू खाता", "मजदूरी", "रोजगार", "बेरोजगारी",
    ],
    "tr": [  # Turkish
        "ekonomi", "ekonomik", "enflasyon", "tüketici fiyat",
        "gıda fiyat", "dolar", "döviz", "rezerv",
        "merkez bankası", "faiz oranı", "banka kredisi",
        "yatırım", "ihracat", "ithalat", "havale",
        "gelir", "bütçe", "gsyh", "gayri safi yurtiçi hasıla",
        "sermaye piyasası", "borsa", "ticaret açığı",
        "cari hesap", "ücret", "istihdam", "işsizlik",
    ],
    "id": [  # Indonesian
        "ekonomi", "ekonomis", "inflasi", "harga konsumen",
        "harga pangan", "dolar", "valuta asing", "cadangan",
        "bank sentral", "suku bunga", "kredit bank",
        "investasi", "ekspor", "impor", "remitansi",
        "pendapatan", "anggaran", "pdb", "produk domestik bruto",
        "pasar modal", "bursa saham", "defisit perdagangan",
        "neraca berjalan", "upah", "tenaga kerja", "pengangguran",
    ],
    "pt": [  # Portuguese (Brazil)
        "economia", "econômico", "inflação", "preço ao consumidor",
        "preço dos alimentos", "dólar", "câmbio", "reservas",
        "banco central", "taxa de juros", "crédito bancário",
        "investimento", "exportação", "importação", "remessas",
        "receita", "orçamento", "pib", "produto interno bruto",
        "mercado de capitais", "bolsa de valores", "déficit comercial",
        "conta corrente", "salário", "emprego", "desemprego",
    ],
    "ar": [  # Arabic (Egypt)
        "اقتصاد", "اقتصادي", "تضخم", "أسعار المستهلك",
        "أسعار الغذاء", "دولار", "عملة أجنبية", "احتياطي",
        "البنك المركزي", "سعر الفائدة", "قرض بنكي",
        "استثمار", "صادرات", "واردات", "تحويلات",
        "إيرادات", "موازنة", "ناتج محلي إجمالي",
        "سوق رأس المال", "سوق الأسهم", "عجز تجاري",
        "حساب جاري", "أجور", "توظيف", "بطالة",
    ],
    "vi": [  # Vietnamese
        "kinh tế", "kinh tế học", "lạm phát", "giá tiêu dùng",
        "giá thực phẩm", "đô la", "ngoại tệ", "dự trữ",
        "ngân hàng trung ương", "lãi suất", "tín dụng ngân hàng",
        "đầu tư", "xuất khẩu", "nhập khẩu", "kiều hối",
        "doanh thu", "ngân sách", "gdp", "tổng sản phẩm quốc nội",
        "thị trường vốn", "thị trường chứng khoán", "thâm hụt thương mại",
        "tài khoản vãng lai", "tiền lương", "việc làm", "thất nghiệp",
    ],
    "tl": [  # Filipino/Tagalog
        "ekonomiya", "pang-ekonomiya", "implasyon", "presyo ng mamimili",
        "presyo ng pagkain", "dolyar", "dayuhang pera", "reserba",
        "bangko sentral", "rate ng interes", "pautang ng bangko",
        "pamumuhunan", "pag-export", "pag-import", "remittance",
        "kita", "badyet", "gdp", "gross domestic product",
        "merkado ng kapital", "merkado ng sapi", "depisit sa kalakalan",
        "kasalukuyang account", "sahod", "trabaho", "kawalan ng trabaho",
    ],
    "sw": [  # Swahili (Kenya/Tanzania)
        "uchumi", "kiuchumi", "mfumuko wa bei", "bei ya watumiaji",
        "bei ya chakula", "dola", "fedha za kigeni", "akiba",
        "benki kuu", "kiwango cha riba", "mkopo wa benki",
        "uwekezaji", "usafirishaji", "uagizaji", "hifadhi ya fedha",
        "mapato", "bajeti", "pato la taifa", "gdp",
        "soko la mitaji", "soko la hisa", "nakisi ya biashara",
        "akaunti ya sasa", "mshahara", "ajira", "ukosefu wa ajira",
    ],
    "ur": [  # Urdu (Pakistan)
        "معیشت", "اقتصادی", "افراط زر", "صارفین کی قیمت",
        "غذائی قیمت", "ڈالر", "زر مبادلہ", "ذخائر",
        "اسٹیٹ بینک", "مرکزی بینک", "سود کی شرح", "بینک قرضہ",
        "سرمایہ کاری", "برآمد", "درآمد", "ترسیلات زر",
        "آمدنی", "بجٹ", "جی ڈی پی", "خام ملکی پیداوار",
        "سرمایہ بازار", "اسٹاک مارکیٹ", "تجارتی خسارہ",
        "کرنٹ اکاؤنٹ", "اجرت", "روزگار", "بے روزگاری",
    ],
}


# ── Dataset source configuration ───────────────────────────────────────
# Each entry describes how to access the dataset for a language.
# All sources verified working against HuggingFace datasets library.

@dataclass
class DatasetSource:
    lang: LanguageCode
    country: str
    language_family: str
    economic_region: str
    source_type: str  # "huggingface" | "local_jsonl" | "varta_json"
    hf_path: str = ""               # HuggingFace dataset path
    hf_config: str = ""             # HuggingFace config name (if needed)
    hf_split: str = "train"         # HuggingFace split
    local_path: str = ""            # Local file path (for local_jsonl)
    text_columns: tuple[str, ...] = ("text",)     # Column(s) containing article body
    headline_column: str = ""       # Column for headline/title
    date_column: str = ""           # Column for publication date
    category_column: str = ""       # Column for category
    date_format: str = "auto"       # "auto" | "unix_ms" | explicit strptime format
    varta_lang_code: str = ""       # langCode filter for Varta dataset (e.g., "hi", "ur")
    max_articles: int = 100_000     # Target articles per language
    checkpoint_interval: int = 5_000
    description: str = ""

    # Additional metadata filled by the pipeline
    total_available: int = 0
    temporal_coverage: str = ""


DATASET_SOURCES: dict[LanguageCode, DatasetSource] = {
    "bn": DatasetSource(
        lang="bn", country="BD", language_family="Indo-Aryan",
        economic_region="South Asia",
        source_type="local_jsonl",
        local_path=str(BENI_V1_ROOT / "Bangla_News_Database"),
        text_columns=("Content", "content", "text"),
        headline_column="Title",
        date_column="Time",
        category_column="Category",
        max_articles=100_000,
        description="BENI v1 Bangla corpus — 2.2M articles from 9 newspapers (JSONL)",
    ),
    "hi": DatasetSource(
        lang="hi", country="IN", language_family="Indo-Aryan",
        economic_region="South Asia",
        source_type="varta_json",
        hf_path="rahular/varta",
        hf_config="",
        hf_split="train",
        headline_column="headline",
        text_columns=("text",),
        date_column="publication_date",
        category_column="tags",
        date_format="unix_ms",
        varta_lang_code="hi",
        max_articles=100_000,
        description="Varta Hindi: ~3-5M news articles from DailyHunt aggregator (2022-2024)",
    ),
    "tr": DatasetSource(
        lang="tr", country="TR", language_family="Turkic",
        economic_region="MENA",
        source_type="huggingface",
        hf_path="turkish-nlp-suite/Havadis",
        hf_config="default",
        hf_split="train",
        headline_column="",
        text_columns=("text",),
        date_column="",
        category_column="",
        max_articles=100_000,
        description="Havadis: 744K Turkish news articles from 11 newspapers",
    ),
    "id": DatasetSource(
        lang="id", country="ID", language_family="Austronesian",
        economic_region="SE Asia",
        source_type="huggingface",
        hf_path="iqballx/indonesian_news_datasets",
        hf_config="default",
        hf_split="train",
        headline_column="title",
        text_columns=("content", "text"),
        date_column="date",
        category_column="source",
        max_articles=100_000,
        description="iqballx/indonesian_news_datasets — news from tempo, cnn, etc.",
    ),
    "pt": DatasetSource(
        lang="pt", country="BR", language_family="Romance",
        economic_region="LATAM",
        source_type="huggingface",
        hf_path="iara-project/news-articles-ptbr-dataset",
        hf_config="default",
        hf_split="train",
        headline_column="title",
        text_columns=("text",),
        date_column="date",
        category_column="category",
        date_format="auto",
        max_articles=100_000,
        description="iara-project: 352K Portuguese news articles from Folha de S.Paulo (2021-2023)",
    ),
    "ar": DatasetSource(
        lang="ar", country="EG", language_family="Semitic",
        economic_region="MENA",
        source_type="huggingface",
        hf_path="YoussefAnwar/Arabic-news",
        hf_config="default",
        hf_split="train",
        headline_column="Title",
        text_columns=("Body", "text"),
        date_column="",
        category_column="",
        max_articles=100_000,
        description="YoussefAnwar/Arabic-news — 589K Arabic news articles",
    ),
    "vi": DatasetSource(
        lang="vi", country="VN", language_family="Austroasiatic",
        economic_region="SE Asia",
        source_type="huggingface",
        hf_path="bkai-foundation-models/BKAINewsCorpus",
        hf_config="default",
        hf_split="train",
        headline_column="",
        text_columns=("text",),
        date_column="publish",
        category_column="",
        max_articles=100_000,
        description="BKAI NewsCorpus: 16.8M Vietnamese news articles (Parquet)",
    ),
    "tl": DatasetSource(
        lang="tl", country="PH", language_family="Austronesian",
        economic_region="SE Asia",
        source_type="huggingface",
        hf_path="LanceBunag/BalitaNLP",
        hf_config="no-image",
        hf_split="train",
        headline_column="title",
        text_columns=("body",),
        date_column="date",
        category_column="category_group",
        date_format="auto",
        max_articles=100_000,
        description="BalitaNLP: 352K Filipino news articles from 4 major outlets (Abante, etc.)",
    ),
    "sw": DatasetSource(
        lang="sw", country="KE", language_family="Niger-Congo",
        economic_region="Africa",
        source_type="huggingface",
        hf_path="swahili_news",
        hf_config="swahili_news",
        hf_split="train",
        headline_column="",
        text_columns=("text",),
        date_column="",
        category_column="label",
        max_articles=100_000,
        description="swahili_news — Swahili mixed-domain text corpus",
    ),
    "ur": DatasetSource(
        lang="ur", country="PK", language_family="Indo-Aryan",
        economic_region="South Asia",
        source_type="varta_json",
        hf_path="rahular/varta",
        hf_config="",
        hf_split="train",
        headline_column="headline",
        text_columns=("text",),
        date_column="publication_date",
        category_column="tags",
        date_format="unix_ms",
        varta_lang_code="ur",
        max_articles=100_000,
        description="Varta Urdu: ~500K news articles from DailyHunt aggregator (2022-2024)",
    ),
}


# ── Pipeline configuration ────────────────────────────────────────────

@dataclass
class MultilingualConfig:
    """Top-level configuration for the multi-language BENI pipeline."""

    seed: int = 42
    output_dir: Path = ROOT / "data"
    processed_dir: Path = ROOT / "data" / "processed"
    reports_dir: Path = ROOT / "data" / "reports"
    checkpoint_dir: Path = ROOT / "data" / "checkpoints"

    # Languages to process (subset of ALL_LANGUAGES)
    languages: list[LanguageCode] = field(default_factory=lambda: list(ALL_LANGUAGES))

    # Per-language source configs
    sources: dict[LanguageCode, DatasetSource] = field(
        default_factory=lambda: dict(DATASET_SOURCES)
    )

    # Processing
    sample_size: int = 100_000        # Target articles per language (0 = all available)
    econ_filter_mode: str = "keyword"  # "keyword" | "keyword+model"
    checkpoint_interval: int = 5_000  # Save checkpoint every N articles

    # Temporal sync
    temporal_granularity: str = "month"  # "month" | "week" | "quarter"
    min_articles_per_month: int = 5      # Drop months with fewer than N articles

    # Output
    export_formats: tuple[str, ...] = ("parquet", "csv")


# ── Singleton ──────────────────────────────────────────────────────────

CONFIG = MultilingualConfig()
