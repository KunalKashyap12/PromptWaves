from __future__ import annotations

import json
import math
import time
from datetime import date
from pathlib import Path
from typing import Any

import yfinance as yf

DEFAULT_NSE_TICKERS: tuple[str, ...] = (
    "RELIANCE.NS",
    "TCS.NS",
    "HDFCBANK.NS",
    "INFY.NS",
    "ICICIBANK.NS",
    "SBIN.NS",
    "BHARTIARTL.NS",
    "ITC.NS",
    "LT.NS",
    "SUNPHARMA.NS",
)
INDEX_TICKER = "^NSEI"


def _compute_4w_return(closes: list[float]) -> float:
    if len(closes) < 21 or closes[-21] == 0:
        return 0.0
    return round((closes[-1] / closes[-21]) - 1.0, 4)


def _compute_annualized_vol(closes: list[float]) -> float:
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


def _extract_news_docs(
    ticker: str, raw_news: list[dict[str, Any]], cutoff: str
) -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    for idx, entry in enumerate(raw_news[:3]):
        nested = entry.get("content")
        content: dict[str, Any] = nested if isinstance(nested, dict) else entry
        title = (content.get("title") or "").strip()
        summary = (content.get("summary") or "").strip()
        pub_raw = str(content.get("pubDate") or content.get("displayTime") or cutoff)[:10]
        if not title or len(pub_raw) < 10 or pub_raw > cutoff:
            continue
        provider = content.get("provider")
        source_name = (
            provider.get("displayName", "Yahoo Finance")
            if isinstance(provider, dict)
            else "Yahoo Finance"
        )
        body = f"{title}. {summary}".strip() if summary else title
        docs.append({
            "id": f"news-{ticker.replace('.NS', '')}-{idx + 1}",
            "company": ticker,
            "timestamp": pub_raw,
            "kind": "news",
            "source_tier": 2,
            "source": source_name,
            "text": f"Market news ({source_name}, {pub_raw}): {body}",
        })
    return docs


def _fetch_history(tk: yf.Ticker, period: str = "3mo") -> Any:
    for attempt in range(2):
        hist = tk.history(period=period)
        if not hist.empty:
            return hist
        if attempt == 0:
            time.sleep(0.6)
    return hist


def fetch_nse_snapshot(
    tickers: tuple[str, ...] = DEFAULT_NSE_TICKERS,
    output_path: str | Path = "data/live_nse.json",
) -> dict[str, Any]:
    """Fetch live NSE market prices, stats, and news via yfinance and save a local snapshot."""
    cutoff = date.today().isoformat()

    index_ticker = yf.Ticker(INDEX_TICKER)
    index_hist = _fetch_history(index_ticker)
    has_index = not index_hist.empty
    index_closes = [float(v) for v in index_hist["Close"].tolist()] if has_index else []
    index_ts = str(index_hist.index[-1])[:10] if has_index else cutoff
    index_return_4w = _compute_4w_return(index_closes) if has_index else 0.0

    prices: list[dict[str, Any]] = []
    documents: list[dict[str, Any]] = []

    for symbol in tickers:
        tk = yf.Ticker(symbol)
        hist = _fetch_history(tk)
        if hist.empty:
            continue
        closes = [float(v) for v in hist["Close"].tolist()]
        last_ts = str(hist.index[-1])[:10]
        if last_ts > cutoff:
            cutoff = last_ts
        last_close = round(closes[-1], 2)
        ret_4w = _compute_4w_return(closes)
        excess_4w = round(ret_4w - index_return_4w, 4)
        vol = _compute_annualized_vol(closes)

        info: dict[str, Any] = {}
        try:
            info = tk.info or {}
        except Exception:
            info = {}

        short_name = str(info.get("shortName") or symbol)
        sector = str(info.get("sector") or "Equities")
        pe = info.get("trailingPE")
        high_52w = info.get("fiftyTwoWeekHigh")
        low_52w = info.get("fiftyTwoWeekLow")

        prices.append({
            "company": symbol,
            "short_name": short_name,
            "timestamp": last_ts,
            "last_close": last_close,
            "return_4w": ret_4w,
            "excess_return_4w": excess_4w,
            "volatility": vol,
            "sector": sector,
        })

        pe_text = (
            f"Trailing P/E is {float(pe):.2f}."
            if isinstance(pe, (int, float))
            else "Trailing P/E unavailable."
        )
        range_text = (
            f"52-week range is INR {float(low_52w):.2f} to {float(high_52w):.2f}."
            if isinstance(low_52w, (int, float)) and isinstance(high_52w, (int, float))
            else ""
        )
        direction_word = "outperformed" if excess_4w >= 0 else "lagged"
        summary_doc = {
            "id": f"nse-{symbol.replace('.NS', '')}-001",
            "company": symbol,
            "timestamp": last_ts,
            "kind": "filing",
            "source_tier": 1,
            "source": "yfinance / NSE",
            "text": (
                f"NSE market snapshot for {short_name} ({symbol}) as of {last_ts}: "
                f"last close INR {last_close:.2f}, 4-week return {ret_4w * 100:+.2f}% "
                f"({direction_word} NIFTY 50 by {excess_4w * 100:+.2f}%), "
                f"annualized 20-day volatility {vol * 100:.1f}%. "
                f"{pe_text} {range_text}"
            ).strip(),
        }
        documents.append(summary_doc)

        try:
            raw_news = tk.news or []
            documents.extend(_extract_news_docs(symbol, raw_news, cutoff))
        except Exception:
            pass

    index_name = "NIFTY 50" if has_index else "Equal-weighted NSE basket"
    if not has_index and prices:
        index_return_4w = round(sum(p["return_4w"] for p in prices) / len(prices), 4)
        for p in prices:
            p["excess_return_4w"] = round(p["return_4w"] - index_return_4w, 4)

    snapshot = {
        "mode": "live-nse-yfinance",
        "source": "yfinance (NSE .NS + ^NSEI NIFTY 50)",
        "cutoff": cutoff,
        "index": {
            "symbol": INDEX_TICKER if has_index else "EW-NSE",
            "name": index_name,
            "price": round(index_closes[-1], 2) if index_closes else 100.0,
            "return_4w": index_return_4w,
            "timestamp": index_ts,
        },
        "documents": documents,
        "prices": prices,
    }
    Path(output_path).write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    return snapshot


if __name__ == "__main__":
    snap = fetch_nse_snapshot()
    print(
        f"Saved {len(snap['prices'])} NSE tickers and "
        f"{len(snap['documents'])} documents (cutoff {snap['cutoff']})."
    )
