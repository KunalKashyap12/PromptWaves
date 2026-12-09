from typing import Literal

from pydantic import BaseModel, Field


class Document(BaseModel):
    doc_id: str
    company: str
    kind: Literal["filing", "news", "post", "macro"]
    source: str
    source_tier: int = Field(ge=1, le=3)
    url_or_symbol: str
    fetched_at: str
    as_of: str
    content_hash: str
    text: str


class MarketQuote(BaseModel):
    company: str
    short_name: str
    sector: str
    timestamp: str
    last_close: float = Field(ge=0.0)
    return_4w: float
    excess_return_4w: float
    volatility: float = Field(ge=0)


class IndexSnapshot(BaseModel):
    symbol: str
    name: str
    price: float
    return_4w: float
    timestamp: str


class Citation(BaseModel):
    doc_id: str
    char_start: int = Field(ge=0)
    char_end: int = Field(ge=1)
    quote: str


class Forecast(BaseModel):
    company: str
    probability: float = Field(ge=0, le=1)
    direction: Literal["up", "down", "neutral"]
    horizon_weeks: int
    resolves_on: str
    thesis: str
    citations: list[Citation]
    evidence_status: Literal["verified", "insufficient"]


class ForecastLedgerEntry(BaseModel):
    created_at: str
    company: str
    horizon_weeks: int
    resolves_on: str
    probability: float = Field(ge=0, le=1)
    direction: Literal["up", "down", "neutral"]
    inputs_hash: str


class FeedItem(BaseModel):
    id: str
    company: str
    kind: Literal["news", "filing", "post", "macro"]
    title: str
    text: str
    source: str
    timestamp: str
    source_tier: int = Field(ge=1, le=3)


class FeedAnalysis(BaseModel):
    item: FeedItem
    status: Literal["verified", "unverified", "suspected-fake", "quarantined"]
    reasons: list[str]
    affected_companies: list[str]
    steps: list[str]
    before: list[Forecast]
    after: list[Forecast]


class ExcludedItem(BaseModel):
    item: FeedItem
    status: Literal["unverified", "suspected-fake", "quarantined"]
    reasons: list[str]


class DebateArgument(BaseModel):
    role: Literal["bull", "bear", "quant"]
    position: Literal["supports", "opposes", "neutral"]
    claim: str
    citations: list[Citation]


class JudgeVerdict(BaseModel):
    thesis: str
    what_would_change_mind: str
    confidence_label: Literal["thin", "moderate"]
    arguments: list[DebateArgument]


class DataSourceInfo(BaseModel):
    name: str
    kind: str
    supplies: str
    terms: str
    citation_format: str
