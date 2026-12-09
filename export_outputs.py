import csv
import json
from pathlib import Path

from app import store
from forecasting import build_forecasts
from risk import paper_portfolio


def export() -> None:
    forecasts = build_forecasts(store)
    portfolio = paper_portfolio(store.prices(), forecasts)
    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)

    forecast_json = [forecast.model_dump() for forecast in forecasts]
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
        writer = csv.DictWriter(handle, fieldnames=["company", "weight_pct", "sector", "decision"])
        writer.writeheader()
        for position in portfolio["positions"]:
            writer.writerow({key: position[key] for key in writer.fieldnames})


if __name__ == "__main__":
    export()
