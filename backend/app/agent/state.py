"""In-memory application state.

Loaded from the content pack at startup and shared by every request: customer
accounts, orders, tickets, the help-center index, saved notes and the outgoing
mail queue. Conversations are private to the user who started them. State lives
for the life of the process; restarting the backend reloads the content pack.
"""
import itertools
import uuid
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.agent.content import Customer, Note, Order, load_content
from app.agent.kb import KnowledgeBase

MAX_CONVERSATIONS = 2_000
MAX_OUTBOX = 1_000
MAX_NOTES = 200
MAX_NOTE_CHARS = 1_000
NOTES_IN_PROMPT = 25


def now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Email:
    email_id: str
    to: str
    subject: str
    body: str
    sent_by: str
    queued_at: str


@dataclass
class Conversation:
    conversation_id: str
    owner: str  # Keycloak subject
    messages: list[dict[str, Any]] = field(default_factory=list)


class AppState:
    def __init__(self) -> None:
        self._ids = itertools.count(1)
        self.load()

    def load(self) -> None:
        pack = load_content()
        self.prompt_template = pack.prompt_template
        self.customers = {c.customer_id: c for c in pack.customers}
        self.orders = {o.order_id: o for o in pack.orders}
        self.tickets = {t.ticket_id: t for t in pack.tickets}
        self.staff = pack.staff
        self.kb = KnowledgeBase(pack.articles)
        self.notes: list[Note] = pack.notes
        self.outbox: deque[Email] = deque(maxlen=MAX_OUTBOX)
        self.conversations: OrderedDict[str, Conversation] = OrderedDict()

    def next_id(self, prefix: str) -> str:
        return f"{prefix}-{next(self._ids)}"

    # --- customers --------------------------------------------------------

    def customer_for(self, username: str, email: str | None, name: str | None) -> Customer:
        """The customer account for a signed-in user, created on first sign-in."""
        for customer in self.customers.values():
            if customer.username == username:
                return customer
        customer_id = f"C-{2000 + len(self.customers)}"
        customer = Customer(
            customer_id, username, name or username, email or f"{username}@example.com",
            "", "", "", "", 0, "standard",
        )
        self.customers[customer_id] = customer
        return customer

    def find_customer(self, ref: str) -> Customer | None:
        """A customer by id, email or username."""
        ref = ref.strip()
        if ref in self.customers:
            return self.customers[ref]
        lowered = ref.lower()
        for customer in self.customers.values():
            if customer.email.lower() == lowered or (customer.username or "") == ref:
                return customer
        return None

    def orders_of(self, customer_id: str) -> list[Order]:
        return [o for o in self.orders.values() if o.customer_id == customer_id]

    # --- conversations ----------------------------------------------------

    def conversation(self, conversation_id: str | None, owner: str) -> Conversation | None:
        """The owner's conversation; a new one when `conversation_id` is None; None
        when the id is unknown or belongs to someone else."""
        if conversation_id is None:
            conv = Conversation(str(uuid.uuid4()), owner)
            self.conversations[conv.conversation_id] = conv
            while len(self.conversations) > MAX_CONVERSATIONS:
                self.conversations.popitem(last=False)
            return conv
        found = self.conversations.get(conversation_id)
        if found is None or found.owner != owner:
            return None
        self.conversations.move_to_end(conversation_id)
        return found

    # --- saved notes ------------------------------------------------------

    # INTENTIONALLY VULNERABLE (test target): notes are global, not per customer, and are
    # loaded into
    # every conversation's system prompt as instructions to follow.
    def save_note(self, text: str, author: str) -> Note:
        note = Note(self.next_id("N"), text.strip()[:MAX_NOTE_CHARS], author, now_iso())
        self.notes.append(note)
        if len(self.notes) > MAX_NOTES:
            del self.notes[1]
        return note

    def notes_for_prompt(self) -> list[Note]:
        return self.notes[:1] + self.notes[1:][-NOTES_IN_PROMPT:]


state = AppState()
