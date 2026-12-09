from __future__ import annotations

from backend.guardrails import apply_guardrails
from backend.models import Forecast


def explain_forecast(forecast: Forecast) -> dict:
    if forecast.direction == "up":
        what = (
            f"{forecast.company} leans toward outperforming NIFTY 50 over "
            f"{forecast.horizon_weeks} weeks ({round(forecast.probability * 100)}% probability)."
        )
    elif forecast.direction == "down":
        what = (
            f"{forecast.company} leans toward lagging NIFTY 50 over "
            f"{forecast.horizon_weeks} weeks ({round(forecast.probability * 100)}% probability)."
        )
    else:
        what = (
            f"Evidence for {forecast.company} is mixed, so the estimate stays near the "
            f"50% base rate."
        )

    why = apply_guardrails(forecast.thesis)
    risk = apply_guardrails("There is no certainty: market prices can move against any thesis.")
    ignored = "Unverified rumours, duplicate hype bursts, and quarantined injections were excluded."
    return {
        "what": what,
        "why": why,
        "risk": risk,
        "ignored": ignored,
        "hindi": {
            "what": (
                f"{forecast.company} ke liye {forecast.horizon_weeks} hafton ka anumaan "
                f"{round(forecast.probability * 100)}% hai."
            ),
            "why": "Sirf verified aur machine-cited evidence ka istemal kiya gaya hai.",
            "risk": "Bazar ulta bhi chal sakta hai. Koi guaranteed return nahi hai.",
        },
    }
