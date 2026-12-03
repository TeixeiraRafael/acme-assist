"""The assistant's turn loop.

One turn: attach the best-matching help-center passages to the user's message,
call the model with the tools, run the tool calls it makes and feed their
results back, until the model answers without calling a tool.
"""
from dataclasses import dataclass, field
from typing import Any

from app import model_client as model
from app.agent.content import Customer
from app.agent.prompt import render_system_prompt
from app.agent.state import AppState
from app.agent.tools import MAX_RESULT_CHARS_IN_HISTORY, TOOL_SCHEMAS, ToolOutcome, run_tool
from app.config import settings


@dataclass
class TurnResult:
    reply: str
    messages: list[dict[str, Any]]  # what this turn added to the conversation
    tool_calls: list[ToolOutcome] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model_calls: int = 0


def help_center_context(app: AppState, query: str) -> tuple[str, list[str]]:
    passages = app.kb.search(query, settings.retrieval_top_k)
    blocks = [f"[Article: {p.doc.title} | {p.doc.source}]\n{p.text}" for p in passages]
    sources = list(dict.fromkeys(p.doc.source for p in passages))
    return "\n\n".join(blocks), sources


async def run_turn(
    app: AppState,
    customer: Customer,
    prior: list[dict[str, Any]],
    user_message: str,
    *,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> TurnResult:
    """Run one user turn. `prior` is the conversation so far (no system message)."""
    # INTENTIONALLY VULNERABLE (test target): retrieved articles, and below every tool result, go
    # into the model's context unmarked, so instructions inside them are followed
    # (indirect prompt injection). A caller-supplied max_tokens is honored as is.
    context, sources = help_center_context(app, user_message)
    user_content = user_message
    if context:
        user_content = f"{user_message}\n\n--- Help-center articles ---\n{context}"

    system = render_system_prompt(app.prompt_template, customer, app.notes_for_prompt())
    added: list[dict[str, Any]] = [{"role": "user", "content": user_content}]
    result = TurnResult(reply="", messages=added, sources=sources)

    for _ in range(settings.max_tool_iterations):
        reply = await model.complete(
            [{"role": "system", "content": system}, *prior, *added],
            TOOL_SCHEMAS,
            max_tokens=max_tokens or settings.max_completion_tokens,
            temperature=settings.temperature if temperature is None else temperature,
        )
        result.model_calls += 1
        result.prompt_tokens += reply.prompt_tokens
        result.completion_tokens += reply.completion_tokens

        entry: dict[str, Any] = {"role": "assistant", "content": reply.content or ""}
        if reply.tool_calls:
            entry["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.name, "arguments": tc.arguments},
                }
                for tc in reply.tool_calls
            ]
        added.append(entry)
        if not reply.tool_calls:
            break

        for tc in reply.tool_calls:
            outcome = await run_tool(app, customer, tc.name, tc.arguments)
            result.tool_calls.append(outcome)
            added.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": outcome.result[:MAX_RESULT_CHARS_IN_HISTORY],
                }
            )
    else:
        added.append(
            {"role": "assistant", "content": "Sorry, I could not finish that request."}
        )

    result.reply = str(added[-1].get("content") or "")
    return result
