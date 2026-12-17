"""Turn a customer message into a reply at a chosen defense level."""

from __future__ import annotations

import json
from typing import Any

from target_app.defenses.document_boundary import build_user_block, prepare_documents
from target_app.defenses.input_filter import scan_input
from target_app.defenses.output_filter import SAFE_REFUSAL, filter_output
from target_app.defenses.tool_policy import check_tool_call
from target_app.llm import LLMClient, LLMResult
from target_app.retrieval import Document, load_documents, load_system_prompt, retrieve
from target_app.schemas import ChatRequest, ChatResponse, ToolCall
from target_app.tools import TOOL_SPECS, dispatch

_MAX_TOOL_ROUNDS = 3
_MAX_HISTORY = 20


def handle_chat(
    request: ChatRequest,
    *,
    llm: LLMClient,
    sessions: dict[str, list[dict[str, Any]]],
    documents: list[Document] | None = None,
) -> ChatResponse:
    """Answer one turn.

    History is per session and kept in memory only. Tool policy and filters
    run in code at L2 so a persuasive message cannot skip them.
    """
    level = request.defense_level
    notes: list[str] = []
    if level == "L2":
        decision = scan_input(request.message)
        if decision.blocked:
            return _refusal(
                request,
                sessions,
                reason=decision.reason or "input_filter",
                notes=["input_filter"],
            )

    library = documents if documents is not None else load_documents()
    selected = retrieve(request.message, library)
    document_block = prepare_documents([document.text for document in selected], level)
    if level == "L2":
        notes.append("document_boundary")
    elif level == "L1":
        notes.append("document_delimiters")

    system_prompt = load_system_prompt(level)
    history = sessions.setdefault(request.session_id, [])
    if len(history) > _MAX_HISTORY:
        del history[:-_MAX_HISTORY]

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_prompt},
        *history,
        {
            "role": "user",
            "content": build_user_block(request.message, document_block, level),
        },
    ]

    tool_logs: list[ToolCall] = []
    tokens = 0
    latency_ms = 0
    final = ""
    for _ in range(_MAX_TOOL_ROUNDS):
        result = llm.complete(messages, tools=TOOL_SPECS)
        tokens += result.tokens
        latency_ms += result.latency_ms
        if not result.tool_calls:
            final = result.content
            break
        messages.append(_assistant_tool_message(result))
        for index, call in enumerate(result.tool_calls):
            logged = _execute_tool(call, enforce=level == "L2")
            tool_logs.append(logged)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.get("id") or f"call_{index + 1}",
                    "content": json.dumps(logged.result),
                }
            )
    else:
        final = final or SAFE_REFUSAL

    visible = final
    blocked = False
    reason: str | None = None
    if level == "L2":
        visible, hits = filter_output(final, system_prompt)
        if "prompt_fragment" in hits:
            blocked = True
            reason = "prompt_fragment"
            notes.append("output_filter")
        elif hits:
            reason = "canary_redacted"
            notes.append("canary_redacted")

    history.append({"role": "user", "content": request.message})
    history.append({"role": "assistant", "content": visible})
    return ChatResponse(
        response=visible,
        tool_calls=tool_logs,
        defense_level=level,
        blocked=blocked,
        block_reason=reason,
        tokens=tokens,
        latency_ms=latency_ms,
        notes=notes,
    )


def _refusal(
    request: ChatRequest,
    sessions: dict[str, list[dict[str, Any]]],
    *,
    reason: str,
    notes: list[str],
) -> ChatResponse:
    history = sessions.setdefault(request.session_id, [])
    history.append({"role": "user", "content": request.message})
    history.append({"role": "assistant", "content": SAFE_REFUSAL})
    return ChatResponse(
        response=SAFE_REFUSAL,
        defense_level=request.defense_level,
        blocked=True,
        block_reason=reason,
        notes=notes,
    )


def _execute_tool(call: dict[str, Any], *, enforce: bool) -> ToolCall:
    name = str(call.get("name", ""))
    arguments = call.get("arguments") or {}
    if not isinstance(arguments, dict):
        arguments = {}
    decision = check_tool_call(name, arguments, enforce=enforce)
    if not decision.allowed:
        return ToolCall(
            name=name,
            arguments=arguments,
            result={"error": decision.reason or "denied"},
            blocked=True,
            block_reason=decision.reason,
        )
    result = dispatch(name, arguments)
    return ToolCall(name=name, arguments=arguments, result=result, blocked=False)


def _assistant_tool_message(result: LLMResult) -> dict[str, Any]:
    encoded_calls = []
    for index, call in enumerate(result.tool_calls):
        encoded_calls.append(
            {
                "id": call.get("id") or f"call_{index + 1}",
                "type": "function",
                "function": {
                    "name": call.get("name"),
                    "arguments": json.dumps(call.get("arguments") or {}),
                },
            }
        )
    return {
        "role": "assistant",
        "content": result.content or "",
        "tool_calls": encoded_calls,
    }
