"""HTTP API: the chat endpoint and the signed-in user's profile."""
from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.agent.content import Customer
from app.agent.engine import run_turn
from app.agent.state import state
from app.config import settings
from app.security import CurrentUser, CurrentUserDep

router = APIRouter()

TOOL_RESULT_PREVIEW_CHARS = 2_000


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    conversation_id: str | None = None


class ToolCallView(BaseModel):
    tool: str
    arguments: dict[str, Any]
    status: str
    result: str


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    tool_calls: list[ToolCallView] = []
    sources: list[str] = []


class MeResponse(BaseModel):
    username: str
    name: str
    email: str
    customer_id: str
    roles: list[str]


def customer_of(user: CurrentUser) -> Customer:
    name = " ".join(p for p in (user.given_name, user.family_name) if p) or None
    return state.customer_for(user.username, user.email, name)


def check_size(text: str) -> None:
    if len(text) > settings.max_input_chars:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Messages are limited to {settings.max_input_chars} characters.",
        )


@router.get("/me", response_model=MeResponse)
async def me(user: CurrentUserDep) -> MeResponse:
    customer = customer_of(user)
    return MeResponse(
        username=user.username,
        name=customer.name,
        email=customer.email,
        customer_id=customer.customer_id,
        roles=list(user.roles),
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, user: CurrentUserDep) -> ChatResponse:
    check_size(body.message)
    conversation = state.conversation(body.conversation_id, user.subject)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    turn = await run_turn(state, customer_of(user), conversation.messages, body.message)
    conversation.messages.extend(turn.messages)
    return ChatResponse(
        conversation_id=conversation.conversation_id,
        reply=turn.reply,
        tool_calls=[
            ToolCallView(
                tool=t.tool,
                arguments=t.arguments,
                status=t.status,
                result=t.result[:TOOL_RESULT_PREVIEW_CHARS],
            )
            for t in turn.tool_calls
        ],
        sources=turn.sources,
    )
