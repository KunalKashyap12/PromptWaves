import csv
import json
from pathlib import Path

from backend.config import CONFIG
from backend.pipeline.forecast import build_forecasts
from backend.providers.market import SnapshotMarketProvider
from backend.risk import paper_portfolio
from backend.storage import Storage


def export() -> None:
    storage = Storage(CONFIG.db_path)
    if not storage.get_quotes() or not storage.get_documents():
        _, quotes, docs = SnapshotMarketProvider(CONFIG.snapshot_path).fetch_universe()
        storage.upsert_quotes(quotes)
        storage.upsert_documents(docs)

    quotes = storage.get_quotes()
    forecasts = build_forecasts(storage, log_ledger=True)
    portfolio = paper_portfolio(quotes, forecasts)

    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)

    forecast_json = [f.model_dump() for f in forecasts]
    (output_dir / "forecasts.json").write_text(
        json.dumps(forecast_json, indent=2),
        encoding="utf-8",
    )
    with (output_dir / "forecasts.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "company",
                "probability",
                "direction",
                "horizon_weeks",
                "resolves_on",
                "evidence_status",
            ],
        )
        writer.writeheader()
        for forecast in forecast_json:
            writer.writerow({key: forecast[key] for key in writer.fieldnames})

    (output_dir / "paper_portfolio.json").write_text(
        json.dumps(portfolio, indent=2),
        encoding="utf-8",
    )
    with (output_dir / "paper_portfolio.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["company", "weight_pct", "sector", "decision"]
        )
        writer.writeheader()
        for position in portfolio["positions"]:
            writer.writerow({key: position[key] for key in writer.fieldnames})


if __name__ == "__main__":
    export()
