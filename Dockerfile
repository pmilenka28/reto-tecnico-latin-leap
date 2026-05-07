FROM node:22-alpine AS frontend-build

WORKDIR /app
RUN corepack enable

COPY frontend/package.json frontend/pnpm-lock.yaml ./frontend/
RUN pnpm --dir frontend install --frozen-lockfile

COPY frontend ./frontend
RUN pnpm --dir frontend build

FROM python:3.12-slim AS app

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV LATIN_LEAP_FRONTEND_DIST=frontend/dist

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY config ./config
COPY latin_leap_radar ./latin_leap_radar
COPY app.py .
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

RUN mkdir -p data

EXPOSE 8000
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
