from __future__ import annotations

from typing import Literal

from backend.citation import CitationVerifier, make_citation
from backend.config import CONFIG
from backend.llm_client import LLMClient
from backend.models import Citation, DebateArgument, Document, JudgeVerdict, MarketQuote
from backend.pipeline.extract import extract_verified_evidence
from backend.prompts import build_prompt
from backend.storage import Storage

POSITIVE_TERMS = ("improved", "stable", "outperformed", "gain", "growth", "takeover", "rose")
NEGATIVE_TERMS = ("declined", "risks", "cost", "lagged", "loss", "pressure")


def _signal_counts(docs: list[Document]) -> tuple[list[Document], list[Document]]:
    pos = [
        d
        for d in docs
        if any(w in d.text.lower() for w in POSITIVE_TERMS)
        and not ("rose" in d.text.lower() and "cost" in d.text.lower())
    ]
    neg = [d for d in docs if any(w in d.text.lower() for w in NEGATIVE_TERMS)]
    return pos, neg


def _filter_valid_citations(
    citations: list[Citation], docs_by_id: dict[str, Document], verifier: CitationVerifier
) -> list[Citation]:
    valid: list[Citation] = []
    for cit in citations:
        doc = docs_by_id.get(cit.doc_id)
        if doc and verifier.verify(cit.quote, doc.text, cit):
            valid.append(cit)
    return valid


def _deterministic_debate(
    quote: MarketQuote,
    docs: list[Document],
    citations: list[Citation],
) -> JudgeVerdict:
    pos_docs, neg_docs = _signal_counts(docs)
    bull = DebateArgument(
        role="bull",
        position="supports" if pos_docs else "neutral",
        claim=(
            "Verified passages show positive operating or relative performance signals."
            if pos_docs
            else "Insufficient positive operating evidence in verified passages."
        ),
        citations=[make_citation(d) for d in pos_docs] if pos_docs else citations[:1],
    )
    bear = DebateArgument(
        role="bear",
        position="opposes" if neg_docs else "neutral",
        claim=(
            "Verified passages highlight cost, margin, or relative underperformance risks."
            if neg_docs
            else "No verified passage identifies a direct downside signal."
        ),
        citations=[make_citation(d) for d in neg_docs] if neg_docs else citations[:1],
    )
    quant = DebateArgument(
        role="quant",
        position="supports" if quote.excess_return_4w > 0 else "opposes",
        claim=(
            f"4-week return is {quote.return_4w * 100:+.2f}% "
            f"({quote.excess_return_4w * 100:+.2f}% vs {CONFIG.benchmark_name}) "
            f"with {quote.volatility * 100:.1f}% annualized volatility."
        ),
        citations=citations[:1],
    )

    balanced = bool(pos_docs) and bool(neg_docs)
    confidence: Literal["thin", "moderate"] = (
        "moderate" if len(docs) >= 2 or balanced else "thin"
    )
    if balanced:
        thesis = "Evidence is mixed; the forecast remains anchored near the 50% base rate."
    elif pos_docs and not neg_docs:
        thesis = "Verified evidence is constructive, with limited downside detail."
    elif neg_docs and not pos_docs:
        thesis = "Verified evidence is cautious, with material downside detail."
    else:
        thesis = "Insufficient evidence for a strong directional thesis."

    return JudgeVerdict(
        thesis=thesis,
        what_would_change_mind=(
            "A Tier-1 exchange filing or corroborated earnings update shifting margin or guidance."
        ),
        confidence_label=confidence,
        arguments=[bull, bear, quant],
    )


def debate_company(
    company: str,
    storage: Storage,
    llm_client: LLMClient | None = None,
    as_of_cutoff: str | None = None,
) -> JudgeVerdict:
    quotes = {q.company: q for q in storage.get_quotes()}
    quote = quotes[company]
    docs, citations = extract_verified_evidence(company, storage, as_of_cutoff=as_of_cutoff)

    if llm_client is not None and not llm_client.using_fallback and docs:
        try:
            data_block = "\n".join(
                f"[{d.doc_id}] ({d.source}, {d.as_of}): {d.text}" for d in docs
            )
            prompt = build_prompt("debate.txt") + f"\n\n<DATA>\n{data_block}\n</DATA>"
            verdict = llm_client.generate(prompt, JudgeVerdict, model=CONFIG.debate_model)
            docs_by_id = {d.doc_id: d for d in docs}
            verifier = CitationVerifier()
            cleaned_args: list[DebateArgument] = []
            for arg in verdict.arguments:
                valid_cits = _filter_valid_citations(arg.citations, docs_by_id, verifier)
                if not valid_cits:
                    continue
                cited_texts = [docs_by_id[c.doc_id].text for c in valid_cits]
                nums_ok, _ = verifier.verify_numeric_claims(arg.claim, cited_texts)
                if nums_ok:
                    cleaned_args.append(arg.model_copy(update={"citations": valid_cits}))
            if len(cleaned_args) >= 3:
                return verdict.model_copy(update={"arguments": cleaned_args})
        except RuntimeError:
            pass

    return _deterministic_debate(quote, docs, citations)
