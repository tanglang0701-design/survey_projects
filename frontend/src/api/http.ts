import axios from 'axios'

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(status: number, message: string, detail?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

function normalizeError(error: any): ApiError {
  const status = error.response?.status ?? 0
  const data = error.response?.data
  let message = '请求失败，请稍后重试'

  if (typeof data?.detail === 'string') {
    message = data.detail
  } else if (Array.isArray(data?.detail)) {
    message = data.detail.map((item: any) => item.msg).join('；')
  } else if (error.code === 'ECONNABORTED') {
    message = '请求超时，请检查网络'
  }

  return new ApiError(status, message, data?.detail)
}

export const http = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem('survey_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const url = error.config?.url ?? ''
    const isAuthEndpoint =
      url.includes('/auth/login') || url.includes('/auth/register')

    if ((status === 401 || status === 403) && !isAuthEndpoint) {
      localStorage.removeItem('survey_token')
      const redirect = encodeURIComponent(
        window.location.pathname + window.location.search,
      )
      window.location.assign(`/login?redirect=${redirect}`)
    }

    return Promise.reject(normalizeError(error))
  },
)

export default http
