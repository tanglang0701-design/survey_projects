export interface User {
  id: number
  username: string
  display_name?: string | null
  role: string
  ai_points_balance: number
}

export interface Conversation {
  id: number
  title: string
  status: string
  created_at: string
  updated_at: string
}

export interface ToolCall {
  id?: string
  name?: string
  args?: Record<string, unknown>
  result?: string | null
  status?: string
}

export interface Message {
  id: number | string
  role: 'user' | 'assistant' | 'tool' | 'system'
  content: string
  reasoning?: string | null
  tool_calls?: ToolCall[] | null
  status: string
  model?: string | null
  prompt_tokens?: number
  completion_tokens?: number
  points?: number
  created_at?: string
}

export interface ConversationDetail extends Conversation {
  messages: Message[]
}

export interface Artifact {
  id: string
  name: string
  content_type: string
  size: number
  survey_id?: number | null
  storage: string
  created_at: string
  expires_at: string
}

export interface PendingAction {
  confirmation_id: string
  action_index?: number
  tool: string
  arguments: Record<string, unknown>
  preview: Record<string, unknown>
  review_config?: Record<string, unknown>
}
