from __future__ import annotations

from datetime import datetime, timezone

from .models import ScanResult
from .scoring import score_item
from .sources import Source, fetch_all, load_sources
from .storage import connect, record_scan, upsert_candidates


def dedupe_by_url(candidates):
    seen = set()
    unique = []
    for candidate in sorted(candidates, key=lambda item: item.score, reverse=True):
        key = candidate.url.split("?")[0].rstrip("/")
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique


def run_scan(
    db_path: str = "data/dealflow.sqlite3",
    source_path: str = "config/sources.json",
    sources: list[Source] | None = None,
) -> ScanResult:
    sources = sources or load_sources(source_path)
    scanned_at = datetime.now(timezone.utc).isoformat()
    raw_items, errors = fetch_all(sources)
    candidates = [score_item(item) for item in raw_items]
    candidates = dedupe_by_url(candidates)

    conn = connect(db_path)
    upsert_candidates(conn, candidates)
    record_scan(conn, scanned_at, len(sources), len(raw_items), len(candidates), errors)
    conn.close()

    return ScanResult(
        scanned_at=scanned_at,
        sources_scanned=len(sources),
        raw_items=len(raw_items),
        candidates=candidates,
        errors=errors,
    )
