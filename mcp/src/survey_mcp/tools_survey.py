import json
from typing import Any

from mcp.server.fastmcp import Context, FastMCP

from survey_mcp.auth import ToolError
from survey_mcp.client import api_request
from survey_mcp.tools_common import summarize_survey

SETTING_KEYS = (
    "max",
    "multiline",
    "max_length",
    "placeholder",
    "min_selected",
    "max_selected",
    "min_label",
    "max_label",
)


def _option_label(option: Any) -> str:
    if isinstance(option, dict):
        return str(option.get("label", "")).strip()
    return str(option).strip()


def convert_question(raw: dict) -> dict:
    """把 AI 友好的题目结构转换成后端 API 需要的结构。"""
    question_type = raw.get("type")
    settings = {
        key: raw[key] for key in SETTING_KEYS if raw.get(key) is not None
    }

    options: list[dict] = []
    if question_type in ("single_choice", "multiple_choice"):
        options = [
            {"label": label}
            for label in (_option_label(item) for item in (raw.get("options") or []))
            if label
        ]
    if question_type == "single_choice":
        settings = {}
    if question_type in ("text", "rating"):
        options = []

    return {
        "type": question_type,
        "title": str(raw.get("title", "")),
        "description": str(raw.get("description", "")),
        "required": bool(raw.get("required", False)),
        "settings": settings,
        "options": options,
    }


def parse_questions_jsonl(text: str) -> list[dict]:
    """解析 JSONL：每行一个题目对象，忽略空行和以 # 开头的注释行。"""
    questions: list[dict] = []
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ToolError(
                f"JSONL 第 {line_number} 行不是合法 JSON：{exc.msg}"
            ) from exc
        if not isinstance(item, dict):
            raise ToolError(f"JSONL 第 {line_number} 行必须是 JSON 对象")
        questions.append(item)

    if not questions:
        raise ToolError("JSONL 中没有有效的题目")
    return questions


def resolve_questions(
    questions: list[dict] | None,
    questions_jsonl: str | None,
    *,
    required: bool,
) -> list[dict] | None:
    if questions is not None and questions_jsonl is not None:
        raise ToolError("questions 和 questions_jsonl 只能选一种，不要同时提供")
    if questions_jsonl is not None:
        return parse_questions_jsonl(questions_jsonl)
    if questions is not None:
        return questions
    if required:
        raise ToolError(
            "请提供 questions（JSON 数组）或 questions_jsonl（JSONL 文本）"
        )
    return None


