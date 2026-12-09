from __future__ import annotations

import html
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Protocol

from backend.config import CONFIG, RSSFeedConfig
from backend.models import Document
from backend.providers.market import make_content_hash


class NewsProvider(Protocol):
    def fetch_news(self, cutoff: str) -> list[Document]: ...


def strip_html(raw: str) -> str:
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(text.split())


def parse_rss_date(raw_date: str, fallback: str) -> str:
    if not raw_date:
        return fallback
    try:
        dt = parsedate_to_datetime(raw_date)
        return dt.date().isoformat()
    except (TypeError, ValueError):
        return raw_date[:10] if len(raw_date) >= 10 else fallback


def match_company(text: str, universe: tuple[str, ...] = CONFIG.universe) -> str:
    lowered = text.lower()
    for symbol in universe:
        stem = symbol.replace(".NS", "").lower()
        if re.search(rf"\b{re.escape(stem)}\b", lowered):
            return symbol
    return "MACRO"


class RSSNewsProvider:
    def __init__(self, feeds: tuple[RSSFeedConfig, ...] = CONFIG.rss_feeds, timeout: float = 8.0):
        self.feeds = feeds
        self.timeout = timeout

    def fetch_news(self, cutoff: str) -> list[Document]:
        fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        docs: list[Document] = []
        for feed in self.feeds:
            try:
                req = urllib.request.Request(
                    feed.url, headers={"User-Agent": "SignalInTheNoise/1.0"}
                )
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    raw_xml = resp.read()
                root = ET.fromstring(raw_xml)
            except Exception:
                continue

            for idx, item in enumerate(root.findall(".//item")[:5]):
                title = strip_html(item.findtext("title") or "")
                desc = strip_html(item.findtext("description") or "")
                link = (item.findtext("link") or feed.url).strip()
                as_of = parse_rss_date(item.findtext("pubDate") or "", cutoff)
                if not title or as_of > cutoff:
                    continue
                body = f"{title}. {desc[:320]}".strip() if desc else title
                text = f"{feed.name} ({as_of}): {body}"
                company = match_company(text)
                slug = re.sub(r"[^a-z0-9]+", "-", feed.name.lower()).strip("-")
                docs.append(Document(
                    doc_id=f"rss-{slug}-{as_of}-{idx + 1}",
                    company=company,
                    kind="macro" if company == "MACRO" else "news",
                    source=feed.name,
                    source_tier=feed.source_tier,
                    url_or_symbol=link,
                    fetched_at=fetched_at,
                    as_of=as_of,
                    content_hash=make_content_hash(text),
                    text=text,
                ))
        return docs
