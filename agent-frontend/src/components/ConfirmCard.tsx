import { useEffect, useState } from 'react'
import { CheckSquare, ShieldAlert, Square } from 'lucide-react'

import type { PendingAction } from '../types'

interface Props {
  actions: PendingAction[]
  busy?: boolean
  onSubmit: (
    decisions: Array<{ action: PendingAction; decision: 'approve' | 'reject' }>,
  ) => void
}

export function ConfirmCard({ actions, busy, onSubmit }: Props) {
  const [selected, setSelected] = useState<Record<string, boolean>>({})

  useEffect(() => {
    setSelected(Object.fromEntries(actions.map((action) => [action.confirmation_id, true])))
  }, [actions])

  if (!actions.length) return null

  const allReject = () =>
    onSubmit(actions.map((action) => ({ action, decision: 'reject' })))

  const submitSelected = () => {
    onSubmit(
      actions.map((action) => ({
        action,
        decision: selected[action.confirmation_id] ? 'approve' : 'reject',
      })),
    )
  }

  return (
    <div className="confirm-card">
      <div className="confirm-head">
        <ShieldAlert size={18} />
        <strong>需要你确认</strong>
        {actions.length > 1 && <span>本批次共 {actions.length} 项</span>}
      </div>
      {actions.map((action) => {
        const checked = selected[action.confirmation_id] !== false
        return (
          <div className="confirm-item" key={action.confirmation_id}>
            <button
              className="confirm-select"
              onClick={() =>
                setSelected((current) => ({
                  ...current,
                  [action.confirmation_id]: !checked,
                }))
              }
            >
              {checked ? <CheckSquare size={18} /> : <Square size={18} />}
              <span>执行</span>
            </button>
            <div className="confirm-body">
              <div className="confirm-title">
                {action.tool === 'publish_survey'
                  ? '发布'
                  : action.tool === 'close_survey'
                    ? '关闭'
                    : '修改线上内容'}
                <span>{String(action.preview.title || action.arguments.survey_id || '')}</span>
              </div>
              <div className="confirm-meta">
                {action.preview.status ? (
                  <span>
                    状态：
                    {({ draft: '草稿', published: '已发布', closed: '已关闭' } as Record<
                      string,
                      string
                    >)[String(action.preview.status)] || String(action.preview.status)}
                  </span>
                ) : null}
                {action.preview.question_count !== undefined && (
                  <span>题目：{String(action.preview.question_count)} 道</span>
                )}
                {action.preview.response_count !== undefined && (
                  <span>已收集：{String(action.preview.response_count)} 份</span>
                )}
              </div>
              <p className="confirm-impact">
                {action.tool === 'publish_survey'
                  ? '发布后题目不可修改，请确认题目和设置无误。'
                  : action.tool === 'close_survey'
                    ? '关闭后不能继续提交，请确认。'
                    : '修改后线上内容立即生效，请确认。'}
              </p>
            </div>
          </div>
        )
      })}
      <div className="confirm-actions">
        <button className="btn btn-danger" disabled={busy} onClick={allReject}>
          全部取消
        </button>
        <button className="btn btn-primary" disabled={busy} onClick={submitSelected}>
          执行已选项
        </button>
      </div>
    </div>
  )
}
