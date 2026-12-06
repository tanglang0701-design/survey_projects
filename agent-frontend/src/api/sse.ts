import { ApiError, apiUrl, getToken, redirectToMainLogin } from './client'

export interface SSEHandlers {
  onEvent: (event: string, data: any) => void
}

export async function streamSSE(
  path: string,
  body: unknown,
  handlers: SSEHandlers,
  signal?: AbortSignal,
): Promise<void> {
  const token = getToken()
  const response = await fetch(apiUrl(path), {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
    signal,
  })
  if (response.status === 401) {
    redirectToMainLogin()
    throw new ApiError('登录已过期', 401, 'sso_required')
  }
  if (!response.ok) {
    let message = `请求失败（${response.status}）`
    try {
      const payload = await response.json()
      message = payload?.message || payload?.detail || message
    } catch {
      // ignore
    }
    throw new ApiError(message, response.status)
  }
  if (!response.body) throw new ApiError('浏览器不支持流式响应', 500)

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let event = 'message'
  let dataLines: string[] = []

  const dispatch = () => {
    if (dataLines.length === 0) {
      event = 'message'
      return
    }
    const raw = dataLines.join('\n')
    let data: any = raw
    try {
      data = raw ? JSON.parse(raw) : null
    } catch {
      // keep text
    }
    handlers.onEvent(event, data)
    event = 'message'
    dataLines = []
  }

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split(/\r?\n/)
    buffer = lines.pop() || ''
    for (const line of lines) {
      if (line === '') {
        dispatch()
      } else if (line.startsWith('event:')) {
        event = line.slice(6).trim()
      } else if (line.startsWith('data:')) {
        dataLines.push(line.slice(5).trimStart())
      }
    }
  }
  if (buffer.trim()) {
    if (buffer.startsWith('data:')) dataLines.push(buffer.slice(5).trimStart())
    dispatch()
  }
}
