import { useMemo, useState } from 'react'
import { Check, ListChecks } from 'lucide-react'

import type { PendingAction } from '../types'

interface Option {
  label: string
  description?: string
}

interface Question {
  id?: string
  title?: string
  options?: Array<Option | string>
  multi_select?: boolean
}

interface Props {
  action: PendingAction
  busy?: boolean
  onSubmit: (
    action: PendingAction,
    answers: Array<{ id: string; title: string; values: string[] }>,
  ) => void
}

export function ChoicePanel({ action, busy, onSubmit }: Props) {
  const questions = useMemo<Question[]>(() => {
    const raw = action.arguments?.questions
    return Array.isArray(raw) ? (raw as Question[]) : []
  }, [action.arguments])
  const [selected, setSelected] = useState<Record<string, string[]>>({})

  const toggle = (question: Question, index: number, label: string) => {
    const qid = question.id || `q${index}`
    setSelected((current) => {
      const values = current[qid] || []
      if (question.multi_select) {
        return {
          ...current,
          [qid]: values.includes(label)
            ? values.filter((item) => item !== label)
            : [...values, label],
        }
      }
      return { ...current, [qid]: [label] }
    })
  }

  const allAnswered = questions.every((question, index) => {
    const qid = question.id || `q${index}`
    return (selected[qid] || []).length > 0
  })

  const submit = () => {
    const answers = questions.map((question, index) => ({
      id: question.id || `q${index}`,
      title: question.title || '',
      values: selected[question.id || `q${index}`] || [],
    }))
    onSubmit(action, answers)
  }

  return (
    <div className="choice-panel">
      <div className="choice-head">
        <ListChecks size={18} />
        <strong>请选择方案</strong>
      </div>
      {questions.map((question, index) => {
        const qid = question.id || `q${index}`
        const values = selected[qid] || []
        return (
          <div className="choice-question" key={qid}>
            <div className="choice-title">
              {index + 1}. {question.title || `事项 ${index + 1}`}
              {question.multi_select && <span>可多选</span>}
            </div>
            <div className="choice-options">
              {(question.options || []).map((option, optionIndex) => {
                const item: Option =
                  typeof option === 'string' ? { label: option } : option
                const active = values.includes(item.label)
                return (
                  <button
                    key={`${item.label}-${optionIndex}`}
                    className={`choice-option ${active ? 'active' : ''}`}
                    onClick={() => toggle(question, index, item.label)}
                  >
                    <span className="choice-check">
                      {active ? <Check size={14} /> : null}
                    </span>
                    <span>
                      <strong>{item.label}</strong>
                      {item.description && <small>{item.description}</small>}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        )
      })}
      <div className="choice-actions">
        <button
          className="btn btn-primary"
          disabled={busy || !allAnswered || questions.length === 0}
          onClick={submit}
        >
          确认选择
        </button>
      </div>
    </div>
  )
}