def _survey_payload(
    questions: list[dict] | None,
    title: str | None,
    description: str | None,
    closes_at: str | None,
) -> dict:
    payload: dict = {}
    if title is not None:
        payload["title"] = title
    if description is not None:
        payload["description"] = description
    if closes_at is not None:
        payload["closes_at"] = closes_at
    if questions is not None:
        payload["questions"] = [convert_question(item) for item in questions]
    return payload


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def create_survey(
        ctx: Context,
        title: str,
        questions: list[dict] | None = None,
        questions_jsonl: str | None = None,
        description: str = "",
        closes_at: str | None = None,
    ) -> dict:
        """创建普通问卷草稿并写入题目。

        题目支持两种格式，二选一：
        1. questions：JSON 数组，每项是一个题目对象；
        2. questions_jsonl：JSONL 文本，每行一个题目对象，空行和 # 注释会被忽略。

        题目示例：
        {"type": "single_choice", "title": "...", "required": true,
         "options": ["A", "B"]}
        支持 single_choice、multiple_choice、text、rating。
        可选设置：max、multiline、max_length、placeholder、
        min_selected、max_selected、min_label、max_label。
        创建前必须让用户确认题目；发布需要另外调用 publish_survey。
        closes_at 必须是带时区的 ISO 8601 时间。
        """
        resolved = resolve_questions(
            questions, questions_jsonl, required=True
        )
        create_payload = {
            "type": "normal",
            "title": title,
            "description": description,
        }
        if closes_at:
            create_payload["closes_at"] = closes_at

        created = await api_request(
            ctx, "POST", "/api/surveys", json=create_payload
        )
        survey_id = created["id"]

        try:
            detail = await api_request(
                ctx,
                "PUT",
                f"/api/surveys/{survey_id}",
                json={
                    "questions": [
                        convert_question(item) for item in (resolved or [])
                    ]
                },
            )
        except ToolError as exc:
            raise ToolError(
                f"问卷草稿已创建（id={survey_id}），但题目保存失败：{exc}"
            ) from exc
        return summarize_survey(detail)

    @mcp.tool()
    async def update_survey(
        ctx: Context,
        survey_id: int,
        title: str | None = None,
        description: str | None = None,
        closes_at: str | None = None,
        questions: list[dict] | None = None,
        questions_jsonl: str | None = None,
    ) -> dict:
        """修改普通问卷草稿。

        只传需要修改的字段。题目支持 questions（JSON 数组）或
        questions_jsonl（JSONL 文本），二选一；都不传表示不改题目。
        题目只能在草稿状态修改；已发布问卷只能改标题、说明和截止时间。
        """
        resolved = resolve_questions(
            questions, questions_jsonl, required=False
        )
        payload = _survey_payload(resolved, title, description, closes_at)
        if not payload:
            return {"message": "没有需要修改的字段"}
        detail = await api_request(
            ctx, "PUT", f"/api/surveys/{survey_id}", json=payload
        )
        return summarize_survey(detail)

    @mcp.tool()
    async def get_stats(ctx: Context, survey_id: int) -> dict:
        """获取普通问卷的各题汇总统计。网页类型没有统计，会返回错误。"""
        return await api_request(
            ctx, "GET", f"/api/surveys/{survey_id}/stats"
        )

    @mcp.tool()
    async def cross_tabulate(
        ctx: Context,
        survey_id: int,
        row_question_id: int,
        col_question_id: int,
    ) -> dict:
        """对两道选择题做交叉分析，例如“性别 × 最喜欢的服务员”。

        只统计同时回答两题的答卷；多选参与时计数合计可能大于答卷数。
        评分题和填空题不支持交叉分析。
        """
        return await api_request(
            ctx,
            "GET",
            f"/api/surveys/{survey_id}/cross-tab",
            params={
                "row_question_id": row_question_id,
                "col_question_id": col_question_id,
            },
        )

    @mcp.tool()
    async def list_text_answers(
        ctx: Context,
        survey_id: int,
        question_id: int,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        """分页查看某道填空题的文本答案，按提交时间倒序。

        page_size 最大 100。文本可能包含个人信息，不要外传。
        """
        return await api_request(
            ctx,
            "GET",
            f"/api/surveys/{survey_id}/questions/{question_id}/answers",
            params={"page": page, "page_size": page_size},
        )

    @mcp.tool()
    async def list_responses(
        ctx: Context,
        survey_id: int,
        page: int = 1,
        page_size: int = 20,
        include_text: bool = True,
        anonymize: bool = True,
    ) -> dict:
        """分页查看原始答卷。

        page_size 最大 50。总量超过 500 时，优先用 get_report_data 或
        export_responses，不要逐页拉全量。原始文本可能包含个人信息。
        """
        return await api_request(
            ctx,
            "GET",
            f"/api/surveys/{survey_id}/responses",
            params={
                "page": page,
                "page_size": page_size,
                "include_text": include_text,
                "anonymize": anonymize,
            },
        )

    @mcp.tool()
    async def export_responses(
        ctx: Context,
        survey_id: int,
        file_format: str = "csv",
    ) -> dict:
        """生成普通问卷的短期下载链接（5 分钟有效）。

        file_format 可选 csv 或 xlsx。返回链接给用户下载，
        不要把文件内容读入对话。网页类型没有答卷，无法导出。
        """
        if file_format not in ("csv", "xlsx"):
            raise ToolError("file_format 只能是 csv 或 xlsx")
        return await api_request(
            ctx,
            "POST",
            f"/api/surveys/{survey_id}/export-links",
            json={"format": file_format},
        )
