from linkedin_search_companies.navigation.boolean_query import normalize_boolean_query
from linkedin_search_companies.navigation.company_search_url import build_company_search_query
from linkedin_search_companies.parsing.company_parser import extract_company_id, parse_compact_count


def test_boolean_uppercases_operators() -> None:
    result = normalize_boolean_query('sap and consulting or "it services"')
    assert result.ok
    assert result.query == 'sap AND consulting OR "it services"'


def test_boolean_rejects_plus() -> None:
    result = normalize_boolean_query("SAP +Consulting")
    assert result.warnings


def test_query_maps_company_facets() -> None:
    q = build_company_search_query(
        keywords="SAP AND Consulting",
        filters={"company_size": ["D", "E"], "industry": ["4"], "location": ["103644278"]},
    )
    assert q["keywords"] == "SAP AND Consulting"
    assert q["companySize"] == '["D","E"]'
    assert q["industryCompanyVertical"] == '["4"]'
    assert q["companyHqGeo"] == '["103644278"]'
    assert "hasJobs" not in q


def test_query_allows_empty_keywords() -> None:
    q = build_company_search_query(
        keywords="",
        filters={"company_size": ["D"], "industry": ["4"]},
    )
    assert "keywords" not in q
    assert q["origin"] == "FACETED_SEARCH"
    assert q["companySize"] == '["D"]'
    assert q["industryCompanyVertical"] == '["4"]'


def test_empty_query_without_filters_opens_companies_vertical() -> None:
    q = build_company_search_query(keywords="", filters=None)
    assert "keywords" not in q
    assert q["origin"] == "SWITCH_SEARCH_VERTICAL"


def test_company_id_and_counts() -> None:
    assert extract_company_id("https://www.linkedin.com/company/sap/") == "sap"
    assert parse_compact_count("12.4K followers") == 12400
