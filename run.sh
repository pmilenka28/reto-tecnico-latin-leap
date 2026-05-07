#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
PNPM_VERSION="${PNPM_VERSION:-10.33.4}"

cd "$ROOT_DIR"

if command -v pnpm >/dev/null 2>&1; then
  PNPM_BIN="pnpm"
elif [[ -x "$ROOT_DIR/.local/pnpm/pnpm" ]]; then
  PNPM_BIN="$ROOT_DIR/.local/pnpm/pnpm"
elif command -v corepack >/dev/null 2>&1; then
  corepack prepare "pnpm@$PNPM_VERSION" --activate
  PNPM_BIN="pnpm"
else
  echo "pnpm is missing. Install pnpm or enable corepack, then run ./run.sh again."
  exit 1
fi

if [[ ! -d ".venv" ]]; then
  "$PYTHON_BIN" -m venv .venv
fi

.venv/bin/python -m pip install -r requirements.txt
"$PNPM_BIN" --dir frontend install
"$PNPM_BIN" --dir frontend build
.venv/bin/python -c "from latin_leap_radar.pipeline import run_scan; run_scan()"
exec .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
