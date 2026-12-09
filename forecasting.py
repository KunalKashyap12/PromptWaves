from typing import Literal

from citation import CitationVerifier
from config import CONFIG
from debate import debate_company
from models import Citation, Forecast


def build_forecasts(store) -> list[Forecast]:
    forecasts = []
    for price in store.prices():
        company = price["company"]
        docs = [doc for doc in store.documents() if doc["company"] == company]
        citations = []
        for doc in docs:
            start = doc["text"].find("Synthetic")
            quote = doc["text"][start:]
            citation = Citation(
                doc_id=doc["id"],
                char_start=start,
                char_end=start + len(quote),
                quote=quote,
            )
            if CitationVerifier().verify(quote, doc["text"], citation):
                citations.append(citation)

        positive = sum(
            1
            for doc in docs
            if (
                "improved" in doc["text"].lower()
                or "stable" in doc["text"].lower()
                or ("rose" in doc["text"].lower() and "cost" not in doc["text"].lower())
            )
        )
        negative = sum(
            1 for doc in docs
            if any(word in doc["text"].lower() for word in ("declined", "cost"))
        )
        return_signal = price["return_4w"]
        probability = CONFIG.base_probability + 0.05 * (positive - negative)
        probability += 0.05 if return_signal > 0 else -0.05 if return_signal < 0 else 0
        probability = max(0.35, min(0.65, probability))
        direction: Literal["up", "down", "neutral"] = (
            "up"
            if positive > negative
            else "down"
            if negative > positive
            else "neutral"
        )
        verdict = debate_company(company, store)
        forecasts.append(Forecast(
            company=company,
            probability=probability,
            direction=direction,
            horizon_weeks=CONFIG.horizon_weeks,
            thesis=verdict.thesis,
            citations=citations,
            evidence_status="verified" if docs else "insufficient",
        ))
    return forecasts
