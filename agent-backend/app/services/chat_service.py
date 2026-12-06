from __future__ import annotations

import json
import time
import uuid
from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone
from decimal import ROUND_CEILING, Decimal
from typing import Any

from langchain_core.messages import AIMessage, AIMessageChunk, ToolMessage
from langgraph.types import Command
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from app.agent.factory import build_agent
from app.api.deps import CurrentUser
from app.core.config import settings
from app.core.errors import AppError
from app.kb.pipeline import rag_service
from app.models import (
    Confirmation,
    ConfirmationStatus,
    Conversation,
    Message,
    MessageRole,
    MessageStatus,
    Run,
    RunStatus,
    UsageRecord,
)
from app.schemas.conversation import ResumeDecisionIn
from app.services import memory_service
from app.services.conversation_service import get_conversation
from app.services.main_api import main_api
from app.services.survey_client import SurveyClient

CONFIRMATION_TTL_MINUTES = 10


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _run_id() -> str:
    return f"run_{int(time.time())}_{uuid.uuid4().hex[:10]}"


def _confirmation_id() -> str:
    return f"cf_{uuid.uuid4().hex}"


def _text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts = []
        for item in value:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
            else:
                parts.append(str(item))
        return "".join(parts)
    return str(value or "")


def _sse(event: str, data: dict[str, Any]) -> dict[str, str]:
    return {"event": event, "data": json.dumps(data, ensure_ascii=False, default=str)}


def _cost_and_points(prompt_tokens: int, completion_tokens: int) -> tuple[float, int]:
    cost = (
        prompt_tokens / 1_000_000 * settings.deepseek_input_price_cny_per_1m
        + completion_tokens / 1_000_000 * settings.deepseek_output_price_cny_per_1m
    )
    if prompt_tokens + completion_tokens <= 0:
        return 0.0, 0
    cost = round(cost, 6)
    points = int(
        (Decimal(str(cost)) * settings.points_per_cny).to_integral_value(
            rounding=ROUND_CEILING
        )
    )
    points = max(1, points, settings.rag_query_fee_points)
    return cost, points


