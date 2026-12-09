# Signal in the Noise

An autonomous, citation-verified, manipulation-resistant AI research desk for first-time Indian retail investors, built on live NSE market data (`yfinance`) and public Indian financial RSS feeds (RBI, Economic Times, LiveMint).

## Architecture

- **Backend (`backend/`)**: Python + FastAPI + SQLite (`Document` store, `ForecastLedger`, BM25 passage retrieval) + `google-genai` SDK (`GeminiProvider` with deterministic fallback) + `yfinance` / RSS providers.
- **Frontend (`frontend/`)**: Next.js 16 + React 19 + TypeScript + Tailwind CSS dark fintech UI with 9 screens, reusable component library (`frontend/components/ui/Primitives.tsx`), English/Hindi toggle, and browser `SpeechSynthesis` read-aloud.

```text
yfinance (.NS + ^NSEI) + RSS (RBI/ET/LiveMint)
   -> Immutable SQLite Document Store + BM25
   -> DataGate + InjectionScanner + CredibilityScorer
   -> Bull / Bear / Quant Debate + Judge Verdict (CitationVerifier)
   -> Deterministic Forecaster + Append-Only ForecastLedger
   -> Deterministic Risk Engine (20% pos, 40% sector, 20% cash, 15% DD, stress tests)
   -> Guardrail-enforced FastAPI -> Next.js UI
```

## One-command setup & run

```powershell
.\run.ps1
```

Or run backend and frontend separately:

```powershell
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
npm --prefix frontend run dev
```

- Frontend UI: <http://127.0.0.1:3000>
- Backend API & `/health`: <http://127.0.0.1:8000/health>

## Requirement-to-Code Mapping

| Requirement | Backend | Frontend / Tests |
|---|---|---|
| 1. Researches filings, prices, news | `backend/providers/market.py`, `news.py`, `pipeline/extract.py` | Desk Overview, Company Research |
| 2. 3+ agents debate + Judge | `backend/pipeline/debate.py`, `prompts/` | Company Research (Bull/Bear/Quant + Judge) |
| 3. Commits to forecast | `backend/pipeline/forecast.py`, `storage.py` (`forecast_ledger`) | `ProbabilityGauge` + `resolves_on` |
| 4. Cites everything | `backend/citation.py` (`CitationVerifier` span + numerics) | `CitationChip` + `EvidenceDrawer` |
| 5. Rejects manipulation | `backend/trust.py` (`InjectionScanner`, `CredibilityScorer`) | Manipulation Inbox (`Excluded & why`), `tests/test_phase1.py` |
| 6. Manages risk | `backend/risk.py` (limits + 3 stress tests) | Portfolio & Risk screen, `tests/test_phase3.py` |
| 7. Explains simply | `backend/explainer.py` (EN/HI + ignored) | Beginner Mode + tooltips + `SpeechSynthesis` |
| 8. Guardrails | `backend/guardrails.py` (blocks promises, adds disclosure) | Persistent footer + API responses |
| Live Feed + 3 Shocks | `backend/app.py` (`POST /feed/items`, `POST /analyze`) | Live Feed + Shock Console, `tests/test_phase3.py` |

## Data Sources

1. **yfinance (Yahoo Finance NSE)**: Daily OHLCV history, 4-week returns, 20-day annualized volatility, P/E, 52W range, and `^NSEI` (NIFTY 50) benchmark. Cached locally in `data/live_nse.json` as automatic fallback.
2. **RBI Press Releases RSS** (`https://www.rbi.org.in/pressreleases_rss.xml`, Tier 1): Official central bank announcements; cited by `doc_id` and source URL.
3. **Economic Times Markets RSS** (`https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms`, Tier 2): Market news headlines/summaries.
4. **LiveMint Markets RSS** (`https://www.livemint.com/rss/markets`, Tier 2): Market news headlines/summaries.

## Models & AI Coding Assistants Disclosure

- **Models declared**: Google Gemini API via AI Studio (`gemini-4-hydrogen` for extraction/debate, `gemini-4-neon` for judge, verified via `models.list()` in `backend/config.py`), with deterministic rule-based fallback when `GEMINI_API_KEY` is unset.
- **AI coding assistants used**: Google Antigravity with Gemini 4 Hydrogen.

## Verification Commands

```powershell
python -m pytest -q tests/test_phase0.py tests/test_phase1.py tests/test_phase2.py tests/test_phase3.py
python -m ruff check backend tests/test_phase0.py tests/test_phase1.py tests/test_phase2.py tests/test_phase3.py export_outputs.py
python -m mypy backend export_outputs.py
npm --prefix frontend run build
```

## Risk Disclosure

Educational, paper trading only. Not investment advice. Forecasts are experimental and do not promise returns.
