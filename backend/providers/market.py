from __future__ import annotations

import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

import yfinance as yf

from backend.config import CONFIG
from backend.models import Document, IndexSnapshot, MarketQuote


class MarketDataProvider(Protocol):
    def fetch_universe(self) -> tuple[IndexSnapshot, list[MarketQuote], list[Document]]: ...


def make_content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def compute_4w_return(closes: list[float]) -> float:
    if len(closes) < 21 or closes[-21] == 0:
        return 0.0
    return round((closes[-1] / closes[-21]) - 1.0, 4)


def compute_annualized_vol(closes: list[float]) -> float:
    if len(closes) < 21:
        return 0.20
    recent = closes[-21:]
    returns = [
        (recent[i] / recent[i - 1]) - 1.0
        for i in range(1, len(recent))
        if recent[i - 1] > 0
    ]
    if not returns:
        return 0.20
    mean = sum(returns) / len(returns)
    variance = sum((r - mean) ** 2 for r in returns) / len(returns)
    return round(math.sqrt(variance) * math.sqrt(252.0), 4)


class YFinanceProvider:
    def __init__(
        self,
        tickers: tuple[str, ...] = CONFIG.universe,
        benchmark: str = CONFIG.benchmark,
    ):
        self.tickers = tickers
        self.benchmark = benchmark

    @staticmethod
    def _history(tk: yf.Ticker, period: str = "3mo") -> Any:
        for attempt in range(2):
            hist = tk.history(period=period)
            if not hist.empty:
                return hist
            if attempt == 0:
                time.sleep(0.5)
        return hist

    def fetch_universe(self) -> tuple[IndexSnapshot, list[MarketQuote], list[Document]]:
        fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        idx_hist = self._history(yf.Ticker(self.benchmark))
        has_idx = not idx_hist.empty
        idx_closes = [float(v) for v in idx_hist["Close"].tolist()] if has_idx else []
        idx_ts = str(idx_hist.index[-1])[:10] if has_idx else fetched_at[:10]
        idx_ret = compute_4w_return(idx_closes) if has_idx else 0.0

        quotes: list[MarketQuote] = []
        docs: list[Document] = []

        for symbol in self.tickers:
            tk = yf.Ticker(symbol)
            hist = self._history(tk)
            if hist.empty:
                continue
            closes = [float(v) for v in hist["Close"].tolist()]
            as_of = str(hist.index[-1])[:10]
            last_close = round(closes[-1], 2)
            ret_4w = compute_4w_return(closes)
            excess_4w = round(ret_4w - idx_ret, 4)
            vol = compute_annualized_vol(closes)

            info: dict[str, Any] = {}
            try:
                info = tk.info or {}
            except Exception:
                info = {}

            short_name = str(info.get("shortName") or symbol)
            sector = str(info.get("sector") or "Equities")
            pe = info.get("trailingPE")
            low_52w = info.get("fiftyTwoWeekLow")
            high_52w = info.get("fiftyTwoWeekHigh")

            quotes.append(MarketQuote(
                company=symbol,
                short_name=short_name,
                sector=sector,
                timestamp=as_of,
                last_close=last_close,
                return_4w=ret_4w,
                excess_return_4w=excess_4w,
                volatility=vol,
            ))

            pe_text = (
                f"Trailing P/E is {float(pe):.2f}."
                if isinstance(pe, (int, float))
                else "Trailing P/E is not available."
            )
            range_text = (
                f"52-week range is INR {float(low_52w):.2f} to {float(high_52w):.2f}."
                if isinstance(low_52w, (int, float)) and isinstance(high_52w, (int, float))
                else ""
            )
            direction_word = "outperformed" if excess_4w >= 0 else "lagged"
            text = (
                f"NSE market snapshot for {short_name} ({symbol}) as of {as_of}: "
                f"last close INR {last_close:.2f}, 4-week return {ret_4w * 100:+.2f}% "
                f"({direction_word} {CONFIG.benchmark_name} by {excess_4w * 100:+.2f}%), "
                f"annualized 20-day volatility {vol * 100:.1f}%. {pe_text} {range_text}"
            ).strip()
            docs.append(Document(
                doc_id=f"nse-{symbol.replace('.NS', '')}-{as_of}",
                company=symbol,
                kind="filing",
                source="yfinance / NSE",
                source_tier=1,
                url_or_symbol=symbol,
                fetched_at=fetched_at,
                as_of=as_of,
                content_hash=make_content_hash(text),
                text=text,
            ))

        if not has_idx and quotes:
            idx_ret = round(sum(q.return_4w for q in quotes) / len(quotes), 4)
            quotes = [
                q.model_copy(update={"excess_return_4w": round(q.return_4w - idx_ret, 4)})
                for q in quotes
            ]

        index_snapshot = IndexSnapshot(
            symbol=self.benchmark if has_idx else "EW-NSE",
            name=CONFIG.benchmark_name if has_idx else "Equal-weighted NSE basket",
            price=round(idx_closes[-1], 2) if idx_closes else 100.0,
            return_4w=idx_ret,
            timestamp=idx_ts,
        )
        return index_snapshot, quotes, docs


class SnapshotMarketProvider:
    def __init__(self, path: str | Path = CONFIG.snapshot_path):
        self.path = Path(path)

    def fetch_universe(self) -> tuple[IndexSnapshot, list[MarketQuote], list[Document]]:
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        fetched_at = str(raw.get("cutoff", "2026-12-09")) + "T00:00:00+00:00"
        idx_raw = raw.get("index", {})
        index_snapshot = IndexSnapshot(
            symbol=str(idx_raw.get("symbol", CONFIG.benchmark)),
            name=str(idx_raw.get("name", CONFIG.benchmark_name)),
            price=float(idx_raw.get("price", 100.0)),
            return_4w=float(idx_raw.get("return_4w", 0.0)),
            timestamp=str(idx_raw.get("timestamp", raw.get("cutoff", "2026-12-09"))),
        )
        quotes = [
            MarketQuote(
                company=str(p["company"]),
                short_name=str(p.get("short_name", p["company"])),
                sector=str(p.get("sector", "Equities")),
                timestamp=str(p["timestamp"]),
                last_close=float(p.get("last_close", 100.0)),
                return_4w=float(p["return_4w"]),
                excess_return_4w=float(p.get("excess_return_4w", p["return_4w"])),
                volatility=float(p["volatility"]),
            )
            for p in raw.get("prices", [])
        ]
        docs = [
            Document(
                doc_id=str(d["id"]),
                company=str(d["company"]),
                kind=d.get("kind", "news"),
                source=str(d.get("source", "Snapshot")),
                source_tier=int(d.get("source_tier", 1)),
                url_or_symbol=str(d.get("url_or_symbol", d["company"])),
                fetched_at=fetched_at,
                as_of=str(d["timestamp"])[:10],
                content_hash=make_content_hash(str(d["text"])),
                text=str(d["text"]),
            )
            for d in raw.get("documents", [])
        ]
        return index_snapshot, quotes, docs
