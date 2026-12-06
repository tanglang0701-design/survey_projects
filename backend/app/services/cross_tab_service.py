from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import Question, QuestionType, Survey, SurveyType

CHOICE_TYPES = (QuestionType.single_choice, QuestionType.multiple_choice)


def _option_map(question: Question) -> list:
    return sorted(question.options, key=lambda option: option.sort_order)


def _percent(count: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return round(count / total * 100, 1)


def build_cross_tab(
    row_question: Question,
    col_question: Question,
    base: int,
    counts: dict[tuple[int, int], int],
    row_totals: dict[int, int],
    col_totals: dict[int, int],
) -> dict:
    rows = []
    for row_option in _option_map(row_question):
        cells = []
        for col_option in _option_map(col_question):
            count = counts.get((row_option.id, col_option.id), 0)
            row_total = row_totals.get(row_option.id, 0)
            col_total = col_totals.get(col_option.id, 0)
            cells.append(
                {
                    "option": {
                        "id": col_option.id,
                        "label": col_option.label,
                    },
                    "count": count,
                    "row_percent": _percent(count, row_total),
                    "col_percent": _percent(count, col_total),
                }
            )
        rows.append(
            {
                "option": {
                    "id": row_option.id,
                    "label": row_option.label,
                },
                "row_total": row_totals.get(row_option.id, 0),
                "cells": cells,
            }
        )

    notes = [
        "只统计同时回答了两道题的答卷",
        "row_percent = 该行内占比，col_percent = 该列内占比",
    ]
    if row_question.type == QuestionType.multiple_choice or (
        col_question.type == QuestionType.multiple_choice
    ):
        notes.append("多选题一人可能选择多个选项，计数合计可能大于答卷数")

    return {
        "survey_id": row_question.survey_id,
        "row_question": {
            "id": row_question.id,
            "title": row_question.title,
            "type": row_question.type,
        },
        "col_question": {
            "id": col_question.id,
            "title": col_question.title,
            "type": col_question.type,
        },
        "base": base,
        "rows": rows,
        "notes": notes,
    }


def cross_tabulate(
    db: Session,
    survey: Survey,
    row_question_id: int,
    col_question_id: int,
) -> dict:
    if survey.type != SurveyType.normal:
        raise HTTPException(409, "网页类型不支持交叉分析")

    questions = {question.id: question for question in survey.questions}
    row_question = questions.get(row_question_id)
    col_question = questions.get(col_question_id)
    if not row_question or not col_question:
        raise HTTPException(404, "题目不存在")
    if row_question.id == col_question.id:
        raise HTTPException(422, "行题和列题不能是同一道题")
    if row_question.type not in CHOICE_TYPES or col_question.type not in CHOICE_TYPES:
        raise HTTPException(422, "交叉分析目前只支持选择题")

    params = {"row_qid": row_question.id, "col_qid": col_question.id}

    base = db.execute(
        text(
            """
            SELECT count(*)
            FROM answers a1
            JOIN answers a2 ON a2.response_id = a1.response_id
            WHERE a1.question_id = :row_qid
              AND a2.question_id = :col_qid
              AND a1.option_ids IS NOT NULL
              AND cardinality(a1.option_ids) > 0
              AND a2.option_ids IS NOT NULL
              AND cardinality(a2.option_ids) > 0
            """
        ),
        params,
    ).scalar_one()

    count_rows = db.execute(
        text(
            """
            SELECT r.option_id AS row_option_id,
                   c.option_id AS col_option_id,
                   count(DISTINCT a1.response_id) AS count
            FROM answers a1
            JOIN answers a2 ON a2.response_id = a1.response_id
            CROSS JOIN LATERAL unnest(a1.option_ids) AS r(option_id)
            CROSS JOIN LATERAL unnest(a2.option_ids) AS c(option_id)
            WHERE a1.question_id = :row_qid
              AND a2.question_id = :col_qid
            GROUP BY r.option_id, c.option_id
            """
        ),
        params,
    ).all()

    row_total_rows = db.execute(
        text(
            """
            SELECT r.option_id, count(DISTINCT a1.response_id)
            FROM answers a1
            JOIN answers a2 ON a2.response_id = a1.response_id
            CROSS JOIN LATERAL unnest(a1.option_ids) AS r(option_id)
            WHERE a1.question_id = :row_qid
              AND a2.question_id = :col_qid
              AND a2.option_ids IS NOT NULL
              AND cardinality(a2.option_ids) > 0
            GROUP BY r.option_id
            """
        ),
        params,
    ).all()

    col_total_rows = db.execute(
        text(
            """
            SELECT c.option_id, count(DISTINCT a2.response_id)
            FROM answers a1
            JOIN answers a2 ON a2.response_id = a1.response_id
            CROSS JOIN LATERAL unnest(a2.option_ids) AS c(option_id)
            WHERE a1.question_id = :row_qid
              AND a2.question_id = :col_qid
              AND a1.option_ids IS NOT NULL
              AND cardinality(a1.option_ids) > 0
            GROUP BY c.option_id
            """
        ),
        params,
    ).all()

    counts = {(row[0], row[1]): row[2] for row in count_rows}
    row_totals = {row[0]: row[1] for row in row_total_rows}
    col_totals = {row[0]: row[1] for row in col_total_rows}

    return build_cross_tab(
        row_question,
        col_question,
        base,
        counts,
        row_totals,
        col_totals,
    )
