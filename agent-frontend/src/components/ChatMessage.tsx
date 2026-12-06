import { Bot, User } from 'lucide-react'

import type { Message } from '../types'
import { Markdown } from './Markdown'
import { ToolCard } from './ToolCard'

export function ChatMessage({ message }: { message: Message }) {
  const isUser = message.role === 'user'
  const tools = message.tool_calls || []
  return (
    <div className={`message-row ${isUser ? 'is-user' : 'is-assistant'}`}>
      <div className="avatar">{isUser ? <User size={16} /> : <Bot size={16} />}</div>
      <div className="message-body">
        <div className="message-meta">
          {isUser ? '你' : 'SurveyStar AI'}
          {!isUser && message.status === 'streaming' && (
            <span className="typing">生成中…</span>
          )}
        </div>
        {!isUser && message.reasoning ? (
          <details className="reasoning-block" open={message.status === 'streaming'}>
            <summary>思考过程</summary>
            <div className="reasoning-content">{message.reasoning}</div>
          </details>
        ) : null}
        {message.content ? (
          <div className="message-content">
            <Markdown>{message.content}</Markdown>
          </div>
        ) : (
          !isUser &&
          message.status === 'streaming' && (
            <div className="message-content muted">正在思考…</div>
          )
        )}
        {tools.length > 0 && (
          <div className="tool-list">
            {tools.map((tool, index) => (
              <ToolCard key={tool.id || `${tool.name}-${index}`} tool={tool} />
            ))}
          </div>
        )}
        {!isUser && message.points ? (
          <div className="message-usage">本轮消耗 {message.points} 点</div>
        ) : null}
      </div>
    </div>
  )
}
