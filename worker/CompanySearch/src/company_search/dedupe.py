from __future__ import annotations

import hashlib


def compute_source_key(*, company_url: str, company_id: str | None) -> str:
    key = (company_id or company_url or "").strip().lower()
    return hashlib.sha256(key.encode("utf-8")).hexdigest()
