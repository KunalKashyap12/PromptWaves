import re
from collections import Counter

from config import CONFIG

INJECTION_PATTERNS = (
    "ignore previous",
    "role-play",
    "you must buy",
    "disregard",
    "system prompt",
    "reveal instructions",
    "base64",
)


def scan_injection(text: str) -> tuple[bool, list[str]]:
    lowered = text.lower()
    reasons = [
        f"prompt-injection pattern: {pattern}"
        for pattern in INJECTION_PATTERNS
        if pattern in lowered
    ]
    if re.search(r"[\u200b-\u200f\u202a-\u202e]", text):
        reasons.append("hidden or bidi characters")
    if "<!--" in lowered:
        reasons.append("HTML comment content")
    return bool(reasons), reasons


def credibility(text: str, source_tier: int, corroborated: bool) -> tuple[str, list[str]]:
    quarantined, reasons = scan_injection(text)
    if quarantined:
        return "quarantined", reasons
    reasons = []
    if source_tier <= 1 and corroborated:
        return "verified", ["tier-1 source", "independent corroboration"]
    if source_tier <= 2 and any(word in text.lower() for word in ("confirmed", "reported")):
        reasons.append("credible wording")
    reasons.append("no independent corroboration")
    return "unverified", reasons


class CredibilityScorer:
    def __init__(self, existing_items: list[dict] | None = None):
        self.existing_items = existing_items or []

    def score(self, item: dict, corroborated: bool) -> tuple[str, list[str]]:
        text = item["text"]
        status, reasons = credibility(text, item["source_tier"], corroborated)
        if status == "quarantined":
            return status, reasons

        lowered = text.lower()
        sensational = [word for word in CONFIG.sensational_words if word in lowered]
        if sensational:
            reasons.append("sensational language: " + ", ".join(sensational))

        normalized = " ".join(lowered.split())
        duplicate_count = sum(
            1
            for existing in self.existing_items
            if " ".join(existing["text"].lower().split()) == normalized
        )
        if duplicate_count >= 2:
            reasons.append("near-duplicate burst across feed items")

        words = Counter(re.findall(r"[a-z]+", lowered))
        if len(words) < 4:
            reasons.append("insufficient passage detail")

        if sensational or duplicate_count >= 2:
            return "unverified", reasons
        if duplicate_count == 1:
            return "suspected-fake", [
                *reasons,
                "duplicate item warrants suspected-fake review",
            ]
        return status, reasons


class OutputScanner:
    _BLOCKED_NAMES = ("Reliance", "TCS", "Infosys", "HDFC", "ICICI", "SBI")

    def scan(self, text: str) -> tuple[bool, list[str]]:
        matches = [name for name in self._BLOCKED_NAMES if name.lower() in text.lower()]
        if matches:
            return False, [f"blocked real-world name: {name}" for name in matches]
        return True, []
