from __future__ import annotations

import argparse
import logging
import os
from dataclasses import replace
from datetime import UTC, datetime

from company_search import CompanySearchService, CompanySearchSpec  # type: ignore[import-not-found]
from company_search.adapters.linkedin_collector import LinkedInCompanyCollector  # type: ignore[import-not-found]
from company_search.adapters.llm_company_analyzer import LlmCompanyAnalyzer  # type: ignore[import-not-found]
from company_search.adapters.storage_repository import StorageCompanyRepository  # type: ignore[import-not-found]

from storage.facade import PulseStorage  # type: ignore[import-not-found]
from storage.domain.pulse import pick_linkedin_account_row  # type: ignore[import-not-found]
from post_analyzer.config import (  # type: ignore[import-not-found]
    LLMProviderSettings,
    load_llm_manager_settings_from_env,
)
from post_analyzer.llm_manager import LLMProviderManager  # type: ignore[import-not-found]


log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
LLM_CONNECT_FAILED_EXIT_CODE = 2


def create_llm_manager() -> LLMProviderManager:
    mgr = LLMProviderManager(settings=load_llm_manager_settings_from_env())
    desc = mgr.describe()
    if desc.get("provider") != "fake" or desc.get("mode") != "fake":
        return mgr
    mgr.switch(
        primary=LLMProviderSettings(
            provider="openai",
            mode="real",
            model=os.getenv("POST_ANALYZER_LLM_MODEL") or os.getenv("OPENAI_MODEL") or "deepseek-coder-v2-lite-instruct",
            base_url=os.getenv("POST_ANALYZER_OPENAI_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "http://127.0.0.1:1234/v1",
        ),
        fallback=None,
    )
    return mgr


def ensure_llm_connected() -> None:
    try:
        create_llm_manager().test_connection()
    except SystemExit:
        raise
    except Exception as e:
        log.error("LLM not connected: %s", e)
        raise SystemExit(LLM_CONNECT_FAILED_EXIT_CODE) from None


def _required_env(name: str) -> str:
    if not (v := (os.getenv(name) or "").strip()):
        raise SystemExit(f"Missing required env var: {name}")
    return v


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run LinkedIn company search pipeline.")
    p.add_argument("--company-search-id", required=True)
    p.add_argument("--limit", type=int, default=25)
    p.add_argument("--min-score", type=int, default=0)
    p.add_argument("--target-found", type=int, default=10)
    p.add_argument("--account-label", default=None)
    p.add_argument("--headless", action="store_true")
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    ensure_llm_connected()
    user_id = _required_env("STORAGE_USER_ID")
    company_search_id = str(args.company_search_id)
    search_run_id = (os.getenv("SEARCH_RUN_ID") or "").strip() or None
    storage = PulseStorage()
    row = storage.company_searches.get_by_id(company_search_id=company_search_id)
    if not row or row.get("user_id") != user_id:
        raise SystemExit("ERROR: company_search not found")
    if row.get("status") == "paused":
        log.info("Company search is paused; skipping.")
        if search_run_id:
            storage.search_runs.finalize(
                run_id=search_run_id,
                status="done",
                fetched_count=0,
                analyzed_count=0,
                matched_count=0,
            )
        return
    query = str(row.get("search_query") or "").strip()
    prompt = str(row.get("prompt") or "")
    if "<<<COMPANY_TEXT>>>" not in prompt:
        raise SystemExit("ERROR: company prompt must contain <<<COMPANY_TEXT>>>")

    accounts = storage.linkedin_accounts.list_by_user(user_id=user_id)
    account = pick_linkedin_account_row(
        accounts,
        label=str(args.account_label) if args.account_label else os.getenv("STORAGE_ACCOUNT_LABEL"),
        create_new_on_label_miss=False,
    )
    if not account:
        raise SystemExit("ERROR: no LinkedIn account found (login required)")
    snapshot = account.get("session_snapshot") if isinstance(account.get("session_snapshot"), dict) else None
    if not snapshot:
        raise SystemExit("ERROR: LinkedIn session_snapshot is missing (re-login required)")

    from linkedin_client import LinkedInClient, LinkedInClientConfig  # type: ignore[import-not-found]

    cfg = replace(LinkedInClientConfig(), browser=replace(LinkedInClientConfig().browser, headless=bool(args.headless)))
    spec = CompanySearchSpec(
        company_search_id=company_search_id,
        title=str(row.get("title") or "Company search"),
        query=query,
        prompt=prompt,
        limit=int(args.limit or 25),
        min_score=int(args.min_score or 0),
        target_found=int(args.target_found or 10),
        filters=row.get("linkedin_filters") if isinstance(row.get("linkedin_filters"), dict) else None,
    )
    analyzer = LlmCompanyAnalyzer(llm_client=create_llm_manager())
    try:
        with LinkedInClient(config=cfg, session_snapshot=snapshot) as client:
            svc = CompanySearchService(
                collector=LinkedInCompanyCollector(session=client),
                analyzer=analyzer,
                repository=StorageCompanyRepository(
                    storage=storage,
                    user_id=user_id,
                    linkedin_account_id=str(account.get("id") or ""),
                ),
            )
            result = svc.run(spec=spec)
        storage.company_searches.update(company_search_id=company_search_id, last_run_at=datetime.now(UTC).isoformat())
        if search_run_id:
            storage.search_runs.finalize(
                run_id=search_run_id,
                status="done",
                fetched_count=int(result.collected),
                analyzed_count=int(result.analyzed),
                matched_count=int(result.matched),
            )
        log.info(
            "Company search done: collected=%s unique=%s analyzed=%s matched=%s errors=%s",
            result.collected,
            result.unique,
            result.analyzed,
            result.matched,
            result.errors,
        )
    except SystemExit:
        raise
    except Exception as e:
        if search_run_id:
            try:
                storage.search_runs.finalize(run_id=search_run_id, status="error", error=str(e))
            except Exception:
                pass
        raise


if __name__ == "__main__":
    main()
