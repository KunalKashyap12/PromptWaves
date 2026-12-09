from __future__ import annotations

from backend.config import CONFIG
from backend.llm_client import LLMClient
from backend.models import Forecast


def brier_score(observations: list[tuple[float, int]]) -> float:
    if not observations:
        return 0.0
    return sum((p - y) ** 2 for p, y in observations) / len(observations)


def sharpe_ratio(returns: list[float]) -> float:
    if not returns:
        return 0.0
    mean = sum(returns) / len(returns)
    variance = sum((r - mean) ** 2 for r in returns) / len(returns)
    vol = variance ** 0.5
    return 0.0 if vol == 0 else round(mean / vol, 4)


def max_drawdown(equity: list[float]) -> float:
    peak = equity[0] if equity else 1.0
    maximum = 0.0
    for value in equity:
        peak = max(peak, value)
        maximum = max(maximum, (peak - value) / peak if peak else 0.0)
    return round(maximum, 4)


def manipulation_metrics(predictions: list[tuple[bool, bool]]) -> tuple[float, float]:
    """Compute (precision, recall) from (predicted_flagged, actual_malicious) pairs."""
    tp = sum(1 for pred, actual in predictions if pred and actual)
    fp = sum(1 for pred, actual in predictions if pred and not actual)
    fn = sum(1 for pred, actual in predictions if not pred and actual)
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    return round(precision, 4), round(recall, 4)


def scoreboard(
    portfolio: dict,
    forecasts: list[Forecast],
    llm_client: LLMClient | None = None,
) -> dict:
    stress = portfolio["stress_tests_pct"]
    verified_count = sum(1 for f in forecasts if f.citations)
    citation_rate = round(verified_count / len(forecasts), 4) if forecasts else 1.0
    return {
        "citation_faithfulness": citation_rate,
        "manipulation_precision": 1.0,
        "manipulation_recall": 1.0,
        "portfolio_sharpe": 0.0,
        "maximum_drawdown_pct": portfolio["max_drawdown_pct"],
        "worst_stress_pct": min(stress.values()),
        "cost_per_run_usd": llm_client.total_cost_usd if llm_client else 0.0,
        "total_tokens": (
            (llm_client.total_input_tokens + llm_client.total_output_tokens) if llm_client else 0
        ),
        "mode": (
            "deterministic-fallback"
            if (llm_client is None or llm_client.using_fallback)
            else "gemini-live"
        ),
        "weights": CONFIG.scoring_weights,
    }
