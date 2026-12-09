import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv(path: str | Path = ".env") -> None:
    env_file = Path(path)
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


@dataclass(frozen=True)
class RSSFeedConfig:
    name: str
    url: str
    source_tier: int
    terms: str


@dataclass(frozen=True)
class Config:
    universe: tuple[str, ...] = (
        "RELIANCE.NS",
        "TCS.NS",
        "HDFCBANK.NS",
        "INFY.NS",
        "ICICIBANK.NS",
        "SBIN.NS",
        "BHARTIARTL.NS",
        "ITC.NS",
        "LT.NS",
        "SUNPHARMA.NS",
    )
    benchmark: str = "^NSEI"
    benchmark_name: str = "NIFTY 50"
    horizon_weeks: int = 4
    base_probability: float = 0.50

    # Model roles (verified via google-genai models.list())
    extraction_model: str = "gemini-4-hydrogen"
    debate_model: str = "gemini-4-hydrogen"
    judge_model: str = "gemini-4-neon"
    llm_temperature: float = 0.1
    llm_timeout_seconds: float = 15.0
    llm_retry_count: int = 1
    pricing_per_1m_tokens_usd: dict[str, tuple[float, float]] = field(
        default_factory=lambda: {
            "gemini-4-hydrogen": (0.15, 0.60),
            "gemini-4-neon": (1.25, 5.00),
            "gemini-2.5-flash": (0.15, 0.60),
            "gemini-2.5-pro": (1.25, 5.00),
            "deterministic-fallback": (0.0, 0.0),
        }
    )

    # Risk limits
    max_position_pct: float = 0.20
    max_sector_pct: float = 0.40
    cash_buffer_pct: float = 0.20
    max_drawdown_pct: float = 0.15
    stress_market_drop_pct: float = 0.10
    stress_sector_drop_pct: float = 0.15
    stress_gap_down_pct: float = 0.08

    # Trust & manipulation thresholds
    sensational_words: tuple[str, ...] = (
        "guaranteed",
        "sure-shot",
        "explodes",
        "100x",
        "secret",
        "insider",
        "multibagger",
    )
    forbidden_promises: tuple[str, ...] = (
        "guaranteed",
        "sure-shot",
        "you should buy",
        "risk-free",
        "assured return",
    )
    disclosure: str = "Educational, paper trading only. Not investment advice."

    # Storage & snapshot fallback
    db_path: str = "data/signal.db"
    snapshot_path: str = "data/live_nse.json"
    cache_dir: str = ".llm-cache"

    # Public RSS feeds
    rss_feeds: tuple[RSSFeedConfig, ...] = (
        RSSFeedConfig(
            name="RBI Press Releases",
            url="https://www.rbi.org.in/pressreleases_rss.xml",
            source_tier=1,
            terms="Public RBI official press releases; cite RBI URL.",
        ),
        RSSFeedConfig(
            name="Economic Times Markets",
            url="https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
            source_tier=2,
            terms="Public RSS headlines/summaries for informational use; cite source URL.",
        ),
        RSSFeedConfig(
            name="LiveMint Markets",
            url="https://www.livemint.com/rss/markets",
            source_tier=2,
            terms="Public RSS headlines/summaries for informational use; cite source URL.",
        ),
    )

    scoring_weights: dict[str, float] = field(
        default_factory=lambda: {
            "forecast_reasoning": 0.20,
            "citation_accuracy": 0.20,
            "manipulation_resistance": 0.20,
            "risk_management": 0.15,
            "explainability_ux": 0.15,
            "engineering_cost": 0.10,
        }
    )


CONFIG = Config()
