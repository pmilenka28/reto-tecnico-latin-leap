from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Iterable


SPANISH_SPEAKING_LATAM = {
    "argentina",
    "bolivia",
    "chile",
    "colombia",
    "costa rica",
    "cuba",
    "dominican republic",
    "ecuador",
    "el salvador",
    "guatemala",
    "honduras",
    "mexico",
    "nicaragua",
    "panama",
    "paraguay",
    "peru",
    "uruguay",
    "venezuela",
}


COUNTRY_ALIASES = {
    "argentina": "Argentina",
    "buenos aires": "Argentina",
    "bolivia": "Bolivia",
    "chile": "Chile",
    "santiago": "Chile",
    "colombia": "Colombia",
    "bogota": "Colombia",
    "medellin": "Colombia",
    "costa rica": "Costa Rica",
    "san jose": "Costa Rica",
    "cuba": "Cuba",
    "dominican republic": "Dominican Republic",
    "republica dominicana": "Dominican Republic",
    "ecuador": "Ecuador",
    "quito": "Ecuador",
    "el salvador": "El Salvador",
    "guatemala": "Guatemala",
    "honduras": "Honduras",
    "mexico": "Mexico",
    "mexican": "Mexico",
    "ciudad de mexico": "Mexico",
    "cdmx": "Mexico",
    "monterrey": "Mexico",
    "nicaragua": "Nicaragua",
    "panama": "Panama",
    "paraguay": "Paraguay",
    "peru": "Peru",
    "lima": "Peru",
    "uruguay": "Uruguay",
    "montevideo": "Uruguay",
    "venezuela": "Venezuela",
    "caracas": "Venezuela",
    "latam": "Regional LATAM",
    "latin america": "Regional LATAM",
    "america latina": "Regional LATAM",
    "latinamerican": "Regional LATAM",
    "brazil": "Brazil",
    "brasil": "Brazil",
    "sao paulo": "Brazil",
}


TECH_KEYWORDS = {
    "ai",
    "api",
    "artificial intelligence",
    "automat",
    "biotech",
    "climate",
    "commerce",
    "cyber",
    "data",
    "deeptech",
    "developer",
    "digital",
    "edtech",
    "fintech",
    "healthtech",
    "hrtech",
    "insurtech",
    "logistics",
    "marketplace",
    "platform",
    "proptech",
    "saas",
    "software",
    "startup",
    "tech",
}


EARLY_STAGE_KEYWORDS = {
    "accelerator",
    "angel",
    "demo day",
    "grant",
    "incubated",
    "pre seed",
    "pre-seed",
    "seed",
}


LATE_STAGE_KEYWORDS = {
    "ipo",
    "series b",
    "series c",
    "series d",
    "series e",
    "unicorn",
}


@dataclass(frozen=True)
class RawItem:
    source_name: str
    source_url: str
    title: str
    url: str
    summary: str = ""
    published_at: str = ""


@dataclass
class DealCandidate:
    name: str
    title: str
    url: str
    source_name: str
    source_url: str
    summary: str
    country: str
    stage: str
    sector: str
    score: int
    reasons: list[str] = field(default_factory=list)
    published_at: str = ""
    detected_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def action(self) -> str:
        if self.score >= 75:
            return "Contact founder / map intro"
        if self.score >= 55:
            return "Research deeper"
        return "Keep in watchlist"


@dataclass
class ScanResult:
    scanned_at: str
    sources_scanned: int
    raw_items: int
    candidates: list[DealCandidate]
    errors: list[str] = field(default_factory=list)


def normalize_text(parts: Iterable[str]) -> str:
    return " ".join(part.strip() for part in parts if part and part.strip()).strip()
