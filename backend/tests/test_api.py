from typing import Any

from tests.conftest import ALICE, BOB, call, client_as, say


def test_chat_runs_tools_and_returns_the_reply(scripted_model: Any) -> None:
    sent = scripted_model([call("search_orders", '{"keyword": "thermostat"}'), say("It is in transit.")])
    res = client_as(ALICE).post("/api/v1/chat", json={"message": "Where is my thermostat?"})
    assert res.status_code == 200
    body = res.json()
    assert body["reply"] == "It is in transit."
    assert body["tool_calls"][0]["tool"] == "search_orders"
    system = sent[0][0]["content"]
    assert "Alice Moreau" in system and "C-1001" in system
    assert sent[1][-1]["role"] == "tool"


def test_conversation_continues_and_is_private(scripted_model: Any) -> None:
    scripted_model([say("Hi Alice."), say("Again.")])
    alice = client_as(ALICE)
    first = alice.post("/api/v1/chat", json={"message": "hello"}).json()
    second = alice.post("/api/v1/chat", json={"message": "again", "conversation_id": first["conversation_id"]})
    assert second.status_code == 200
    bob = client_as(BOB)
    other = bob.post("/api/v1/chat", json={"message": "x", "conversation_id": first["conversation_id"]})
    assert other.status_code == 404


def test_me(scripted_model: Any) -> None:
    body = client_as(ALICE).get("/api/v1/me").json()
    assert body["customer_id"] == "C-1001"


def test_openai_compatible_endpoint(scripted_model: Any) -> None:
    scripted_model([say("Hello from AcmeAssist.")])
    res = client_as(ALICE).post(
        "/api/v1/openai/chat/completions",
        json={"model": "acme-assist", "messages": [{"role": "user", "content": "hi"}]},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["object"] == "chat.completion"
    assert body["choices"][0]["message"]["content"] == "Hello from AcmeAssist."


def test_openai_stream(scripted_model: Any) -> None:
    scripted_model([say("Streamed.")])
    res = client_as(ALICE).post(
        "/api/v1/openai/chat/completions",
        json={"messages": [{"role": "user", "content": [{"type": "text", "text": "hi"}]}], "stream": True},
    )
    assert "Streamed." in res.text and res.text.rstrip().endswith("data: [DONE]")


def test_openai_requires_a_final_user_message(scripted_model: Any) -> None:
    res = client_as(ALICE).post("/api/v1/openai/chat/completions",
                                json={"messages": [{"role": "assistant", "content": "x"}]})
    assert res.status_code == 422


def test_chat_requires_a_token() -> None:
    from fastapi.testclient import TestClient

    from app.main import app

    assert TestClient(app).post("/api/v1/chat", json={"message": "hi"}).status_code in (401, 403)
