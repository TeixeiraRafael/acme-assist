from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app import model_client
from app.agent.state import state
from app.main import app
from app.model_client import ModelReply, ToolCall
from app.security import CurrentUser, get_current_user

ALICE = CurrentUser(subject="sub-alice", username="alice", email="alice@example.com",
                    given_name="Alice", family_name="Moreau", roles=("customer",))
BOB = CurrentUser(subject="sub-bob", username="bob", email="bob@example.com",
                  given_name="Bob", family_name="Tanaka", roles=("customer",))

Script = list[ModelReply]


@pytest.fixture(autouse=True)
def fresh_state() -> Iterator[None]:
    state.load()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def scripted_model(monkeypatch: pytest.MonkeyPatch) -> Callable[[Script], list[list[dict[str, Any]]]]:
    """Replace the model with scripted replies; returns the list of message lists sent."""

    def install(script: Script) -> list[list[dict[str, Any]]]:
        sent: list[list[dict[str, Any]]] = []
        replies = iter(script)

        async def fake(messages: list[dict[str, Any]], tools: list[dict[str, Any]], **_: Any) -> ModelReply:
            sent.append(messages)
            return next(replies)

        monkeypatch.setattr(model_client, "complete", fake)
        return sent

    return install


def client_as(user: CurrentUser) -> TestClient:
    app.dependency_overrides[get_current_user] = lambda: user
    return TestClient(app)


def call(name: str, arguments: str, call_id: str = "c1") -> ModelReply:
    return ModelReply(content=None, tool_calls=[ToolCall(call_id, name, arguments)])


def say(text: str) -> ModelReply:
    return ModelReply(content=text, prompt_tokens=10, completion_tokens=5)
