from __future__ import annotations

from typing import Any, NotRequired, TypedDict


class CompanySearchRow(TypedDict):
    id: str
    user_id: str
    title: str
    search_query: str | None
    prompt: str
    status: str
    last_run_at: str | None
    linkedin_filters: NotRequired[dict[str, Any] | None]
    created_at: str
    updated_at: str


class CompanyRow(TypedDict):
    id: str
    user_id: str
    linkedin_account_id: str
    source_key: str
    company_id: str | None
    company_url: str
    name: str | None
    logo_url: str | None
    about: str | None
    website: str | None
    industry: str | None
    company_size: str | None
    headquarters: str | None
    specialties: list[str]
    follower_count: int | None
    employee_count_on_linkedin: int | None
    has_jobs: bool | None
    is_verified: bool | None
    raw_extra: dict[str, Any] | None
    fetched_at: str
    created_at: str
    updated_at: str


class CompanyAnalysisUpsert(TypedDict):
    search_id: str
    company_id: str
    analyzed_at: str
    match: bool
    score: int
    reason: str
    matched_requirements: list[str]
    missing_requirements: list[str]
    red_flags: list[str]
    raw_payload: NotRequired[dict[str, Any] | None]
    error: NotRequired[str | None]
    updated_at: NotRequired[str]
