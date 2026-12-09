from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    data_path: str = "data/live_nse.json"
    cutoff: str = "2026-12-09"
    horizon_weeks: int = 4
    base_probability: float = 0.50
    max_position_pct: float = 0.20
    cash_buffer_pct: float = 0.20
    max_drawdown_pct: float = 0.15
    model: str = "Google Gemini - deterministic fallback enabled"
    sensational_words: tuple[str, ...] = (
        "guaranteed",
        "sure-shot",
        "explodes",
        "100x",
        "secret",
        "insider",
    )
    sector_max_pct: float = 0.40
    stress_market_drop_pct: float = 0.10
    stress_sector_drop_pct: float = 0.15
    stress_gap_down_pct: float = 0.08


CONFIG = Config()
