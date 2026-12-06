from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.responses import Response as FastAPIResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings as app_settings
from app.core.db import get_db
from app.models import Question, Survey, SurveyStatus, SurveyType
from app.schemas.public import PublicConfigOut, SubmissionIn
from app.services.export_link_service import decode_export_token
from app.services.export_service import content_disposition, export_survey
from app.services.html_service import (
    RAW_HEADERS,
    is_publicly_available,
    prepare_public_html,
)
from app.services.submit_service import submit_response
from app.utils.time import is_expired

router = APIRouter()


@router.get("/config", response_model=PublicConfigOut)
def public_config():
    return PublicConfigOut(
        allow_registration=app_settings.allow_registration,
        max_html_size=app_settings.max_html_size,
    )


@router.get("/surveys/{slug}")
def public_content(slug: str, db: Session = Depends(get_db)):
    survey = db.scalar(
        select(Survey)
        .where(Survey.slug == slug)
        .options(selectinload(Survey.questions).selectinload(Question.options))
    )
    if not survey or survey.status == SurveyStatus.draft:
        raise HTTPException(404, "内容不存在")

    if survey.status == SurveyStatus.closed or is_expired(survey.closes_at):
        return {
            "type": survey.type,
            "title": survey.title,
            "description": survey.description,
            "status": "closed",
        }

    if survey.type == SurveyType.webpage:
        return {
            "type": "webpage",
            "title": survey.title,
            "description": survey.description,
            "status": "published",
            "raw_url": f"/api/public/pages/{slug}/raw",
        }

    survey_settings = survey.settings or {}
    return {
        "type": "normal",
        "title": survey.title,
        "description": survey.description,
        "status": "published",
        "closes_at": survey.closes_at,
        "settings": {
            "thank_you_text": survey_settings.get(
                "thank_you_text", "感谢您的参与！"
            ),
            "footer_text": survey_settings.get("footer_text", ""),
        },
        "questions": [
            {
                "id": question.id,
                "type": question.type,
                "title": question.title,
                "description": question.description,
                "required": question.required,
                "settings": question.settings or {},
                "options": [
                    {
                        "id": option.id,
                        "label": option.label,
                        "sort_order": option.sort_order,
                    }
                    for option in question.options
                ],
            }
            for question in survey.questions
        ],
    }


@router.get("/pages/{slug}/raw")
def public_page_raw(slug: str, db: Session = Depends(get_db)):
    survey = db.scalar(
        select(Survey).where(
            Survey.slug == slug,
            Survey.type == SurveyType.webpage,
        )
    )
    if not survey or survey.status == SurveyStatus.draft:
        return HTMLResponse(
            "<h1>页面不存在</h1>",
            status_code=404,
            headers=RAW_HEADERS,
        )
    if not is_publicly_available(survey):
        return HTMLResponse(
            "<h1>页面已关闭</h1>",
            status_code=410,
            headers=RAW_HEADERS,
        )

    survey.view_count += 1
    db.commit()
    return HTMLResponse(
        content=prepare_public_html(survey.html_content or ""),
        headers=RAW_HEADERS,
    )


@router.get("/exports/{token}")
def download_export(token: str, db: Session = Depends(get_db)):
    payload = decode_export_token(token)
    survey = db.scalar(
        select(Survey)
        .where(Survey.id == payload["sid"])
        .options(selectinload(Survey.questions).selectinload(Question.options))
    )
    if not survey or survey.owner_id != payload["uid"]:
        raise HTTPException(404, "内容不存在")

    content, filename, media_type = export_survey(db, survey, payload["fmt"])
    return FastAPIResponse(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": content_disposition(filename)},
    )


@router.post("/surveys/{slug}/responses")
def submit(
    slug: str,
    payload: SubmissionIn,
    request: Request,
    db: Session = Depends(get_db),
):
    survey = db.scalar(
        select(Survey)
        .where(Survey.slug == slug)
        .options(selectinload(Survey.questions).selectinload(Question.options))
    )
    if not survey:
        raise HTTPException(404, "内容不存在")
    if survey.type != SurveyType.normal:
        raise HTTPException(409, "网页类型不支持提交答卷")
    if survey.status != SurveyStatus.published or is_expired(survey.closes_at):
        raise HTTPException(409, "问卷已结束")

    forwarded = request.headers.get("x-forwarded-for", "")
    ip = (
        request.headers.get("x-real-ip")
        or (forwarded.split(",")[0].strip() if forwarded else "")
        or (request.client.host if request.client else "")
    )
    user_agent = request.headers.get("user-agent")

    response, created = submit_response(db, survey, payload, ip, user_agent)
    return JSONResponse(
        {"response_id": response.id, "message": "提交成功"},
        status_code=201 if created else 200,
    )
