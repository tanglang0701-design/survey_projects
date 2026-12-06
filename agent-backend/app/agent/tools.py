from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import tool

from app.api.deps import CurrentUser
from app.core.db import AsyncSessionLocal
from app.core.errors import AppError, ToolError
from app.services import artifact_service, memory_service
from app.services.survey_client import SurveyClient

GUIDES = {
    "usage": """
问卷平台操作规则：
- 创建普通问卷：先确认标题、说明、题目和选项，再创建草稿；发布前必须让用户确认。
- 网页类型：只保存单文件 HTML，用于展示/跳转，不收集答卷。
- 发布后不能修改题目结构，只能改标题/说明/设置；关闭后不能提交。
- 不提供删除；需要删除请引导用户到主站。

题目 JSON 结构（必须严格遵守，不要用 single/multi/radio 等简写）：
{"type":"single_choice","title":"题干","required":true,"options":[{"label":"选项A"},{"label":"选项B"}]}
{"type":"multiple_choice","title":"题干","required":false,"settings":{"min_selected":1,"max_selected":3},"options":[{"label":"选项A"}]}
{"type":"rating","title":"题干","required":true,"settings":{"max":5,"min_label":"非常不满意","max_label":"非常满意"}}
{"type":"text","title":"题干","required":false,"settings":{"multiline":true,"max_length":200}}

设置项必须放在 settings 里；不要传 id、sort_order、max_select 等额外字段。
需要用户做多项选择时，用 ask_user_questions，不要在正文里罗列 A/B/C。
""".strip(),
    "webpage": """
网页生成规范：
- 必须是单个完整 HTML，可直接打开；不依赖构建工具。
- JS/CSS 优先使用阿里云 CDN（g.alicdn.com）+ 固定版本，禁止 @latest 和 http。
- 在无 same-origin 的沙箱中运行：禁止依赖 Cookie、localStorage、父页面。
- 只做展示/跳转，不包含提交到平台的数据表单。
- 发布前让用户预览；发布后仍可修改 HTML。
""".strip(),
    "report": """
AI 报告规范：
- 固定 7 节：执行摘要、样本与方法、关键指标、分题洞察、交叉分析、开放题主题、结论与建议。
- 必须写明样本量、时间范围、文本抽样方式、多选题口径、交叉分析口径和局限性。
- 只写数据支持的结论；不编造原因；不复制可识别个人身份的长段原文。
""".strip(),
}


def _json_limit(value: Any, max_chars: int = 12000) -> Any:
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text) <= max_chars:
        return value
    return text[:max_chars] + "\n…（结果过长，已截断；完整内容可导出）"


def _tool_error(exc: Exception) -> ToolError:
    if isinstance(exc, AppError):
        return ToolError(f"{exc.message}（{exc.code}）")
    return ToolError(str(exc))


def _error_result(exc: Exception) -> dict[str, Any]:
    if isinstance(exc, AppError):
        return {"error": exc.message, "code": exc.code}
    return {"error": str(exc), "code": "TOOL_ERROR"}


_TYPE_MAP = {
    "single": "single_choice",
    "single_choice": "single_choice",
    "single-select": "single_choice",
    "radio": "single_choice",
    "单选题": "single_choice",
    "multi": "multiple_choice",
    "multiple": "multiple_choice",
    "multiple_choice": "multiple_choice",
    "multi-select": "multiple_choice",
    "checkbox": "multiple_choice",
    "多选题": "multiple_choice",
    "rating": "rating",
    "score": "rating",
    "评分": "rating",
    "评分题": "rating",
    "text": "text",
    "textarea": "text",
    "open": "text",
    "open_text": "text",
    "填空": "text",
    "填空题": "text",
}


