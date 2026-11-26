from __future__ import annotations

from typing import Any

from .core.client import create_supabase_client
from .domain.companies import CompanyAnalysisRepository, CompanyRepository, CompanySearchRepository
from .domain.jobs import JobAnalysisRepository, JobRepository, JobSearchRepository
from .domain.people import PeopleAnalysisRepository, PeopleRepository, PeopleSearchRepository
from .domain.pulse import (
    FeedPostRepository,
    LinkedInAccountRepository,
    PostAnalysisRepository,
    PostSearchRepository,
    SearchTariffRepository,
    SearchRunRepository,
)


class PulseStorage:
    """
    Facade for the current LinkedIn Pulse storage domain.

    Expects SUPABASE_SERVICE_ROLE_KEY in worker/demo runs (RLS bypass for ingestion).
    """

    def __init__(self, client: Any | None = None) -> None:
        self.client = client or create_supabase_client()
        self.linkedin_accounts = LinkedInAccountRepository(self.client)
        self.feed_posts = FeedPostRepository(self.client)
        self.post_searches = PostSearchRepository(self.client)
        self.post_analyses = PostAnalysisRepository(self.client)
        self.search_tariffs = SearchTariffRepository(self.client)
        self.search_runs = SearchRunRepository(self.client)
        # Job Search MVP storage (kept separate from feed_posts).
        self.job_searches = JobSearchRepository(self.client)
        self.jobs = JobRepository(self.client)
        self.job_analyses = JobAnalysisRepository(self.client)
        self.people_searches = PeopleSearchRepository(self.client)
        self.people = PeopleRepository(self.client)
        self.people_analyses = PeopleAnalysisRepository(self.client)
        self.company_searches = CompanySearchRepository(self.client)
        self.companies = CompanyRepository(self.client)
        self.company_analyses = CompanyAnalysisRepository(self.client)

