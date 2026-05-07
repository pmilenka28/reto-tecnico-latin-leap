# Latin Leap Dealflow Radar Architecture

## Stack

| Layer | Technology | Why |
|---|---|---|
| Frontend | React 19 + Vite 8 + TypeScript 6 | Modern, fast UI stack |
| UI system | Tailwind CSS 4 + shadcn-style components | Polished dashboard without a heavy design framework |
| Data fetching | TanStack Query | Caching, refetching, and mutation state for scans |
| Charts | Recharts | Fast operational charts for country/stage distribution |
| Backend | FastAPI + Uvicorn | Clear API surface, OpenAPI docs, simple deployment |
| Database | SQLite | Local, portable, no Docker or external service required |
| Scanner | Python + httpx | Concurrent RSS fetching with explicit scoring logic |

## Runtime

```mermaid
flowchart LR
    Browser["Browser"] --> React["React/Vite build"]
    React --> API["FastAPI API"]
    API --> DB["SQLite: data/dealflow.sqlite3"]
    API --> Scanner["Scan pipeline"]
    Scanner --> Sources["Google News RSS, LatamList, Startups Latam"]
    Scanner --> Scoring["VC scoring rules"]
    Scoring --> DB
```

## Scan Flow

```mermaid
sequenceDiagram
    participant UI as React dashboard
    participant API as FastAPI
    participant Pipeline as Pipeline
    participant Sources as RSS sources
    participant Score as Scoring engine
    participant DB as SQLite

    UI->>API: POST /api/scan?wait=true
    API->>Pipeline: run_scan()
    Pipeline->>Sources: fetch_all() concurrently
    Sources-->>Pipeline: Raw RSS items
    Pipeline->>Score: score_item(raw_item)
    Score-->>Pipeline: DealCandidate
    Pipeline->>Pipeline: dedupe_by_url()
    Pipeline->>DB: upsert_candidates()
    Pipeline->>DB: record_scan()
    API-->>UI: scan result
    UI->>API: GET /api/candidates, /api/stats, /api/scans
```

## Local Database

SQLite is a local file database. It does not need Docker because there is no database server process.

```text
data/dealflow.sqlite3
```

The backend opens that file with Python's SQLite driver, creates tables if needed, and persists leads/scans there.

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Health check |
| `GET /api/state` | Current scan status |
| `GET /api/stats` | Pipeline metrics |
| `GET /api/candidates` | Filterable candidate list |
| `GET /api/scans` | Recent scan history |
| `POST /api/scan?wait=true` | Run sourcing scan |
| `GET /api/export.csv` | Download CSV |

## Product Rationale

The tool increases dealflow by automating discovery and triage. The stated target is 6 extra qualified deals per month. The dashboard tracks priority leads, qualified/watch leads, and the monthly lift target directly, while each lead carries explainable reasons for its score.
