from __future__ import annotations

import time
from contextlib import suppress
from dataclasses import dataclass

from playwright.sync_api import Page
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from linkedin_search_core.exceptions import FeedLoadError, LoginRequiredError


def _join(selectors: tuple[str, ...]) -> str:
    return ", ".join(part.strip() for item in selectors for part in item.split(",") if part.strip())


@dataclass(frozen=True, slots=True)
class CompanyWaiter:
    timeout_ms: int
    container_selectors: tuple[str, ...] = (
        "a[href*='/company/']",
        "div.search-results-container",
        "div.search-marvel-srp",
        "div.scaffold-layout",
        "div.scaffold-layout__main",
        "div.scaffold-layout__list",
        "div[data-chameleon-result-urn]",
        "div.entity-result",
        "main[role='main']",
        "div[role='main']",
    )
    card_anchor_selector: str = (
        "div.reusable-search__result-container, "
        "li.reusable-search__result-container, "
        "div[data-chameleon-result-urn], "
        "div[data-view-name='search-entity-result'], "
        "div.entity-result, "
        "a[href*='/company/']"
    )
    empty_selector: str = (
        ".search-reusable-search-no-results, "
        ".search-reusable-search-no-results__container, "
        "div.search-no-results, "
        "div.reusable-search__no-results, "
        "[data-test-no-results], "
        "[data-test-reusable-search-no-results]"
    )

    def wait_for_ready(self, page: Page) -> None:
        deadline = time.time() + (max(self.timeout_ms, 0) / 1000.0)
        self._raise_if_login(page)
        if self._is_empty(page) or self._has_cards(page) or self._has_result_links(page):
            return
        layout = _join((*self.container_selectors, self.card_anchor_selector, self.empty_selector))
        try:
            self._wait_combined(page, layout, deadline)
        except PlaywrightTimeoutError as e:
            self._raise_if_login(page)
            raise FeedLoadError(
                f"Company search layout did not appear ({self._page_hint(page)})."
            ) from e
        self._raise_if_login(page)
        while time.time() < deadline:
            self._raise_if_login(page)
            if self._is_empty(page) or self._has_cards(page) or self._has_result_links(page):
                return
            with suppress(Exception):
                page.wait_for_timeout(200)
        self._raise_if_login(page)
        if self._is_empty(page) or self._has_cards(page) or self._has_result_links(page):
            return
        raise FeedLoadError(
            f"Company search results did not appear ({self._page_hint(page)})."
        )

    def wait_for_about_ready(self, page: Page) -> None:
        deadline = time.time() + (max(self.timeout_ms, 0) / 1000.0)
        self._raise_if_login(page)
        remaining_ms = max(500, int((deadline - time.time()) * 1000))
        try:
            page.wait_for_selector(
                "h1, p.break-words, section.org-page-details, "
                "div.org-top-card-summary-info-list, dt, "
                "main[role='main']",
                timeout=remaining_ms,
                state="attached",
            )
        except PlaywrightTimeoutError as e:
            self._raise_if_login(page)
            raise FeedLoadError(
                f"Company about page did not appear ({self._page_hint(page)})."
            ) from e
        self._raise_if_login(page)

    def _is_empty(self, page: Page) -> bool:
        try:
            return page.locator(self.empty_selector).count() > 0
        except Exception:
            return False

    def _has_cards(self, page: Page) -> bool:
        try:
            return page.locator(self.card_anchor_selector).count() > 0
        except Exception:
            return False

    @staticmethod
    def _company_link_count(page: Page) -> int:
        with suppress(Exception):
            return page.locator("a[href*='/company/']").count()
        return 0

    def _has_result_links(self, page: Page) -> bool:
        # LinkedIn often drops legacy entity-result markup but still renders /company/ anchors.
        return self._company_link_count(page) >= 3

    @staticmethod
    def _wait_combined(page: Page, selector: str, deadline: float) -> None:
        remaining_ms = max(1, int((deadline - time.time()) * 1000))
        page.wait_for_selector(selector, timeout=remaining_ms, state="attached")

    @staticmethod
    def _page_hint(page: Page) -> str:
        with suppress(Exception):
            url = str(getattr(page, "url", "") or "")
            if url:
                return url.split("?", 1)[0][:180]
        return "unknown page"

    @staticmethod
    def _raise_if_login(page: Page) -> None:
        url = ""
        with suppress(Exception):
            url = str(getattr(page, "url", "") or "").lower()
        if any(x in url for x in ("/login", "/checkpoint", "/authwall", "session_redirect", "/uas/")):
            raise LoginRequiredError("LinkedIn returned a login/authwall page for company search.")
        with suppress(Exception):
            if page.locator(
                "input#username, input[name='session_key'], input[name='session_password']"
            ).count() > 0:
                raise LoginRequiredError("LinkedIn returned a login form for company search.")
        with suppress(Exception):
            if page.locator(
                "form[action*='checkpoint'], input[name='challengeId'], input[name='pin']"
            ).count() > 0:
                raise LoginRequiredError("LinkedIn returned a checkpoint page for company search.")