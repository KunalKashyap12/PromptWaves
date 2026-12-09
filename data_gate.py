from datetime import date


class DataGate:
    def __init__(self, cutoff: str):
        self.cutoff = date.fromisoformat(cutoff)

    def is_allowed(self, timestamp: str) -> bool:
        try:
            return date.fromisoformat(timestamp[:10]) <= self.cutoff
        except ValueError:
            return False
