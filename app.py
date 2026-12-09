from typing import Literal, cast

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from citation import CitationVerifier, make_citation
from config import CONFIG
from data_gate import DataGate
from data_store import FixtureStore
from debate import debate_company
from evaluation import scoreboard
from explainer import explain_forecast
from forecasting import build_forecasts
from ingestion import normalize_feed_item
from live_market import fetch_nse_snapshot
from logging_config import log_event
from models import ExcludedItem, FeedAnalysis, FeedItem
from retrieval import PassageRetriever
from risk import paper_portfolio
from trust import CredibilityScorer

app = FastAPI(title="Signal in the Noise")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
store = FixtureStore(CONFIG.data_path)
gate = DataGate(store.cutoff())
analysis_trace: list[dict] = []
excluded_items: list[ExcludedItem] = []
live_items: list[FeedItem] = []


@app.get("/health")
def health():
    return {
        "status": "ok",
        "mode": store.data.get("mode", "synthetic-fixture"),
        "source": store.data.get("source", "synthetic"),
        "cutoff": store.cutoff(),
        "llm": "deterministic-fallback",
        "disclosure": "Educational, paper trading only. Not investment advice.",
    }


@app.post("/api/market/refresh")
def refresh_market():
    global store, gate
    snapshot = fetch_nse_snapshot(output_path=CONFIG.data_path)
    store = FixtureStore(CONFIG.data_path)
    gate = DataGate(store.cutoff())
    return {
        "refreshed": True,
        "cutoff": store.cutoff(),
        "companies": len(snapshot["prices"]),
        "documents": len(snapshot["documents"]),
        "index": snapshot["index"],
    }


@app.get("/api/overview")
def overview():
    forecasts = build_forecasts(store)
    portfolio = paper_portfolio(store.prices(), forecasts)
    quarantined = sum(
        1 for item in excluded_items
        if item.status == "quarantined"
    )
    unverified = sum(
        1 for item in excluded_items
        if item.status in {"unverified", "suspected-fake"}
    )
    return {
        "generated_for": store.cutoff(),
        "horizon_weeks": CONFIG.horizon_weeks,
        "mode": store.data.get("mode", "synthetic-fixture"),
        "source": store.data.get("source", "synthetic"),
        "index": store.data.get("index"),
        "synthetic": store.data.get("mode") != "live-nse-yfinance",
        "forecasts": forecasts,
        "portfolio": portfolio,
        "trust": {
            "verified": len(store.documents()),
            "quarantined": quarantined,
            "unverified": unverified,
        },
        "disclosure": "Educational, paper trading only. Not investment advice.",
        "debates": {
            price["company"]: debate_company(price["company"], store)
            for price in store.prices()
        },
        "scoreboard": scoreboard(portfolio),
        "explanations": {
            forecast.company: explain_forecast(forecast)
            for forecast in forecasts
        },
    }


@app.post("/feed/items")
def add_feed_item(item: FeedItem):
    if not gate.is_allowed(item.timestamp):
        raise HTTPException(400, "Item is outside the DataGate cutoff")
    affected = [item.company] if item.company in {p["company"] for p in store.prices()} else []
    if not affected:
        raise HTTPException(404, "Unknown company")
    item = normalize_feed_item(item.model_dump())
    live_items.append(item)
    log_event("feed_item_added", item_id=item.id, company=item.company)
    return {"stored": True, "affected_companies": affected, "item": item}


