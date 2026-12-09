from __future__ import annotations

from backend.config import CONFIG
from backend.models import Forecast, MarketQuote


def paper_portfolio(quotes: list[MarketQuote], forecasts: list[Forecast]) -> dict:
    positions: list[dict] = []
    sector_weights: dict[str, float] = {}
    invested = 0.0
    forecast_by_company = {f.company: f for f in forecasts}

    for quote in quotes:
        forecast = forecast_by_company.get(quote.company)
        sector = quote.sector
        sector_weight = sector_weights.get(sector, 0.0)
        weight = 0.0
        decision = "rejected"
        reasons = ["Forecast is neutral or below the 52% sizing threshold"]

        if forecast and forecast.direction == "up" and forecast.probability >= 0.52:
            candidate = CONFIG.max_position_pct * max(0.25, 1.0 - quote.volatility)
            trimmed = False
            trim_reasons: list[str] = []

            if sector_weight + candidate > CONFIG.max_sector_pct:
                candidate = max(0.0, CONFIG.max_sector_pct - sector_weight)
                trimmed = True
                trim_reasons.append(
                    f"Trimmed: {sector} exposure capped at {CONFIG.max_sector_pct * 100:.0f}%"
                )

            max_invested = 1.0 - CONFIG.cash_buffer_pct
            if invested + candidate > max_invested:
                candidate = max(0.0, max_invested - invested)
                trimmed = True
                trim_reasons.append(
                    f"Trimmed: {CONFIG.cash_buffer_pct * 100:.0f}% cash buffer protected"
                )

            weight = round(candidate, 4)
            if weight > 0:
                sector_weights[sector] = sector_weight + weight
                invested += weight
                decision = "trimmed" if trimmed else "accepted"
                reasons = (
                    trim_reasons
                    if trimmed
                    else ["Accepted: positive thesis; volatility & risk limits applied"]
                )
            else:
                decision = "rejected"
                reasons = trim_reasons or ["Rejected: zero allocation after limits"]

        positions.append({
            "company": quote.company,
            "short_name": quote.short_name,
            "weight_pct": round(weight * 100, 2),
            "sector": sector,
            "decision": decision,
            "reasons": reasons,
        })

    max_pos_pct = max((p["weight_pct"] for p in positions), default=0.0)
    stress_tests = {
        "market_minus_10pct": round(-CONFIG.stress_market_drop_pct * invested * 100, 2),
        "sector_shock_minus_15pct": round(
            -CONFIG.stress_sector_drop_pct * max(sector_weights.values(), default=0.0) * 100, 2
        ),
        "single_stock_gap_down_minus_8pct": round(
            -CONFIG.stress_gap_down_pct * (max_pos_pct / 100.0) * 100, 2
        ),
    }
    return {
        "positions": positions,
        "sector_exposure_pct": {
            sector: round(weight * 100, 2) for sector, weight in sector_weights.items()
        },
        "cash_pct": round((1.0 - invested) * 100, 2),
        "invested_pct": round(invested * 100, 2),
        "max_drawdown_pct": CONFIG.max_drawdown_pct * 100,
        "stress_tests_pct": stress_tests,
    }
