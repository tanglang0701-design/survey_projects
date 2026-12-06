from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import QuestionType, Response, Survey, SurveyType
from app.utils.time import to_local


def _answer_payload(
    question,
    answer,
    option_labels: dict[int, str],
    include_text: bool,
    anonymize: bool,
) -> dict:
    item: dict = {
        "question_id": question.id,
        "type": question.type,
    }
    if question.type in (QuestionType.single_choice, QuestionType.multiple_choice):
        option_ids = list(answer.option_ids or [])
        item["option_ids"] = option_ids
        item["option_labels"] = [
            option_labels.get(option_id, str(option_id)) for option_id in option_ids
        ]
    elif question.type == QuestionType.rating:
        item["number_value"] = (
            int(answer.number_value) if answer.number_value is not None else None
        )
    elif question.type == QuestionType.text:
        if include_text:
            item["text_value"] = answer.text_value or ""
        else:
            item["text_length"] = len(answer.text_value or "")

    if not anonymize:
        item["answer_id"] = answer.id
    return item


def list_responses(
    db: Session,
    survey: Survey,
    page: int = 1,
    page_size: int = 20,
    include_text: bool = True,
    anonymize: bool = True,
) -> dict:
    if survey.type != SurveyType.normal:
        raise HTTPException(409, "网页类型没有答卷")

    page = max(page, 1)
    page_size = min(max(page_size, 1), 50)

    total = (
        db.scalar(
            select(func.count())
            .select_from(Response)
            .where(Response.survey_id == survey.id)
        )
        or 0
    )

    responses = list(
        db.scalars(
            select(Response)
            .where(Response.survey_id == survey.id)
            .options(selectinload(Response.answers))
            .order_by(Response.submitted_at.desc(), Response.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )

    questions = sorted(survey.questions, key=lambda question: question.sort_order)
    option_labels = {
        option.id: option.label
        for question in questions
        for option in question.options
    }

    items = []
    for response in responses:
        answer_map = {answer.question_id: answer for answer in response.answers}
        answers = []
        for question in questions:
            answer = answer_map.get(question.id)
            if answer is None:
                continue
            answers.append(
                _answer_payload(
                    question,
                    answer,
                    option_labels,
                    include_text,
                    anonymize,
                )
            )

        item: dict = {
            "submitted_at": to_local(response.submitted_at).isoformat(),
            "duration_seconds": response.duration_seconds,
            "answers": answers,
        }
        if not anonymize:
            item["response_id"] = response.id
        items.append(item)

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
    }
