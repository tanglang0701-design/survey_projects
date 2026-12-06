import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { api, MAIN_SITE_URL, setToken } from '../api/client'

let ssoInFlight = false

export function SsoView() {
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const started = useRef(false)

  useEffect(() => {
    if (started.current || ssoInFlight) return
    started.current = true
    ssoInFlight = true
    const code = new URLSearchParams(window.location.search).get('code')
    if (!code) {
      setError('缺少授权码，请从主站重新进入')
      return
    }
    api<{ access_token: string }>('/api/auth/sso', {
      method: 'POST',
      body: JSON.stringify({ code }),
    })
      .then((data) => {
        setToken(data.access_token)
        navigate('/', { replace: true })
      })
      .catch((err) => setError(err?.message || '登录失败'))
  }, [navigate])

  return (
    <div className="center-screen">
      <div className="loading-card">
        {error ? (
          <>
            <h2>无法进入 AI 助手</h2>
            <p>{error}</p>
            <a className="btn btn-primary" href={`${MAIN_SITE_URL}/agent-entry`}>
              返回主站重新进入
            </a>
          </>
        ) : (
          <>
            <div className="spinner" />
            <p>正在登录…</p>
          </>
        )}
      </div>
    </div>
  )
}
