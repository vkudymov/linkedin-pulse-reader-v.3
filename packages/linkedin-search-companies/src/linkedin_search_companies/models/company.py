from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class Company:
    """
    Best-effort LinkedIn company search card.

    Search cards usually fill company_id, url, name, industry, headquarters, and size.
    About, website, and specialties are filled only when the card actually contains them.
    """

    company_id: str | None = None
    url: str | None = None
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
    extra: dict[str, Any] = field(default_factory=dict)
