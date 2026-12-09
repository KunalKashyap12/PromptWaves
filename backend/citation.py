from __future__ import annotations

import re

from backend.models import Citation, Document


def _normalize_number(token: str) -> str:
    cleaned = token.replace(",", "").rstrip("%")
    if "." in cleaned:
        cleaned = cleaned.rstrip("0").rstrip(".")
    return cleaned


def extract_numbers(text: str) -> set[str]:
    raw = re.findall(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?%?", text)
    return {_normalize_number(tok) for tok in raw if _normalize_number(tok)}


class CitationVerifier:
    """Machine-verifies exact character spans and numeric grounding against stored Documents."""

    def verify(self, quote: str, document_text: str, citation: Citation) -> bool:
        if citation.quote != quote:
            return False
        if citation.char_end > len(document_text):
            return False
        return document_text[citation.char_start : citation.char_end] == quote

    def verify_numeric_claims(self, prose: str, cited_texts: list[str]) -> tuple[bool, list[str]]:
        prose_nums = extract_numbers(prose)
        if not prose_nums:
            return True, []
        source_nums: set[str] = set()
        for text in cited_texts:
            source_nums |= extract_numbers(text)
        missing = sorted(prose_nums - source_nums)
        return not missing, missing


def make_citation(doc: Document, max_chars: int = 240) -> Citation:
    quote = doc.text[:max_chars] if len(doc.text) > max_chars else doc.text
    return Citation(
        doc_id=doc.doc_id,
        char_start=0,
        char_end=len(quote),
        quote=quote,
    )
