from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class CompanyProfile:
    source_key: str
    company_url: str
    company_id: str | None = None
    name: str | None = None
    logo_url: str | None = None
    about: str | None = None
    website: str | None = None
    industry: str | None = None
    company_size: str | None = None
    headquarters: str | None = None
    specialties: tuple[str, ...] = ()
    follower_count: int | None = None
    employee_count_on_linkedin: int | None = None
    has_jobs: bool | None = None
    is_verified: bool | None = None
    raw: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class CompanySearchSpec:
    """`prompt` must contain the marker <<<COMPANY_TEXT>>>."""

    company_search_id: str
    title: str
    query: str
    prompt: str
    limit: int = 25
    min_score: int = 0
    target_found: int = 10
    filters: Mapping[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class StoredCompany:
    company_row_id: str
    source_key: str
    company_url: str


@dataclass(frozen=True, slots=True)
class StoredCompanyAnalysis:
    search_id: str
    company_id: str
    analyzed_at: datetime
    match: bool
    score: int
    reason: str
    matched_requirements: tuple[str, ...]
    missing_requirements: tuple[str, ...]
    red_flags: tuple[str, ...]
    raw_payload: Mapping[str, Any] | None = None
    error: str | None = None
