from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str, detail: Any = None):
        self.status_code = status_code
        self.code = code
        self.message = message
        self.detail = detail
        super().__init__(message)


class SurveyAPIError(AppError):
    pass


class ToolError(Exception):
    """Raised by agent tools; the message is safe to show to the model/user."""


def install_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        payload: dict[str, Any] = {"code": exc.code, "message": exc.message}
        if exc.detail is not None:
            payload["detail"] = exc.detail
        return JSONResponse(status_code=exc.status_code, content=payload)

    @app.exception_handler(ToolError)
    async def _tool_error(_: Request, exc: ToolError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"code": "TOOL_ERROR", "message": str(exc)},
        )
