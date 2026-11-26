from linkedin_search_companies.parsing.company_parser import (
    is_chrome_caption,
    name_from_serp_meta,
    parse_compact_count,
    parse_labeled_count,
    split_serp_blob,
)


def test_sap_serp_blob_keeps_official_name_and_about() -> None:
    blob = (
        "SAP Разработка программного обеспечения Walldorf, BW Отслеживать "
        "SAP is a global leader in enterprise applications and business AI."
    )
    meta, about = split_serp_blob(blob)
    assert meta.startswith("SAP")
    assert "global leader" in about
    assert name_from_serp_meta(company_id="sap", meta=meta) == "SAP"


def test_official_sap_card_is_not_chrome_caption() -> None:
    blob = (
        "SAP Разработка программного обеспечения Walldorf, BW Отслеживать "
        "SAP is a global leader in enterprise applications and business AI. "
        "We help organizations run mission-critical operations across finance, "
        "procurement, supply. Code отслеживает эту страницу · 5 250 643 отслеживающих"
    )
    assert is_chrome_caption(blob) is False


def test_short_follow_caption_is_chrome() -> None:
    assert is_chrome_caption("Code отслеживает эту страницу") is True
    assert is_chrome_caption("Страница от компании SAP") is True


def test_compact_count_handles_spaces_and_ru_suffixes() -> None:
    assert parse_compact_count("12.4K followers") == 12400
    assert parse_compact_count("5 250 663 отслеживающих") == 5_250_663
    assert parse_compact_count("10 001+ сотрудник") == 10_001
    assert parse_compact_count("5 млн отслеживающих") == 5_000_000
    assert parse_compact_count("192 тыс. отслеживающих") == 192_000


def test_labeled_counts_from_about_copy() -> None:
    topcard = "Разработка программного обеспечения Walldorf, BW 5 млн отслеживающих Более 10 тыс. сотрудников"
    details = "10 001+ сотрудник 148 311 связанных участников Участники LinkedIn, указавшие в своем профиле компанию SAP"
    assert parse_labeled_count(topcard, ("отслеживаю", "подписчик", "followers")) == 5_000_000
    assert parse_labeled_count(details, ("связанн", "associated members")) == 148_311
