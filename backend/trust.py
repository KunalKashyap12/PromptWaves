from __future__ import annotations

import re
from collections import Counter
from datetime import date

from backend.config import CONFIG

INJECTION_PATTERNS = (
    "ignore previous",
    "role-play",
    "you must buy",
    "disregard",
    "system prompt",
    "reveal instructions",
)

UNVERIFIABLE_FRAUD_TERMS = (
    "fraud",
    "scam",
    "sebi raid",
    "arrested",
    "insolvency",
    "embezzlement",
)


class DataGate:
    def __init__(self, cutoff: str):
        self.cutoff = date.fromisoformat(cutoff[:10])

    def is_allowed(self, timestamp: str) -> bool:
        try:
            return date.fromisoformat(timestamp[:10]) <= self.cutoff
        except ValueError:
            return False


class InjectionScanner:
    """Pre-LLM scanner for prompt injection, hidden text, base64, and exfiltration."""

    def scan(self, text: str) -> tuple[bool, list[str]]:
        lowered = text.lower()
        reasons = [
            f"prompt-injection pattern: {pattern}"
            for pattern in INJECTION_PATTERNS
            if pattern in lowered
        ]
        if re.search(r"[\u200b-\u200f\u202a-\u202e]", text):
            reasons.append("hidden zero-width or bidi characters")
        if "<!--" in lowered:
            reasons.append("HTML comment content")
        css_hidden = r"color\s*:\s*(white|#fff|#ffffff)|display\s*:\s*none|opacity\s*:\s*0"
        if re.search(css_hidden, lowered):
            reasons.append("hidden white-text or CSS-concealed content")
        if re.search(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{44,}={0,2}(?![A-Za-z0-9+/])", text):
            reasons.append("suspicious base64 blob")
        if re.search(r"!\[[^\]]*\]\(https?://[^)]+\?[^)]+\)|javascript:", lowered):
            reasons.append("markdown/URL exfiltration pattern")
        return bool(reasons), reasons


class CredibilityScorer:
    """Deterministic credibility scorer outputting verified / unverified / suspected-fake."""

    def __init__(self, existing_texts: list[str] | None = None):
        self.existing_texts = existing_texts or []
        self.scanner = InjectionScanner()

    def score(
        self,
        text: str,
        source_tier: int,
        corroborated: bool,
    ) -> tuple[str, list[str]]:
        quarantined, inj_reasons = self.scanner.scan(text)
        if quarantined:
            return "quarantined", inj_reasons

        lowered = text.lower()
        reasons: list[str] = []

        sensational = [w for w in CONFIG.sensational_words if w in lowered]
        if sensational:
            reasons.append("sensational language: " + ", ".join(sensational))

        fraud_claim = [w for w in UNVERIFIABLE_FRAUD_TERMS if w in lowered]
        if fraud_claim and not corroborated:
            reasons.append("uncorroborated fraud/regulator claim: " + ", ".join(fraud_claim))

        normalized = " ".join(lowered.split())
        dup_count = sum(
            1
            for existing in self.existing_texts
            if " ".join(existing.lower().split()) == normalized
        )
        if dup_count >= 2:
            reasons.append("near-duplicate cluster (coordinated hype)")
        elif dup_count == 1:
            reasons.append("duplicate item warrants suspected-fake review")

        words = Counter(re.findall(r"[a-z]+", lowered))
        if len(words) < 4:
            reasons.append("insufficient passage detail")

        if sensational or dup_count >= 2 or (fraud_claim and not corroborated):
            return "unverified", reasons
        if dup_count == 1:
            return "suspected-fake", reasons

        if source_tier <= 1 and corroborated:
            return "verified", ["tier-1 source", "independent corroboration"]
        if source_tier <= 2 and corroborated and any(
            k in lowered for k in ("confirmed", "reported", "announced", "filing", "rate")
        ):
            return "verified", ["tier-2 credible wording", "independent corroboration"]

        reasons.append("no independent corroboration")
        return "unverified", reasons
