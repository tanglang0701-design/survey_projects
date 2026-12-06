from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings as app_settings
from app.models import QuestionType, Survey, SurveyStatus, SurveyType
from app.utils.time import now_utc


def validate_for_publish(survey: Survey) -> None:
    if not survey.title.strip():
        raise HTTPException(422, "标题不能为空")

    if survey.type == SurveyType.normal:
        if not survey.questions:
            raise HTTPException(409, "至少需要一道题才能发布")
        if len(survey.questions) > app_settings.max_questions:
            raise HTTPException(422, "题目数量超过上限")

        for question in survey.questions:
            if not question.title.strip():
                raise HTTPException(
                    422, f"题目 {question.sort_order + 1} 的题干不能为空"
                )
            if question.type in (
                QuestionType.single_choice,
                QuestionType.multiple_choice,
            ):
                if len(question.options) < 2:
                    raise HTTPException(
                        422, f"题目 {question.sort_order + 1} 至少需要 2 个选项"
                    )
                labels = [option.label.strip() for option in question.options]
                if any(not label for label in labels):
                    raise HTTPException(
                        422, f"题目 {question.sort_order + 1} 存在空选项"
                    )
                if len(set(labels)) != len(labels):
                    raise HTTPException(
                        422, f"题目 {question.sort_order + 1} 存在重复选项"
                    )
                if len(question.options) > app_settings.max_options:
                    raise HTTPException(
                        422, f"题目 {question.sort_order + 1} 选项过多"
                    )
    else:
        if not survey.html_content or not survey.html_content.strip():
            raise HTTPException(409, "网页内容不能为空")
        if len(survey.html_content.encode("utf-8")) > app_settings.max_html_size:
            raise HTTPException(422, "网页内容超过大小限制")
        if survey.questions:
            raise HTTPException(409, "网页类型不能包含题目")


def publish_survey(db: Session, survey: Survey) -> Survey:
    if survey.status == SurveyStatus.published:
        return survey
    if survey.status == SurveyStatus.closed:
        raise HTTPException(409, "已关闭的内容不能重新发布")

    validate_for_publish(survey)
    survey.status = SurveyStatus.published
    survey.published_at = now_utc()
    db.commit()
    db.refresh(survey)
    return survey


def close_survey(db: Session, survey: Survey) -> Survey:
    if survey.status != SurveyStatus.closed:
        survey.status = SurveyStatus.closed
        db.commit()
        db.refresh(survey)
    return survey
