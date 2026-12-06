from __future__ import annotations

from typing import Any

import httpx

from app.core.config import settings
from app.core.errors import AppError


def _detail_text(payload: Any) -> str:
    if isinstance(payload, dict):
        detail = payload.get("detail", payload.get("message", payload))
    else:
        detail = payload
    if isinstance(detail, list):
        return "；".join(str(item.get("msg", item)) if isinstance(item, dict) else str(item) for item in detail)
    return str(detail)


class MainAPI:
    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or settings.survey_api_base_url).rstrip("/")

    async def _request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        try:
            async with httpx.AsyncClient(
                timeout=timeout or settings.request_timeout_seconds,
                trust_env=False,
            ) as client:
                response = await client.request(method, url, headers=headers, json=json, params=params)
        except httpx.HTTPError as exc:
            raise AppError(502, "MAIN_API_UNAVAILABLE", "主站服务暂时不可用", str(exc)) from exc

        if response.status_code >= 400:
            try:
                payload = response.json()
            except ValueError:
                payload = response.text
            message = _detail_text(payload)
            code = "MAIN_API_ERROR"
            if response.status_code == 401:
                code = "sso_required"
            elif response.status_code == 403:
                code = "FORBIDDEN"
            elif response.status_code == 404:
                code = "NOT_FOUND"
            elif response.status_code == 409:
                code = "CONFLICT"
            elif response.status_code == 422:
                code = "VALIDATION_ERROR"
            raise AppError(response.status_code, code, message)

        if response.status_code == 204 or not response.content:
            return None
        return response.json()

    async def exchange_code(self, code: str) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/api/internal/agent/exchange",
            headers={"X-Internal-Token": settings.internal_api_token},
            json={"code": code},
        )

    async def get_me(self, access_token: str) -> dict[str, Any]:
        return await self._request(
            "GET",
            "/api/auth/me",
            headers={"Authorization": f"Bearer {access_token}"},
        )

    async def consume_points(
        self,
        *,
        user_id: int,
        points: int,
        reason: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/api/internal/ai-points/consume",
            headers={"X-Internal-Token": settings.internal_api_token},
            json={
                "user_id": user_id,
                "points": points,
                "reason": reason,
                "idempotency_key": idempotency_key,
            },
        )

    async def get_points(self, user_id: int) -> dict[str, Any]:
        return await self._request(
            "GET",
            f"/api/internal/ai-points/{user_id}",
            headers={"X-Internal-Token": settings.internal_api_token},
        )

    async def request_user(
        self,
        method: str,
        path: str,
        access_token: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> Any:
        return await self._request(
            method,
            path,
            headers={"Authorization": f"Bearer {access_token}"},
            json=json,
            params=params,
            timeout=timeout,
        )


main_api = MainAPI()
