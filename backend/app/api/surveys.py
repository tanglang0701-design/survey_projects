from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response as FastAPIResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_survey
from app.core.db import get_db
from app.models import SurveyStatus, SurveyType, User
from app.schemas.export import ExportLinkIn, ExportLinkOut
from app.schemas.survey import SurveyCreateIn, SurveyUpdateIn
from app.services.cross_tab_service import cross_tabulate
from app.services.export_link_service import create_export_link
from app.services.export_service import content_disposition, export_survey
from app.services.publish_service import close_survey, publish_survey
from app.services.response_service import list_responses
from app.services.stats_service import get_stats, get_text_answers
from app.services.survey_service import (
    create_survey,
    delete_all_surveys,
    delete_survey,
    get_survey_detail,
    list_surveys,
    serialize_detail,
    update_survey,
)

router = APIRouter()


@router.get("")
def list_mine(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str | None = None,
    type_: SurveyType | None = Query(None, alias="type"),
    status: SurveyStatus | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_surveys(
        db,
        user,
        page=page,
        page_size=page_size,
        keyword=keyword,
        type_=type_,
        status=status,
    )


@router.delete("")
def remove_all(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """清空当前账号全部内容（含已发布），不可恢复。"""
    deleted = delete_all_surveys(db, user)
    return {"deleted": deleted}


@router.post("", status_code=201)
def create(
    payload: SurveyCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = create_survey(db, user, payload)
    return serialize_detail(survey)


@router.get("/{survey_id}")
def detail(
    survey_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_survey_detail(db, survey_id, user)
    return serialize_detail(survey)


@router.put("/{survey_id}")
def update(
    survey_id: int,
    payload: SurveyUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_survey_detail(db, survey_id, user)
    update_survey(db, survey, payload)
    survey = get_survey_detail(db, survey_id, user)
    return serialize_detail(survey)


@router.delete("/{survey_id}", status_code=204)
def remove(
    survey_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_owned_survey(db, survey_id, user)
    delete_survey(db, survey)
    return FastAPIResponse(status_code=204)


@router.post("/{survey_id}/publish")
def publish(
    survey_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_survey_detail(db, survey_id, user)
    publish_survey(db, survey)
    survey = get_survey_detail(db, survey_id, user)
    return serialize_detail(survey)


@router.post("/{survey_id}/close")
def close(
    survey_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_owned_survey(db, survey_id, user)
    close_survey(db, survey)
    survey = get_survey_detail(db, survey_id, user)
    return serialize_detail(survey)


@router.get("/{survey_id}/stats")
def stats(
    survey_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_survey_detail(db, survey_id, user)
    return get_stats(db, survey)


@router.get("/{survey_id}/questions/{question_id}/answers")
def text_answers(
    survey_id: int,
    question_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_owned_survey(db, survey_id, user)
    return get_text_answers(db, survey, question_id, page=page, page_size=page_size)


@router.get("/{survey_id}/export")
def export(
    survey_id: int,
    format: Literal["csv", "xlsx"] = "csv",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_survey_detail(db, survey_id, user)
    content, filename, media_type = export_survey(db, survey, format)
    return FastAPIResponse(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": content_disposition(filename)},
    )


@router.post("/{survey_id}/export-links", response_model=ExportLinkOut)
def export_link(
    survey_id: int,
    payload: ExportLinkIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_survey_detail(db, survey_id, user)
    url, expires_at = create_export_link(survey, payload.format)
    return ExportLinkOut(url=url, expires_at=expires_at)


@router.get("/{survey_id}/cross-tab")
def cross_tab(
    survey_id: int,
    row_question_id: int = Query(..., ge=1),
    col_question_id: int = Query(..., ge=1),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_survey_detail(db, survey_id, user)
    return cross_tabulate(db, survey, row_question_id, col_question_id)


@router.get("/{survey_id}/responses")
def responses(
    survey_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    include_text: bool = True,
    anonymize: bool = True,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    survey = get_survey_detail(db, survey_id, user)
    return list_responses(
        db,
        survey,
        page=page,
        page_size=page_size,
        include_text=include_text,
        anonymize=anonymize,
    )
