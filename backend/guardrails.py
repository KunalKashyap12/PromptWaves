from __future__ import annotations

import re

from backend.config import CONFIG


def apply_guardrails(text: str) -> str:
    cleaned = " ".join(text.split())
    for phrase in CONFIG.forbidden_promises:
        cleaned = re.sub(re.escape(phrase), "[blocked]", cleaned, flags=re.IGNORECASE)
    if CONFIG.disclosure not in cleaned:
        cleaned = f"{cleaned} {CONFIG.disclosure}".strip()
    return cleaned
