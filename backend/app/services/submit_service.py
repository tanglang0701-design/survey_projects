from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings as app_settings
from app.core.security import hash_ip
from app.models import (
    Answer,
    Question,
    QuestionType,
    Response,
    Survey,
    SurveyStatus,
    SurveyType,
)
from app.schemas.public import AnswerIn, SubmissionIn
from app.schemas.survey import (
    MultipleChoiceSettings,
    RatingSettings,
    TextSettings,
)
from app.utils.time import is_expired


def has_answer_value(question: Question, answer: AnswerIn) -> bool:
    if question.type in (QuestionType.single_choice, QuestionType.multiple_choice):
        return bool(answer.option_ids)
    if question.type == QuestionType.text:
        return bool((answer.text_value or "").strip())
    if question.type == QuestionType.rating:
        return answer.number_value is not None
    return False


def validate_answer(question: Question, answer: AnswerIn) -> None:
    if question.type == QuestionType.single_choice:
        option_ids = answer.option_ids or []
        if not option_ids:
            if question.required:
                raise HTTPException(422, "单选题为必填")
            return
        if len(option_ids) != 1:
            raise HTTPException(422, "单选题只能选择 1 项")
        if option_ids[0] not in {option.id for option in question.options}:
            raise HTTPException(422, "选项不属于该题")

    elif question.type == QuestionType.multiple_choice:
        option_ids = answer.option_ids or []
        if not option_ids:
            if question.required:
                raise HTTPException(422, "多选题至少选择 1 项")
            return
        if len(set(option_ids)) != len(option_ids):
            raise HTTPException(422, "多选题选项重复")
        allowed = {option.id for option in question.options}
        if any(option_id not in allowed for option_id in option_ids):
            raise HTTPException(422, "选项不属于该题")
        config = MultipleChoiceSettings(**(question.settings or {}))
        if len(option_ids) < config.min_selected:
            raise HTTPException(422, "选择数量少于下限")
        if config.max_selected is not None and len(option_ids) > config.max_selected:
            raise HTTPException(422, "选择数量超过上限")

    elif question.type == QuestionType.text:
        text = (answer.text_value or "").strip()
        if not text:
            if question.required:
                raise HTTPException(422, "填空题不能为空")
            return
        config = TextSettings(**(question.settings or {}))
        max_length = min(config.max_length, app_settings.max_text_length)
        if len(text) > max_length:
            raise HTTPException(422, "填空内容超过长度限制")

    elif question.type == QuestionType.rating:
        if answer.number_value is None:
            if question.required:
                raise HTTPException(422, "评分题为必填")
            return
        if float(answer.number_value) != int(answer.number_value):
            raise HTTPException(422, "评分必须是整数")
        config = RatingSettings(**(question.settings or {}))
        if not (1 <= int(answer.number_value) <= config.max):
            raise HTTPException(422, "评分超出范围")


def submit_response(
    db: Session,
    survey: Survey,
    payload: SubmissionIn,
    ip: str,
    user_agent: str | None,
) -> tuple[Response, bool]:
    if survey.type != SurveyType.normal:
        raise HTTPException(409, "网页类型不支持提交答卷")
    if survey.status != SurveyStatus.published or is_expired(survey.closes_at):
        raise HTTPException(409, "问卷已结束")

    if payload.submission_token:
        existing = db.scalar(
            select(Response).where(
                Response.survey_id == survey.id,
                Response.submission_token == payload.submission_token,
            )
        )
        if existing:
            return existing, False

    questions = {question.id: question for question in survey.questions}
    answer_map: dict[int, AnswerIn] = {}
    seen_question_ids: set[int] = set()

    if len(payload.answers) > len(survey.questions):
        raise HTTPException(422, "答案数量超过题目数量")

    for answer in payload.answers:
        if answer.question_id in seen_question_ids:
            raise HTTPException(422, "同一题提交了多条答案")
        seen_question_ids.add(answer.question_id)
        question = questions.get(answer.question_id)
        if not question:
            raise HTTPException(422, "答案包含不属于该问卷的题目")
        validate_answer(question, answer)
        if has_answer_value(question, answer):
            answer_map[question.id] = answer

    for question in survey.questions:
        if question.required and question.id not in answer_map:
            raise HTTPException(422, f"题目「{question.title[:20]}」为必填")

    response = Response(
        survey_id=survey.id,
        submission_token=payload.submission_token,
        ip_hash=hash_ip(ip),
        user_agent=(user_agent or "")[:1000] or None,
        duration_seconds=payload.duration_seconds,
    )
    db.add(response)
    db.flush()

    for question_id, answer in answer_map.items():
        question = questions[question_id]
        row = Answer(response_id=response.id, question_id=question_id)
        if question.type in (
            QuestionType.single_choice,
            QuestionType.multiple_choice,
        ):
            row.option_ids = answer.option_ids or []
        elif question.type == QuestionType.text:
            row.text_value = (answer.text_value or "").strip()
        elif question.type == QuestionType.rating:
            row.number_value = Decimal(str(answer.number_value))
        db.add(row)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if payload.submission_token:
            existing = db.scalar(
                select(Response).where(
                    Response.survey_id == survey.id,
                    Response.submission_token == payload.submission_token,
                )
            )
            if existing:
                return existing, False
        raise HTTPException(409, "提交冲突，请重试")

    db.refresh(response)
    return response, True
