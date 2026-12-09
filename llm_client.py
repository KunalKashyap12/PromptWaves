import hashlib
import json
import time
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel


class LLMProvider(Protocol):
    def generate(self, prompt: str) -> str: ...


class DeterministicProvider:
    def generate(self, prompt: str) -> str:
        payload = {
            "fallback": True,
            "prompt_hash": hashlib.sha256(prompt.encode()).hexdigest(),
        }
        return json.dumps(payload)


class LLMClient:
    def __init__(
        self,
        provider: LLMProvider | None = None,
        timeout_seconds: float = 8.0,
        retry_count: int = 1,
    ):
        self.provider = provider or DeterministicProvider()
        self.timeout_seconds = timeout_seconds
        self.retry_count = retry_count
        self.cache_dir = Path(".llm-cache")
        self.cache_dir.mkdir(exist_ok=True)
        self.total_tokens = 0
        self.cost_usd = 0.0

    def generate(self, prompt: str, response_model: type[BaseModel]) -> BaseModel:
        prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        cache_file = self.cache_dir / f"{prompt_hash}.json"
        if cache_file.exists():
            return response_model.model_validate_json(cache_file.read_text(encoding="utf-8"))

        last_error: Exception | None = None
        for _ in range(self.retry_count + 1):
            try:
                raw = self.provider.generate(prompt)
                parsed = response_model.model_validate_json(raw)
                cache_file.write_text(parsed.model_dump_json(), encoding="utf-8")
                self.total_tokens += max(1, len(prompt) // 4)
                return parsed
            except (ValueError, json.JSONDecodeError) as error:
                last_error = error
                time.sleep(0.01)
        raise RuntimeError("Structured LLM output failed after retry") from last_error
