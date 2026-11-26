# linkedin-search-companies

## Description

LinkedIn company search. Depends on `linkedin-search-core` and does not import the jobs, posts, or people libraries.

Requires Python 3.11+.

## Installation

```bash
pip install linkedin-search-companies
```

That also installs `linkedin-search-core`.

Local editable install (core first):

```bash
pip install -e packages/linkedin-search-core
pip install -e packages/linkedin-search-companies
```

## Usage

```python
from linkedin_search_core import LinkedInSession
from linkedin_search_companies import CompanySearch

with LinkedInSession(cookies=cookies) as session:
    companies = CompanySearch(session).fetch(
        keywords='SAP AND Consulting',
        limit=10,
        filters={"company_size": ["D", "E"], "industry": ["4"], "location": ["103644278"]},
    )
```

## API

- `CompanySearch.fetch(keywords, limit=25, filters=None)` and `CompanySearch.search(...)` (same operation)
- `Company`
- `normalize_boolean_query` / `validate_boolean_query`

## Filters

LinkedIn company search URL facets that this library sends:

- `company_size`: LinkedIn size codes `B` (1-10) through `I` (10001+)
- `industry`: numeric industry ids (same catalog as people search)
- `location`: headquarters geo ids (`companyHqGeo`)
- `keywords`: extra keywords merged into the query

Boolean operators `AND`, `OR`, `NOT`, quotes, and parentheses are uppercased and passed in `keywords`. LinkedIn does not accept `+` / `-` as boolean operators.

`has_jobs` is applied locally after parsing. LinkedIn company search does not expose a stable "has open jobs" URL facet, so the library keeps cards whose text mentions hiring or jobs. Missing fields stay `None`.

Sort order from LinkedIn is relevance. Name, size, and location sorts are done by the application, not by this library.
