from guardrails import apply_guardrails


def explain_forecast(forecast) -> dict:
    if forecast.direction == "up":
        what = "The estimate leans toward outperforming in the shown horizon."
    elif forecast.direction == "down":
        what = "The estimate leans toward underperforming in the shown horizon."
    else:
        what = "The evidence is too mixed for a clear direction."
    why = apply_guardrails(forecast.thesis)
    risk = "There is no certainty: prices can move in the opposite direction."
    ignored = "Unverified posts, rumours, and quarantined documents were excluded."
    return {
        "what": what,
        "why": why,
        "risk": apply_guardrails(risk),
        "ignored": ignored,
        "hindi": {
            "what": "Anumaan dikhaye hue samay mein disha ka sanket deta hai.",
            "why": "Sirf sacchi aur machine se mile evidence ka istemal hua hai.",
            "risk": "Bazar ulta bhi chal sakta hai. Nischit return nahi hai.",
        },
    }
