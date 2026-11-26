from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any
from urllib.parse import urlencode

from linkedin_search_companies.navigation.boolean_query import normalize_boolean_query

# LinkedIn companySize facet codes used by /search/results/companies/.
COMPANY_SIZE_CODES: dict[str, str] = {
    "B": "1-10",
    "C": "11-50",
    "D": "51-200",
    "E": "201-500",
    "F": "501-1000",
    "G": "1001-5000",
    "H": "5001-10000",
    "I": "10001+",
}

COMPANY_INDUSTRIES: tuple[tuple[str, str], ...] = (
    ("4", "Software Development"),
    ("6", "Technology, Information and Internet"),
    ("96", "IT Services and IT Consulting"),
    ("11", "Business Consulting and Services"),
    ("43", "Financial Services"),
    ("41", "Banking"),
    ("80", "Advertising Services"),
    ("25", "Manufacturing"),
    ("14", "Higher Education"),
)

DEFAULT_COMPANY_FILTERS: dict[str, Any] = {
    "company_size": [],
    "industry": [],
    "location": [],
    "keywords": "",
    "has_jobs": False,
}


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        s = value.strip()
        return [s] if s else []
    if isinstance(value, Sequence) and not isinstance(value, (bytes, bytearray)):
        out: list[str] = []
        for item in value:
            if isinstance(item, str) and item.strip():
                out.append(item.strip())
            elif isinstance(item, (int, float)) and not isinstance(item, bool):
                out.append(str(int(item)))
        return out
    return []


def resolve_company_filters(raw: Mapping[str, Any] | None) -> dict[str, Any]:
    out = dict(DEFAULT_COMPANY_FILTERS)
    if not isinstance(raw, Mapping) or not raw:
        return out
    for key in DEFAULT_COMPANY_FILTERS:
        if key not in raw or raw[key] is None:
            continue
        if key == "keywords":
            out[key] = str(raw[key]).strip()
        elif key == "has_jobs":
            out[key] = bool(raw[key])
        elif key == "company_size":
            codes = [c.upper() for c in _as_list(raw[key])]
            out[key] = [c for c in codes if c in COMPANY_SIZE_CODES]
        else:
            out[key] = _as_list(raw[key])
    return out


def compose_company_keywords(base: str, filters: Mapping[str, Any] | None) -> str:
    resolved = resolve_company_filters(filters)
    keywords = (base or "").strip()
    extra = str(resolved.get("keywords") or "").strip()
    if extra and extra.casefold() not in keywords.casefold():
        keywords = f"{keywords} {extra}".strip()
    return normalize_boolean_query(keywords).query


def _facet_ids(values: Sequence[str]) -> list[str]:
    ids: list[str] = []
    for v in values:
        if v.isdigit():
            ids.append(v)
        elif ":" in v and v.split(":")[-1].isdigit():
            ids.append(v.split(":")[-1])
    return ids


def _json_list(values: Sequence[str]) -> str:
    return json.dumps(list(values), separators=(",", ":"))


def build_company_search_query(
    *,
    keywords: str,
    filters: Mapping[str, Any] | None = None,
) -> dict[str, str]:
    resolved = resolve_company_filters(filters)
    composed = compose_company_keywords(keywords, resolved)
    sizes = resolved["company_size"]
    industries = _facet_ids(resolved["industry"])
    locations = _facet_ids(resolved["location"])
    has_facets = bool(sizes or industries or locations)
    q: dict[str, str] = {
        "origin": "FACETED_SEARCH" if (composed or has_facets) else "SWITCH_SEARCH_VERTICAL",
    }
    if composed:
        q["keywords"] = composed
    if sizes:
        q["companySize"] = _json_list(sizes)
    if industries:
        q["industryCompanyVertical"] = _json_list(industries)
    if locations:
        q["companyHqGeo"] = _json_list(locations)
    return q


def build_company_search_url(
    *,
    base_url: str = "https://www.linkedin.com/search/results/companies/",
    keywords: str,
    filters: Mapping[str, Any] | None = None,
) -> str:
    q = build_company_search_query(keywords=keywords, filters=filters)
    return f"{base_url}?{urlencode(q)}"
