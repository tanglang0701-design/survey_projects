import { useState } from 'react'
import { ArrowUp, Square } from 'lucide-react'

interface Props {
  disabled?: boolean
  streaming?: boolean
  onSend: (content: string) => void
  onStop: () => void
}

export function Composer({ disabled, streaming, onSend, onStop }: Props) {
  const [value, setValue] = useState('')

  const submit = () => {
    const content = value.trim()
    if (!content || disabled || streaming) return
    setValue('')
    onSend(content)
  }

  return (
    <div className="composer">
      <textarea
        value={value}
        disabled={disabled}
        placeholder="描述你的问题或需求，Enter 发送，Shift+Enter 换行"
        rows={2}
        maxLength={4000}
        onChange={(event) => setValue(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault()
            submit()
          }
        }}
      />
      <div className="composer-bottom">
        <span className="composer-hint">{value.length}/4000</span>
        {streaming ? (
          <button className="send-btn stop" onClick={onStop} title="停止生成">
            <Square size={16} />
          </button>
        ) : (
          <button
            className="send-btn"
            onClick={submit}
            disabled={disabled || !value.trim()}
            title="发送"
          >
            <ArrowUp size={18} />
          </button>
        )}
      </div>
    </div>
  )
}
