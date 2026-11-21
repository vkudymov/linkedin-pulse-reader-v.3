# Шаблоны файлов библиотеки

Замени `{entity}` на имя сущности (например: `companies`), `{Entity}` на CamelCase (например: `Company`).

---

## pyproject.toml

```toml
[build-system]
requires = ["hatchling>=1.21.0"]
build-backend = "hatchling.build"

[project]
name = "linkedin-search-{entity}"
version = "0.1.0"
description = "LinkedIn {entity} search built on linkedin-search-core."
readme = "README.md"
requires-python = ">=3.11"
license = { text = "Proprietary" }
authors = [{ name = "LinkedIn Pulse Reader" }]
maintainers = [{ name = "LinkedIn Pulse Reader" }]
keywords = ["linkedin", "{entity}", "playwright"]
classifiers = [
  "Development Status :: 3 - Alpha",
  "Intended Audience :: Developers",
  "License :: Other/Proprietary License",
  "Operating System :: OS Independent",
  "Programming Language :: Python :: 3",
  "Programming Language :: Python :: 3.11",
  "Programming Language :: Python :: 3.12",
  "Programming Language :: Python :: 3.13",
  "Typing :: Typed",
]
dependencies = [
  "linkedin-search-core>=0.1.0",
  "playwright>=1.49.0",
]

[project.urls]
Homepage = "https://github.com/vkudymov/linkedin-pulse-reader-v.3"
Repository = "https://github.com/vkudymov/linkedin-pulse-reader-v.3"
Issues = "https://github.com/vkudymov/linkedin-pulse-reader-v.3/issues"

[project.optional-dependencies]
dev = [
  "pytest>=8.0.0",
]

[tool.hatch.build.targets.sdist]
include = [
  "/src",
  "/README.md",
  "/LICENSE",
]

[tool.hatch.build.targets.wheel]
packages = ["src/linkedin_search_{entity}"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

---

## README.md

```markdown
# linkedin-search-{entity}

## Description

LinkedIn {entity} search. Depends on `linkedin-search-core` and does not import other search libraries.

Requires Python 3.11+.

## Installation

\`\`\`bash
pip install linkedin-search-{entity}
\`\`\`

That also installs `linkedin-search-core`.

Local editable install (core first):

\`\`\`bash
pip install -e packages/linkedin-search-core
pip install -e packages/linkedin-search-{entity}
\`\`\`

## Usage

\`\`\`python
from linkedin_search_core import LinkedInSession
from linkedin_search_{entity} import {Entity}Search

with LinkedInSession(cookies=cookies) as session:
    results = {Entity}Search(session).fetch(keywords="query", limit=10)
\`\`\`

## API

- `{Entity}Search.fetch(keywords, limit=25, filters=None)` and `{Entity}Search.search(...)` (same operation)
- `{Entity}`
```

---

## src/linkedin_search_{entity}/__init__.py

```python
"""LinkedIn {entity} search on top of linkedin-search-core."""

from .models.{entity} import {Entity}
from .search import {Entity}Search

__all__ = ["{Entity}", "{Entity}Search"]
```

---

## src/linkedin_search_{entity}/search.py

```python
from __future__ import annotations

from collections.abc import Mapping
from contextlib import suppress
from typing import Any

from linkedin_search_core.exceptions import BrowserLifecycleError, FeedLoadError
from linkedin_search_core.session import LinkedInSession
from linkedin_search_core.loading.scroller import HumanScroller

from linkedin_search_{entity}.loading.{entity}_waiter import {Entity}Waiter
from linkedin_search_{entity}.models.{entity} import {Entity}
from linkedin_search_{entity}.navigation.{entity} import {Entity}Navigator
from linkedin_search_{entity}.parsing.{entity}_parser import {Entity}Parser


class {Entity}Search:
    """Collect LinkedIn {entity} search results from an open LinkedInSession."""

    def __init__(self, session: LinkedInSession) -> None:
        self._session = session

    def fetch(
        self,
        *,
        keywords: str,
        limit: int = 25,
        filters: Mapping[str, Any] | None = None,
    ) -> list[{Entity}]:
        """
        High-level "fetch LinkedIn {entity} search results" operation.

        Best-effort: selectors vary between accounts/AB tests. Returns partial data when needed.
        """
        session = self._session
        if not session._entered:
            raise BrowserLifecycleError(
                "Client not started. Use LinkedInClient as a context manager."
            )
        if limit <= 0:
            return []
        if not isinstance(keywords, str) or not keywords.strip():
            return []

        navigator = {Entity}Navigator()
        waiter = {Entity}Waiter(timeout_ms=session._client_cfg.browser.timeout_ms)
        scroller = HumanScroller(config=session._client_cfg.scroll)
        parser = {Entity}Parser()

        def item_key(item: {Entity}) -> str | None:
            if item.id:
                return f"id:{item.id}"
            if item.url:
                return f"url:{item.url}"
            return None

        for attempt in range(2):
            try:
                navigator.goto_search(
                    session.page,
                    keywords=keywords.strip(),
                    filters=filters,
                )
                waiter.wait_for_ready(session.page)

                results: list[{Entity}] = []
                seen: set[str] = set()

                def merge(new_items: list[{Entity}]) -> None:
                    for item in new_items:
                        k = item_key(item)
                        if not k or k in seen:
                            continue
                        seen.add(k)
                        results.append(item)

                parse_limit = min(max(limit * 2, 50), 250)
                merge(parser.parse(session.page, limit=parse_limit))
                if len(results) >= limit:
                    return results[:limit]

                no_progress = 0
                max_scrolls = session._client_cfg.scroll.max_scrolls
                for _ in range(max_scrolls):
                    before_len = len(results)
                    scroller.scroll_batch(page=session.page)
                    with suppress(Exception):
                        session.page.wait_for_load_state("networkidle", timeout=1500)
                    session.page.wait_for_timeout(250)

                    merge(parser.parse(session.page, limit=parse_limit))
                    if len(results) >= limit:
                        return results[:limit]

                    if len(results) > before_len:
                        no_progress = 0
                    else:
                        no_progress += 1
                        if no_progress >= session._client_cfg.scroll.max_no_progress_scrolls:
                            break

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
    ) -> list[{Entity}]:
        """Alias of fetch()."""
        return self.fetch(keywords=keywords, limit=limit, filters=filters)
```

