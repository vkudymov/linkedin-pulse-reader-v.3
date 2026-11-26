from __future__ import annotations

import logging
from collections.abc import Mapping
from contextlib import suppress
from dataclasses import dataclass
from typing import Any

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from linkedin_search_core.exceptions import LoginRequiredError
from linkedin_search_companies.navigation.company_search_url import build_company_search_url
from linkedin_search_companies.parsing.company_parser import normalize_company_url

log = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class CompanyNavigator:
    base_url: str = "https://www.linkedin.com/search/results/companies/"

    def goto_search(
        self,
        page: Page,
        *,
        keywords: str,
        filters: Mapping[str, Any] | None = None,
    ) -> None:
        url = build_company_search_url(base_url=self.base_url, keywords=keywords, filters=filters)
        log.info("Opening company search: %s", url.split("?", 1)[0])
        try:
            page.goto(url, wait_until="domcontentloaded")
        except PlaywrightTimeoutError:
            page.goto(url, wait_until="commit")
        except PlaywrightError as e:
            raise LoginRequiredError(f"LinkedIn company search did not open: {e}") from e

        self._dismiss_interstitials(page)
        with suppress(Exception):
            page.wait_for_selector(
                "div.search-results-container, div.search-marvel-srp, "
                "div.scaffold-layout, div.scaffold-layout__main, "
                "div[data-chameleon-result-urn], div.entity-result, "
                "a[href*='/company/'], "
                ".search-reusable-search-no-results, "
                "input#username, input[name='session_key']",
                timeout=20_000,
            )
        if self._looks_like_login_page(page):
            raise LoginRequiredError(
                "LinkedIn returned a login/authwall page for the company search URL. "
                "Provide valid cookies or complete manual login first."
            )

    def goto_about(self, page: Page, *, company_url: str) -> None:
        url = normalize_company_url(company_url)
        if not url:
            raise ValueError("company_url is empty")
        about_url = url.rstrip("/") + "/about/"
        log.info("Opening company about: %s", about_url)
        try:
            page.goto(about_url, wait_until="domcontentloaded")
        except PlaywrightTimeoutError:
            page.goto(about_url, wait_until="commit")
        except PlaywrightError as e:
            raise LoginRequiredError(f"LinkedIn company about page did not open: {e}") from e
        self._dismiss_interstitials(page)
        if self._looks_like_login_page(page):
            raise LoginRequiredError(
                "LinkedIn returned a login/authwall page for the company about URL."
            )

    @staticmethod
    def _dismiss_interstitials(page: Page) -> None:
        for selector in (
            "button[action-type='ACCEPT']",
            "button[data-control-name='ga-cookie.consent.accept.v4']",
        ):
            with suppress(Exception):
                loc = page.locator(selector).first
                if loc.count() > 0:
                    loc.click(timeout=1_500)
                    return

    def _looks_like_login_page(self, page: Page) -> bool:
        url = (page.url or "").lower()
        if any(x in url for x in ("/login", "/checkpoint", "/authwall", "session_redirect", "/uas/")):
            return True
        with suppress(Exception):
            title = (page.title() or "").lower()
            if "sign in" in title or "login" in title:
                return True
        with suppress(Exception):
            if page.locator(
                "input#username, input[name='session_key'], input[name='session_password']"
            ).count() > 0:
                return True
        return False