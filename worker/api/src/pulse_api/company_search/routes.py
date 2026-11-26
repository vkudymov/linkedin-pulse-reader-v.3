from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..deps.auth import _get_supabase_admin_client, require_user_id
from ..search_runs.helpers import start_company_search_session
from ..search_runs.status import poll_search_run
from .schemas import CompanySearchRunResponse, CompanySearchStartRequest
from .sessions import CompanySearchSessionManager

router = APIRouter(prefix="/v1/company-search", tags=["company-search"])
_sessions = CompanySearchSessionManager()


def _ensure_not_blocked(*, user_id: str) -> None:
    client = _get_supabase_admin_client()
    try:
        prof_resp = (
            client.table("user_admin_state")
            .select("is_blocked")
            .eq("id", user_id)
            .maybe_single()
            .execute()
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Profile check failed.") from e
    row = getattr(prof_resp, "data", None)
    if bool(row.get("is_blocked")) if isinstance(row, dict) else False:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Пользователь заблокирован.")


@router.post("/run", response_model=CompanySearchRunResponse)
def start_run(
    req: CompanySearchStartRequest,
    user_id: str = Depends(require_user_id),
) -> CompanySearchRunResponse:
    _ensure_not_blocked(user_id=user_id)
    client = _get_supabase_admin_client()
    try:
        resp = (
            client.table("searches")
            .select("id,search_types!inner(code)")
            .eq("id", req.company_search_id)
            .eq("user_id", user_id)
            .eq("search_types.code", "companies")
            .maybe_single()
            .execute()
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to load company search.") from e
    row = getattr(resp, "data", None)
    if not isinstance(row, dict) or not row.get("id"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company search not found.")
    sess = start_company_search_session(
        sessions=_sessions,
        user_id=user_id,
        company_search_id=req.company_search_id,
        limit=req.limit,
        account_label=req.account_label,
        initiated_by="user",
    )
    return CompanySearchRunResponse(session_id=sess.session_id, status=sess.status, message=sess.message)


@router.get("/run/{session_id}", response_model=CompanySearchRunResponse)
def get_status(session_id: str, user_id: str = Depends(require_user_id)) -> CompanySearchRunResponse:
    polled = poll_search_run(
        user_id=user_id,
        session_id=session_id,
        executor_alive=_sessions.owns(user_id=user_id, session_id=session_id),
    )
    if polled is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    status_out = polled["status"]
    message_out = polled["message"]
    mem = _sessions.view(user_id=user_id, session_id=session_id)
    if mem is not None:
        mem_status, mem_message, future_done = mem
        if polled["status"] == "running" and future_done and mem_status in ("done", "error"):
            status_out = mem_status
            message_out = mem_message or polled["message"]
    return CompanySearchRunResponse(
        session_id=polled["session_id"],
        status=status_out,  # type: ignore[arg-type]
        message=message_out,
    )
