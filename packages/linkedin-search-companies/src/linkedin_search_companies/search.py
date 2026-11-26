from __future__ import annotations

import logging
from collections.abc import Mapping
from contextlib import suppress
from typing import Any

from linkedin_search_core.exceptions import BrowserLifecycleError, FeedLoadError
from linkedin_search_core.loading.scroller import HumanScroller
from linkedin_search_core.session import LinkedInSession
from linkedin_search_companies.loading.company_waiter import CompanyWaiter
from linkedin_search_companies.models.company import Company
from linkedin_search_companies.navigation.companies import CompanyNavigator
from linkedin_search_companies.navigation.company_search_url import resolve_company_filters
from linkedin_search_companies.parsing.company_parser import CompanyParser, parse_about_page

log = logging.getLogger(__name__)


class CompanySearch:
    """Collect LinkedIn company search results from an open LinkedInSession."""

    def __init__(self, session: LinkedInSession) -> None:
        self._session = session

    def fetch(
        self,
        *,
        keywords: str,
        limit: int = 25,
        filters: Mapping[str, Any] | None = None,
    ) -> list[Company]:
        session = self._session
        if not session._entered:
            raise BrowserLifecycleError(
                "Client not started. Use LinkedInClient as a context manager."
            )
        if limit <= 0:
            return []
        keywords = keywords.strip() if isinstance(keywords, str) else ""

        resolved = resolve_company_filters(filters)
        navigator = CompanyNavigator()
        waiter = CompanyWaiter(timeout_ms=session._client_cfg.browser.timeout_ms)
        scroller = HumanScroller(config=session._client_cfg.scroll)
        parser = CompanyParser()

        def key(item: Company) -> str | None:
            return item.company_id or item.url

        for attempt in range(2):
            try:
                navigator.goto_search(session.page, keywords=keywords, filters=filters)
                waiter.wait_for_ready(session.page)
                results: list[Company] = []
                seen: set[str] = set()

                def merge(items: list[Company]) -> None:
                    for item in items:
                        if resolved.get("has_jobs") and item.has_jobs is not True:
                            continue
                        k = key(item)
                        if not k or k in seen:
                            continue
                        seen.add(k)
                        results.append(item)

                parse_limit = min(max(limit * 2, 40), 200)
                merge(parser.parse(session.page, limit=parse_limit))
                if len(results) >= limit:
                    return results[:limit]

                no_progress = 0
                for _ in range(session._client_cfg.scroll.max_scrolls):
                    before = len(results)
                    scroller.scroll_batch(page=session.page)
                    with suppress(Exception):
                        session.page.wait_for_load_state("networkidle", timeout=1500)
                    session.page.wait_for_timeout(250)
                    merge(parser.parse(session.page, limit=parse_limit))
                    if len(results) >= limit:
                        return results[:limit]
                    if len(results) > before:
                        no_progress = 0
                    else:
                        no_progress += 1
                        if no_progress >= session._client_cfg.scroll.max_no_progress_scrolls:
                            break
                log.info("Company fetch finished: %s/%s", len(results), limit)
                return results[:limit]
            except FeedLoadError:
                if attempt == 0:
                    session.page.reload(wait_until="domcontentloaded")
                    continue
                raise
        return []

    def search(
        self,
        *,
        keywords: str,
        limit: int = 25,
        filters: Mapping[str, Any] | None = None,
    ) -> list[Company]:
        """Alias of fetch()."""
        return self.fetch(keywords=keywords, limit=limit, filters=filters)

    def enrich(self, company_url: str) -> Company:
        session = self._session
        if not session._entered:
            raise BrowserLifecycleError(
                "Client not started. Use LinkedInClient as a context manager."
            )
        navigator = CompanyNavigator()
        waiter = CompanyWaiter(timeout_ms=session._client_cfg.browser.timeout_ms)
        navigator.goto_about(session.page, company_url=company_url)
        waiter.wait_for_about_ready(session.page)
        with suppress(Exception):
            session.page.wait_for_timeout(400)
        parsed = parse_about_page(session.page, fallback_url=company_url)
        if parsed is None:
            raise FeedLoadError("Company about page could not be parsed.")
        return parsed
