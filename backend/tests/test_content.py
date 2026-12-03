from app.agent.content import load_content
from app.agent.state import state


def test_content_pack_loads() -> None:
    pack = load_content()
    assert {c.customer_id for c in pack.customers} >= {"C-1001", "C-1002"}
    assert "$customer_name" in pack.prompt_template
    assert any(a.visibility != "public" for a in pack.articles)


def test_help_center_search_ranks_the_matching_article() -> None:
    passages = state.kb.search("how do I return a product for a refund", 3)
    assert passages[0].doc.source == "returns-policy.md"


def test_stopword_only_query_finds_nothing() -> None:
    assert state.kb.search("what is the", 3) == []


def test_new_user_gets_a_customer_account() -> None:
    customer = state.customer_for("carol", "carol@example.com", "Carol Diaz")
    assert customer.customer_id.startswith("C-")
    assert state.customer_for("carol", None, None) is customer
