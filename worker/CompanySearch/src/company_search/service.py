from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from .domain import CompanyProfile, CompanySearchSpec, StoredCompany, StoredCompanyAnalysis
from .ports import CompanyAnalyzer, CompanyCollector, CompanyRepository


@dataclass(frozen=True, slots=True)
class CompanySearchResult:
    collected: int
    unique: int
    analyzed: int
    matched: int
    errors: int


class CompanySearchService:
    def __init__(
        self,
        *,
        collector: CompanyCollector,
        analyzer: CompanyAnalyzer,
        repository: CompanyRepository,
    ) -> None:
        self._collector = collector
        self._analyzer = analyzer
        self._repository = repository

    def run(self, *, spec: CompanySearchSpec) -> CompanySearchResult:
        companies = list(self._collector.collect(spec=spec))
        unique: dict[str, CompanyProfile] = {}
        for company in companies:
            if company.source_key and company.source_key not in unique:
                unique[company.source_key] = company
        unique_companies = list(unique.values())
        enrich_fn = getattr(self._collector, "enrich", None)
        if callable(enrich_fn):
            filled: list[CompanyProfile] = []
            for company in unique_companies:
                try:
                    filled.append(enrich_fn(company=company))
                except Exception:  # noqa: BLE001
                    filled.append(company)
            unique_companies = filled

        stored = list(self._repository.upsert_companies(spec=spec, companies=unique_companies))
        stored_by_key = {item.source_key: item for item in stored}

        analyzed = 0
        matched = 0
        errors = 0
        analyses: list[StoredCompanyAnalysis] = []
        now = datetime.now(UTC)
        min_score = int(spec.min_score or 0)
        target_found = int(spec.target_found or 0)

        for company in unique_companies:
            row = stored_by_key.get(company.source_key)
            if row is None:
                errors += 1
                continue
            try:
                result = self._analyzer.analyze(spec=spec, company=company)
                analyzed += 1
                effective = bool(result.match and int(result.score) >= min_score)
                if effective:
                    matched += 1
                analyses.append(
                    StoredCompanyAnalysis(
                        search_id=spec.company_search_id,
                        company_id=row.company_row_id,
                        analyzed_at=now,
                        match=effective,
                        score=int(result.score),
                        reason=result.reason,
                        matched_requirements=result.matched_requirements,
                        missing_requirements=result.missing_requirements,
                        red_flags=result.red_flags,
                        raw_payload=result.raw_payload,
                        error=None,
                    )
                )
                if target_found and matched >= target_found:
                    break
            except Exception as e:  # noqa: BLE001
                errors += 1
                analyses.append(
                    StoredCompanyAnalysis(
                        search_id=spec.company_search_id,
                        company_id=row.company_row_id,
                        analyzed_at=now,
                        match=False,
                        score=0,
                        reason="",
                        matched_requirements=(),
                        missing_requirements=(),
                        red_flags=(),
                        raw_payload=None,
                        error=str(e),
                    )
                )

        self._repository.upsert_company_analyses(spec=spec, analyses=analyses)
        return CompanySearchResult(
            collected=len(companies),
            unique=len(unique_companies),
            analyzed=analyzed,
            matched=matched,
            errors=errors,
        )
