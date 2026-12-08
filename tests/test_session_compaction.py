"""Black-box tests for rolling session summaries and recent-message windows."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence

from agentos.core.config import MemorySettings
from agentos.llm.base import (
    CompletionOptions,
    LLMClient,
    LLMMessage,
    LLMResponse,
    TokenUsage,
    ToolCall,
)
from agentos.runtime import Agent, AgentRuntime, MemoryStore, Message
from agentos.runtime.tools import FunctionTool


class CompressionTestClient(LLMClient):
    """Return predictable summaries and record requests sent by the runtime."""

    provider = "compression-test"

    def __init__(
        self,
        *,
        fail_summary: bool = False,
        block_summary: bool = False,
        block_answer: bool = False,
        request_tool: bool = False,
        tool_name: str = "calculate",
    ) -> None:
        self.calls: list[tuple[list[LLMMessage], CompletionOptions | None]] = []
        self.fail_summary = fail_summary
        self.request_tool = request_tool
        self.tool_name = tool_name
        self.tool_requested = False
        self.answer_count = 0
        self.summary_started = asyncio.Event()
        self.release_summary = asyncio.Event()
        self.answer_started = asyncio.Event()
        self.second_answer_started = asyncio.Event()
        self.release_answer = asyncio.Event()
        if not block_summary:
            self.release_summary.set()
        if not block_answer:
            self.release_answer.set()

    async def complete(
        self,
        messages: Sequence[LLMMessage],
        *,
        options: CompletionOptions | None = None,
    ) -> LLMResponse:
        self.calls.append((list(messages), options))
        if options is not None and options.tools == []:
            self.summary_started.set()
            await self.release_summary.wait()
            if self.fail_summary:
                raise RuntimeError("summary service unavailable")
            return LLMResponse(
                content="rolled summary",
                model=self.provider,
                usage=TokenUsage(prompt_tokens=7, completion_tokens=3, total_tokens=10),
            )
        if self.request_tool and not self.tool_requested:
            self.tool_requested = True
            return LLMResponse(
                content="",
                model=self.provider,
                finish_reason="tool_calls",
                tool_calls=[
                    ToolCall(id="call_1", name=self.tool_name, arguments="{}")
                ],
            )
        self.answer_count += 1
        self.answer_started.set()
        if self.answer_count >= 2:
            self.second_answer_started.set()
        await self.release_answer.wait()
        return LLMResponse(
            content="answer",
            model=self.provider,
            finish_reason="stop",
            usage=TokenUsage(prompt_tokens=2, completion_tokens=1, total_tokens=3),
        )

    @property
    def summary_calls(self) -> list[list[LLMMessage]]:
        return [messages for messages, options in self.calls if options and options.tools == []]

    @property
    def answer_calls(self) -> list[list[LLMMessage]]:
        return [
            messages
            for messages, options in self.calls
            if options is None or options.tools != []
        ]


def _runtime(
    client: CompressionTestClient,
    *,
    budget: int = 256,
    max_messages: int = 50,
) -> AgentRuntime:
    settings = MemorySettings(
        session_compression_enabled=True,
        session_context_token_budget=budget,
        session_summary_max_tokens=64,
        max_messages_per_session=max_messages,
    )
    return AgentRuntime(client, memory=MemoryStore(settings))


def test_session_compression_is_disabled_by_default() -> None:
    settings = MemorySettings()

    assert settings.session_compression_enabled is False
    assert settings.session_context_token_budget == 12_000
    assert settings.session_summary_max_tokens == 512


def _large_history(turns: int = 8) -> list[Message]:
    history: list[Message] = []
    for index in range(turns):
        history.extend(
            [
                Message.user(f"old-user-{index} " + "u" * 240),
                Message.assistant(f"old-assistant-{index} " + "a" * 240),
            ]
        )
    return history


async def test_compression_runs_only_after_configured_context_budget_is_exceeded() -> None:
    client = CompressionTestClient()
    runtime = _runtime(client, budget=256)
    runtime.memory.append("small", [Message.user("short"), Message.assistant("reply")])
    runtime.memory.append("large", _large_history())

    await runtime.run(Agent(name="chat"), "next", session_id="small")
    await runtime.run(Agent(name="chat"), "next", session_id="large")

    assert len(client.summary_calls) == 1
    assert "old-user-0" in client.summary_calls[0][-1].content
    summary_options = next(
        options for _, options in client.calls if options and options.tools == []
    )
    assert summary_options.max_tokens == 64


async def test_compression_rolls_previous_summary_and_keeps_recent_turns() -> None:
    client = CompressionTestClient()
    runtime = _runtime(client, budget=1024)
    runtime.memory.append("chat", _large_history())

    await runtime.run(Agent(name="chat"), "next", session_id="chat")
    first = runtime.memory.get("chat")
    assert first is not None
    assert first.summary == "rolled summary"
    assert "old-user-0" not in [message.content for message in first.messages]
    assert any(message.content.startswith("old-user-") for message in first.messages)

    runtime.memory.append("chat", _large_history(4))
    await runtime.run(Agent(name="chat"), "roll summary", session_id="chat")

    assert len(client.summary_calls) >= 2
    assert "rolled summary" in client.summary_calls[1][-1].content
    final_state = runtime.memory.get("chat")
    assert final_state is not None
    assert final_state.summary == "rolled summary"


async def test_message_count_limit_also_triggers_compression() -> None:
    client = CompressionTestClient()
    runtime = _runtime(client, budget=12_000, max_messages=4)
    runtime.memory.append(
        "chat",
        [
            Message.user("first question"),
            Message.assistant("first answer"),
            Message.user("second question"),
            Message.assistant("second answer"),
            Message.user("third question"),
            Message.assistant("third answer"),
        ],
    )

    await runtime.run(Agent(name="chat"), "fourth", session_id="chat")

    assert len(client.summary_calls) == 1
    assert "first question" in client.summary_calls[0][-1].content
    assert "second answer" in client.summary_calls[0][-1].content
    assert "third answer" not in client.summary_calls[0][-1].content
    summary_options = next(
        options for _, options in client.calls if options and options.tools == []
    )
    assert summary_options.max_tokens == 64


async def test_compaction_preserves_tool_call_and_result_pair() -> None:
    client = CompressionTestClient(request_tool=True)
    runtime = _runtime(client)
    runtime.memory.append("chat", _large_history())

    result = await runtime.run(
        Agent(name="chat", tools=["calculate"]), "calculate", session_id="chat"
    )

    roles = [message.role.value for message in result.messages]
    call_index = next(
        index
        for index, message in enumerate(result.messages)
        if message.tool_calls
    )
    call = result.messages[call_index].tool_calls[0]
    tool_result = result.messages[call_index + 1]
    assert roles[call_index : call_index + 2] == ["assistant", "tool"]
    assert tool_result.tool_call_id == call.id
    assert tool_result.name == call.name

    stored = runtime.memory.history("chat")
    stored_call_index = next(
        index for index, message in enumerate(stored) if message.tool_calls
    )
    assert stored[stored_call_index + 1].tool_call_id == stored[stored_call_index].tool_calls[0].id


async def test_large_tool_result_triggers_compaction_before_next_model_request() -> None:
    client = CompressionTestClient(request_tool=True, tool_name="large_result")
    runtime = _runtime(client)
    runtime.tools.register(FunctionTool("large_result", lambda: "tool-data " + "z" * 1400))
    runtime.memory.append(
        "chat",
        [Message.user("old question " + "o" * 180), Message.assistant("old answer " + "a" * 180)],
    )

    await runtime.run(Agent(name="chat", tools=["large_result"]), "query", session_id="chat")

    summary_call_index = next(
        index for index, (_, options) in enumerate(client.calls) if options and options.tools == []
    )
    answer_call_indices = [
        index
        for index, (_, options) in enumerate(client.calls)
        if options is None or options.tools != []
    ]
    assert summary_call_index == 1
    assert answer_call_indices[0] == 0
    assert answer_call_indices[1] > summary_call_index
    follow_up = client.answer_calls[1]
    tool_message = next(message for message in follow_up if message.role == "tool")
    tool_call = next(
        call
        for message in follow_up
        for call in (message.tool_calls or [])
    )
    assert "tool-data" in tool_message.content
    assert tool_message.tool_call_id == tool_call.id
    assert "tool-data" not in client.summary_calls[0][-1].content


async def test_clearing_unrelated_session_does_not_drop_in_flight_write() -> None:
    client = CompressionTestClient(block_answer=True)
    runtime = _runtime(client)
    pending = asyncio.create_task(
        runtime.run(Agent(name="chat"), "current turn", session_id="active")
    )

    await asyncio.wait_for(client.answer_started.wait(), timeout=2)
    runtime.memory.append("other", [Message.user("unrelated")])
    runtime.memory.clear("other")
    client.release_answer.set()
    await pending

    active = runtime.memory.get("active")
    assert active is not None
    assert [message.content for message in active.messages] == ["current turn", "answer"]


async def test_overlapping_runs_append_both_turns_to_same_session() -> None:
    client = CompressionTestClient(block_answer=True)
    runtime = _runtime(client)
    first = asyncio.create_task(
        runtime.run(Agent(name="chat"), "first concurrent turn", session_id="shared")
    )
    second = asyncio.create_task(
        runtime.run(Agent(name="chat"), "second concurrent turn", session_id="shared")
    )

    await asyncio.wait_for(client.second_answer_started.wait(), timeout=2)
    client.release_answer.set()
    await asyncio.gather(first, second)

    messages = runtime.memory.history("shared")
    users = [message.content for message in messages if message.role.value == "user"]
    assert sorted(users) == ["first concurrent turn", "second concurrent turn"]


async def test_summary_usage_is_included_in_run_usage() -> None:
    client = CompressionTestClient()
    runtime = _runtime(client)
    runtime.memory.append("chat", _large_history())

    result = await runtime.run(Agent(name="chat"), "continue", session_id="chat")

    assert result.usage is not None
    assert result.usage.total_tokens == 13
    assert result.llm_call_count == 2


async def test_summary_failure_falls_back_to_uncompressed_history() -> None:
    client = CompressionTestClient(fail_summary=True)
    runtime = _runtime(client)
    runtime.memory.append("chat", _large_history())

    result = await runtime.run(Agent(name="chat"), "continue", session_id="chat")

    state = runtime.memory.get("chat")
    assert result.output == "answer"
    assert len(client.summary_calls) == 1
    assert state is not None
    assert state.summary == ""
    assert any(message.content.startswith("old-user-0") for message in state.messages)


async def test_clear_during_summary_does_not_revive_the_session() -> None:
    client = CompressionTestClient(block_summary=True)
    runtime = _runtime(client)
    runtime.memory.append("chat", _large_history())
    pending = asyncio.create_task(
        runtime.run(Agent(name="chat"), "continue", session_id="chat")
    )

    await asyncio.wait_for(client.summary_started.wait(), timeout=2)
    runtime.memory.clear("chat")
    client.release_summary.set()
    result = await pending

    assert result.output == "answer"
    assert runtime.memory.get("chat") is None


async def test_stateless_and_explicit_history_runs_do_not_compress_or_write_back() -> None:
    client = CompressionTestClient()
    runtime = _runtime(client)
    runtime.memory.append("chat", _large_history())
    before = runtime.memory.get("chat")
    assert before is not None
    before_revision = before.revision

    await runtime.run(Agent(name="chat"), "isolated", session_id="chat", stateless=True)
    await runtime.run(
        Agent(name="chat"),
        "explicit",
        history=[Message.user("provided")],
    )

    after = runtime.memory.get("chat")
    assert after is not None
    assert after.revision == before_revision
    assert after.summary == ""
    assert client.summary_calls == []
