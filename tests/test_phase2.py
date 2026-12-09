from pathlib import Path

from backend.config import CONFIG
from backend.models import JudgeVerdict
from backend.pipeline.debate import debate_company
from backend.pipeline.extract import extract_verified_evidence
from backend.pipeline.forecast import build_forecasts
from backend.providers.market import SnapshotMarketProvider
from backend.storage import Storage


def test_extract_debate_and_forecast_pipeline(tmp_path: Path):
    storage = Storage(tmp_path / "phase2.db")
    _, quotes, docs = SnapshotMarketProvider(CONFIG.snapshot_path).fetch_universe()
    storage.upsert_quotes(quotes)
    storage.upsert_documents(docs)

    verified_docs, citations = extract_verified_evidence("RELIANCE.NS", storage)
    assert verified_docs
    assert citations

    verdict = debate_company("RELIANCE.NS", storage)
    assert isinstance(verdict, JudgeVerdict)
    assert len(verdict.arguments) == 3
    assert {arg.role for arg in verdict.arguments} == {"bull", "bear", "quant"}
    assert all(arg.citations for arg in verdict.arguments)

    forecasts = build_forecasts(storage, log_ledger=True)
    assert len(forecasts) == len(quotes)
    assert all(0.35 <= f.probability <= 0.65 for f in forecasts)
    assert all(f.resolves_on > "2026-12-09" for f in forecasts)
    assert len(storage.get_ledger()) == len(quotes)
