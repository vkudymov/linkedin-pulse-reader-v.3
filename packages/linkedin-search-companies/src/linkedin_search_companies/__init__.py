"""LinkedIn company search on top of linkedin-search-core."""

from .models.company import Company
from .navigation.boolean_query import BooleanQueryResult, normalize_boolean_query, validate_boolean_query
from .search import CompanySearch

__all__ = [
    "BooleanQueryResult",
    "Company",
    "CompanySearch",
    "normalize_boolean_query",
    "validate_boolean_query",
]
