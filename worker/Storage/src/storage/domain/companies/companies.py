from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from storage.core.response import expect_list
from storage.errors import StorageResponseError

from .models import CompanyRow


class CompanyRepository:
    def __init__(self, client: Any) -> None:
        self._client = client

    def upsert_companies(
        self,
        *,
        user_id: str,
        linkedin_account_id: str,
        companies: list[dict[str, Any]],
    ) -> list[CompanyRow]:
        now = datetime.now(UTC).isoformat()
        rows: list[dict[str, Any]] = []
        for item in companies:
            if not isinstance(item, Mapping):
                continue
            source_key = item.get("source_key")
            company_url = item.get("company_url")
            if not isinstance(source_key, str) or not source_key.strip():
                continue
            if not isinstance(company_url, str) or not company_url.strip():
                continue
            specialties = item.get("specialties") if isinstance(item.get("specialties"), list) else []
            rows.append(
                {
                    "user_id": user_id,
                    "linkedin_account_id": linkedin_account_id,
                    "source_key": source_key.strip(),
                    "company_id": item.get("company_id") if isinstance(item.get("company_id"), str) else None,
                    "company_url": company_url.strip(),
                    "name": item.get("name") if isinstance(item.get("name"), str) else None,
                    "logo_url": item.get("logo_url") if isinstance(item.get("logo_url"), str) else None,
                    "about": item.get("about") if isinstance(item.get("about"), str) else None,
                    "website": item.get("website") if isinstance(item.get("website"), str) else None,
                    "industry": item.get("industry") if isinstance(item.get("industry"), str) else None,
                    "company_size": item.get("company_size") if isinstance(item.get("company_size"), str) else None,
                    "headquarters": item.get("headquarters") if isinstance(item.get("headquarters"), str) else None,
                    "specialties": specialties,
                    "follower_count": item.get("follower_count") if isinstance(item.get("follower_count"), int) else None,
                    "employee_count_on_linkedin": item.get("employee_count_on_linkedin")
                    if isinstance(item.get("employee_count_on_linkedin"), int)
                    else None,
                    "has_jobs": item.get("has_jobs") if isinstance(item.get("has_jobs"), bool) else None,
                    "is_verified": item.get("is_verified") if isinstance(item.get("is_verified"), bool) else None,
                    "raw_extra": item.get("raw_extra") if isinstance(item.get("raw_extra"), dict) else None,
                    "fetched_at": now,
                    "updated_at": now,
                }
            )
        if not rows:
            return []
        resp = (
            self._client.table("companies")
            .upsert(rows, on_conflict="user_id,source_key")
            .select("*")
            .execute()
        )
        data = getattr(resp, "data", None)
        if not isinstance(data, list):
            raise StorageResponseError("Expected list response from Supabase upsert.")
        return data  # type: ignore[return-value]

    def list_for_user(self, *, user_id: str, limit: int = 100) -> list[CompanyRow]:
        resp = (
            self._client.table("companies")
            .select("*")
            .eq("user_id", user_id)
            .order("fetched_at", desc=True)
            .limit(limit)
            .execute()
        )
        return expect_list(resp)  # type: ignore[return-value]

    def delete(self, *, company_id: str, user_id: str) -> None:
        self._client.table("companies").delete().eq("id", company_id).eq("user_id", user_id).execute()
