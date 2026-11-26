from __future__ import annotations

import os
import subprocess
import sys
import traceback
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any, Literal

from ..search_runs.client_message import client_failure_message

RunStatus = Literal["running", "done", "error"]
LLM_CONNECT_FAILED_EXIT_CODE = 2


@dataclass(slots=True)
class CompanySearchSession:
    session_id: str
    user_id: str
    search_run_id: str | None
    status: RunStatus
    message: str | None
    future: Future[None] | None = None


class CompanySearchSessionManager:
    def __init__(self) -> None:
        self._lock = Lock()
        self._sessions: dict[str, CompanySearchSession] = {}
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="company-search")

    def start(
        self,
        *,
        user_id: str,
        company_search_id: str,
        limit: int,
        min_score: int = 0,
        target_found: int = 1,
        account_label: str | None,
        search_run_id: str | None = None,
    ) -> CompanySearchSession:
        with self._lock:
            session_id = str(uuid.uuid4())
            sess = CompanySearchSession(
                session_id=session_id,
                user_id=user_id,
                search_run_id=search_run_id,
                status="running",
                message="Company search started.",
            )
            self._sessions[session_id] = sess
            fut = self._executor.submit(
                self._run,
                sess.session_id,
                company_search_id,
                limit,
                min_score,
                target_found,
                account_label,
                search_run_id,
            )
            sess.future = fut
            return sess

    def owns(self, *, user_id: str, session_id: str) -> bool:
        with self._lock:
            sess = self._sessions.get(session_id)
            return sess is not None and sess.user_id == user_id

    def view(self, *, user_id: str, session_id: str) -> tuple[RunStatus, str | None, bool] | None:
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess is None or sess.user_id != user_id:
                return None
            future_done = sess.future is None or sess.future.done()
            return sess.status, sess.message, future_done

    def _update(self, session_id: str, *, status: RunStatus | None = None, message: str | None = None) -> None:
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess is None:
                return
            if status is not None:
                sess.status = status
            if message is not None:
                sess.message = message

    def _worker_root(self) -> Path:
        here = Path(__file__).resolve()
        found = next((p for p in (here, *here.parents) if (p / "run_company_search.py").exists()), None)
        return found if found is not None else here.parents[5]

    def _run(
        self,
        session_id: str,
        company_search_id: str,
        limit: int,
        min_score: int,
        target_found: int,
        account_label: str | None,
        search_run_id: str | None,
    ) -> None:
        worker_root = self._worker_root()
        script = worker_root / "run_company_search.py"
        try:
            if not script.exists():
                msg = f"Script not found: {script}"
                self._finalize_run(search_run_id, msg)
                self._update(session_id, status="error", message=msg)
                return
            env: dict[str, str] = dict(os.environ)
            sess_any: Any = self._sessions[session_id]
            env["STORAGE_USER_ID"] = str(sess_any.user_id)
            if account_label:
                env["STORAGE_ACCOUNT_LABEL"] = account_label
            if search_run_id:
                env["SEARCH_RUN_ID"] = search_run_id
            proc = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--company-search-id",
                    company_search_id,
                    "--limit",
                    str(limit),
                    "--min-score",
                    str(min_score),
                    "--target-found",
                    str(target_found),
                ],
                cwd=str(worker_root),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            output = (proc.stdout or "").rstrip()
            if output:
                print(output)
            if proc.returncode == 0:
                self._update(session_id, status="done", message="Company search completed.")
                return
            fallback = f"Company search failed with exit code {proc.returncode}."
            if proc.returncode == LLM_CONNECT_FAILED_EXIT_CODE:
                fallback = "Не удалось подключиться к LLM. Поиск компаний не запущен."
            msg = client_failure_message(output, fallback=fallback)
            self._finalize_run(search_run_id, msg)
            self._update(session_id, status="error", message=msg)
        except Exception as e:
            detail = str(e).splitlines()[0] if str(e).strip() else type(e).__name__
            print(traceback.format_exc(limit=10))
            self._finalize_run(search_run_id, f"ERROR: {detail}")
            self._update(session_id, status="error", message=f"ERROR: {detail}")

    @staticmethod
    def _finalize_run(search_run_id: str | None, error: str | None) -> None:
        if not search_run_id:
            return
        try:
            from ..search_runs.service import finalize_run_error  # noqa: PLC0415

            finalize_run_error(run_id=search_run_id, error=error)
        except Exception:
            pass