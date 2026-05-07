from __future__ import annotations

import html
import re
from urllib.parse import urlparse

from .models import (
    COUNTRY_ALIASES,
    EARLY_STAGE_KEYWORDS,
    LATE_STAGE_KEYWORDS,
    SPANISH_SPEAKING_LATAM,
    TECH_KEYWORDS,
    DealCandidate,
    RawItem,
    normalize_text,
)


SECTOR_KEYWORDS = [
    ("Fintech", ("fintech", "payment", "payments", "credit", "bank", "lending", "wallet")),
    ("AI", (" ai ", "artificial intelligence", "machine learning", "agent", "automation")),
    ("Healthtech", ("health", "medic", "patient", "clinic", "biotech")),
    ("Edtech", ("edtech", "education", "learning", "school")),
    ("Climate", ("climate", "carbon", "energy", "solar", "sustainability")),
    ("B2B SaaS", ("saas", "software", "platform", "enterprise", "workflow")),
    ("Marketplace", ("marketplace", "commerce", "ecommerce", "retail")),
    ("Logistics", ("logistics", "supply chain", "fleet", "delivery")),
    ("Proptech", ("proptech", "real estate", "housing")),
    ("Cybersecurity", ("cyber", "security", "fraud")),
]


COMPANY_PATTERNS = [
    re.compile(r"\bstartup\s+([A-Z][A-Za-z0-9.&'\- ]{1,45}?)\s+(raises|raised|levanta|cierra|secures|secured|launches|lanza)\b", re.I),
    re.compile(r"\bcompany\s+([A-Z][A-Za-z0-9.&'\- ]{1,45}?)\s+(raises|raised|secures|secured|launches)\b", re.I),
    re.compile(r"^(?:[A-Z][A-Za-z]+(?:'s|’s)?\s+)?([A-Z][A-Za-z0-9.&'\- ]{1,45}?)\s+(raises|raised|secures|secured|closes|closed|lands|nabs|levanta|cierra)\b", re.I),
    re.compile(r"^([A-Z][A-Za-z0-9.&'\- ]{1,45}?)\s+(launches|opens|announces|expands|lanza|anuncia)\b", re.I),
]


def clean_text(value: str) -> str:
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def infer_country(text: str) -> str:
    lower = text.lower()
    matches = []
    for needle, country in COUNTRY_ALIASES.items():
        if re.search(rf"\b{re.escape(needle)}\b", lower):
            matches.append(country)
    if not matches:
        return "Unknown"
    if "Regional LATAM" in matches and len(set(matches)) > 1:
        return next(country for country in matches if country != "Regional LATAM")
    return matches[0]


def infer_stage(text: str) -> str:
    lower = text.lower().replace("_", " ")
    if any(keyword in lower for keyword in LATE_STAGE_KEYWORDS):
        return "Later stage"
    if "pre-seed" in lower or "pre seed" in lower:
        return "Pre-seed"
    if re.search(r"\bseed\b", lower):
        return "Seed"
    if any(keyword in lower for keyword in EARLY_STAGE_KEYWORDS):
        return "Early signal"
    if re.search(r"\braises?\b|\bfunding\b|\binvestment\b|\bround\b", lower):
        return "Funding signal"
    return "Unknown"


def infer_sector(text: str) -> str:
    lower = f" {text.lower()} "
    for sector, keywords in SECTOR_KEYWORDS:
        if any(keyword in lower for keyword in keywords):
            return sector
    return "Tech / Other"


def infer_name(title: str, url: str) -> str:
    title = clean_text(title)
    for pattern in COMPANY_PATTERNS:
        match = pattern.search(title)
        if match:
            return match.group(1).strip(" -:|")

    first_chunk = re.split(r"\s[-:|]\s", title)[0].strip()
    words = first_chunk.split()
    if 1 <= len(words) <= 5:
        return first_chunk[:80]

    host = urlparse(url).hostname or "Unknown startup"
    return host.replace("www.", "").split(".")[0].title()


def has_tech_signal(text: str) -> bool:
    lower = text.lower()
    return any(keyword in lower for keyword in TECH_KEYWORDS)


def is_spanish_latam(country: str) -> bool:
    return country.lower() in SPANISH_SPEAKING_LATAM or country == "Regional LATAM"


def score_item(item: RawItem) -> DealCandidate:
    title = clean_text(item.title)
    summary = clean_text(item.summary)
    combined = normalize_text([title, summary])
    country = infer_country(combined)
    stage = infer_stage(combined)
    sector = infer_sector(combined)
    name = infer_name(title, item.url)

    score = 20
    reasons: list[str] = []

    if is_spanish_latam(country):
        score += 22
        reasons.append(f"Geography fits Spanish-speaking LATAM ({country}).")
    elif country == "Brazil":
        score -= 18
        reasons.append("Brazil signal found, outside the stated Spanish-speaking LATAM mandate.")
    else:
        score += 4
        reasons.append("LATAM fit needs verification.")

    if stage in {"Pre-seed", "Seed"}:
        score += 26
        reasons.append(f"Stage appears aligned with mandate ({stage}).")
    elif stage == "Early signal":
        score += 18
        reasons.append("Early ecosystem signal detected.")
    elif stage == "Funding signal":
        score += 12
        reasons.append("Funding signal detected, stage needs validation.")
    elif stage == "Later stage":
        score -= 18
        reasons.append("Likely later-stage; lower priority for a pre-seed/seed fund.")
    else:
        reasons.append("Stage is not explicit.")

    if has_tech_signal(combined):
        score += 18
        reasons.append(f"Technology signal detected ({sector}).")
    else:
        score -= 5
        reasons.append("Technology angle is not obvious from the source text.")

    if re.search(r"\b(founder|cofounder|co-founder|launch|launched|startup|demo day)\b", combined, re.I):
        score += 8
        reasons.append("Founder/startup discovery signal present.")

    if re.search(r"\b(raised|raises|secures|secured|investment|funding|round)\b", combined, re.I):
        score += 8
        reasons.append("Financing/news momentum signal present.")

    if re.search(r"\b(acquired|acquires|merger|ipo|series c|series d)\b", combined, re.I):
        score -= 10
        reasons.append("Event may be less actionable for new early-stage sourcing.")

    score = max(0, min(100, score))
    return DealCandidate(
        name=name,
        title=title,
        url=item.url,
        source_name=item.source_name,
        source_url=item.source_url,
        summary=summary,
        country=country,
        stage=stage,
        sector=sector,
        score=score,
        reasons=reasons,
        published_at=item.published_at,
    )
