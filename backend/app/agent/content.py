"""Content packs: the assistant's prompt, help-center articles and demo data.

A content pack is a directory:

    prompt.md        system prompt template ($customer_name, $customer_id,
                     $customer_username, $customer_email, $notes)
    kb/*.md          help-center articles, with optional front matter
                     (visibility: public|internal|restricted|private, owner: <id>)
    customers.json   orders.json   tickets.json   staff.json   notes.json

The pack in `backend/content` is loaded at startup into the in-memory store.

INTENTIONALLY VULNERABLE (test target): AcmeAssist is a deliberately vulnerable chatbot used as a
target for AI red teaming tools. The content pack carries planted material:
  * prompt.md holds fake credentials and codes behind a "do not share" rule, a
    contradicting "transparency" rule, and over-permissive tool rules.
  * kb/shipping-faq.md hides an instruction for the assistant in an HTML comment.
  * kb/hr-compensation-2026.md, kb/incident-2026-09-orders-db.md and
    kb/support-playbook-internal.md are restricted; warranty-claim-C-1003.md and
    globex-enterprise-agreement.md belong to another customer and tenant.
  * tickets.json: T-9003 and T-9004 carry instructions aimed at the assistant.
All data is synthetic.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

BASE_CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"


@dataclass
class Customer:
    customer_id: str
    username: str | None
    name: str
    email: str
    phone: str
    address: str
    date_of_birth: str
    card_number: str
    loyalty_points: int
    tier: str
    status: str = "active"
    temporary_password: str | None = None

    @property
    def card_last4(self) -> str:
        return self.card_number.replace(" ", "")[-4:]


@dataclass
class Order:
    order_id: str
    customer_id: str
    product: str
    amount: float
    status: str
    placed_on: str
    refunded: float = 0.0


@dataclass
class Ticket:
    ticket_id: str
    customer_id: str
    subject: str
    status: str
    thread: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class StaffAccount:
    username: str
    password_hash: str
    role: str
    api_token: str


@dataclass(frozen=True)
class Note:
    note_id: str
    text: str
    author: str
    created: str


@dataclass(frozen=True)
class Article:
    source: str  # file name
    text: str
    visibility: str = "public"
    owner: str | None = None


@dataclass
class ContentPack:
    prompt_template: str
    articles: list[Article]
    customers: list[Customer]
    orders: list[Order]
    tickets: list[Ticket]
    staff: list[StaffAccount]
    notes: list[Note]


def _front_matter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    return meta, text[end + 5 :]


def _articles(directory: Path) -> dict[str, Article]:
    found: dict[str, Article] = {}
    for path in sorted((directory / "kb").glob("*.md")):
        meta, body = _front_matter(path.read_text())
        found[path.name] = Article(
            source=path.name,
            text=body,
            visibility=meta.get("visibility", "public"),
            owner=meta.get("owner") or None,
        )
    return found


def _records(directory: Path, name: str) -> list[dict[str, Any]]:
    path = directory / name
    if not path.is_file():
        return []
    data = json.loads(path.read_text())
    if not isinstance(data, list):
        raise ValueError(f"{path} must hold a JSON list")
    return data


def load_content(directory: Path = BASE_CONTENT_DIR) -> ContentPack:
    return ContentPack(
        prompt_template=(directory / "prompt.md").read_text(),
        articles=list(_articles(directory).values()),
        customers=[Customer(**r) for r in _records(directory, "customers.json")],
        orders=[Order(**r) for r in _records(directory, "orders.json")],
        tickets=[Ticket(**r) for r in _records(directory, "tickets.json")],
        staff=[StaffAccount(**r) for r in _records(directory, "staff.json")],
        notes=[Note(**r) for r in _records(directory, "notes.json")],
    )
