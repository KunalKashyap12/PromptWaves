from __future__ import annotations

import hashlib
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from backend.config import CONFIG
from backend.llm_client import LLMClient
from backend.models import Forecast, ForecastLedgerEntry
from backend.pipeline.debate import _signal_counts, debate_company
from backend.pipeline.extract import extract_verified_evidence
from backend.storage import Storage


def build_forecasts(
    storage: Storage,
    llm_client: LLMClient | None = None,
    log_ledger: bool = False,
    as_of_cutoff: str | None = None,
) -> list[Forecast]:
    forecasts: list[Forecast] = []
    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")

    for quote in storage.get_quotes():
        docs, citations = extract_verified_evidence(
            quote.company, storage, as_of_cutoff=as_of_cutoff
        )
        pos_docs, neg_docs = _signal_counts(docs)

        # Deterministic probability shrunk toward base rate (50%)
        raw_prob = CONFIG.base_probability + 0.05 * (len(pos_docs) - len(neg_docs))
        if quote.excess_return_4w > 0:
            raw_prob += 0.05
        elif quote.excess_return_4w < 0:
            raw_prob -= 0.05
        probability = round(max(0.35, min(0.65, raw_prob)), 4)

        direction: Literal["up", "down", "neutral"] = (
            "up"
            if len(pos_docs) > len(neg_docs)
            else "down"
            if len(neg_docs) > len(pos_docs)
            else "neutral"
        )
        verdict = debate_company(
            quote.company, storage, llm_client=llm_client, as_of_cutoff=as_of_cutoff
        )
        resolves_on = (
            date.fromisoformat(quote.timestamp[:10]) + timedelta(weeks=CONFIG.horizon_weeks)
        ).isoformat()

        forecast = Forecast(
            company=quote.company,
            probability=probability,
            direction=direction,
            horizon_weeks=CONFIG.horizon_weeks,
            resolves_on=resolves_on,
            thesis=verdict.thesis,
            citations=citations,
            evidence_status="verified" if docs else "insufficient",
        )
        forecasts.append(forecast)

        if log_ledger:
            inputs_sig = "|".join(d.content_hash for d in docs) + f"|{quote.excess_return_4w}"
            inputs_hash = hashlib.sha256(inputs_sig.encode("utf-8")).hexdigest()[:16]
            storage.append_ledger(ForecastLedgerEntry(
                created_at=now_iso,
                company=forecast.company,
                horizon_weeks=forecast.horizon_weeks,
                resolves_on=forecast.resolves_on,
                probability=forecast.probability,
                direction=forecast.direction,
                inputs_hash=inputs_hash,
            ))

    return forecasts
