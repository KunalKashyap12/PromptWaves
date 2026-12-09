from pathlib import Path

import pytest

from backend.config import CONFIG
from backend.llm_client import LLMClient, LLMUsageResult
from backend.models import Citation, ForecastLedgerEntry
from backend.providers.market import SnapshotMarketProvider
from backend.providers.news import match_company, parse_rss_date, strip_html
from backend.storage import Storage


def test_snapshot_market_provider_loads_live_snapshot():
    provider = SnapshotMarketProvider(CONFIG.snapshot_path)
    index_snap, quotes, docs = provider.fetch_universe()
    assert index_snap.symbol
    assert len(quotes) >= 5
    assert len(docs) >= 5
    assert all(doc.content_hash for doc in docs)


def test_rss_helpers_clean_html_and_match_company():
    cleaned = strip_html("<p>RBI &amp; <b>SEBI</b> update</p>")
    assert cleaned == "RBI & SEBI update"
    assert parse_rss_date("Wed, 09 Dec 2026 18:30:00", "2026-12-09") == "2026-12-09"
    assert match_company("TCS signs multi-year cloud contract") == "TCS.NS"
    assert match_company("RBI keeps repo rate unchanged") == "MACRO"


def test_sqlite_storage_documents_ledger_and_bm25(tmp_path: Path):
    storage = Storage(tmp_path / "test.db")
    _, quotes, docs = SnapshotMarketProvider(CONFIG.snapshot_path).fetch_universe()
    inserted = storage.upsert_documents(docs)
    assert inserted == len(docs)
    # Immutable: re-inserting same doc_ids inserts 0
    assert storage.upsert_documents(docs) == 0

    storage.upsert_quotes(quotes)
    assert len(storage.get_quotes()) == len(quotes)

    hits = storage.bm25_search("RELIANCE.NS", "volatility close NIFTY", limit=2)
    assert hits
    assert all(h.company == "RELIANCE.NS" for h in hits)

    entry = ForecastLedgerEntry(
        created_at="2026-12-09T12:00:00Z",
        company="RELIANCE.NS",
        horizon_weeks=4,
        resolves_on="2027-01-06",
        probability=0.55,
        direction="up",
        inputs_hash="abc123",
    )
    storage.append_ledger(entry)
    assert len(storage.get_ledger("RELIANCE.NS")) == 1


def test_llm_client_caches_and_tracks_cost(tmp_path: Path):
    class FakeProvider:
        def __init__(self) -> None:
            self.calls = 0

        def generate_structured(self, prompt: str, response_model, model: str) -> LLMUsageResult:
            self.calls += 1
            return LLMUsageResult(
                raw_json='{"doc_id":"d1","char_start":0,"char_end":4,"quote":"Test"}',
                input_tokens=100,
                output_tokens=50,
                model="gemini-2.5-flash",
            )

    fake = FakeProvider()
    client = LLMClient(provider=fake, cache_dir=tmp_path / "cache")
    first = client.generate("extract", Citation, model="gemini-2.5-flash")
    second = client.generate("extract", Citation, model="gemini-2.5-flash")
    assert first == second
    assert fake.calls == 1
    assert client.total_input_tokens == 100
    assert client.total_cost_usd > 0

    class BrokenProvider:
        def generate_structured(self, prompt: str, response_model, model: str) -> LLMUsageResult:
            return LLMUsageResult(raw_json="not-json", model="gemini-2.5-flash")

    broken = LLMClient(provider=BrokenProvider(), cache_dir=tmp_path / "cache2", retry_count=1)
    with pytest.raises(RuntimeError):
        broken.generate("bad", Citation)
