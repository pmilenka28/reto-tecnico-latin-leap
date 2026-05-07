from __future__ import annotations

import os
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import BackgroundTasks, FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from latin_leap_radar.pipeline import run_scan
from latin_leap_radar.storage import (
    connect,
    export_csv,
    list_candidates_filtered,
    recent_scans,
    stats,
)


DB_PATH = os.environ.get("LATIN_LEAP_DB", "data/dealflow.sqlite3")
SOURCE_PATH = os.environ.get("LATIN_LEAP_SOURCES", "config/sources.json")
SCAN_INTERVAL_MINUTES = int(os.environ.get("LATIN_LEAP_SCAN_INTERVAL_MINUTES", "360"))
FRONTEND_DIST = Path(os.environ.get("LATIN_LEAP_FRONTEND_DIST", "frontend/dist"))


class ScanState(BaseModel):
    scanning: bool = False
    last_status: str = "Ready"
    last_error: str | None = None


class ScanResponse(BaseModel):
    scanned_at: str
    sources_scanned: int
    raw_items: int
    candidates: int
    errors: list[str]


STATE = ScanState()
STATE_LOCK = threading.Lock()


def run_scan_job() -> ScanResponse | None:
    with STATE_LOCK:
        if STATE.scanning:
            return None
        STATE.scanning = True
        STATE.last_status = "Scan running..."
        STATE.last_error = None

    try:
        result = run_scan(DB_PATH, SOURCE_PATH)
        response = ScanResponse(
            scanned_at=result.scanned_at,
            sources_scanned=result.sources_scanned,
            raw_items=result.raw_items,
            candidates=len(result.candidates),
            errors=result.errors,
        )
        with STATE_LOCK:
            STATE.last_status = (
                f"Last scan: {response.candidates} candidates from "
                f"{response.raw_items} raw items; {len(response.errors)} source errors."
            )
        return response
    except Exception as exc:  # pragma: no cover - live server guard
        with STATE_LOCK:
            STATE.last_status = "Scan failed"
            STATE.last_error = str(exc)
        raise
    finally:
        with STATE_LOCK:
            STATE.scanning = False


def scheduler_loop() -> None:
    while True:
        time.sleep(max(60, SCAN_INTERVAL_MINUTES * 60))
        run_scan_job()


@asynccontextmanager
async def lifespan(_: FastAPI):
    connect(DB_PATH).close()
    threading.Thread(target=scheduler_loop, daemon=True).start()
    yield


app = FastAPI(title="Latin Leap Dealflow Radar API", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/state", response_model=ScanState)
def scan_state() -> ScanState:
    return STATE


@app.get("/api/stats")
def get_stats() -> dict[str, int]:
    conn = connect(DB_PATH)
    payload = stats(conn)
    conn.close()
    payload["monthly_lift_target"] = 6
    return payload


@app.get("/api/candidates")
def candidates(
    min_score: Annotated[int, Query(ge=0, le=100)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 150,
    q: str = "",
    country: str = "",
    stage: str = "",
    sector: str = "",
) -> list[dict]:
    conn = connect(DB_PATH)
    rows = list_candidates_filtered(
        conn,
        limit=limit,
        min_score=min_score,
        q=q,
        country=country,
        stage=stage,
        sector=sector,
    )
    conn.close()
    return [dict(row) for row in rows]


@app.get("/api/scans")
def scans(limit: Annotated[int, Query(ge=1, le=50)] = 8) -> list[dict]:
    conn = connect(DB_PATH)
    rows = recent_scans(conn, limit=limit)
    conn.close()
    return [dict(row) for row in rows]


@app.post("/api/scan", response_model=ScanResponse | ScanState)
def scan(background_tasks: BackgroundTasks, wait: bool = False):
    if wait:
        response = run_scan_job()
        return response or STATE
    background_tasks.add_task(run_scan_job)
    return STATE


@app.get("/api/export.csv")
def export():
    conn = connect(DB_PATH)
    path = export_csv(conn)
    conn.close()
    return FileResponse(path, media_type="text/csv", filename="latin_leap_dealflow.csv")


if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")


@app.get("/{full_path:path}")
def serve_frontend(full_path: str):
    index = FRONTEND_DIST / "index.html"
    if index.exists():
        return FileResponse(index)
    return {
        "message": "Frontend build not found. Run `pnpm --dir frontend build` or use `pnpm --dir frontend dev`."
    }
