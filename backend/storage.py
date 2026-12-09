from __future__ import annotations

import math
import re
import sqlite3
from collections import Counter
from pathlib import Path

from backend.config import CONFIG
from backend.models import Document, ForecastLedgerEntry, MarketQuote


class Storage:
    """SQLite store for immutable Documents, MarketQuotes, and append-only ForecastLedger."""

    def __init__(self, db_path: str | Path = CONFIG.db_path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    company TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    source TEXT NOT NULL,
                    source_tier INTEGER NOT NULL,
                    url_or_symbol TEXT NOT NULL,
                    fetched_at TEXT NOT NULL,
                    as_of TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    text TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS quotes (
                    company TEXT PRIMARY KEY,
                    short_name TEXT NOT NULL,
                    sector TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    last_close REAL NOT NULL,
                    return_4w REAL NOT NULL,
                    excess_return_4w REAL NOT NULL,
                    volatility REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS forecast_ledger (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    company TEXT NOT NULL,
                    horizon_weeks INTEGER NOT NULL,
                    resolves_on TEXT NOT NULL,
                    probability REAL NOT NULL,
                    direction TEXT NOT NULL,
                    inputs_hash TEXT NOT NULL
                );
                """
            )

    def upsert_documents(self, docs: list[Document]) -> int:
        inserted = 0
        with self._connect() as conn:
            for doc in docs:
                cur = conn.execute(
                    """
                    INSERT OR IGNORE INTO documents
                    (doc_id, company, kind, source, source_tier, url_or_symbol,
                     fetched_at, as_of, content_hash, text)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        doc.doc_id,
                        doc.company,
                        doc.kind,
                        doc.source,
                        doc.source_tier,
                        doc.url_or_symbol,
                        doc.fetched_at,
                        doc.as_of,
                        doc.content_hash,
                        doc.text,
                    ),
                )
                inserted += cur.rowcount
        return inserted

    def upsert_quotes(self, quotes: list[MarketQuote]) -> None:
        with self._connect() as conn:
            for q in quotes:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO quotes
                    (company, short_name, sector, timestamp, last_close,
                     return_4w, excess_return_4w, volatility)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        q.company,
                        q.short_name,
                        q.sector,
                        q.timestamp,
                        q.last_close,
                        q.return_4w,
                        q.excess_return_4w,
                        q.volatility,
                    ),
                )

    def get_documents(
        self, company: str | None = None, as_of_cutoff: str | None = None
    ) -> list[Document]:
        clauses: list[str] = []
        params: list[str] = []
        if company is not None:
            clauses.append("company = ?")
            params.append(company)
        if as_of_cutoff is not None:
            clauses.append("as_of <= ?")
            params.append(as_of_cutoff)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM documents {where} ORDER BY as_of DESC, doc_id ASC",
                params,
            ).fetchall()
        return [Document(**dict(row)) for row in rows]

    def get_document(self, doc_id: str) -> Document | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE doc_id = ?", (doc_id,)
            ).fetchone()
        return Document(**dict(row)) if row else None

    def get_quotes(self) -> list[MarketQuote]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM quotes ORDER BY company ASC").fetchall()
        return [MarketQuote(**dict(row)) for row in rows]

    def append_ledger(self, entry: ForecastLedgerEntry) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO forecast_ledger
                (created_at, company, horizon_weeks, resolves_on,
                 probability, direction, inputs_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.created_at,
                    entry.company,
                    entry.horizon_weeks,
                    entry.resolves_on,
                    entry.probability,
                    entry.direction,
                    entry.inputs_hash,
                ),
            )

    def get_ledger(self, company: str | None = None, limit: int = 50) -> list[ForecastLedgerEntry]:
        with self._connect() as conn:
            if company:
                rows = conn.execute(
                    "SELECT created_at, company, horizon_weeks, resolves_on, "
                    "probability, direction, inputs_hash FROM forecast_ledger "
                    "WHERE company = ? ORDER BY id DESC LIMIT ?",
                    (company, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT created_at, company, horizon_weeks, resolves_on, "
                    "probability, direction, inputs_hash FROM forecast_ledger "
                    "ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [ForecastLedgerEntry(**dict(row)) for row in rows]

    def bm25_search(
        self,
        company: str,
        query: str,
        limit: int = 5,
        as_of_cutoff: str | None = None,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> list[Document]:
        docs = self.get_documents(company=company, as_of_cutoff=as_of_cutoff)
        if not docs:
            return []
        query_terms = re.findall(r"[a-z0-9]+", query.lower())
        if not query_terms:
            return docs[:limit]

        tokenized = [re.findall(r"[a-z0-9]+", d.text.lower()) for d in docs]
        avg_dl = sum(len(t) for t in tokenized) / len(tokenized) or 1.0
        df: Counter[str] = Counter()
        for tokens in tokenized:
            for term in set(tokens):
                df[term] += 1

        n_docs = len(docs)
        scored: list[tuple[float, Document]] = []
        for doc, tokens in zip(docs, tokenized):
            tf = Counter(tokens)
            dl = len(tokens)
            score = 0.0
            for term in query_terms:
                if tf[term] == 0:
                    continue
                idf = math.log(1.0 + (n_docs - df[term] + 0.5) / (df[term] + 0.5))
                denom = tf[term] + k1 * (1.0 - b + b * (dl / avg_dl))
                score += idf * (tf[term] * (k1 + 1.0)) / denom
            if score > 0:
                scored.append((score, doc))

        scored.sort(key=lambda pair: (-pair[0], pair[1].as_of, pair[1].doc_id))
        return [doc for _, doc in scored[:limit]] if scored else docs[:limit]
