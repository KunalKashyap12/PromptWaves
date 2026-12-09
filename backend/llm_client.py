from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Protocol, TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel

from backend.config import CONFIG

TModel = TypeVar("TModel", bound=BaseModel)


class LLMUsageResult(BaseModel):
    raw_json: str
    input_tokens: int = 0
    output_tokens: int = 0
    model: str = "deterministic-fallback"


class LLMProvider(Protocol):
    def generate_structured(
        self,
        prompt: str,
        response_model: type[TModel],
        model: str,
    ) -> LLMUsageResult: ...


def discover_gemini_models(api_key: str | None = None) -> list[str]:
    key = api_key or os.getenv("GEMINI_API_KEY")
    if not key:
        return []
    client = genai.Client(api_key=key)
    return [m.name for m in client.models.list() if m.name]


class GeminiProvider:
    def __init__(self, api_key: str | None = None):
        key = api_key or os.getenv("GEMINI_API_KEY")
        if not key:
            raise ValueError("GEMINI_API_KEY is not set")
        self.client = genai.Client(api_key=key)

    def generate_structured(
        self,
        prompt: str,
        response_model: type[TModel],
        model: str,
    ) -> LLMUsageResult:
        response = self.client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=CONFIG.llm_temperature,
                response_mime_type="application/json",
                response_schema=response_model,
            ),
        )
        raw_text = response.text or "{}"
        usage = getattr(response, "usage_metadata", None)
        in_tok = int(getattr(usage, "prompt_token_count", 0) or 0)
        out_tok = int(getattr(usage, "candidates_token_count", 0) or 0)
        return LLMUsageResult(
            raw_json=raw_text,
            input_tokens=in_tok,
            output_tokens=out_tok,
            model=model,
        )


class DeterministicProvider:
    def generate_structured(
        self,
        prompt: str,
        response_model: type[TModel],
        model: str,
    ) -> LLMUsageResult:
        raise RuntimeError("DeterministicProvider does not generate freeform LLM JSON")


class LLMClient:
    def __init__(
        self,
        provider: LLMProvider | None = None,
        cache_dir: str | Path = CONFIG.cache_dir,
        retry_count: int = CONFIG.llm_retry_count,
    ):
        if provider is not None:
            self.provider = provider
        elif os.getenv("GEMINI_API_KEY"):
            self.provider = GeminiProvider()
        else:
            self.provider = DeterministicProvider()
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.retry_count = retry_count
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost_usd = 0.0
        self.using_fallback = isinstance(self.provider, DeterministicProvider)

    def _estimate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        in_price, out_price = CONFIG.pricing_per_1m_tokens_usd.get(model, (0.0, 0.0))
        return round((input_tokens * in_price + output_tokens * out_price) / 1_000_000.0, 6)

    def generate(
        self,
        prompt: str,
        response_model: type[TModel],
        model: str = CONFIG.extraction_model,
    ) -> TModel:
        key_material = f"{model}:{response_model.__name__}:{prompt}"
        prompt_hash = hashlib.sha256(key_material.encode("utf-8")).hexdigest()
        cache_file = self.cache_dir / f"{prompt_hash}.json"
        if cache_file.exists():
            return response_model.model_validate_json(cache_file.read_text(encoding="utf-8"))

        last_error: Exception | None = None
        for attempt in range(self.retry_count + 1):
            try:
                usage = self.provider.generate_structured(prompt, response_model, model)
                parsed = response_model.model_validate_json(usage.raw_json)
                cache_file.write_text(parsed.model_dump_json(), encoding="utf-8")
                self.total_input_tokens += usage.input_tokens
                self.total_output_tokens += usage.output_tokens
                self.total_cost_usd += self._estimate_cost(
                    usage.model, usage.input_tokens, usage.output_tokens
                )
                return parsed
            except (ValueError, json.JSONDecodeError, RuntimeError, genai_errors.APIError) as exc:
                last_error = exc
                time.sleep(0.2 * (attempt + 1))
        raise RuntimeError("Structured LLM output failed after retry") from last_error
