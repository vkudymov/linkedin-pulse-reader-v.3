from __future__ import annotations

import re
from dataclasses import dataclass

from company_search.analysis import CompanyMatchResult, parse_company_match_json
from company_search.domain import CompanyProfile, CompanySearchSpec

DEFAULT_MATCH_SYSTEM_PROMPT = (
    "You are a strict JSON generator. Return ONLY valid JSON (no markdown, no commentary)."
)


def extract_llm_json(text: str) -> str:
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s*```$", "", t)
    if t.startswith("{") and t.endswith("}"):
        return t
    start = t.find("{")
    end = t.rfind("}")
    if start >= 0 and end > start:
        return t[start : end + 1]
    return t


def _company_text(company: CompanyProfile) -> str:
    parts: list[str] = []
    if company.name:
        parts.append(f"Name: {company.name}")
    if company.industry:
        parts.append(f"Industry: {company.industry}")
    if company.company_size:
        parts.append(f"Size: {company.company_size}")
    if company.headquarters:
        parts.append(f"Headquarters: {company.headquarters}")
    if company.website:
        parts.append(f"Website: {company.website}")
    if company.specialties:
        parts.append("Specialties: " + ", ".join(company.specialties))
    if company.about:
        parts.append("")
        parts.append("About:")
        parts.append(company.about)
    if company.has_jobs is not None:
        parts.append(f"Has jobs: {company.has_jobs}")
    if company.company_url:
        parts.append(f"LinkedIn: {company.company_url}")
    return "\n".join(parts).strip()


@dataclass(frozen=True, slots=True)
class LlmCompanyAnalyzer:
    llm_client: object
    system_prompt: str | None = DEFAULT_MATCH_SYSTEM_PROMPT
    marker: str = "<<<COMPANY_TEXT>>>"

    def analyze(self, *, spec: CompanySearchSpec, company: CompanyProfile) -> CompanyMatchResult:
        complete = getattr(self.llm_client, "complete", None)
        if not callable(complete):
            raise TypeError("llm_client must have .complete(system, user) -> str")
        template = (spec.prompt or "").strip()
        if self.marker not in template:
            raise ValueError(f"prompt must contain marker {self.marker}")
        company_text = _company_text(company)
        raw = complete(system=self.system_prompt, user=template.replace(self.marker, company_text))
        return parse_company_match_json(extract_llm_json(raw))
