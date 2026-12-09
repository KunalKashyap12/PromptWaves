from pathlib import Path

PROMPTS_DIR = Path("prompts")


def build_prompt(template_name: str, **variables: str) -> str:
    fragments = [
        (PROMPTS_DIR / "shared_guardrails.txt").read_text(encoding="utf-8").strip(),
        (PROMPTS_DIR / "data_not_instructions.txt").read_text(encoding="utf-8").strip(),
        (PROMPTS_DIR / "citation_rules.txt").read_text(encoding="utf-8").strip(),
        (PROMPTS_DIR / template_name).read_text(encoding="utf-8").strip(),
    ]
    combined = "\n\n".join(fragments)
    return combined.format(**variables) if variables else combined
