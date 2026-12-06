import { useEffect, useRef, useState } from 'react'
import type { MouseEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  FileText,
  MessageSquarePlus,
  Plus,
  Sparkles,
  Trash2,
  UserRound,
} from 'lucide-react'

import { api, downloadArtifact, MAIN_SITE_URL } from '../api/client'
import { streamSSE } from '../api/sse'
import { ChatMessage } from '../components/ChatMessage'
import { ChoicePanel } from '../components/ChoicePanel'
import { Composer } from '../components/Composer'
import { ConfirmCard } from '../components/ConfirmCard'
import type {
  Artifact,
  Conversation,
  ConversationDetail,
  Message,
  PendingAction,
  ToolCall,
  User,
} from '../types'

const SUGGESTIONS = [
  '帮我创建一份员工满意度问卷',
  '帮我制作一个产品介绍网页',
  '根据这份问卷的数据生成分析报告',
  '教我使用平台：怎么发布问卷和导出答卷？',
]

let tempSeed = 0
function tempId(prefix: string): string {
  tempSeed += 1
  return `${prefix}-${Date.now()}-${tempSeed}`
}

export function ChatView() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [user, setUser] = useState<User | null>(null)
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [currentId, setCurrentId] = useState<number | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [artifacts, setArtifacts] = useState<Artifact[]>([])
  const [pending, setPending] = useState<PendingAction[]>([])
  const [streaming, setStreaming] = useState(false)
  const [confirmBusy, setConfirmBusy] = useState(false)
  const [error, setError] = useState('')
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const abortRef = useRef<AbortController | null>(null)

  const refreshUser = async () => {
    const data = await api<{ user: User }>('/api/auth/me')
    setUser(data.user)
  }

  const refreshConversations = async () => {
    const data = await api<{ items: Conversation[] }>('/api/conversations')
    setConversations(data.items)
  }

  const loadConversation = async (conversationId: number) => {
    const detail = await api<ConversationDetail>(
      `/api/conversations/${conversationId}`,
    )
    setCurrentId(conversationId)
    setMessages(detail.messages.filter((message) => message.role !== 'tool'))
    const artifactData = await api<{ items: Artifact[] }>(
      `/api/conversations/${conversationId}/artifacts`,
    )
    setArtifacts(artifactData.items)
    try {
      const pendingData = await api<{ items: any[] }>(
        `/api/conversations/${conversationId}/pending`,
      )
      setPending(
        pendingData.items.map((item) => ({
          confirmation_id: item.id,
          action_index: item.action_index,
          tool: item.tool_name,
          arguments: item.arguments || {},
          preview: item.preview || {},
        })),
      )
    } catch {
      setPending([])
    }
  }

  useEffect(() => {
    refreshUser().catch((err) => setError(err?.message || '加载用户失败'))
    refreshConversations().catch(() => undefined)
  }, [])

  useEffect(() => {
    if (id && Number(id) !== currentId) {
      loadConversation(Number(id)).catch((err) =>
        setError(err?.message || '加载会话失败'),
      )
    }
  }, [id])

  useEffect(() => {
    return () => abortRef.current?.abort()
  }, [])

  const createConversation = async (): Promise<number> => {
    const conversation = await api<Conversation>('/api/conversations', {
      method: 'POST',
      body: JSON.stringify({}),
    })
    setConversations((items) => [conversation, ...items])
    setCurrentId(conversation.id)
    navigate(`/c/${conversation.id}`, { replace: true })
    return conversation.id
  }

  const patchAssistant = (
    assistantId: string,
    patch: (message: Message) => Message,
  ) => {
    setMessages((items) =>
      items.map((message) => (message.id === assistantId ? patch(message) : message)),
    )
  }

  const patchTool = (
    assistantId: string,
    toolCallId: string | undefined,
    patch: (tool: ToolCall) => ToolCall,
  ) => {
    if (!toolCallId) return
    patchAssistant(assistantId, (message) => ({
      ...message,
      tool_calls: (message.tool_calls || []).map((tool) =>
        tool.id === toolCallId ? patch(tool) : tool,
      ),
    }))
  }

  const handleEvents = (assistantId: string) => ({
    onEvent: (event: string, data: any) => {
      if (event === 'message_start') {
        setPending([])
      } else if (event === 'reasoning_delta') {
        patchAssistant(assistantId, (message) => ({
          ...message,
          reasoning: `${message.reasoning || ''}${data?.delta || ''}`,
        }))
      } else if (event === 'content_delta') {
        patchAssistant(assistantId, (message) => ({
          ...message,
          content: `${message.content}${data?.delta || ''}`,
        }))
      } else if (event === 'tool_start') {
        patchAssistant(assistantId, (message) => ({
          ...message,
          tool_calls: [
            ...(message.tool_calls || []),
            {
              id: data.tool_call_id,
              name: data.name,
              args: data.arguments,
              status: 'running',
            },
          ],
        }))
      } else if (event === 'tool_end') {
        patchTool(assistantId, data.tool_call_id, (tool) => ({
          ...tool,
          status: data.status,
          result: data.summary,
        }))
      } else if (event === 'action_required') {
        setPending(data.actions || [])
        patchAssistant(assistantId, (message) => ({
          ...message,
          tool_calls: (message.tool_calls || []).map((tool) =>
            tool.status === 'running'
              ? { ...tool, status: 'pending_confirmation' }
              : tool,
          ),
        }))
        setStreaming(false)
      } else if (event === 'usage') {
        setUser((current) =>
          current ? { ...current, ai_points_balance: data.balance } : current,
        )
        patchAssistant(assistantId, (message) => ({
          ...message,
          points: data.deducted,
          prompt_tokens: data.prompt_tokens,
          completion_tokens: data.completion_tokens,
        }))
      } else if (event === 'message_end') {
        patchAssistant(assistantId, (message) => ({
          ...message,
          status: data.status || 'completed',
        }))
      } else if (event === 'error') {
        setError(data.message || 'Agent 执行失败')
        patchAssistant(assistantId, (message) => ({
          ...message,
          status: 'failed',
        }))
      }
    },
  })

  const afterStream = async (conversationId: number) => {
    setStreaming(false)
    await refreshConversations().catch(() => undefined)
    try {
      await loadConversation(conversationId)
    } catch {
      // keep local state
    }
  }

  const send = async (content: string) => {
    setError('')
    let conversationId = currentId
    try {
      if (!conversationId) conversationId = await createConversation()
      const assistantId = tempId('assistant')
      setMessages((items) => [
        ...items,
        {
          id: tempId('user'),
          role: 'user',
          content,
          status: 'completed',
        },
        {
          id: assistantId,
          role: 'assistant',
          content: '',
          status: 'streaming',
          tool_calls: [],
        },
      ])
      setStreaming(true)
      const controller = new AbortController()
      abortRef.current = controller
      await streamSSE(
        `/api/conversations/${conversationId}/messages`,
        { content },
        handleEvents(assistantId),
        controller.signal,
      )
      await afterStream(conversationId)
    } catch (err: any) {
      setError(err?.message || '发送失败')
      setStreaming(false)
    }
  }

  const resume = async (
    submissions: Array<{
      action: PendingAction
      decision: 'approve' | 'reject' | 'respond'
      message?: string
    }>,
  ) => {
    if (!currentId || submissions.length === 0) return
    setConfirmBusy(true)
    setError('')
    const assistantId = tempId('assistant')
    setPending([])
    setMessages((items) => [
      ...items,
      {
        id: assistantId,
        role: 'assistant',
        content: '',
        status: 'streaming',
        tool_calls: [],
      },
    ])
    setStreaming(true)
    try {
      const controller = new AbortController()
      abortRef.current = controller
      await streamSSE(
        `/api/conversations/${currentId}/resume`,
        {
          decisions: submissions.map(({ action, decision, message }) => ({
            confirmation_id: action.confirmation_id,
            decision,
            note: decision === 'reject' ? '用户取消' : undefined,
            message,
          })),
        },
        handleEvents(assistantId),
        controller.signal,
      )
      await afterStream(currentId)
    } catch (err: any) {
      setError(err?.message || '确认失败')
      setStreaming(false)
    } finally {
      setConfirmBusy(false)
    }
  }

  const stop = () => {
    abortRef.current?.abort()
    setStreaming(false)
  }

  const newChat = () => {
    abortRef.current?.abort()
    setCurrentId(null)
    setMessages([])
    setPending([])
    setArtifacts([])
    setError('')
    navigate('/')
  }

  const removeConversation = async (
    event: MouseEvent,
    conversation: Conversation,
  ) => {
    event.preventDefault()
    event.stopPropagation()
    if (!window.confirm(`删除会话「${conversation.title}」？`)) return
    await api(`/api/conversations/${conversation.id}`, { method: 'DELETE' })
    setConversations((items) => items.filter((item) => item.id !== conversation.id))
    if (currentId === conversation.id) newChat()
  }

  const pendingChoices = pending.filter(
    (action) => action.tool === 'ask_user_questions',
  )
  const pendingConfirmations = pending.filter(
    (action) => action.tool !== 'ask_user_questions',
  )

  return (
    <div className="app-shell">
      <header className="app-header">
        <button className="icon-btn mobile-only" onClick={() => setSidebarOpen(true)}>
          ☰
        </button>
        <Link className="brand" to="/">
          <Sparkles size={18} /> SurveyStar AI
        </Link>
        <div className="header-right">
          <span className="points">
            {user ? `${user.ai_points_balance} 点` : '—'}
          </span>
          <Link className="text-link" to="/memories">
            记忆
          </Link>
          <a className="main-site-link" href={`${MAIN_SITE_URL}/surveys`}>
            <ArrowLeft size={14} /> 返回主站
          </a>
        </div>
      </header>

      <div className="workspace">
        <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
          <button className="new-chat-btn" onClick={newChat}>
            <MessageSquarePlus size={16} /> 新建会话
          </button>
          <div className="sidebar-section-title">最近会话</div>
          <div className="conversation-list">
            {conversations.map((conversation) => (
              <button
                key={conversation.id}
                className={`conversation-item ${
                  currentId === conversation.id ? 'active' : ''
                }`}
                onClick={() => {
                  navigate(`/c/${conversation.id}`)
                  setSidebarOpen(false)
                }}
              >
                <span>{conversation.title || '新对话'}</span>
                <span
                  className="conversation-delete"
                  onClick={(event) => removeConversation(event, conversation)}
                >
                  <Trash2 size={13} />
                </span>
              </button>
            ))}
            {conversations.length === 0 && (
              <div className="sidebar-empty">还没有会话</div>
            )}
          </div>

          <div className="sidebar-section-title">产出</div>
          <div className="artifact-list">
            {artifacts.map((artifact) => (
              <button
                key={artifact.id}
                className="artifact-item"
                onClick={() => downloadArtifact(artifact.id, artifact.name)}
              >
                <FileText size={15} />
                <span>{artifact.name}</span>
              </button>
            ))}
            {artifacts.length === 0 && (
              <div className="sidebar-empty">Agent 生成的文件会出现在这里</div>
            )}
          </div>
        </aside>

        {sidebarOpen && (
          <div className="sidebar-backdrop" onClick={() => setSidebarOpen(false)} />
        )}

        <main className="chat-main">
          {messages.length === 0 ? (
            <div className="empty-state">
              <img
                className="empty-mascot"
                src="/agent-mascot.svg"
                alt="SurveyStar AI 助手"
              />
              <h1>今天想让 AI 做什么？</h1>
              <p>创建问卷、生成网页、查看统计、生成报告，或者问平台怎么用。</p>
              <div className="suggestions">
                {SUGGESTIONS.map((suggestion) => (
                  <button key={suggestion} onClick={() => send(suggestion)}>
                    <Plus size={14} /> {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="message-list">
              {messages.map((message) => (
                <ChatMessage key={message.id} message={message} />
              ))}
              {pendingChoices.map((action) => (
                <ChoicePanel
                  key={action.confirmation_id}
                  action={action}
                  busy={confirmBusy}
                  onSubmit={(item, answers) =>
                    resume([
                      {
                        action: item,
                        decision: 'respond',
                        message: JSON.stringify(answers),
                      },
                    ])
                  }
                />
              ))}
              {pendingConfirmations.length > 0 && (
                <ConfirmCard
                  actions={pendingConfirmations}
                  busy={confirmBusy}
                  onSubmit={(decisions) =>
                    resume(
                      decisions.map(({ action, decision }) => ({
                        action,
                        decision,
                      })),
                    )
                  }
                />
              )}
            </div>
          )}

          {error && (
            <div className="error-banner">
              <span>{error}</span>
              <button onClick={() => setError('')}>关闭</button>
            </div>
          )}

          <div className="composer-wrap">
            <Composer
              disabled={pending.length > 0}
              streaming={streaming}
              onSend={send}
              onStop={stop}
            />
            <div className="composer-footer">
              内容由 AI 生成，请仔细甄别。
              {user && (
                <span>
                  <UserRound size={13} /> {user.display_name || user.username}
                </span>
              )}
            </div>
          </div>
        </main>
      </div>
    </div>
  )
}
