from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings as app_settings
from app.models import (
    Question,
    QuestionOption,
    Response,
    Survey,
    SurveyStatus,
    SurveyType,
    User,
)
from app.schemas.survey import (
    OptionOut,
    QuestionOut,
    SurveyCreateIn,
    SurveyDetailOut,
    SurveyListItemOut,
    SurveySettings,
    SurveyUpdateIn,
    normalize_question_settings,
    normalize_survey_settings,
)
from app.utils.slug import generate_slug


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _question_out(question: Question) -> QuestionOut:
    return QuestionOut(
        id=question.id,
        type=question.type,
        title=question.title,
        description=question.description,
        required=question.required,
        sort_order=question.sort_order,
        settings=question.settings or {},
        options=[
            OptionOut(id=option.id, label=option.label, sort_order=option.sort_order)
            for option in question.options
        ],
    )


def serialize_detail(survey: Survey) -> SurveyDetailOut:
    return SurveyDetailOut(
        id=survey.id,
        type=survey.type,
        slug=survey.slug,
        title=survey.title,
        description=survey.description,
        status=survey.status,
        settings=survey.settings or {},
        closes_at=survey.closes_at,
        published_at=survey.published_at,
        public_url=f"{app_settings.public_base_url.rstrip('/')}/s/{survey.slug}",
        view_count=survey.view_count,
        response_count=getattr(survey, "response_count", 0),
        html_content=survey.html_content,
        questions=[_question_out(question) for question in survey.questions],
    )


def serialize_list_item(survey: Survey, response_count: int) -> SurveyListItemOut:
    return SurveyListItemOut(
        id=survey.id,
        type=survey.type,
        slug=survey.slug,
        title=survey.title,
        status=survey.status,
        response_count=response_count,
        view_count=survey.view_count,
        public_url=f"{app_settings.public_base_url.rstrip('/')}/s/{survey.slug}",
        created_at=survey.created_at,
        closes_at=survey.closes_at,
    )


def get_survey_detail(db: Session, survey_id: int, user: User) -> Survey:
    survey = db.scalar(
        select(Survey)
        .where(Survey.id == survey_id, Survey.owner_id == user.id)
        .options(
            selectinload(Survey.questions).selectinload(Question.options)
        )
    )
    if not survey:
        raise HTTPException(404, "问卷不存在")

    survey.response_count = (
        db.scalar(
            select(func.count())
            .select_from(Response)
            .where(Response.survey_id == survey.id)
        )
        or 0
    )
    return survey


def create_survey(db: Session, user: User, payload: SurveyCreateIn) -> Survey:
    count = (
        db.scalar(
            select(func.count()).select_from(Survey).where(Survey.owner_id == user.id)
        )
        or 0
    )
    if count >= app_settings.max_surveys_per_user:
        raise HTTPException(409, "问卷数量已达上限")

    title = payload.title.strip()
    if not title:
        raise HTTPException(422, "标题不能为空")

    html_content: str | None = None
    if payload.type == SurveyType.normal:
        if payload.html_content is not None:
            raise HTTPException(422, "普通问卷不能包含网页内容")
    else:
        html_content = payload.html_content or ""
        if len(html_content.encode("utf-8")) > app_settings.max_html_size:
            raise HTTPException(422, "网页内容超过大小限制")

    survey = Survey(
        owner_id=user.id,
        type=payload.type,
        slug=generate_slug(db),
        title=title,
        description=(payload.description or "").strip(),
        status=SurveyStatus.draft,
        html_content=html_content,
        settings=SurveySettings().model_dump(),
        closes_at=payload.closes_at,
    )
    db.add(survey)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "链接生成冲突，请重试")
    db.refresh(survey)
    return survey


def list_surveys(
    db: Session,
    user: User,
    page: int = 1,
    page_size: int = 20,
    keyword: str | None = None,
    type_: SurveyType | None = None,
    status: SurveyStatus | None = None,
) -> dict:
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)

    filters = [Survey.owner_id == user.id]
    if keyword:
        filters.append(
            Survey.title.ilike(f"%{_escape_like(keyword)}%", escape="\\")
        )
    if type_ is not None:
        filters.append(Survey.type == type_)
    if status is not None:
        filters.append(Survey.status == status)

    total = (
        db.scalar(select(func.count()).select_from(Survey).where(*filters)) or 0
    )

    stmt = (
        select(Survey, func.count(Response.id).label("response_count"))
        .outerjoin(Response, Response.survey_id == Survey.id)
        .where(*filters)
        .group_by(Survey.id)
        .order_by(Survey.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = db.execute(stmt).all()
    items = [serialize_list_item(survey, count) for survey, count in rows]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


def replace_questions(db: Session, survey: Survey, questions_in: list) -> None:
    survey.questions.clear()
    db.flush()

    for index, question_in in enumerate(questions_in):
        settings = normalize_question_settings(question_in)
        question = Question(
            type=question_in.type,
            title=question_in.title.strip(),
            description=question_in.description.strip(),
            required=question_in.required,
            sort_order=index,
            settings=settings,
        )
        for option_index, option_in in enumerate(question_in.options):
            question.options.append(
                QuestionOption(
                    label=option_in.label.strip(),
                    sort_order=option_index,
                )
            )
        survey.questions.append(question)


def update_survey(db: Session, survey: Survey, payload: SurveyUpdateIn) -> None:
    fields = payload.model_fields_set
    data = payload.model_dump(exclude_unset=True, exclude={"questions"})

    if "title" in data:
        title = (data["title"] or "").strip()
        if not title:
            raise HTTPException(422, "标题不能为空")
        survey.title = title

    if "description" in data:
        survey.description = (data["description"] or "").strip()

    if "closes_at" in data:
        survey.closes_at = data["closes_at"]

    if "settings" in data and data["settings"] is not None:
        merged = {**(survey.settings or {}), **data["settings"]}
        survey.settings = normalize_survey_settings(merged)

    if survey.type == SurveyType.normal:
        if "html_content" in fields:
            raise HTTPException(422, "普通问卷不能包含网页内容")
        if "questions" in fields:
            if survey.status != SurveyStatus.draft:
                raise HTTPException(409, "发布后不能修改题目结构")
            if payload.questions is not None:
                replace_questions(db, survey, payload.questions)

    elif survey.type == SurveyType.webpage:
        if "questions" in fields:
            raise HTTPException(409, "网页类型不能包含题目")
        if "html_content" in fields:
            html_content = data["html_content"] or ""
            if len(html_content.encode("utf-8")) > app_settings.max_html_size:
                raise HTTPException(422, "网页内容超过大小限制")
            survey.html_content = html_content

    survey.updated_at = datetime.now(timezone.utc)
    db.commit()


def delete_survey(db: Session, survey: Survey) -> None:
    if survey.status != SurveyStatus.draft:
        raise HTTPException(409, "已发布内容不能删除，请先关闭")
    db.delete(survey)
    db.commit()


def delete_all_surveys(db: Session, user: User) -> int:
    """删除当前用户全部内容（含已发布），返回删除数量。

    公开链接会立即失效，题库、答卷和统计随之级联删除，不可恢复。
    """
    surveys = db.scalars(
        select(Survey).where(Survey.owner_id == user.id)
    ).all()
    count = len(surveys)
    for survey in surveys:
        db.delete(survey)
    db.commit()
    return count
