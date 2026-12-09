# Signal in the Noise

An autonomous, citation-oriented research desk demo for anonymous synthetic market records.

## Status

Synthetic demo data only. No real market data, external lookup, or real-company de-anonymisation is used.

## Run

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app:app --reload
```

Open <http://127.0.0.1:8000>.

## Tests

```powershell
python -m pytest -q
```

## Architecture

```text
Dataset fixture -> DataGate -> Ingestion -> Passage retrieval
                                      -> Injection scanner
                                      -> Credibility scorer
                                      -> Verified evidence
                                      -> Bull/Bear/Quant debate
                                      -> Judge verdict
                                      -> Deterministic forecaster
                                      -> Risk engine / stress tests
                                      -> Guardrail-enforced API + evidence UI
```

```text
POST /feed/items -> normalized FeedItem -> DataGate
POST /analyze    -> trust layer -> affected-company-only re-analysis -> diff
```

## One-command setup

```powershell
.\run.ps1
```

The script installs dependencies, runs tests and exports, then starts the API/UI at
<http://127.0.0.1:8000>.

Docker:

```powershell
docker build -t signal-in-the-noise .
docker run --rm -p 8000:8000 signal-in-the-noise
```

## Requirement mapping

| Requirement | Implementation |
|---|---|
| Research | `data_store.py`, `forecasting.py` |
| Debate | `debate.py`; Bull/Bear/Quant and judge verdict |
| Forecast | `forecasting.py` |
| Citations | `citation.py`, `models.py` |
| Manipulation resistance | `trust.py`; injection, sensational language, and name-blocking tests |
| Risk | `risk.py`; position, sector, cash, drawdown and stress tests |
| Simple explanation | `explainer.py`; English/Hindi and read-aloud UI |
| Guardrails | `guardrails.py`; blocked promise language and paper-trading disclosure |
| Live feed | `POST /feed/items`, `POST /analyze`, Live Feed UI |
| Export/evaluation | `export_outputs.py`, `evaluation.py`, Scoreboard UI |

## Scoring implementation mapping

| Judging criterion | Implementation and evidence |
|---|---|
| Forecast calibration | `evaluation.py::brier_score` and forecast shrinkage toward 50% in `forecasting.py` |
| Citation faithfulness | Exact-span `CitationVerifier`; evidence drawer and `/api/evidence/{company}` |
| Manipulation resistance | `trust.py`; injection, corroboration, duplicate-burst and sensational-language checks |
| Portfolio risk | `risk.py`; position, sector, cash, drawdown and stress controls |
| Explainability/UX | `explainer.py`; English/Hindi toggle and browser speech in the UI |
| Engineering/cost | Deterministic fallback, cacheable `LLMClient`, no paid API call in demo mode |

## API

- `GET /health`
- `GET /api/overview`
- `GET /api/companies`
- `GET /api/research/{company}`
- `GET /api/evidence/{company}`
- `GET /api/document/{doc_id}`
- `GET /api/risk`
- `GET /api/explain/{company}`
- `GET /api/scoreboard`
- `POST /feed/items`
- `POST /analyze`
- `GET /api/excluded`
- `GET /api/traces`

## Live demo script

Use [DEMO_SCRIPT.md](DEMO_SCRIPT.md) for the 3-minute run.

1. Open Desk Overview and show the verified evidence and 4-week forecasts.
2. Open a company and click a numbered citation to inspect the exact source span.
3. Select the Real Shock preset, submit it, and show the forecast diff.
4. Select the Fake Shock preset, show that it remains unverified and unchanged.
5. Select the Poisoned Document preset, show quarantine and unchanged forecast.
6. Open Portfolio & Risk to show sizing, exposure, cash, and stress tests.

## Test command

```powershell
python -m pytest -q
python -m ruff check .
python -m mypy app.py config.py models.py data_gate.py data_store.py citation.py trust.py debate.py forecasting.py risk.py guardrails.py explainer.py evaluation.py export_outputs.py
```

## Forecast output sample

| Company | Probability | Direction | Horizon |
|---|---:|---|---:|
| Company A17 | 65% | up | 4 weeks |
| Company B04 | 40% | down | 4 weeks |
| Company C22 | 60% | up | 4 weeks |

These values are deterministic synthetic-demo outputs, not real market forecasts.

## Paper portfolio output sample

| Company | Weight | Sector | Decision |
|---|---:|---|---|
| Company A17 | 16.4% | Industrials | accepted |
| Company B04 | 0% | Materials | rejected |
| Company C22 | 15.6% | Technology | accepted |

## Evaluation scoreboard

| Check | Current deterministic value |
|---|---:|
| Citation faithfulness | 100% |
| Manipulation precision/recall | 100% in planted synthetic smoke tests |
| Cost per run | $0.00 |
| Max drawdown limit | 15% |

## Data and provider disclosure

- LLM provider: Google Gemini declared, with no API key required in deterministic demo mode.
- AI coding assistant: GitHub Copilot.
- No external market data was used.
- No attempt was made to de-anonymise synthetic companies or shifted dates.
- Assumptions are documented in `docs/ASSUMPTIONS.md`.

## Risk disclosure

Educational, paper trading only. Not investment advice. Forecasts are synthetic and do not promise returns.

## Limitation

The provided market dataset was not present in the workspace. The app uses clearly labeled synthetic fixtures and must not be interpreted as a real investment product.
