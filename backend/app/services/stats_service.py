from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models import (
    Answer,
    Question,
    QuestionType,
    Response,
    Survey,
    SurveyType,
)


def get_stats(db: Session, survey: Survey) -> dict:
    if survey.type != SurveyType.normal:
        raise HTTPException(409, "网页类型不支持统计")

    response_count, last_submitted_at = db.execute(
        text(
            "SELECT count(*), max(submitted_at) FROM responses WHERE survey_id = :sid"
        ),
        {"sid": survey.id},
    ).one()

    questions = []
    for question in survey.questions:
        answered_count = (
            db.scalar(
                select(func.count())
                .select_from(Answer)
                .where(Answer.question_id == question.id)
            )
            or 0
        )

        item: dict = {
            "id": question.id,
            "type": question.type,
            "title": question.title,
            "answered_count": answered_count,
        }

        if question.type in (
            QuestionType.single_choice,
            QuestionType.multiple_choice,
        ):
            rows = db.execute(
                text(
                    """
                    SELECT o.id, o.label, count(a.id) AS count
                    FROM question_options o
                    LEFT JOIN answers a
                      ON a.question_id = o.question_id
                     AND o.id = ANY(a.option_ids)
                    WHERE o.question_id = :qid
                    GROUP BY o.id, o.label, o.sort_order
                    ORDER BY o.sort_order
                    """
                ),
                {"qid": question.id},
            ).all()
            item["options"] = [
                {
                    "id": row[0],
                    "label": row[1],
                    "count": row[2],
                    "percent": round(row[2] / answered_count * 100, 1)
                    if answered_count
                    else 0,
                }
                for row in rows
            ]
            if question.type == QuestionType.multiple_choice:
                item["note"] = "多选题百分比 = 选择人数 / 该题作答人数，合计可能超过 100%"

        elif question.type == QuestionType.rating:
            average = db.scalar(
                text(
                    """
                    SELECT avg(number_value) FROM answers
                    WHERE question_id = :qid AND number_value IS NOT NULL
                    """
                ),
                {"qid": question.id},
            )
            distribution_rows = db.execute(
                text(
                    """
                    SELECT number_value, count(*) FROM answers
                    WHERE question_id = :qid AND number_value IS NOT NULL
                    GROUP BY number_value ORDER BY number_value
                    """
                ),
                {"qid": question.id},
            ).all()
            item["average"] = round(float(average), 2) if average is not None else 0
            item["distribution"] = [
                {"value": int(row[0]), "count": row[1]} for row in distribution_rows
            ]

        elif question.type == QuestionType.text:
            item["text_total"] = answered_count

        questions.append(item)

    return {
        "survey": {
            "id": survey.id,
            "type": survey.type,
            "title": survey.title,
            "status": survey.status,
            "response_count": response_count,
            "last_submitted_at": last_submitted_at,
        },
        "questions": questions,
    }


def get_text_answers(
    db: Session,
    survey: Survey,
    question_id: int,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)

    question = db.scalar(
        select(Question).where(
            Question.id == question_id,
            Question.survey_id == survey.id,
        )
    )
    if not question:
        raise HTTPException(404, "题目不存在")
    if question.type != QuestionType.text:
        raise HTTPException(422, "只有填空题支持查看文本答案")

    total = (
        db.scalar(
            select(func.count())
            .select_from(Answer)
            .where(
                Answer.question_id == question_id,
                Answer.text_value.isnot(None),
            )
        )
        or 0
    )

    rows = db.execute(
        select(
            Answer.id,
            Answer.response_id,
            Answer.text_value,
            Response.submitted_at,
        )
        .join(Response, Response.id == Answer.response_id)
        .where(
            Answer.question_id == question_id,
            Answer.text_value.isnot(None),
        )
        .order_by(Response.submitted_at.desc(), Answer.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": [
            {
                "answer_id": row[0],
                "response_id": row[1],
                "text_value": row[2],
                "submitted_at": row[3],
            }
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
