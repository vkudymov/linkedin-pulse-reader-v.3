from __future__ import annotations

from typing import Protocol

from .analysis import CompanyMatchResult
from .domain import CompanyProfile, CompanySearchSpec, StoredCompany, StoredCompanyAnalysis


class CompanyCollector(Protocol):
    def collect(self, *, spec: CompanySearchSpec) -> list[CompanyProfile]: ...

    def enrich(self, *, company: CompanyProfile) -> CompanyProfile: ...


class CompanyAnalyzer(Protocol):
    def analyze(self, *, spec: CompanySearchSpec, company: CompanyProfile) -> CompanyMatchResult: ...


class CompanyRepository(Protocol):
    def upsert_companies(
        self, *, spec: CompanySearchSpec, companies: list[CompanyProfile]
    ) -> list[StoredCompany]: ...

    def upsert_company_analyses(
        self, *, spec: CompanySearchSpec, analyses: list[StoredCompanyAnalysis]
    ) -> None: ...
