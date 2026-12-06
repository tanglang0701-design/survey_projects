export const MAIN_SITE_URL =
  import.meta.env.VITE_MAIN_SITE_URL || 'http://127.0.0.1:5173'

const TOKEN_KEY = 'agent_jwt'

// 生产环境部署在 /agent/ 子路径时，API 也走 /agent/api；本地开发默认 /api。
const API_BASE = (import.meta.env.VITE_API_BASE || '/api').replace(/\/$/, '')

export function apiUrl(path: string): string {
  if (path === '/api') return API_BASE
  if (path.startsWith('/api/')) return `${API_BASE}${path.slice(4)}`
  return path
}

export function getToken(): string | null {
  return sessionStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string): void {
  sessionStorage.setItem(TOKEN_KEY, token)
}

export function clearToken(): void {
  sessionStorage.removeItem(TOKEN_KEY)
}

export function redirectToMainLogin(): void {
  clearToken()
  window.location.replace(`${MAIN_SITE_URL}/agent-entry`)
}

export class ApiError extends Error {
  status: number
  code?: string

  constructor(message: string, status: number, code?: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = getToken()
  const headers = new Headers(options.headers || {})
  headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(apiUrl(path), { ...options, headers })
  if (response.status === 401 && !path.includes('/auth/sso')) {
    redirectToMainLogin()
    throw new ApiError('登录已过期', 401, 'sso_required')
  }
  const text = await response.text()
  let payload: any = null
  try {
    payload = text ? JSON.parse(text) : null
  } catch {
    payload = text
  }
  if (!response.ok) {
    throw new ApiError(
      payload?.message || payload?.detail || `请求失败（${response.status}）`,
      response.status,
      payload?.code,
    )
  }
  return payload as T
}

export function artifactDownloadUrl(id: string): string {
  return apiUrl(`/api/artifacts/${encodeURIComponent(id)}/download`)
}

export async function downloadArtifact(id: string, name: string): Promise<void> {
  const token = getToken()
  const response = await fetch(artifactDownloadUrl(id), {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (!response.ok) throw new ApiError('下载失败', response.status)
  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = name || 'artifact'
  anchor.click()
  URL.revokeObjectURL(url)
}
