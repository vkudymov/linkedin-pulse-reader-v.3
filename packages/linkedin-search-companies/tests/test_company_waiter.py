from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from linkedin_search_companies.loading.company_waiter import CompanyWaiter
from linkedin_search_core.exceptions import LoginRequiredError


class _FakePage:
    def __init__(
        self,
        present: set[str],
        *,
        url: str = "https://www.linkedin.com/search/results/companies/",
        locator_counts: dict[str, int] | None = None,
    ) -> None:
        self.present = present
        self.locator_counts = locator_counts or {}
        self.calls: list[tuple[str, int, str]] = []
        self.url = url

    def wait_for_selector(self, selector: str, timeout: int, state: str = "attached") -> None:
        self.calls.append((selector, timeout, state))
        parts = [part.strip() for part in selector.split(",") if part.strip()]
        if any(part in self.present for part in parts):
            return
        raise PlaywrightTimeoutError("timeout")

    def locator(self, selector: str) -> object:
        exact = self.locator_counts.get(selector)
        parts = [part.strip() for part in selector.split(",") if part.strip()]
        found = any(part in self.present for part in parts)

        class _Loc:
            def count(self_inner) -> int:
                if exact is not None:
                    return exact
                return 1 if found else 0

        return _Loc()


def test_waiter_uses_one_combined_wait_for_layout() -> None:
    page = _FakePage({"div.entity-result"})
    waiter = CompanyWaiter(timeout_ms=6_000, container_selectors=("missing", "div.entity-result"))
    waiter.wait_for_ready(page)
    assert len(page.calls) >= 1
    first_selector, first_timeout, _ = page.calls[0]
    assert "missing" in first_selector
    assert "div.entity-result" in first_selector
    assert first_timeout >= 5_000


def test_waiter_accepts_empty_results() -> None:
    page = _FakePage({".search-reusable-search-no-results", "main[role='main']"})
    waiter = CompanyWaiter(
        timeout_ms=2_000,
        container_selectors=("main[role='main']",),
    )
    waiter.wait_for_ready(page)


def test_waiter_accepts_company_link_anchors() -> None:
    page = _FakePage(set(), locator_counts={"a[href*='/company/']": 31})
    waiter = CompanyWaiter(timeout_ms=1_000)
    waiter.wait_for_ready(page)
    assert page.calls == []


def test_waiter_rejects_login_page() -> None:
    page = _FakePage({"input#username"}, url="https://www.linkedin.com/login")
    waiter = CompanyWaiter(timeout_ms=1_000, container_selectors=("main[role='main']",))
    try:
        waiter.wait_for_ready(page)
    except LoginRequiredError:
        return
    raise AssertionError("expected LoginRequiredError")
