from company_search.analysis import parse_company_match_json
from company_search.dedupe import compute_source_key


def test_parse_company_json() -> None:
    result = parse_company_match_json(
        '{"match": true, "score": 80, "reason": "Fits SAP consulting.", '
        '"matched_requirements": ["SAP"], "missing_requirements": [], "red_flags": []}'
    )
    assert result.match is True
    assert result.score == 80


def test_source_key_stable() -> None:
    a = compute_source_key(company_url="https://www.linkedin.com/company/sap/", company_id="sap")
    b = compute_source_key(company_url="https://www.linkedin.com/company/sap/", company_id="sap")
    assert a == b
