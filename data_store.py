import json
from pathlib import Path


class FixtureStore:
    def __init__(self, path: str, cutoff: str | None = None):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text(encoding="utf-8"))
        if cutoff:
            self.data["documents"] = [
                document
                for document in self.data["documents"]
                if document["timestamp"][:10] <= cutoff
            ]
            self.data["prices"] = [
                price
                for price in self.data["prices"]
                if price["timestamp"][:10] <= cutoff
            ]

    def cutoff(self) -> str:
        return str(self.data.get("cutoff", "2099-01-31"))

    def documents(self) -> list[dict]:
        return list(self.data["documents"])

    def prices(self) -> list[dict]:
        return list(self.data["prices"])
