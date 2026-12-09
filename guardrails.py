FORBIDDEN_PROMISES = (
    "guaranteed",
    "sure-shot",
    "you should buy",
    "risk-free",
)


DISCLOSURE = "Educational, paper trading only. Not investment advice."


def apply_guardrails(text: str) -> str:
    cleaned = " ".join(text.split())
    lowered = cleaned.lower()
    for phrase in FORBIDDEN_PROMISES:
        if phrase in lowered:
            cleaned = cleaned.replace(phrase, "[blocked]")
            cleaned = cleaned.replace(phrase.capitalize(), "[blocked]")
    if DISCLOSURE not in cleaned:
        cleaned = f"{cleaned} {DISCLOSURE}"
    return cleaned
