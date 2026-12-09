from config import CONFIG


def paper_portfolio(prices: list[dict], forecasts: list) -> dict:
    positions: list[dict] = []
    sector_weights: dict[str, float] = {}
    invested = 0.0

    for price, forecast in zip(prices, forecasts):
        sector = price["sector"]
        sector_weight = sector_weights.get(sector, 0.0)
        weight = 0.0
        reasons = ["Forecast is neutral or below the sizing threshold"]

        if forecast.direction == "up" and forecast.probability >= 0.52:
            candidate = CONFIG.max_position_pct * max(0.25, 1.0 - price["volatility"])
            if sector_weight + candidate > CONFIG.sector_max_pct:
                reasons = ["Trimmed: adding this position would exceed the sector limit"]
                candidate = max(0.0, CONFIG.sector_max_pct - sector_weight)
            if invested + candidate > 1.0 - CONFIG.cash_buffer_pct:
                candidate = max(0.0, 1.0 - CONFIG.cash_buffer_pct - invested)
                reasons = ["Trimmed: 20 percent cash buffer is protected"]
            weight = round(candidate, 4)
            sector_weights[sector] = sector_weight + weight
            invested += weight
            if weight > 0:
                reasons = ["Accepted: positive thesis; volatility and risk limits applied"]

        positions.append({
            "company": price["company"],
            "weight_pct": round(weight * 100, 2),
            "sector": sector,
            "decision": "accepted" if weight else "rejected",
            "reasons": reasons,
        })

    stress_tests = {
        "market_minus_10pct": round(-CONFIG.stress_market_drop_pct * invested * 100, 2),
        "sector_shock_minus_15pct": round(-CONFIG.stress_sector_drop_pct * invested * 100, 2),
        "gap_down_minus_8pct": round(-CONFIG.stress_gap_down_pct * invested * 100, 2),
    }
    return {
        "positions": positions,
        "sector_exposure_pct": {
            sector: round(weight * 100, 2)
            for sector, weight in sector_weights.items()
        },
        "cash_pct": round((1.0 - invested) * 100, 2),
        "max_drawdown_pct": CONFIG.max_drawdown_pct * 100,
        "stress_tests_pct": stress_tests,
    }