def _as_int(value: Any, default: int | None) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _normalize_questions(value: Any) -> list[dict[str, Any]] | None:
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        try:
            value = json.loads(text)
        except json.JSONDecodeError:
            value = [
                json.loads(line)
                for line in text.splitlines()
                if line.strip()
            ]
    if not isinstance(value, list):
        return None

    questions: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        raw_settings = item.get("settings") if isinstance(item.get("settings"), dict) else {}
        raw_type = str(item.get("type") or "").strip()
        qtype = _TYPE_MAP.get(raw_type.lower(), raw_type)
        if qtype not in {"single_choice", "multiple_choice", "text", "rating"}:
            qtype = "single_choice"

        title = str(
            item.get("title")
            or item.get("question")
            or item.get("text")
            or ""
        ).strip()
        description = str(item.get("description") or item.get("desc") or "").strip()
        required = bool(item.get("required", False))
        options: list[dict[str, str]] = []
        raw_options = item.get("options")
        if isinstance(raw_options, list):
            for option in raw_options:
                if isinstance(option, str):
                    label = option.strip()
                elif isinstance(option, dict):
                    label = str(
                        option.get("label")
                        or option.get("value")
                        or option.get("text")
                        or ""
                    ).strip()
                else:
                    label = ""
                if label:
                    options.append({"label": label})

        settings: dict[str, Any] = {}
        if qtype == "rating":
            max_value = _as_int(
                raw_settings.get("max")
                or item.get("max")
                or item.get("max_score"),
                5,
            )
            settings = {
                "max": min(max(max_value or 5, 2), 10),
                "min_label": str(
                    raw_settings.get("min_label") or item.get("min_label") or ""
                )[:50],
                "max_label": str(
                    raw_settings.get("max_label") or item.get("max_label") or ""
                )[:50],
            }
        elif qtype == "multiple_choice":
            min_selected = _as_int(
                raw_settings.get("min_selected")
                or raw_settings.get("min_select")
                or item.get("min_selected")
                or item.get("min_select"),
                1,
            )
            max_selected = _as_int(
                raw_settings.get("max_selected")
                or raw_settings.get("max_select")
                or item.get("max_selected")
                or item.get("max_select"),
                None,
            )
            min_selected = max(1 if required else 0, min_selected or 0)
            if max_selected is not None:
                max_selected = max(min_selected, min(max_selected, 50))
            settings = {
                "min_selected": min_selected,
                "max_selected": max_selected,
            }
        elif qtype == "text":
            settings = {
                "multiline": bool(
                    raw_settings.get("multiline")
                    or item.get("multiline")
                    or "建议" in title
                    or "意见" in title
                ),
                "max_length": min(
                    max(
                        _as_int(
                            raw_settings.get("max_length")
                            or item.get("max_length"),
                            200,
                        )
                        or 200,
                        1,
                    ),
                    5000,
                ),
                "placeholder": str(
                    raw_settings.get("placeholder")
                    or item.get("placeholder")
                    or ""
                )[:200],
            }

        question: dict[str, Any] = {
            "type": qtype,
            "title": title[:500],
            "description": description[:1000],
            "required": required,
            "settings": settings,
        }
        if qtype in {"single_choice", "multiple_choice"}:
            question["options"] = options
        questions.append(question)
    return questions


