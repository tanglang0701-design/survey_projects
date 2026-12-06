from __future__ import annotations

from typing import Any

from app.services.main_api import main_api


class SurveyClient:
    """主站 REST 的薄客户端；权限和业务规则仍由主站负责。"""

    def __init__(self, access_token: str) -> None:
        self.access_token = access_token

    async def list_surveys(
        self,
        *,
        keyword: str | None = None,
        type_: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if keyword:
            params["keyword"] = keyword
        if type_:
            params["type"] = type_
        if status:
            params["status"] = status
        return await main_api.request_user(
            "GET", "/api/surveys", self.access_token, params=params
        )

    async def get_survey(self, survey_id: int) -> dict[str, Any]:
        return await main_api.request_user(
            "GET", f"/api/surveys/{survey_id}", self.access_token
        )

    async def create_survey(
        self,
        *,
        title: str,
        description: str = "",
        questions: list[dict[str, Any]] | None = None,
        closes_at: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "type": "normal",
            "title": title,
            "description": description,
        }
        if closes_at:
            payload["closes_at"] = closes_at
        survey = await main_api.request_user(
            "POST", "/api/surveys", self.access_token, json=payload
        )
        survey_id = survey["id"]
        if questions:
            return await main_api.request_user(
                "PUT",
                f"/api/surveys/{survey_id}",
                self.access_token,
                json={"questions": questions},
            )
        return survey

    async def update_survey(
        self, survey_id: int, payload: dict[str, Any]
    ) -> dict[str, Any]:
        return await main_api.request_user(
            "PUT", f"/api/surveys/{survey_id}", self.access_token, json=payload
        )

    async def publish_survey(self, survey_id: int) -> dict[str, Any]:
        return await main_api.request_user(
            "POST", f"/api/surveys/{survey_id}/publish", self.access_token
        )

    async def close_survey(self, survey_id: int) -> dict[str, Any]:
        return await main_api.request_user(
            "POST", f"/api/surveys/{survey_id}/close", self.access_token
        )

    async def get_stats(self, survey_id: int) -> dict[str, Any]:
        return await main_api.request_user(
            "GET", f"/api/surveys/{survey_id}/stats", self.access_token
        )

    async def cross_tabulate(
        self, survey_id: int, row_question_id: int, col_question_id: int
    ) -> dict[str, Any]:
        return await main_api.request_user(
            "GET",
            f"/api/surveys/{survey_id}/cross-tab",
            self.access_token,
            params={
                "row_question_id": row_question_id,
                "col_question_id": col_question_id,
            },
        )

    async def list_text_answers(
        self,
        survey_id: int,
        question_id: int,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        return await main_api.request_user(
            "GET",
            f"/api/surveys/{survey_id}/questions/{question_id}/answers",
            self.access_token,
            params={"page": page, "page_size": page_size},
        )

    async def list_responses(
        self,
        survey_id: int,
        *,
        page: int = 1,
        page_size: int = 20,
        include_text: bool = True,
        anonymize: bool = True,
    ) -> dict[str, Any]:
        return await main_api.request_user(
            "GET",
            f"/api/surveys/{survey_id}/responses",
            self.access_token,
            params={
                "page": page,
                "page_size": page_size,
                "include_text": str(include_text).lower(),
                "anonymize": str(anonymize).lower(),
            },
        )

    async def export_link(
        self, survey_id: int, fmt: str = "csv"
    ) -> dict[str, Any]:
        return await main_api.request_user(
            "POST",
            f"/api/surveys/{survey_id}/export-links",
            self.access_token,
            json={"format": fmt},
        )

    async def get_webpage_html(self, survey_id: int) -> dict[str, Any]:
        survey = await self.get_survey(survey_id)
        return {
            "survey_id": survey["id"],
            "title": survey["title"],
            "status": survey["status"],
            "html_content": survey.get("html_content") or "",
            "public_url": survey.get("public_url"),
        }

    async def create_webpage(
        self,
        *,
        title: str,
        description: str = "",
        html_content: str,
        closes_at: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "type": "webpage",
            "title": title,
            "description": description,
            "html_content": html_content,
        }
        if closes_at:
            payload["closes_at"] = closes_at
        return await main_api.request_user(
            "POST", "/api/surveys", self.access_token, json=payload
        )

    async def get_report_data(
        self,
        survey_id: int,
        *,
        cross_tabs: list[dict[str, int]] | None = None,
        text_limit_per_question: int = 50,
    ) -> dict[str, Any]:
        survey = await self.get_survey(survey_id)
        stats = await self.get_stats(survey_id)
        text_answers: dict[str, Any] = {}
        for question in survey.get("questions", []):
            if question.get("type") == "text":
                text_answers[str(question["id"])] = await self.list_text_answers(
                    survey_id,
                    question["id"],
                    page=1,
                    page_size=min(max(text_limit_per_question, 1), 100),
                )
        cross_results: list[dict[str, Any]] = []
        for item in cross_tabs or []:
            cross_results.append(
                await self.cross_tabulate(
                    survey_id,
                    int(item["row_question_id"]),
                    int(item["col_question_id"]),
                )
            )
        return {
            "survey": survey,
            "stats": stats,
            "cross_tabs": cross_results,
            "text_answers": text_answers,
        }