---

## src/linkedin_search_{entity}/models/__init__.py

```python
from .{entity} import {Entity}

__all__ = ["{Entity}"]
```

---

## src/linkedin_search_{entity}/models/{entity}.py

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class {Entity}:
    """
    Best-effort LinkedIn {entity} model extracted from the UI.

    Some fields may be None depending on the page variant and account.
    """

    id: str | None = None
    url: str | None = None
    name: str | None = None
    # Добавь специфичные для сущности поля
```

---

## src/linkedin_search_{entity}/navigation/__init__.py

```python
from .{entity} import {Entity}Navigator

__all__ = ["{Entity}Navigator"]
```

---

## src/linkedin_search_{entity}/navigation/{entity}.py

```python
from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlencode

from playwright.sync_api import Page


class {Entity}Navigator:
    """Navigate to LinkedIn {entity} search pages."""

    BASE_URL = "https://www.linkedin.com/search/results/{entity}/?"

    def goto_search(
        self,
        page: Page,
        *,
        keywords: str,
        filters: Mapping[str, Any] | None = None,
    ) -> None:
        """Navigate to {entity} search results page."""
        params = {"keywords": keywords}
        # Добавь обработку filters
        url = self.BASE_URL + urlencode(params)
        page.goto(url, wait_until="domcontentloaded")
```

---

## src/linkedin_search_{entity}/loading/__init__.py

```python
from .{entity}_waiter import {Entity}Waiter

__all__ = ["{Entity}Waiter"]
```

---

## src/linkedin_search_{entity}/loading/{entity}_waiter.py

```python
from __future__ import annotations

from playwright.sync_api import Page

from linkedin_search_core.exceptions import FeedLoadError


class {Entity}Waiter:
    """Wait for {entity} search results to load."""

    def __init__(self, timeout_ms: int = 15000) -> None:
        self._timeout_ms = timeout_ms

    def wait_for_ready(self, page: Page) -> None:
        """Wait until {entity} search results are loaded."""
        # Пример селекторов — адаптируй под конкретную сущность
        selectors = [
            "div.search-results-container",
            "ul.reusable-search__entity-result-list",
        ]
        for sel in selectors:
            try:
                page.wait_for_selector(sel, timeout=self._timeout_ms)
                return
            except Exception:
                continue
        raise FeedLoadError("Could not load {entity} search results")
```

---

## src/linkedin_search_{entity}/parsing/__init__.py

```python
from .{entity}_parser import {Entity}Parser

__all__ = ["{Entity}Parser"]
```

---

## src/linkedin_search_{entity}/parsing/{entity}_parser.py

```python
from __future__ import annotations

from playwright.sync_api import Page

from linkedin_search_{entity}.models.{entity} import {Entity}


class {Entity}Parser:
    """Parse {entity} from LinkedIn search results."""

    def parse(self, page: Page, *, limit: int = 50) -> list[{Entity}]:
        """
        Parse {entity} items from the current page.

        Returns list of {Entity} objects, best-effort extraction.
        """
        results: list[{Entity}] = []
        # Реализуй парсинг DOM — селекторы зависят от типа сущности
        # Пример:
        # cards = page.locator("li.reusable-search__result-container").all()
        # for card in cards[:limit]:
        #     ...
        return results[:limit]
```

---

## tests/test_{entity}_search.py

```python
import pytest

from linkedin_search_{entity} import {Entity}, {Entity}Search


def test_{entity}_dataclass_defaults() -> None:
    """Test that {Entity} dataclass has sensible defaults."""
    item = {Entity}()
    assert item.id is None
    assert item.name is None


def test_{entity}_search_requires_session() -> None:
    """Test that {Entity}Search requires a valid session."""
    # Этот тест проверяет только импорт и базовую структуру
    assert {Entity}Search is not None


def test_{entity}_search_empty_keywords() -> None:
    """Test that empty keywords return empty list."""
    # Для полного теста нужна mock-сессия
    pass
```

---

## Checklist после создания

```
- [ ] pyproject.toml заполнен
- [ ] README.md написан
- [ ] __init__.py экспортирует классы
- [ ] search.py реализован
- [ ] models/{entity}.py создан
- [ ] navigation/{entity}.py создан
- [ ] loading/{entity}_waiter.py создан
- [ ] parsing/{entity}_parser.py создан
- [ ] tests/test_{entity}_search.py создан
- [ ] pip install -e проходит
- [ ] pytest проходит
- [ ] python -m build проходит
- [ ] twine check проходит
```