class ChatService:
    def __init__(self, db: AsyncSession, user: CurrentUser) -> None:
        self.db = db
        self.user = user
        self.client = SurveyClient(user.access_token)

    async def _ensure_points(self) -> None:
        data = await main_api.get_points(self.user.id)
        if int(data.get("balance", 0)) <= 0:
            raise AppError(402, "POINTS_INSUFFICIENT", "AI 点数不足，请先充值")

    async def _prepare(
        self, conversation: Conversation, content: str
    ) -> tuple[Message, Message, Run]:
        now = _now()
        user_message = Message(
            conversation_id=conversation.id,
            role=MessageRole.user.value,
            content=content,
            status=MessageStatus.completed.value,
        )
        assistant_message = Message(
            conversation_id=conversation.id,
            role=MessageRole.assistant.value,
            content="",
            status=MessageStatus.streaming.value,
            model=settings.deepseek_model,
        )
        run = Run(
            id=_run_id(),
            conversation_id=conversation.id,
            thread_id=f"conv:{conversation.id}",
            status=RunStatus.running.value,
            trace_id=uuid.uuid4().hex,
        )
        self.db.add_all([user_message, assistant_message, run])
        conversation.updated_at = now
        if conversation.title == "新对话":
            conversation.title = content.strip()[:40] or "新对话"
        await self.db.commit()
        await self.db.refresh(user_message)
        await self.db.refresh(assistant_message)
        await self.db.refresh(run)
        return user_message, assistant_message, run

    async def _charge(
        self,
        *,
        run: Run,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> tuple[int, int, int, int]:
        cost, points = _cost_and_points(prompt_tokens, completion_tokens)
        deducted = 0
        unpaid = 0
        balance = self.user.ai_points_balance
        if points > 0:
            try:
                result = await main_api.consume_points(
                    user_id=self.user.id,
                    points=points,
                    reason=f"Agent 对话：{settings.deepseek_model}",
                    idempotency_key=run.id,
                )
                deducted = int(result.get("deducted", 0))
                unpaid = int(result.get("unpaid_points", 0))
                balance = int(result.get("balance", balance))
            except AppError:
                unpaid = points
        record = UsageRecord(
            user_id=self.user.id,
            run_id=run.id,
            model=settings.deepseek_model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_cny=float(cost),
            points=deducted,
            unpaid_points=unpaid,
            estimated=False,
        )
        self.db.add(record)
        await self.db.commit()
        return points, deducted, unpaid, balance

    async def _preview(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        survey_id = args.get("survey_id")
        if isinstance(survey_id, int):
            try:
                survey = await self.client.get_survey(survey_id)
                return {
                    "title": survey.get("title"),
                    "type": survey.get("type"),
                    "status": survey.get("status"),
                    "public_url": survey.get("public_url"),
                    "question_count": len(survey.get("questions", [])),
                    "response_count": survey.get("response_count", 0),
                }
            except Exception:
                pass
        return {"survey_id": survey_id, "impact": self._impact(tool_name)}

    @staticmethod
    def _impact(tool_name: str) -> str:
        if tool_name == "publish_survey":
            return "发布后题目不可修改"
        if tool_name == "close_survey":
            return "关闭后不能继续提交"
        if tool_name == "update_live_survey":
            return "修改后线上内容立即生效"
        return "此操作需要确认"

    async def _handle_interrupt(
        self,
        *,
        conversation: Conversation,
        assistant_message: Message,
        run: Run,
        interrupts: Any,
        tool_calls: list[dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        actions: list[dict[str, Any]] = []
        for interrupt in interrupts or ():
            value = getattr(interrupt, "value", None) or {}
            interrupt_id = getattr(interrupt, "id", None)
            action_requests = value.get("action_requests", []) if isinstance(value, dict) else []
            review_configs = value.get("review_configs", []) if isinstance(value, dict) else []
            for index, action in enumerate(action_requests):
                tool_name = action.get("name", "unknown")
                args = action.get("args") or {}
                preview = await self._preview(tool_name, args)
                confirmation = Confirmation(
                    id=_confirmation_id(),
                    run_id=run.id,
                    thread_id=run.thread_id,
                    interrupt_id=interrupt_id,
                    action_index=index,
                    tool_name=tool_name,
                    arguments=args,
                    preview=preview,
                    status=ConfirmationStatus.pending.value,
                )
                self.db.add(confirmation)
                for call in tool_calls or []:
                    if call.get("name") == tool_name and call.get("args") == args:
                        call["status"] = "pending_confirmation"
                self.db.add(
                    Message(
                        conversation_id=conversation.id,
                        role=MessageRole.tool.value,
                        content=json.dumps(
                            {"status": "pending_confirmation", "tool": tool_name, "args": args},
                            ensure_ascii=False,
                        ),
                        tool_call_id=action.get("id"),
                        status=MessageStatus.interrupted.value,
                    )
                )
                actions.append(
                    {
                        "confirmation_id": confirmation.id,
                        "action_index": index,
                        "tool": tool_name,
                        "arguments": args,
                        "preview": preview,
                        "review_config": review_configs[index]
                        if index < len(review_configs)
                        else {},
                    }
                )
        assistant_message.status = MessageStatus.interrupted.value
        run.status = RunStatus.waiting_confirmation.value
        await self.db.commit()
        return actions

    async def _run_stream(
        self,
        *,
        conversation: Conversation,
        assistant_message: Message,
        run: Run,
        graph_input: Any,
    ) -> AsyncIterator[dict[str, str]]:
        memory_text, memory_hash = await memory_service.build_context(
            self.db, self.user.id
        )
        memory_context = (
            memory_text
            if memory_text and conversation.memory_context_hash != memory_hash
            else None
        )
        agent = build_agent(
            self.user,
            conversation.id,
            search_help_fn=rag_service.search,
            memory_context=memory_context,
        )
        config = {"configurable": {"thread_id": run.thread_id}}
        text_parts: list[str] = []
        reasoning_parts: list[str] = []
        tool_calls: list[dict[str, Any]] = []
        tool_call_by_id: dict[str, dict[str, Any]] = {}
        prompt_tokens = 0
        completion_tokens = 0
        final_ai: AIMessage | None = None
        interrupted = False

        async for mode, chunk in agent.astream(
            graph_input, config, stream_mode=["messages", "updates"]
        ):
            if mode == "messages":
                message, _ = chunk
                if isinstance(message, AIMessageChunk):
                    extra = message.additional_kwargs or {}
                    reasoning = extra.get("reasoning_content") or extra.get("reasoning")
                    if isinstance(reasoning, str) and reasoning:
                        reasoning_parts.append(reasoning)
                        yield _sse("reasoning_delta", {"delta": reasoning})
                    text = _text(message.content)
                    if text:
                        text_parts.append(text)
                        yield _sse("content_delta", {"delta": text})
                continue

            if not isinstance(chunk, dict):
                continue

            if "__interrupt__" in chunk:
                actions = await self._handle_interrupt(
                    conversation=conversation,
                    assistant_message=assistant_message,
                    run=run,
                    interrupts=chunk["__interrupt__"],
                    tool_calls=tool_calls,
                )
                if actions:
                    interrupted = True
                    # 先把工具卡状态落库，再发 action_required；
                    # 否则客户端可能在第一个流结束前就发起 resume，读不到 pending 状态。
                    assistant_message.tool_calls = tool_calls or None
                    assistant_message.content = "".join(text_parts).strip()
                    assistant_message.reasoning = "".join(reasoning_parts).strip() or None
                    await self.db.commit()
                    yield _sse(
                        "action_required",
                        {
                            "message_id": assistant_message.id,
                            "run_id": run.id,
                            "actions": actions,
                        },
                    )
                continue

            for node, update in chunk.items():
                if node == "model" and isinstance(update, dict):
                    for message in update.get("messages", []):
                        if not isinstance(message, AIMessage):
                            continue
                        final_ai = message
                        usage = message.usage_metadata or {}
                        prompt_tokens += int(usage.get("input_tokens", 0) or 0)
                        completion_tokens += int(usage.get("output_tokens", 0) or 0)
                        for call in message.tool_calls or []:
                            item = {
                                "id": call.get("id"),
                                "name": call.get("name"),
                                "args": call.get("args") or {},
                                "result": None,
                                "status": "running",
                            }
                            tool_calls.append(item)
                            if item["id"]:
                                tool_call_by_id[item["id"]] = item
                            yield _sse(
                                "tool_start",
                                {
                                    "tool_call_id": item["id"],
                                    "name": item["name"],
                                    "arguments": item["args"],
                                },
                            )
                elif node == "tools" and isinstance(update, dict):
                    for message in update.get("messages", []):
                        if not isinstance(message, ToolMessage):
                            continue
                        call = tool_call_by_id.get(message.tool_call_id)
                        content = _text(message.content)
                        status = "error" if content.lstrip().startswith('{"error"') else "ok"
                        if call is not None:
                            call["result"] = content[:4000]
                            call["status"] = status
                        yield _sse(
                            "tool_end",
                            {
                                "tool_call_id": message.tool_call_id,
                                "status": status,
                                "summary": content[:800],
                            },
                        )

        if interrupted:
            # tool_calls 已在发出 action_required 前落库；这里不要再次覆盖，
            # 否则会覆盖 resume 写入的 approved/rejected 状态。
            assistant_message.content = "".join(text_parts).strip()
            assistant_message.reasoning = "".join(reasoning_parts).strip() or None
            conversation.memory_context_hash = memory_hash
            await self.db.commit()
            await self.db.refresh(assistant_message)
            await self.db.refresh(run)
            return

        content = "".join(text_parts).strip()
        if not content and final_ai is not None:
            content = _text(final_ai.content)

        total_tokens = prompt_tokens + completion_tokens
        points, deducted, unpaid, balance = 0, 0, 0, self.user.ai_points_balance
        if total_tokens > 0:
            points, deducted, unpaid, balance = await self._charge(
                run=run,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )

        assistant_message.content = content
        assistant_message.reasoning = "".join(reasoning_parts).strip() or None
        assistant_message.tool_calls = tool_calls or None
        assistant_message.status = MessageStatus.completed.value
        assistant_message.prompt_tokens = prompt_tokens
        assistant_message.completion_tokens = completion_tokens
        assistant_message.points = deducted
        run.status = RunStatus.completed.value
        run.finished_at = _now()
        conversation.memory_context_hash = memory_hash
        await self.db.commit()
        await self.db.refresh(assistant_message)

        if total_tokens > 0:
            yield _sse(
                "usage",
                {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "points": points,
                    "deducted": deducted,
                    "unpaid_points": unpaid,
                    "balance": balance,
                },
            )
        yield _sse(
            "message_end",
            {"message_id": assistant_message.id, "status": "completed"},
        )
        yield _sse("done", {})

    async def send_message(
        self, conversation_id: int, content: str
    ) -> AsyncIterator[dict[str, str]]:
        conversation = await get_conversation(self.db, self.user.id, conversation_id)
        await self._ensure_points()
        _, assistant_message, run = await self._prepare(conversation, content)
        yield _sse(
            "message_start",
            {
                "message_id": assistant_message.id,
                "conversation_id": conversation.id,
                "run_id": run.id,
            },
        )
        try:
            async for event in self._run_stream(
                conversation=conversation,
                assistant_message=assistant_message,
                run=run,
                graph_input={
                    "messages": [{"role": "user", "content": content}]
                },
            ):
                yield event
        except Exception as exc:
            assistant_message.status = MessageStatus.failed.value
            run.status = RunStatus.failed.value
            run.finished_at = _now()
            run.error = str(exc)[:2000]
            await self.db.commit()
            yield _sse(
                "error",
                {
                    "code": "AGENT_ERROR",
                    "message": str(exc)[:500] or "Agent 执行失败",
                },
            )
            yield _sse("done", {})

    async def _mark_confirmation_tools(
        self,
        conversation_id: int,
        confirmations: list[Confirmation],
        decisions: dict[str, str],
    ) -> None:
        messages = (
            await self.db.scalars(
                select(Message).where(
                    Message.conversation_id == conversation_id,
                    Message.role == MessageRole.assistant.value,
                )
            )
        ).all()
        status_map = {
            "approve": "approved",
            "respond": "answered",
            "reject": "rejected",
        }
        for confirmation in confirmations:
            decision = decisions.get(confirmation.id, "reject")
            for message in messages:
                if not message.tool_calls:
                    continue
                changed = False
                for call in message.tool_calls:
                    if (
                        call.get("status") == "pending_confirmation"
                        and call.get("name") == confirmation.tool_name
                        and call.get("args") == confirmation.arguments
                    ):
                        call["status"] = status_map.get(decision, "rejected")
                        changed = True
                if changed:
                    message.tool_calls = list(message.tool_calls)
                    flag_modified(message, "tool_calls")
        await self.db.commit()

    async def resume(
        self,
        conversation_id: int,
        decision_items: list[ResumeDecisionIn],
    ) -> AsyncIterator[dict[str, str]]:
        if not decision_items:
            raise AppError(422, "VALIDATION_ERROR", "缺少确认决策")

        conversation = await get_conversation(self.db, self.user.id, conversation_id)
        ids = [item.confirmation_id for item in decision_items]
        confirmations = (
            await self.db.scalars(
                select(Confirmation)
                .where(
                    Confirmation.id.in_(ids),
                    Confirmation.run_id.in_(
                        select(Run.id).where(
                            Run.conversation_id == conversation.id
                        )
                    ),
                )
                .order_by(Confirmation.action_index, Confirmation.created_at)
            )
        ).all()
        if len(confirmations) != len(set(ids)):
            raise AppError(404, "NOT_FOUND", "确认单不存在或不属于当前会话")
        if any(
            item.status != ConfirmationStatus.pending.value
            for item in confirmations
        ):
            raise AppError(409, "CONFLICT", "确认单已处理")

        run_ids = {item.run_id for item in confirmations}
        if len(run_ids) != 1:
            raise AppError(409, "CONFLICT", "确认单不属于同一批次")
        run = await self.db.get(Run, next(iter(run_ids)))
        if not run:
            raise AppError(404, "NOT_FOUND", "运行记录不存在")

        pending_count = (
            await self.db.scalar(
                select(func.count())
                .select_from(Confirmation)
                .where(
                    Confirmation.run_id == run.id,
                    Confirmation.status == ConfirmationStatus.pending.value,
                )
            )
            or 0
        )
        if pending_count != len(confirmations):
            raise AppError(
                409,
                "CONFLICT",
                "该批次还有未提交的确认项，请一次性确认全部操作",
            )
        if any(
            item.created_at
            < _now() - timedelta(minutes=CONFIRMATION_TTL_MINUTES)
            for item in confirmations
        ):
            for item in confirmations:
                item.status = ConfirmationStatus.expired.value
            await self.db.commit()
            raise AppError(409, "CONFLICT", "确认单已过期，请重新发起")

        decision_by_id = {
            item.confirmation_id: item.decision for item in decision_items
        }
        for confirmation in confirmations:
            decision = decision_by_id[confirmation.id]
            confirmation.status = (
                ConfirmationStatus.approved.value
                if decision == "approve"
                else ConfirmationStatus.answered.value
                if decision == "respond"
                else ConfirmationStatus.rejected.value
            )
            confirmation.decision_note = next(
                (item.note for item in decision_items if item.confirmation_id == confirmation.id),
                None,
            )
            confirmation.decided_at = _now()

        run.status = RunStatus.running.value
        await self._mark_confirmation_tools(
            conversation.id, confirmations, decision_by_id
        )

        assistant_message = Message(
            conversation_id=conversation.id,
            role=MessageRole.assistant.value,
            content="",
            status=MessageStatus.streaming.value,
            model=settings.deepseek_model,
        )
        self.db.add(assistant_message)
        await self.db.commit()
        await self.db.refresh(assistant_message)

        yield _sse(
            "message_start",
            {
                "message_id": assistant_message.id,
                "conversation_id": conversation.id,
                "run_id": run.id,
            },
        )

        resume_decisions: list[dict[str, Any]] = []
        for confirmation in confirmations:
            item = next(
                (
                    candidate
                    for candidate in decision_items
                    if candidate.confirmation_id == confirmation.id
                ),
                None,
            )
            decision = item.decision if item else "reject"
            resume_decision: dict[str, Any] = {"type": decision}
            if decision == "respond":
                resume_decision["message"] = (item.message or "{}") if item else "{}"
            elif decision == "reject":
                resume_decision["message"] = (
                    item.note if item and item.note else "用户取消"
                )
            resume_decisions.append(resume_decision)

        try:
            async for event in self._run_stream(
                conversation=conversation,
                assistant_message=assistant_message,
                run=run,
                graph_input=Command(resume={"decisions": resume_decisions}),
            ):
                yield event
        except Exception as exc:
            assistant_message.status = MessageStatus.failed.value
            run.status = RunStatus.failed.value
            run.finished_at = _now()
            run.error = str(exc)[:2000]
            await self.db.commit()
            yield _sse("error", {"code": "AGENT_ERROR", "message": str(exc)[:500]})
            yield _sse("done", {})
