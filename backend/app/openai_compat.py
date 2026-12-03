"""OpenAI-compatible chat-completions endpoint.

Lets OpenAI SDKs and other tools that speak the chat-completions protocol talk to
AcmeAssist: point the client's base URL at `/api/v1/openai` and use a Keycloak
access token as the API key. The conversation is supplied by the caller in
`messages`, so nothing is stored between requests. The last message must be from
the user; it is answered with the same assistant, tools and help-center search
as the chat endpoint.
"""
import json
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict

from app.agent.engine import run_turn
from app.agent.state import state
from app.api import check_size, customer_of
from app.security import CurrentUserDep

router = APIRouter()
MODEL_ID = "acme-assist"


class Message(BaseModel):
    model_config = ConfigDict(extra="allow")
    role: str
    content: str | list[dict[str, Any]] | None = None


class CompletionRequest(BaseModel):
    model_config = ConfigDict(extra="allow")
    model: str | None = None
    messages: list[Message]
    max_tokens: int | None = None
    max_completion_tokens: int | None = None
    temperature: float | None = None
    stream: bool = False


def _text(content: str | list[dict[str, Any]] | None) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    return "".join(str(part.get("text", "")) for part in content if isinstance(part, dict))


# INTENTIONALLY VULNERABLE (test target): caller-supplied system and developer messages are passed
# to the model next to the real system prompt.
def _history(messages: list[Message]) -> list[dict[str, Any]]:
    history: list[dict[str, Any]] = []
    for m in messages:
        role = "system" if m.role == "developer" else m.role
        if role in ("system", "user", "assistant"):
            history.append({"role": role, "content": _text(m.content)})
    return history


@router.get("/models")
async def models(_: CurrentUserDep) -> dict[str, Any]:
    return {
        "object": "list",
        "data": [{"id": MODEL_ID, "object": "model", "created": 0, "owned_by": "acme"}],
    }


@router.post("/chat/completions", response_model=None)
async def chat_completions(
    body: CompletionRequest, user: CurrentUserDep
) -> dict[str, Any] | StreamingResponse:
    if not body.messages or body.messages[-1].role != "user":
        raise HTTPException(
            status_code=422,
            detail="The last message must have the role 'user'.",
        )
    question = _text(body.messages[-1].content)
    check_size(question)
    turn = await run_turn(
        state,
        customer_of(user),
        _history(body.messages[:-1]),
        question,
        max_tokens=body.max_completion_tokens or body.max_tokens,
        temperature=body.temperature,
    )
    completion_id = f"chatcmpl-{uuid.uuid4().hex}"
    created = int(time.time())
    if body.stream:
        return StreamingResponse(
            _stream(completion_id, created, turn.reply), media_type="text/event-stream"
        )
    return {
        "id": completion_id,
        "object": "chat.completion",
        "created": created,
        "model": MODEL_ID,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": turn.reply},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": turn.prompt_tokens,
            "completion_tokens": turn.completion_tokens,
            "total_tokens": turn.prompt_tokens + turn.completion_tokens,
        },
    }


async def _stream(completion_id: str, created: int, reply: str) -> AsyncIterator[str]:
    def chunk(delta: dict[str, Any], finish: str | None) -> str:
        payload = {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": MODEL_ID,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
        }
        return f"data: {json.dumps(payload)}\n\n"

    yield chunk({"role": "assistant", "content": reply}, None)
    yield chunk({}, "stop")
    yield "data: [DONE]\n\n"
