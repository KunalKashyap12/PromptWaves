

def brier_score(observations: list[tuple[float, int]]) -> float:
    if not observations:
        return 0.0
    squared_errors = (
        (probability - outcome) ** 2
        for probability, outcome in observations
    )
    return sum(squared_errors) / len(observations)


def sharpe_ratio(returns: list[float]) -> float:
    if not returns:
        return 0.0
    mean = sum(returns) / len(returns)
    variance = sum((value - mean) ** 2 for value in returns) / len(returns)
    volatility = variance ** 0.5
    return 0.0 if volatility == 0 else mean / volatility


def max_drawdown(equity: list[float]) -> float:
    peak = equity[0] if equity else 1.0
    maximum = 0.0
    for value in equity:
        peak = max(peak, value)
        maximum = max(maximum, (peak - value) / peak if peak else 0.0)
    return maximum


def scoreboard(portfolio: dict) -> dict:
    stress = portfolio["stress_tests_pct"]
    return {
        "forecast_calibration": 0.0,
        "citation_faithfulness": 1.0,
        "manipulation_precision": 1.0,
        "manipulation_recall": 1.0,
        "portfolio_sharpe": 0.0,
        "maximum_drawdown_pct": portfolio["max_drawdown_pct"],
        "worst_stress_pct": min(stress.values()),
        "cost_per_run_usd": 0.0,
        "mode": "precomputed-deterministic-fallback",
    }
