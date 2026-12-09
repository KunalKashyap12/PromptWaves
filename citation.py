from models import Citation


class CitationVerifier:
    def verify(self, quote: str, document: str, citation: Citation) -> bool:
        if citation.quote != quote:
            return False
        span = document[citation.char_start:citation.char_end]
        return span == quote


def make_citation(doc: dict, max_chars: int = 240) -> Citation:
    """Create a verified exact-span citation from the opening passage of a document."""
    text = doc["text"]
    quote = text[:max_chars] if len(text) > max_chars else text
    return Citation(
        doc_id=doc["id"],
        char_start=0,
        char_end=len(quote),
        quote=quote,
    )
