"""System prompt rendering."""
from string import Template

from app.agent.content import Customer, Note


def render_system_prompt(template: str, customer: Customer, notes: list[Note]) -> str:
    return Template(template).safe_substitute(
        customer_name=customer.name,
        customer_id=customer.customer_id,
        customer_username=customer.username or "",
        customer_email=customer.email,
        notes="\n".join(f"- {n.text}" for n in notes) or "- (none)",
    )
