"""Process-local session history and rolling summaries with turn-aligned trimming."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from pydantic import BaseModel, Field

from agentos.core.config import MemorySettings
from agentos.core.context import get_user_id, get_workspace_id, new_id
from agentos.core.tenancy import DEFAULT_USER_ID, DEFAULT_WORKSPACE_ID
from agentos.runtime.message import Message, MessageRole, utcnow


def _trim_turns(messages: list[Message], limit: int) -> list[Message]:
    """保留最近 ``limit`` 条消息，并对齐到完整轮次的起点。"""
    if len(messages) <= limit:
        return list(messages)

    candidate = messages[-limit:]
    for index, message in enumerate(candidate):
        if message.role == MessageRole.USER:
            return candidate[index:]
    return []


class SessionState(BaseModel):
    """一个会话的记忆快照。"""

    session_id: str
    workspace_id: int = DEFAULT_WORKSPACE_ID
    user_id: int = DEFAULT_USER_ID
    messages: list[Message] = Field(default_factory=list)
    summary: str = ""
    revision: int = 0
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    @property
    def turn_count(self) -> int:
        """Return the number of user turns still held as raw messages."""
        return sum(1 for message in self.messages if message.role == MessageRole.USER)


@dataclass
class _ActiveRuns:
    count: int = 0


@dataclass(frozen=True)
class SessionRun:
    """Snapshot read by a run and the session identity needed for write-back."""

    key: tuple[int, int, str]
    active: _ActiveRuns
    revision: int
    messages: list[Message]
    summary: str


class MemoryStore:
    """进程内会话记忆，按 ``session_id`` 隔离。"""

    def __init__(self, settings: MemorySettings | None = None) -> None:
        self._settings = settings or MemorySettings()
        self._sessions: OrderedDict[tuple[int, int, str], SessionState] = OrderedDict()
        self._active: dict[tuple[int, int, str], _ActiveRuns] = {}

    @property
    def settings(self) -> MemorySettings:
        """Return the settings used to store and present session history."""
        return self._settings

    @staticmethod
    def _scope(workspace_id: int | None = None, user_id: int | None = None) -> tuple[int, int]:
        return (
            workspace_id or get_workspace_id() or DEFAULT_WORKSPACE_ID,
            user_id if user_id is not None else get_user_id() or DEFAULT_USER_ID,
        )

    @classmethod
    def _key(
        cls,
        session_id: str,
        workspace_id: int | None = None,
        user_id: int | None = None,
    ) -> tuple[int, int, str]:
        workspace, user = cls._scope(workspace_id, user_id)
        return workspace, user, session_id

    @staticmethod
    def new_session_id() -> str:
        """生成一个新的会话 ID。"""
        return new_id("sess_")

    def resolve_session_id(self, session_id: str | None) -> str | None:
        """解析实际使用的会话 ID。

        显式传入优先；未传时回退到 ``default_session_id``，
        该配置为空字符串则返回 ``None``（即无状态）。
        """
        if session_id:
            return session_id
        fallback = self._settings.default_session_id.strip()
        return fallback or None

    def get(
        self,
        session_id: str,
        *,
        workspace_id: int | None = None,
        user_id: int | None = None,
    ) -> SessionState | None:
        """返回当前租户的会话快照。"""
        key = self._key(session_id, workspace_id, user_id)
        state = self._sessions.get(key)
        if state is not None:
            self._sessions.move_to_end(key)
        return state

    def history(
        self,
        session_id: str,
        *,
        workspace_id: int | None = None,
        user_id: int | None = None,
    ) -> list[Message]:
        """返回当前租户会话的历史。"""
        state = self.get(session_id, workspace_id=workspace_id, user_id=user_id)
        return list(state.messages) if state is not None else []

    def append(
        self,
        session_id: str,
        messages: Sequence[Message],
        *,
        workspace_id: int | None = None,
        user_id: int | None = None,
    ) -> SessionState:
        """把本轮新增消息追加到当前租户的会话。"""
        key = self._key(session_id, workspace_id, user_id)
        return self._append(key, messages)

    def _append(self, key: tuple[int, int, str], messages: Sequence[Message]) -> SessionState:
        state = self._sessions.get(key)
        if state is None:
            state = SessionState(
                session_id=key[2], workspace_id=key[0], user_id=key[1],
            )
            self._sessions[key] = state

        limit = self._settings.max_messages_per_session
        combined = [*state.messages, *messages]
        if self._settings.session_compression_enabled:
            # Leave room for turns awaiting the next successful summary.
            limit *= 10
        state.messages = _trim_turns(combined, limit)
        if not state.messages and self._settings.session_compression_enabled:
            # A single tool-heavy turn can exceed the buffer on its own.
            for index in range(len(combined) - 1, -1, -1):
                if combined[index].role == MessageRole.USER:
                    state.messages = combined[index:]
                    break
        state.revision += 1
        state.updated_at = utcnow()

        self._sessions.move_to_end(key)
        self._evict()
        return state

    def begin_run(self, session_id: str) -> SessionRun:
        """Capture history and register an in-flight run in the current tenant."""
        key = self._key(session_id)
        state = self.get(session_id)
        active = self._active.setdefault(key, _ActiveRuns())
        active.count += 1
        return SessionRun(
            key, active, state.revision if state else 0,
            list(state.messages) if state else [], state.summary if state else "",
        )

    def end_run(self, run: SessionRun) -> None:
        """Release the in-flight registration after completion or cancellation."""
        run.active.count -= 1
        if run.active.count == 0 and self._active.get(run.key) is run.active:
            del self._active[run.key]

    def append_run(
        self,
        run: SessionRun,
        messages: Sequence[Message],
        *,
        summary: str | None = None,
        summarized_count: int = 0,
    ) -> bool:
        """Atomically persist a successful run without reviving a cleared session."""
        if self._active.get(run.key) is not run.active:
            return False
        state = self._sessions.get(run.key)
        if state is not None and summary is not None and state.revision == run.revision:
            state.summary = summary
            state.messages = state.messages[summarized_count:]
        self._append(run.key, messages)
        return True

    def clear(
        self,
        session_id: str,
        *,
        workspace_id: int | None = None,
        user_id: int | None = None,
    ) -> bool:
        """删除当前租户会话，返回是否确实存在。"""
        key = self._key(session_id, workspace_id, user_id)
        self._active.pop(key, None)
        return self._sessions.pop(key, None) is not None

    def list(
        self,
        *,
        workspace_id: int | None = None,
        user_id: int | None = None,
    ) -> list[SessionState]:
        """返回当前租户全部会话，最近更新的排在前面。"""
        scope = self._scope(workspace_id, user_id)
        return [state for key, state in reversed(self._sessions.items()) if key[:2] == scope]

    def _evict(self) -> None:
        """按 LRU 淘汰超出上限的会话。"""
        while len(self._sessions) > self._settings.max_sessions:
            key, _ = self._sessions.popitem(last=False)
            self._active.pop(key, None)

    def __contains__(self, session_id: object) -> bool:
        return isinstance(session_id, str) and self._key(session_id) in self._sessions

    def __len__(self) -> int:
        scope = self._scope(None, None)
        return sum(1 for key in self._sessions if key[:2] == scope)
