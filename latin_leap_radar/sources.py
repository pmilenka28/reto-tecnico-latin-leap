from __future__ import annotations

import json
import socket
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

import httpx

from .models import RawItem


DEFAULT_USER_AGENT = "LatinLeapDealflowRadar/0.2"


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    kind: str = "rss"


def load_sources(path: str | Path = "config/sources.json") -> list[Source]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Source(**item) for item in payload["sources"]]


def google_news_rss(query: str) -> str:
    encoded = urllib.parse.quote_plus(query)
    return f"https://news.google.com/rss/search?q={encoded}&hl=es-419&gl=US&ceid=US:es-419"


def fetch_url(url: str, timeout: float = 12.0) -> bytes:
    with httpx.Client(headers={"User-Agent": DEFAULT_USER_AGENT}, timeout=timeout, follow_redirects=True) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.content


def parse_rss(xml_bytes: bytes, source: Source) -> list[RawItem]:
    root = ET.fromstring(xml_bytes)
    items = root.findall(".//item")
    if not items:
        items = root.findall(".//{http://www.w3.org/2005/Atom}entry")

    raw_items: list[RawItem] = []
    for node in items:
        title = _text(node, "title")
        link = _text(node, "link")
        if not link:
            atom_link = node.find("{http://www.w3.org/2005/Atom}link")
            link = atom_link.attrib.get("href", "") if atom_link is not None else ""
        summary = _text(node, "description") or _text(node, "summary")
        published_at = _text(node, "pubDate") or _text(node, "published") or _text(node, "updated")
        if title and link:
            raw_items.append(
                RawItem(
                    source_name=source.name,
                    source_url=source.url,
                    title=title,
                    url=link,
                    summary=summary,
                    published_at=published_at,
                )
            )
    return raw_items


def fetch_source(source: Source) -> list[RawItem]:
    xml = fetch_url(source.url)
    return parse_rss(xml, source)


def fetch_all(sources: list[Source]) -> tuple[list[RawItem], list[str]]:
    socket.setdefaulttimeout(12)
    items: list[RawItem] = []
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=min(8, max(1, len(sources)))) as executor:
        futures = {executor.submit(fetch_source, source): source for source in sources}
        for future in as_completed(futures):
            source = futures[future]
            try:
                items.extend(future.result())
            except (httpx.HTTPError, TimeoutError, ET.ParseError, OSError) as exc:
                errors.append(f"{source.name}: {exc}")
    return items, errors


def _text(node: ET.Element, tag: str) -> str:
    found = node.find(tag)
    if found is None:
        found = node.find(f"{{http://www.w3.org/2005/Atom}}{tag}")
    return (found.text or "").strip() if found is not None else ""
