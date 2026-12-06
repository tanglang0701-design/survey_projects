import csv
import io
import re
from urllib.parse import quote

from fastapi import HTTPException
from openpyxl import Workbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import QuestionType, Response, Survey, SurveyType
from app.utils.csv_safe import csv_safe
from app.utils.time import now_utc, to_local

MAX_EXPORT_ROWS = 100_000


def _format_answer(question, answer, option_labels: dict[int, str]) -> str:
    if answer is None:
        return ""
    if question.type in (QuestionType.single_choice, QuestionType.multiple_choice):
        return "；".join(
            option_labels.get(option_id, str(option_id))
            for option_id in (answer.option_ids or [])
        )
    if question.type == QuestionType.text:
        return answer.text_value or ""
    if question.type == QuestionType.rating:
        if answer.number_value is None:
            return ""
        return str(int(answer.number_value))
    return ""


def _rows(survey: Survey, responses: list[Response], option_labels: dict[int, str]):
    questions = survey.questions
    header = ["答卷ID", "提交时间", "答题用时(秒)", *[question.title for question in questions]]
    yield header

    for response in responses:
        answers = {answer.question_id: answer for answer in response.answers}
        row = [
            response.id,
            to_local(response.submitted_at).isoformat(),
            response.duration_seconds or "",
        ]
        for question in questions:
            row.append(_format_answer(question, answers.get(question.id), option_labels))
        yield row


def export_survey(db: Session, survey: Survey, fmt: str) -> tuple[bytes, str, str]:
    if survey.type != SurveyType.normal:
        raise HTTPException(409, "网页类型不支持导出")

    response_count = (
        db.scalar(
            select(func.count())
            .select_from(Response)
            .where(Response.survey_id == survey.id)
        )
        or 0
    )
    if response_count > MAX_EXPORT_ROWS:
        raise HTTPException(409, "答卷数量超过导出上限，请缩小范围")

    responses = list(
        db.scalars(
            select(Response)
            .where(Response.survey_id == survey.id)
            .options(selectinload(Response.answers))
            .order_by(Response.submitted_at.asc(), Response.id.asc())
        ).all()
    )

    option_labels = {
        option.id: option.label
        for question in survey.questions
        for option in question.options
    }
    rows = list(_rows(survey, responses, option_labels))

    safe_title = re.sub(r'[\\/:*?"<>|\r\n]+', "_", survey.title).strip()[:50] or "survey"
    date_str = to_local(now_utc()).strftime("%Y%m%d")
    filename = f"{safe_title}_{date_str}.{fmt}"

    if fmt == "csv":
        buffer = io.StringIO()
        buffer.write("﻿")
        writer = csv.writer(buffer)
        for row in rows:
            writer.writerow([csv_safe(str(value)) for value in row])
        content = buffer.getvalue().encode("utf-8")
        return content, filename, "text/csv; charset=utf-8"

    workbook = Workbook(write_only=True)
    sheet = workbook.create_sheet("答卷")
    for row in rows:
        sheet.append([csv_safe(str(value)) for value in row])
    output = io.BytesIO()
    workbook.save(output)
    return (
        output.getvalue(),
        filename,
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def content_disposition(filename: str) -> str:
    return f"attachment; filename*=UTF-8''{quote(filename)}"
