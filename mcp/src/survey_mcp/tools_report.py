from datetime import datetime, timezone

from mcp.server.fastmcp import Context, FastMCP

from survey_mcp.auth import ToolError
from survey_mcp.client import api_request
from survey_mcp.sampling import evenly_sample

MAX_TEXT_FETCH = 2000
TEXT_PAGE_SIZE = 100
MAX_CROSS_TABS = 5
MAX_TEXT_LIMIT = 200


async def _collect_text_sample(
    ctx: Context,
    survey_id: int,
    question_id: int,
    title: str,
    limit: int,
) -> tuple[dict, bool, bool]:
    endpoint = f"/api/surveys/{survey_id}/questions/{question_id}/answers"
    first = await api_request(
        ctx,
        "GET",
        endpoint,
        params={"page": 1, "page_size": TEXT_PAGE_SIZE},
    )
    total = int(first.get("total", 0))
    items = list(first.get("items") or [])

    fetch_total = min(total, MAX_TEXT_FETCH)
    pages = (fetch_total + TEXT_PAGE_SIZE - 1) // TEXT_PAGE_SIZE
    for page in range(2, pages + 1):
        if len(items) >= fetch_total:
            break
        data = await api_request(
            ctx,
            "GET",
            endpoint,
            params={"page": page, "page_size": TEXT_PAGE_SIZE},
        )
        items.extend(data.get("items") or [])

    items = items[:fetch_total]
    sampled = evenly_sample(items, limit)
    truncated = total > MAX_TEXT_FETCH
    sampled_flag = len(sampled) < total

    sample = {
        "question_id": question_id,
        "title": title,
        "total": total,
        "sampled_count": len(sampled),
        "sampling": "deterministic_even" if sampled_flag else "full",
        "truncated": truncated,
        "items": [
            {
                "text_value": item.get("text_value", ""),
                "submitted_at": item.get("submitted_at"),
            }
            for item in sampled
        ],
    }
    return sample, sampled_flag, truncated


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def get_report_data(
        ctx: Context,
        survey_id: int,
        text_limit_per_question: int = 50,
        include_text: bool = True,
        anonymize: bool = True,
        cross_tabs: list[dict] | None = None,
    ) -> dict:
        """一次获取生成 AI 报告所需的数据集：
        统计汇总 + 可选交叉分析 + 抽样后的文本答案。

        生成报告前先调用 get_report_guide。
        text_limit_per_question 默认 50，最大 200。
        cross_tabs 每项为 {"row_question_id": 1, "col_question_id": 2}，最多 5 组。
        文本为等距抽样，meta.notes 会说明口径；不要把结果当作全量原始数据。
        """
        detail = await api_request(ctx, "GET", f"/api/surveys/{survey_id}")
        if detail.get("type") != "normal":
            raise ToolError("AI 报告目前只支持普通问卷")

        stats = await api_request(
            ctx, "GET", f"/api/surveys/{survey_id}/stats"
        )
        question_map = {
            question["id"]: question
            for question in (detail.get("questions") or [])
        }

        notes: list[str] = []
        has_rating = False
        for item in stats.get("questions") or []:
            if item.get("type") != "rating":
                continue
            has_rating = True
            max_value = int(
                (question_map.get(item["id"], {}).get("settings") or {}).get(
                    "max", 5
                )
            )
            distribution = {
                int(entry["value"]): entry["count"]
                for entry in (item.get("distribution") or [])
            }
            item["distribution"] = [
                {"value": value, "count": distribution.get(value, 0)}
                for value in range(1, max_value + 1)
            ]

        limit = min(max(int(text_limit_per_question), 1), MAX_TEXT_LIMIT)
        text_samples: list[dict] = []
        sampled_any = False
        truncated_any = False
        if include_text:
            for item in stats.get("questions") or []:
                if item.get("type") != "text":
                    continue
                sample, sampled, truncated = await _collect_text_sample(
                    ctx,
                    survey_id,
                    int(item["id"]),
                    str(item.get("title", "")),
                    limit,
                )
                text_samples.append(sample)
                sampled_any = sampled_any or sampled
                truncated_any = truncated_any or truncated

        cross_results: list[dict] = []
        for spec in (cross_tabs or [])[:MAX_CROSS_TABS]:
            row_question_id = spec.get("row_question_id")
            col_question_id = spec.get("col_question_id")
            if not row_question_id or not col_question_id:
                notes.append("交叉分析跳过：缺少 row_question_id 或 col_question_id")
                continue
            try:
                result = await api_request(
                    ctx,
                    "GET",
                    f"/api/surveys/{survey_id}/cross-tab",
                    params={
                        "row_question_id": row_question_id,
                        "col_question_id": col_question_id,
                    },
                )
                cross_results.append(result)
            except ToolError as exc:
                notes.append(f"交叉分析跳过：{exc}")

        if sampled_any:
            notes.append("文本答案为等距抽样，非全量")
        if truncated_any:
            notes.append(
                f"单题文本最多取最近 {MAX_TEXT_FETCH} 条参与抽样"
            )
        if has_rating:
            notes.append("评分分布已补齐 1–max 分，未出现的分值为 0")
        if cross_results:
            notes.append("交叉分析只统计同时作答两题的答卷")

        survey = stats.get("survey") or {}
        return {
            "survey": survey,
            "stats": {"questions": stats.get("questions") or []},
            "cross_tabs": cross_results,
            "text_samples": text_samples,
            "meta": {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "response_count": survey.get("response_count", 0),
                "data_complete": not (sampled_any or truncated_any),
                "anonymized": anonymize,
                "notes": notes,
            },
        }
