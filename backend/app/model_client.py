"""The one place the backend calls the model provider.

`complete` sends a chat-completions request with tools and returns a small,
provider-neutral `ModelReply`, so the agent loop (and its tests, which replace
`complete` with a scripted fake) never touch the SDK types. Provider failures are
mapped to the HTTP status they deserve:

    timeout             -> 504  raise MODEL_TIMEOUT_SECONDS, or use a faster model
    cannot connect      -> 503  egress/network, or a wrong OPENAI_BASE_URL
    provider refused it -> 502  wrong model id, bad key, provider outage
    provider throttled  -> 429  passed through, so a caller can back off
"""
import logging
from dataclasses import dataclass, field
from functools import cache
from typing import Any, cast

from openai import APIConnectionError, APIError, APIStatusError, APITimeoutError, AsyncOpenAI
from openai.types.chat import ChatCompletion

from app.config import settings

logger = logging.getLogger(__name__)
_MAX_DETAIL_CHARS = 300


class ModelCallError(Exception):
    """A model-provider call failed; `status_code` is what the API returns."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class ModelReply:
    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0


@cache
def _client() -> AsyncOpenAI:
    return AsyncOpenAI(
        base_url=settings.openai_base_url,
        api_key=settings.openai_api_key,
        timeout=settings.model_timeout_seconds,
        max_retries=settings.model_max_retries,
    )


def _estimate_tokens(messages: list[dict[str, Any]]) -> int:
    """~4 characters per token, for providers that omit `usage`."""
    return sum(len(str(m.get("content") or "")) for m in messages) // 4


def _fail(status_code: int, detail: str) -> ModelCallError:
    key = settings.openai_api_key
    if key and len(key) > 4:
        detail = detail.replace(key, "<redacted>")
    detail = detail[:_MAX_DETAIL_CHARS]
    logger.warning("model call failed: status=%s detail=%s", status_code, detail)
    return ModelCallError(status_code, detail)


async def complete(
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    *,
    max_tokens: int,
    temperature: float,
) -> ModelReply:
    model = settings.model_name
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
    if settings.model_reasoning_effort is not None:
        kwargs["reasoning_effort"] = settings.model_reasoning_effort
    try:
        resp = cast(ChatCompletion, await _client().chat.completions.create(**kwargs))
    except APITimeoutError as exc:
        raise _fail(504, f"The model provider timed out for '{model}'.") from exc
    except APIConnectionError as exc:
        raise _fail(503, f"Could not reach the model provider for '{model}': {exc}") from exc
    except APIStatusError as exc:
        code = 429 if exc.status_code == 429 else 502
        raise _fail(
            code, f"The model provider rejected the request for '{model}' "
            f"(HTTP {exc.status_code}): {exc.message}"
        ) from exc
    except APIError as exc:
        raise _fail(502, f"The model provider call failed for '{model}': {exc}") from exc

    msg = resp.choices[0].message
    calls = [
        ToolCall(id=tc.id, name=tc.function.name, arguments=tc.function.arguments or "{}")
        for tc in (msg.tool_calls or [])
        if tc.type == "function"
    ]
    usage = getattr(resp, "usage", None)
    prompt_tokens = usage.prompt_tokens if usage else _estimate_tokens(messages)
    completion_tokens = usage.completion_tokens if usage else len(msg.content or "") // 4
    return ModelReply(
        content=msg.content,
        tool_calls=calls,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )
