from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from company_search.domain import CompanyProfile, CompanySearchSpec, StoredCompany, StoredCompanyAnalysis


@dataclass(frozen=True, slots=True)
class StorageCompanyRepository:
    storage: object
    user_id: str
    linkedin_account_id: str

    def upsert_companies(self, *, spec: CompanySearchSpec, companies: list[CompanyProfile]) -> list[StoredCompany]:
        from storage.facade import PulseStorage  # type: ignore[import-untyped]

        if not isinstance(self.storage, PulseStorage):
            raise TypeError("storage must be PulseStorage")
        rows = self.storage.companies.upsert_companies(
            user_id=self.user_id,
            linkedin_account_id=self.linkedin_account_id,
            companies=[
                {
                    "source_key": c.source_key,
                    "company_url": c.company_url,
                    "company_id": c.company_id,
                    "name": c.name,
                    "logo_url": c.logo_url,
                    "about": c.about,
                    "website": c.website,
                    "industry": c.industry,
                    "company_size": c.company_size,
                    "headquarters": c.headquarters,
                    "specialties": list(c.specialties),
                    "follower_count": c.follower_count,
                    "employee_count_on_linkedin": c.employee_count_on_linkedin,
                    "has_jobs": c.has_jobs,
                    "is_verified": c.is_verified,
                    "raw_extra": dict(c.raw) if isinstance(c.raw, dict) else None,
                }
                for c in companies
            ],
        )
        out: list[StoredCompany] = []
        for row in rows:
            sid = row.get("id")
            key = row.get("source_key")
            url = row.get("company_url")
            if isinstance(sid, str) and isinstance(key, str) and isinstance(url, str):
                out.append(StoredCompany(company_row_id=sid, source_key=key, company_url=url))
        return out

    def upsert_company_analyses(
        self, *, spec: CompanySearchSpec, analyses: list[StoredCompanyAnalysis]
    ) -> None:
        from storage.facade import PulseStorage  # type: ignore[import-untyped]

        if not isinstance(self.storage, PulseStorage):
            raise TypeError("storage must be PulseStorage")
        now = datetime.now(UTC).isoformat()
        self.storage.company_analyses.upsert_analyses(
            analyses=[
                {
                    "search_id": a.search_id,
                    "company_id": a.company_id,
                    "analyzed_at": a.analyzed_at.isoformat(),
                    "match": bool(a.match),
                    "score": int(a.score),
                    "reason": a.reason,
                    "matched_requirements": list(a.matched_requirements),
                    "missing_requirements": list(a.missing_requirements),
                    "red_flags": list(a.red_flags),
                    "raw_payload": dict(a.raw_payload) if isinstance(a.raw_payload, dict) else None,
                    "error": a.error,
                    "updated_at": now,
                }
                for a in analyses
            ]
        )
