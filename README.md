# Latin Leap Dealflow Radar

Automated sourcing and triage dashboard for early-stage technology dealflow in Spanish-speaking LATAM.

The project monitors public startup and funding signals, converts them into candidate leads, scores each opportunity by mandate fit, and exposes the results through a FastAPI API and React dashboard.

## Features

- RSS/Atom source ingestion for startup, funding, accelerator, and ecosystem signals.
- Candidate deduplication by normalized URL.
- Explainable lead scoring from 0 to 100.
- Geography, stage, sector, and text search filters.
- SQLite persistence for candidates and scan history.
- CSV export for investment team review.
- Manual scans from the dashboard.
- Background scan scheduler while the backend is running.

## Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, Vite 8, TypeScript 6, Tailwind CSS 4 |
| UI | Radix primitives, shadcn-style components, lucide-react, Recharts |
| Backend | FastAPI, Uvicorn, Python 3.12 |
| Data | SQLite, CSV |
| HTTP | httpx |
| Tests | pytest |

## Requirements

- Python 3.12+
- Node.js 20+
- pnpm 10+, or Corepack enabled

## Quick Start

Run the application:

```bash
./run.sh
```

Open:

```text
http://127.0.0.1:8000
```

The script creates a local Python virtual environment, installs backend dependencies, installs frontend dependencies, builds the frontend, runs an initial scan, and starts the FastAPI server.

## Development

Install backend dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Install frontend dependencies:

```bash
pnpm --dir frontend install
```

Run the backend:

```bash
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Run the frontend dev server:

```bash
pnpm --dir frontend dev
```

The Vite dev server proxies `/api` requests to FastAPI.

## Configuration

Sources are configured in:

```text
config/sources.json
```

Each source entry includes a name, URL, and kind. Any RSS-compatible source can be added there.

Runtime environment variables:

| Variable | Default | Description |
|---|---|---|
| `LATIN_LEAP_DB` | `data/dealflow.sqlite3` | SQLite database path |
| `LATIN_LEAP_SOURCES` | `config/sources.json` | Source configuration path |
| `LATIN_LEAP_SCAN_INTERVAL_MINUTES` | `360` | Background scan interval |
| `LATIN_LEAP_FRONTEND_DIST` | `frontend/dist` | Built frontend directory |

## API

| Endpoint | Method | Description |
|---|---|---|
| `/api/health` | `GET` | Health check |
| `/api/state` | `GET` | Current scan state |
| `/api/stats` | `GET` | Dashboard metrics |
| `/api/candidates` | `GET` | Filterable candidate list |
| `/api/scans` | `GET` | Recent scan history |
| `/api/scan?wait=true` | `POST` | Run a scan and wait for the result |
| `/api/export.csv` | `GET` | Download CSV export |

## Scoring

The scoring engine is implemented in `latin_leap_radar/scoring.py`.

Each raw source item is evaluated for:

- Spanish-speaking LATAM geography fit.
- Pre-seed, seed, or early-stage signal.
- Technology and sector relevance.
- Startup, founder, launch, accelerator, or demo day signal.
- Funding or investment momentum.
- Lower-priority late-stage or exit signals.

Action labels are derived from the final score:

| Score | Action |
|---:|---|
| `75+` | Contact founder / map intro |
| `55-74` | Research deeper |
| `<55` | Keep in watchlist |

## Project Structure

```text
latin_leap/
├── backend/                  # FastAPI app, API routes, scheduler, static serving
├── config/                   # Source configuration
├── docs/                     # Architecture documentation
├── frontend/                 # React/Vite dashboard
├── latin_leap_radar/         # Sourcing, scoring, pipeline, storage modules
├── tests/                    # Unit tests and fixtures
├── app.py                    # ASGI app re-export
├── requirements.txt          # Python dependencies
└── run.sh                    # Local install/build/run script
```

## Tests

Run backend tests:

```bash
.venv/bin/python -m pytest
```

Run frontend typecheck and build:

```bash
pnpm --dir frontend build
```

## Generated Files

The following local artifacts are generated during development/runtime and are excluded from git:

- `.venv/`
- `.local/`
- `frontend/node_modules/`
- `frontend/dist/`
- `data/*.sqlite3`
- `data/*.csv`
- Python, pytest, and lint caches
