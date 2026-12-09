from typing import Literal

from pydantic import BaseModel, Field


class Citation(BaseModel):
    doc_id: str
    char_start: int = Field(ge=0)
    char_end: int = Field(gt=0)
    quote: str


class Forecast(BaseModel):
    company: str
    probability: float = Field(ge=0, le=1)
    direction: Literal["up", "down", "neutral"]
    horizon_weeks: int
    thesis: str
    citations: list[Citation]
    evidence_status: Literal["verified", "insufficient"]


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


class EvidencePassage(BaseModel):
    doc_id: str
    company: str
    timestamp: str
    kind: str
    text: str
    citation: Citation


class CompanyResearch(BaseModel):
    company: str
    forecast: Forecast
    debate: JudgeVerdict
    explanation: dict
