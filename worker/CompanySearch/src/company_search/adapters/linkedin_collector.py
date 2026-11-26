from __future__ import annotations

from dataclasses import dataclass

from company_search.dedupe import compute_source_key
from company_search.domain import CompanyProfile, CompanySearchSpec


def _from_linkedin_company(item: object) -> CompanyProfile | None:
    url = str(getattr(item, "url", None) or "").strip()
    company_id = str(getattr(item, "company_id", None) or "").strip() or None
    if not url:
        return None
    specialties = getattr(item, "specialties", ())
    spec_tuple = tuple(str(x).strip() for x in specialties if str(x).strip()) if specialties else ()
    return CompanyProfile(
        source_key=compute_source_key(company_url=url, company_id=company_id),
        company_url=url,
        company_id=company_id,
        name=getattr(item, "name", None) or None,
        logo_url=getattr(item, "logo_url", None) or None,
        about=getattr(item, "about", None) or None,
        website=getattr(item, "website", None) or None,
        industry=getattr(item, "industry", None) or None,
        company_size=getattr(item, "company_size", None) or None,
        headquarters=getattr(item, "headquarters", None) or None,
        specialties=spec_tuple,
        follower_count=getattr(item, "follower_count", None),
        employee_count_on_linkedin=getattr(item, "employee_count_on_linkedin", None),
        has_jobs=getattr(item, "has_jobs", None),
        is_verified=getattr(item, "is_verified", None),
        raw={"company_id": company_id, "url": url, "name": getattr(item, "name", None)},
    )


@dataclass(frozen=True, slots=True)
class LinkedInCompanyCollector:
    session: object

    def collect(self, *, spec: CompanySearchSpec) -> list[CompanyProfile]:
        from linkedin_search_companies import CompanySearch  # type: ignore[import-untyped]

        raw = CompanySearch(self.session).fetch(
            keywords=spec.query,
            limit=spec.limit,
            filters=spec.filters,
        )
        out: list[CompanyProfile] = []
        for item in raw:
            mapped = _from_linkedin_company(item)
            if mapped is not None:
                out.append(mapped)
        return out

    def enrich(self, *, company: CompanyProfile) -> CompanyProfile:
        from linkedin_search_companies import CompanySearch  # type: ignore[import-untyped]

        raw = CompanySearch(self.session).enrich(company.company_url)
        mapped = _from_linkedin_company(raw)
        if mapped is None:
            return company
        return CompanyProfile(
            source_key=company.source_key,
            company_url=mapped.company_url or company.company_url,
            company_id=mapped.company_id or company.company_id,
            name=mapped.name or company.name,
            logo_url=mapped.logo_url or company.logo_url,
            about=mapped.about or company.about,
            website=mapped.website or company.website,
            industry=mapped.industry or company.industry,
            company_size=mapped.company_size or company.company_size,
            headquarters=mapped.headquarters or company.headquarters,
            specialties=mapped.specialties or company.specialties,
            follower_count=mapped.follower_count if mapped.follower_count is not None else company.follower_count,
            employee_count_on_linkedin=(
                mapped.employee_count_on_linkedin
                if mapped.employee_count_on_linkedin is not None
                else company.employee_count_on_linkedin
            ),
            has_jobs=mapped.has_jobs if mapped.has_jobs is not None else company.has_jobs,
            is_verified=mapped.is_verified if mapped.is_verified is not None else company.is_verified,
            raw=mapped.raw or company.raw,
        )