def build_survey_tools(
    user: CurrentUser,
    conversation_id: int,
    *,
    search_help_fn=None,
) -> list:
    client = SurveyClient(user.access_token)
    current_conversation_id = conversation_id

    @tool
    async def get_me() -> dict[str, Any]:
        """返回当前登录用户、AI 点数余额和角色。"""
        return {
            "id": user.id,
            "username": user.username,
            "display_name": user.display_name,
            "role": user.role,
            "ai_points_balance": user.ai_points_balance,
        }

    @tool
    async def list_surveys(
        keyword: str | None = None,
        type: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """列出当前用户的问卷/网页。type 可选 normal/webpage，status 可选 draft/published/closed。"""
        try:
            return _json_limit(
                await client.list_surveys(
                    keyword=keyword,
                    type_=type,
                    status=status,
                    page=page,
                    page_size=page_size,
                )
            )
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def get_survey(survey_id: int) -> dict[str, Any]:
        """查看一份问卷/网页的详情、题目、状态和公开链接。"""
        try:
            return _json_limit(await client.get_survey(survey_id))
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def create_survey(
        title: str,
        description: str = "",
        questions: list[dict[str, Any]] | str | None = None,
        closes_at: str | None = None,
    ) -> dict[str, Any]:
        """创建普通问卷草稿。questions 支持 JSON 数组或 JSONL；创建前先和用户确认标题与题目。"""
        try:
            return _json_limit(
                await client.create_survey(
                    title=title,
                    description=description,
                    questions=_normalize_questions(questions),
                    closes_at=closes_at,
                )
            )
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def update_survey(
        survey_id: int,
        title: str | None = None,
        description: str | None = None,
        questions: list[dict[str, Any]] | str | None = None,
        settings: dict[str, Any] | None = None,
        closes_at: str | None = None,
    ) -> dict[str, Any]:
        """修改草稿问卷的标题、说明、题目或设置；发布后的题目结构不能改。"""
        payload: dict[str, Any] = {}
        if title is not None:
            payload["title"] = title
        if description is not None:
            payload["description"] = description
        if questions is not None:
            payload["questions"] = _normalize_questions(questions)
        if settings is not None:
            payload["settings"] = settings
        if closes_at is not None:
            payload["closes_at"] = closes_at
        try:
            return _json_limit(await client.update_survey(survey_id, payload))
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def update_live_survey(
        survey_id: int,
        title: str | None = None,
        description: str | None = None,
        html_content: str | None = None,
        settings: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """修改已发布内容（标题/说明/网页 HTML/设置）；此操作需要用户确认。"""
        payload: dict[str, Any] = {}
        if title is not None:
            payload["title"] = title
        if description is not None:
            payload["description"] = description
        if html_content is not None:
            payload["html_content"] = html_content
        if settings is not None:
            payload["settings"] = settings
        try:
            return _json_limit(await client.update_survey(survey_id, payload))
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def publish_survey(survey_id: int) -> dict[str, Any]:
        """发布问卷/网页；发布后题目不可修改。此操作需要用户确认。"""
        try:
            return _json_limit(await client.publish_survey(survey_id))
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def close_survey(survey_id: int) -> dict[str, Any]:
        """关闭问卷/网页；关闭后不能继续提交。此操作需要用户确认。"""
        try:
            return _json_limit(await client.close_survey(survey_id))
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def get_stats(survey_id: int) -> dict[str, Any]:
        """获取问卷分题统计（样本量、选项分布、评分均值等）。"""
        try:
            return _json_limit(await client.get_stats(survey_id))
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def cross_tabulate(
        survey_id: int, row_question_id: int, col_question_id: int
    ) -> dict[str, Any]:
        """对两道选择题做交叉分析。"""
        try:
            return _json_limit(
                await client.cross_tabulate(
                    survey_id, row_question_id, col_question_id
                )
            )
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def list_text_answers(
        survey_id: int,
        question_id: int,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """分页查看开放题的文本答案（默认抽样）。"""
        try:
            return _json_limit(
                await client.list_text_answers(
                    survey_id, question_id, page=page, page_size=page_size
                )
            )
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def list_responses(
        survey_id: int,
        page: int = 1,
        page_size: int = 20,
        include_text: bool = True,
        anonymize: bool = True,
    ) -> dict[str, Any]:
        """分页查看原始答卷；默认匿名、包含文本。"""
        try:
            return _json_limit(
                await client.list_responses(
                    survey_id,
                    page=page,
                    page_size=page_size,
                    include_text=include_text,
                    anonymize=anonymize,
                )
            )
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def export_responses(survey_id: int, format: str = "csv") -> dict[str, Any]:
        """生成 CSV/XLSX 全量导出短期下载链接。format 可选 csv/xlsx。"""
        try:
            return await client.export_link(survey_id, format)
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def get_webpage_html(survey_id: int) -> dict[str, Any]:
        """读取网页类型的 HTML 和公开链接。"""
        try:
            return _json_limit(await client.get_webpage_html(survey_id))
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def create_webpage(
        title: str,
        html_content: str,
        description: str = "",
        closes_at: str | None = None,
    ) -> dict[str, Any]:
        """创建网页草稿；html_content 必须是单个完整 HTML。创建前先确认用途和风格。"""
        try:
            return _json_limit(
                await client.create_webpage(
                    title=title,
                    description=description,
                    html_content=html_content,
                    closes_at=closes_at,
                )
            )
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def get_report_data(
        survey_id: int,
        cross_tabs: list[dict[str, int]] | None = None,
        text_limit_per_question: int = 50,
    ) -> dict[str, Any]:
        """一次获取报告所需数据：问卷信息、统计、交叉表、抽样文本。"""
        try:
            return _json_limit(
                await client.get_report_data(
                    survey_id,
                    cross_tabs=cross_tabs,
                    text_limit_per_question=text_limit_per_question,
                ),
                max_chars=24000,
            )
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def get_guide(name: str = "usage") -> str:
        """返回操作规范：usage（通用）、webpage（网页）、report（报告）。"""
        return GUIDES.get(name, GUIDES["usage"])

    @tool
    async def search_help(query: str, top_k: int = 5, scope: str = "all") -> dict[str, Any]:
        """检索平台帮助手册；scope 可选 survey/webpage/report/account/billing/all。"""
        if search_help_fn is None:
            return {
                "query": query,
                "scope": scope,
                "items": [],
                "note": "帮助知识库尚未初始化，请直接根据平台规则回答或提示用户查看帮助中心。",
            }
        try:
            return await search_help_fn(query=query, top_k=top_k, scope=scope)
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def ask_user_questions(questions: list[dict[str, Any]]) -> dict[str, Any]:
        """当需要用户在多个方案/选项之间做选择时调用，前端会展示选择面板。

        questions 格式：
        [{"id":"q1","title":"事项一","options":[{"label":"A","description":"可选说明"}],"multi_select":false}]
        不要在普通文本里罗列 A/B/C 让用户回复；需要结构化选择时用这个工具。
        """
        return {"status": "waiting_for_user_selection"}

    @tool
    async def save_artifact(
        name: str,
        content: str,
        content_type: str = "text/plain",
        survey_id: int | None = None,
    ) -> dict[str, Any]:
        """保存中间结果/报告草稿等文本工件，返回 artifact_id。"""
        try:
            async with AsyncSessionLocal() as db:
                row = await artifact_service.save_artifact(
                    db,
                    user.id,
                    current_conversation_id,
                    name=name,
                    content=content.encode("utf-8"),
                    content_type=content_type,
                    survey_id=survey_id,
                )
                return artifact_service.artifact_out(row)
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def read_artifact(
        artifact_id: str, offset: int = 0, limit: int = 8000
    ) -> dict[str, Any]:
        """按需读取工件片段；limit 为字符数。"""
        try:
            async with AsyncSessionLocal() as db:
                row = await artifact_service.get_artifact(db, user.id, artifact_id)
                data = artifact_service.read_artifact(
                    row, offset=offset, limit=limit
                )
                return {
                    "id": row.id,
                    "name": row.name,
                    "content_type": row.content_type,
                    "offset": offset,
                    "content": data.decode("utf-8", errors="replace"),
                }
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def list_artifacts(conversation_id: int | None = None) -> dict[str, Any]:
        """列出当前会话（或指定会话）的工件。"""
        try:
            target = conversation_id or current_conversation_id
            async with AsyncSessionLocal() as db:
                rows = await artifact_service.list_artifacts(
                    db, user.id, target
                )
                return {
                    "items": [artifact_service.artifact_out(row) for row in rows],
                    "total": len(rows),
                }
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def save_memory(
        key: str, value: str, category: str = "preference"
    ) -> dict[str, Any]:
        """保存用户明确要求记住的偏好；只在用户说“记住/以后都这样”时调用。"""
        try:
            async with AsyncSessionLocal() as db:
                row = await memory_service.upsert_memory(
                    db,
                    user.id,
                    key=key,
                    value=value,
                    category=category,
                    source_conversation_id=current_conversation_id,
                )
                return memory_service.memory_out(row)
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def list_memories() -> dict[str, Any]:
        """列出当前用户保存的长期记忆。"""
        try:
            async with AsyncSessionLocal() as db:
                rows = await memory_service.list_memories(db, user.id)
                return {
                    "items": [memory_service.memory_out(row) for row in rows],
                    "total": len(rows),
                }
        except Exception as exc:
            return _error_result(exc)

    @tool
    async def forget_memory(key: str) -> dict[str, Any]:
        """删除一条长期记忆；key 不存在时返回 deleted=false。"""
        try:
            async with AsyncSessionLocal() as db:
                row = await memory_service.get_memory_by_key(db, user.id, key)
                if not row:
                    return {"deleted": False, "key": key}
                await memory_service.delete_memory(db, user.id, row.id)
                return {"deleted": True, "key": key}
        except Exception as exc:
            return _error_result(exc)

    return [
        get_me,
        list_surveys,
        get_survey,
        create_survey,
        update_survey,
        update_live_survey,
        publish_survey,
        close_survey,
        get_stats,
        cross_tabulate,
        list_text_answers,
        list_responses,
        export_responses,
        get_webpage_html,
        create_webpage,
        get_report_data,
        get_guide,
        search_help,
        ask_user_questions,
        save_artifact,
        read_artifact,
        list_artifacts,
        save_memory,
        list_memories,
        forget_memory,
    ]
