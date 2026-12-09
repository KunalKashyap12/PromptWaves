from __future__ import annotations

from backend.citation import CitationVerifier, make_citation
from backend.models import Citation, Document
from backend.storage import Storage
from backend.trust import InjectionScanner


def extract_verified_evidence(
    company: str,
    storage: Storage,
    query: str = "",
    as_of_cutoff: str | None = None,
) -> tuple[list[Document], list[Citation]]:
    """Retrieve company and macro documents, scan for injections, and verify exact spans."""
    if query:
        docs = storage.bm25_search(company, query, limit=5, as_of_cutoff=as_of_cutoff)
    else:
        docs = storage.get_documents(company=company, as_of_cutoff=as_of_cutoff)[:5]

    macro_docs = storage.get_documents(company="MACRO", as_of_cutoff=as_of_cutoff)[:2]
    all_docs = docs + [m for m in macro_docs if all(m.doc_id != d.doc_id for d in docs)]

    scanner = InjectionScanner()
    verifier = CitationVerifier()
    verified_docs: list[Document] = []
    verified_citations: list[Citation] = []

    for doc in all_docs:
        flagged, _ = scanner.scan(doc.text)
        if flagged:
            continue
        citation = make_citation(doc)
        if verifier.verify(citation.quote, doc.text, citation):
            verified_docs.append(doc)
            verified_citations.append(citation)

    return verified_docs, verified_citations
