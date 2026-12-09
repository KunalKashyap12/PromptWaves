import re


class PassageRetriever:
    def __init__(self, documents: list[dict]):
        self.documents = documents

    def search(self, company: str, query: str, limit: int = 5) -> list[dict]:
        terms = set(re.findall(r"[a-z0-9]+", query.lower()))
        ranked: list[tuple[int, dict]] = []
        for document in self.documents:
            if document["company"] != company:
                continue
            words = set(re.findall(r"[a-z0-9]+", document["text"].lower()))
            score = len(terms & words)
            if score:
                ranked.append((score, document))
        ranked.sort(key=lambda row: (-row[0], row[1]["timestamp"], row[1]["id"]))
        return [document for _, document in ranked[:limit]]
