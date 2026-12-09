from models import Citation


class CitationVerifier:
    def verify(self, quote: str, document: str, citation: Citation) -> bool:
        if citation.quote != quote:
            return False
        span = document[citation.char_start:citation.char_end]
        return span == quote
