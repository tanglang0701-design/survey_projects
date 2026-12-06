from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse, ServerSentEvent

from app.api.deps import CurrentUser, get_current_user
from app.core.config import settings
from app.core.db import AsyncSessionLocal, get_db
from app.core.errors import AppError
from app.models import Confirmation, ConfirmationStatus, Run
from app.schemas.conversation import (
    ChatIn,
    ConversationCreateIn,
    ConversationDetailOut,
    ConversationListOut,
    ConversationOut,
    ConversationUpdateIn,
    MessageOut,
    PendingConfirmationOut,
    PendingListOut,
    ResumeIn,
)
from app.services.chat_service import ChatService
from app.services.conversation_service import (
    create_conversation,
    delete_conversation,
    get_conversation,
    list_conversations,
    list_messages,
    rename_conversation,
)

router = APIRouter()


@router.get("", response_model=ConversationListOut)
async def list_my_conversations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows, total = await list_conversations(db, user.id, page=page, page_size=page_size)
    return ConversationListOut(
        items=[ConversationOut.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ConversationOut, status_code=201)
async def create_my_conversation(
    payload: ConversationCreateIn | None = None,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conversation = await create_conversation(
        db, user.id, payload.title if payload else None
    )
    return ConversationOut.model_validate(conversation)


@router.post("/{conversation_id}/messages")
async def send_message(
    conversation_id: int,
    payload: ChatIn,
    user: CurrentUser = Depends(get_current_user),
):
    async def event_stream():
        async with AsyncSessionLocal() as db:
            service = ChatService(db, user)
            async for event in service.send_message(conversation_id, payload.content):
                yield ServerSentEvent(event=event["event"], data=event["data"])

    return EventSourceResponse(
        event_stream(), ping=settings.sse_heartbeat_seconds
    )


@router.post("/{conversation_id}/resume")
async def resume_message(
    conversation_id: int,
    payload: ResumeIn,
    user: CurrentUser = Depends(get_current_user),
):
    decisions = payload.decisions
    if not decisions:
        if not payload.confirmation_id or not payload.decision:
            raise AppError(422, "VALIDATION_ERROR", "缺少确认单或决策")
        from app.schemas.conversation import ResumeDecisionIn

        decisions = [
            ResumeDecisionIn(
                confirmation_id=payload.confirmation_id,
                decision=payload.decision,
                note=payload.note,
                message=payload.message,
            )
        ]

    async def event_stream():
        async with AsyncSessionLocal() as db:
            service = ChatService(db, user)
            async for event in service.resume(conversation_id, decisions):
                yield ServerSentEvent(event=event["event"], data=event["data"])

    return EventSourceResponse(
        event_stream(), ping=settings.sse_heartbeat_seconds
    )


@router.get("/{conversation_id}/pending", response_model=PendingListOut)
async def pending_confirmations(
    conversation_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await get_conversation(db, user.id, conversation_id)
    rows = (
        await db.scalars(
            select(Confirmation)
            .where(
                Confirmation.run_id.in_(
                    select(Run.id).where(Run.conversation_id == conversation_id)
                ),
                Confirmation.status == ConfirmationStatus.pending.value,
            )
            .order_by(Confirmation.action_index, Confirmation.created_at)
        )
    ).all()
    return PendingListOut(
        items=[PendingConfirmationOut.model_validate(row) for row in rows]
    )


@router.get("/{conversation_id}", response_model=ConversationDetailOut)
async def get_my_conversation(
    conversation_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conversation = await get_conversation(db, user.id, conversation_id)
    messages = await list_messages(db, conversation_id)
    return ConversationDetailOut(
        **ConversationOut.model_validate(conversation).model_dump(),
        messages=[MessageOut.model_validate(message) for message in messages],
    )


@router.patch("/{conversation_id}", response_model=ConversationOut)
async def rename_my_conversation(
    conversation_id: int,
    payload: ConversationUpdateIn,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conversation = await rename_conversation(
        db, user.id, conversation_id, payload.title
    )
    return ConversationOut.model_validate(conversation)


@router.delete("/{conversation_id}", status_code=204)
async def delete_my_conversation(
    conversation_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await delete_conversation(db, user.id, conversation_id)
    return Response(status_code=204)
