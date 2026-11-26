from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class CompanyMatchResult:
    match: bool
    score: int
    reason: str
    matched_requirements: tuple[str, ...]
    missing_requirements: tuple[str, ...]
    red_flags: tuple[str, ...]
    raw_payload: Mapping[str, Any] | None = None


def _as_str_list(v: Any) -> tuple[str, ...]:
    if v is None:
        return ()
    if not isinstance(v, list):
        raise ValueError("expected list")
    return tuple(item.strip() for item in v if isinstance(item, str) and item.strip())


def parse_company_match_json(text: str) -> CompanyMatchResult:
    try:
        payload = json.loads(text)
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"invalid json: {e}") from e
    if not isinstance(payload, dict):
        raise ValueError("expected JSON object")
    score_raw = payload.get("score")
    if not isinstance(score_raw, int):
        raise ValueError("score must be int")
    reason = payload.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("reason must be non-empty string")
    return CompanyMatchResult(
        match=bool(payload.get("match")),
        score=max(0, min(100, int(score_raw))),
        reason=reason.strip(),
        matched_requirements=_as_str_list(payload.get("matched_requirements")),
        missing_requirements=_as_str_list(payload.get("missing_requirements")),
        red_flags=_as_str_list(payload.get("red_flags")),
        raw_payload=payload,
    )
