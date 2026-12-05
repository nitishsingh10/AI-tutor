"""Server-side anonymous session store with concurrency locking and idempotency."""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from app.contracts.session import RunStatus, SessionState


class SessionNotFoundError(KeyError):
    """Raised when a requested anonymous session does not exist."""


class InMemorySessionStore:
    """Thread/async-safe server-side session store collecting zero PII."""

    def __init__(self) -> None:
        self._sessions: dict[str, SessionState] = {}
        self._locks: dict[str, asyncio.Lock] = {}
        self._global_lock = asyncio.Lock()

    async def create_session(self, module_id: str) -> SessionState:
        session_id = uuid.uuid4().hex
        state = SessionState(session_id=session_id, module_id=module_id)
        async with self._global_lock:
            self._sessions[session_id] = state
            self._locks[session_id] = asyncio.Lock()
        return state.model_copy(deep=True)

    async def get_session(self, session_id: str) -> SessionState:
        async with self._global_lock:
            state = self._sessions.get(session_id)
            if state is None:
                raise SessionNotFoundError(f"Session {session_id} not found")
            return state.model_copy(deep=True)

    async def get_lock(self, session_id: str) -> asyncio.Lock:
        async with self._global_lock:
            lock = self._locks.get(session_id)
            if lock is None:
                raise SessionNotFoundError(f"Session {session_id} not found")
            return lock

    async def save_session(self, state: SessionState) -> None:
        async with self._global_lock:
            if state.session_id not in self._sessions:
                raise SessionNotFoundError(f"Session {state.session_id} not found")
            self._sessions[state.session_id] = state.model_copy(deep=True)

    async def reset_session(self, session_id: str, module_id: str) -> SessionState:
        """Completely reset all run state for Start New Run."""
        lock = await self.get_lock(session_id)
        async with lock:
            fresh = SessionState(
                session_id=session_id,
                module_id=module_id,
                run_status=RunStatus.ACTIVE,
            )
            async with self._global_lock:
                self._sessions[session_id] = fresh
            return fresh.model_copy(deep=True)

    async def get_cached_idempotent_response(
        self,
        session_id: str,
        request_id: str | None,
    ) -> dict[str, Any] | None:
        if not request_id:
            return None
        state = await self.get_session(session_id)
        return state.processed_request_ids.get(request_id)
