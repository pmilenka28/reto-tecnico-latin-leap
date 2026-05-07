from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from .models import DealCandidate


SCHEMA = """
CREATE TABLE IF NOT EXISTS candidates (
    url TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    title TEXT NOT NULL,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    summary TEXT NOT NULL,
    country TEXT NOT NULL,
    stage TEXT NOT NULL,
    sector TEXT NOT NULL,
    score INTEGER NOT NULL,
    reasons TEXT NOT NULL,
    action TEXT NOT NULL,
    published_at TEXT NOT NULL,
    detected_at TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scanned_at TEXT NOT NULL,
    sources_scanned INTEGER NOT NULL,
    raw_items INTEGER NOT NULL,
    candidates INTEGER NOT NULL,
    errors TEXT NOT NULL
);
"""


def connect(db_path: str | Path = "data/dealflow.sqlite3") -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def upsert_candidates(conn: sqlite3.Connection, candidates: list[DealCandidate]) -> int:
    inserted = 0
    for candidate in candidates:
        before = conn.total_changes
        conn.execute(
            """
            INSERT INTO candidates (
                url, name, title, source_name, source_url, summary, country, stage, sector,
                score, reasons, action, published_at, detected_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(url) DO UPDATE SET
                name=excluded.name,
                title=excluded.title,
                source_name=excluded.source_name,
                source_url=excluded.source_url,
                summary=excluded.summary,
                country=excluded.country,
                stage=excluded.stage,
                sector=excluded.sector,
                score=excluded.score,
                reasons=excluded.reasons,
                action=excluded.action,
                published_at=excluded.published_at,
                updated_at=CURRENT_TIMESTAMP
            """,
            (
                candidate.url,
                candidate.name,
                candidate.title,
                candidate.source_name,
                candidate.source_url,
                candidate.summary,
                candidate.country,
                candidate.stage,
                candidate.sector,
                candidate.score,
                "\n".join(candidate.reasons),
                candidate.action,
                candidate.published_at,
                candidate.detected_at,
            ),
        )
        if conn.total_changes > before:
            inserted += 1
    conn.commit()
    return inserted


def record_scan(conn: sqlite3.Connection, scanned_at: str, sources_scanned: int, raw_items: int, candidates: int, errors: list[str]) -> None:
    conn.execute(
        "INSERT INTO scans (scanned_at, sources_scanned, raw_items, candidates, errors) VALUES (?, ?, ?, ?, ?)",
        (scanned_at, sources_scanned, raw_items, candidates, "\n".join(errors)),
    )
    conn.commit()


def list_candidates(conn: sqlite3.Connection, limit: int = 100, min_score: int = 0) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT * FROM candidates
        WHERE score >= ?
        ORDER BY score DESC, updated_at DESC
        LIMIT ?
        """,
        (min_score, limit),
    ).fetchall()


def list_candidates_filtered(
    conn: sqlite3.Connection,
    limit: int = 150,
    min_score: int = 0,
    q: str = "",
    country: str = "",
    stage: str = "",
    sector: str = "",
) -> list[sqlite3.Row]:
    clauses = ["score >= ?"]
    params: list[str | int] = [min_score]
    if q:
        clauses.append("(name LIKE ? OR title LIKE ? OR summary LIKE ?)")
        needle = f"%{q}%"
        params.extend([needle, needle, needle])
    if country:
        clauses.append("country = ?")
        params.append(country)
    if stage:
        clauses.append("stage = ?")
        params.append(stage)
    if sector:
        clauses.append("sector = ?")
        params.append(sector)
    params.append(limit)
    return conn.execute(
        f"""
        SELECT * FROM candidates
        WHERE {" AND ".join(clauses)}
        ORDER BY score DESC, updated_at DESC
        LIMIT ?
        """,
        params,
    ).fetchall()


def recent_scans(conn: sqlite3.Connection, limit: int = 5) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM scans ORDER BY id DESC LIMIT ?", (limit,)).fetchall()


def stats(conn: sqlite3.Connection) -> dict[str, int]:
    row = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN score >= 75 THEN 1 ELSE 0 END) AS priority,
            SUM(CASE WHEN score >= 55 THEN 1 ELSE 0 END) AS qualified,
            SUM(CASE WHEN country != 'Brazil' THEN 1 ELSE 0 END) AS mandate_possible
        FROM candidates
        """
    ).fetchone()
    return {key: int(row[key] or 0) for key in row.keys()}


def export_csv(conn: sqlite3.Connection, path: str | Path = "data/dealflow_export.csv") -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = list_candidates(conn, limit=1000)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "score",
                "name",
                "country",
                "stage",
                "sector",
                "action",
                "title",
                "url",
                "source",
                "reasons",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row["score"],
                    row["name"],
                    row["country"],
                    row["stage"],
                    row["sector"],
                    row["action"],
                    row["title"],
                    row["url"],
                    row["source_name"],
                    row["reasons"],
                ]
            )
    return path
