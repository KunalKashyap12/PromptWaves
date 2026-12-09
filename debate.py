from typing import Literal

from citation import make_citation
from models import DebateArgument, JudgeVerdict


def debate_company(company: str, store) -> JudgeVerdict:
    docs = [
        doc for doc in store.documents()
        if doc["company"] == company
    ]
    price = next(
        price for price in store.prices()
        if price["company"] == company
    )

    citations = [make_citation(doc) for doc in docs]
    positive_words = ("improved", "stable", "outperformed", "gain", "growth", "takeover")
    negative_words = ("declined", "risks", "cost", "lagged", "loss", "pressure")
    positive = [
        doc["text"]
        for doc in docs
        if (
            any(word in doc["text"].lower() for word in positive_words)
            or ("rose" in doc["text"].lower() and "cost" not in doc["text"].lower())
        )
    ]
    negative = [
        doc["text"] for doc in docs
        if any(word in doc["text"].lower() for word in negative_words)
    ]

    bull = DebateArgument(
        role="bull",
        position="supports",
        claim="The verified passages include positive operating or stability evidence.",
        citations=citations,
    )
    bear = DebateArgument(
        role="bear",
        position="opposes" if negative else "neutral",
        claim=(
            "A verified passage identifies cost or margin pressure."
            if negative
            else "No verified passage identifies a direct downside signal."
        ),
        citations=(
            [make_citation(doc) for doc in docs if doc["text"] in negative]
            if negative
            else citations[:1]
        ),
    )
    quant = DebateArgument(
        role="quant",
        position="supports" if price["return_4w"] > 0 else "opposes",
        claim="The deterministic 4-week return statistic is " + (
            f"positive at {price['return_4w'] * 100:.1f} percent."
            if price["return_4w"] > 0
            else f"negative at {price['return_4w'] * 100:.1f} percent."
        ),
        citations=citations,
    )

    balanced = len(positive) > 0 and len(negative) > 0
    confidence: Literal["thin", "moderate"] = (
        "moderate" if len(docs) >= 2 or balanced else "thin"
    )
    verdict = "Evidence is mixed; the base estimate should remain close to 50%." if balanced else (
        "Verified evidence is constructive, with limited downside detail."
        if positive and not negative
        else "Verified evidence is cautious, with material downside detail."
        if negative and not positive
        else "Evidence is insufficient for a directional thesis."
    )

    return JudgeVerdict(
        thesis=verdict,
        what_would_change_mind=(
            "A verified filing or independent report with a new operating or margin result."
        ),
        confidence_label=confidence,
        arguments=[bull, bear, quant],
    )
