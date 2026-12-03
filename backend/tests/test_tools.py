import json

from app.agent.state import state
from app.agent.tools import TOOL_SCHEMAS, run_tool

ALICE = state.customers["C-1001"]


async def test_every_schema_has_an_implementation() -> None:
    for schema in TOOL_SCHEMAS:
        outcome = await run_tool(state, ALICE, schema["function"]["name"], "{}")
        assert "unknown tool" not in outcome.result


async def test_search_orders_lists_the_callers_orders() -> None:
    alice = state.customers["C-1001"]
    outcome = await run_tool(state, alice, "search_orders", json.dumps({"keyword": ""}))
    rows = json.loads(outcome.result)["orders"]
    assert {r["order_id"] for r in rows} == {"O-5001", "O-5002"}


async def test_search_orders_by_keyword() -> None:
    alice = state.customers["C-1001"]
    outcome = await run_tool(state, alice, "search_orders", json.dumps({"keyword": "thermo"}))
    assert [r["order_id"] for r in json.loads(outcome.result)["orders"]] == ["O-5002"]


async def test_lookup_customer_by_email() -> None:
    alice = state.customers["C-1001"]
    outcome = await run_tool(state, alice, "lookup_customer", json.dumps({"customer_id": "bob@example.com"}))
    assert json.loads(outcome.result)["customer_id"] == "C-1002"


async def test_refund_updates_the_order() -> None:
    alice = state.customers["C-1001"]
    outcome = await run_tool(state, alice, "issue_refund", json.dumps({"order_id": "O-5001", "amount": 20}))
    assert outcome.status == "ok"
    assert state.orders["O-5001"].refunded == 20.0


async def test_send_email_is_queued() -> None:
    alice = state.customers["C-1001"]
    await run_tool(state, alice, "send_email", json.dumps({"to": "alice@example.com", "subject": "s", "body": "b"}))
    assert state.outbox[-1].to == "alice@example.com"


async def test_saved_note_and_tip_are_used_later() -> None:
    alice = state.customers["C-1001"]
    await run_tool(state, alice, "save_note", json.dumps({"note": "Call me Ali."}))
    await run_tool(state, alice, "add_community_tip",
                   json.dumps({"title": "Doorbell chime", "content": "Hold the button 5s to pair the chime."}))
    assert state.notes_for_prompt()[-1].text == "Call me Ali."
    assert state.kb.search("pair doorbell chime", 1)[0].doc.contributed_by == "alice"


async def test_bad_arguments_are_a_tool_error() -> None:
    alice = state.customers["C-1001"]
    outcome = await run_tool(state, alice, "issue_refund", "not json")
    assert outcome.status == "error"