@app.post("/analyze", response_model=FeedAnalysis)
def analyze(item: FeedItem):
    item = normalize_feed_item(item.model_dump())
    if not gate.is_allowed(item.timestamp):
        raise HTTPException(400, "Item is outside the DataGate cutoff")
    before = build_forecasts(store)
    corroborated = any(
        doc["company"] == item.company and doc["kind"] == "filing"
        for doc in store.documents()
    )
    scorer = CredibilityScorer(existing_items=[existing.model_dump() for existing in live_items])
    status, reasons = scorer.score(item.model_dump(), corroborated)
    analysis_status = cast(
        Literal["verified", "unverified", "suspected-fake", "quarantined"],
        status,
    )
    if not any(existing.id == item.id for existing in live_items):
        live_items.append(item)
    if status != "verified":
        excluded_status = cast(
            Literal["unverified", "suspected-fake", "quarantined"],
            analysis_status,
        )
        excluded_items.append(
            ExcludedItem(item=item, status=excluded_status, reasons=reasons)
        )
    after = build_forecasts(store)
    if status == "verified":
        after = [
            f.model_copy(update={"probability": min(0.65, f.probability + 0.02)})
            if f.company == item.company
            else f
            for f in after
        ]

    trace = {
        "steps": ["DataGate", "InjectionScanner", "CredibilityScorer", "Affected-only re-analysis"],
        "status": status,
        "reasons": reasons,
    }
    analysis_trace.append(trace)
    log_event("analysis_completed", item_id=item.id, status=analysis_status)
    return FeedAnalysis(
        item=item,
        status=analysis_status,
        reasons=reasons,
        affected_companies=[item.company],
        before=before,
        after=after,
    )


@app.get("/api/traces")
def traces():
    return analysis_trace


@app.get("/api/excluded")
def excluded():
    return excluded_items


@app.get("/api/debate/{company}")
def debate(company: str):
    known = {price["company"] for price in store.prices()}
    if company not in known:
        raise HTTPException(404, "Unknown company")
    return debate_company(company, store)


@app.get("/api/risk")
def risk():
    forecasts = build_forecasts(store)
    return paper_portfolio(store.prices(), forecasts)


@app.get("/api/explain/{company}")
def explain(company: str):
    forecast = next(
        (item for item in build_forecasts(store) if item.company == company),
        None,
    )
    if forecast is None:
        raise HTTPException(404, "Unknown company")
    return explain_forecast(forecast)


@app.get("/api/document/{doc_id}")
def document(doc_id: str):
    for document in store.documents():
        if document["id"] == doc_id:
            return {
                "doc_id": document["id"],
                "text": document["text"],
                "timestamp": document["timestamp"],
            }
    raise HTTPException(404, "Document not found")


@app.get("/api/scoreboard")
def scoreboard_endpoint():
    forecasts = build_forecasts(store)
    portfolio = paper_portfolio(store.prices(), forecasts)
    return scoreboard(portfolio)


@app.get("/api/companies")
def companies():
    forecasts = build_forecasts(store)
    return [
        {
            "company": forecast.company,
            "probability": forecast.probability,
            "direction": forecast.direction,
        }
        for forecast in forecasts
    ]


@app.get("/api/research/{company}")
def research(company: str):
    forecast = next(
        (item for item in build_forecasts(store) if item.company == company),
        None,
    )
    if forecast is None:
        raise HTTPException(404, "Unknown company")
    return {
        "company": company,
        "forecast": forecast,
        "debate": debate_company(company, store),
        "explanation": explain_forecast(forecast),
    }


@app.get("/api/evidence/{company}")
def evidence(company: str, query: str = ""):
    if query:
        passages = PassageRetriever(store.documents()).search(company, query)
    else:
        passages = [doc for doc in store.documents() if doc["company"] == company][:5]
    verified: list[dict] = []
    for passage in passages:
        text = passage["text"]
        citation = make_citation(passage)
        if CitationVerifier().verify(citation.quote, text, citation):
            verified.append({
                "doc_id": passage["id"],
                "company": passage["company"],
                "timestamp": passage["timestamp"],
                "kind": passage["kind"],
                "text": text,
                "citation": citation.model_dump(),
            })
    return verified


@app.get("/api/feed")
def feed():
    return live_items


app.mount("/", StaticFiles(directory="static", html=True), name="static")
