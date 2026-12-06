import { Navigate, Route, Routes, useLocation } from 'react-router-dom'

import { getToken, MAIN_SITE_URL } from './api/client'
import { ChatView } from './views/ChatView'
import { MemoryView } from './views/MemoryView'
import { SsoView } from './views/SsoView'

function RequireAuth({ children }: { children: React.ReactNode }) {
  const location = useLocation()
  if (!getToken()) {
    return (
      <div className="center-screen">
        <div className="loading-card">
          <h2>需要从主站进入</h2>
          <p>AI 助手使用主站登录态，请回到主站点击「AI 助手」。</p>
          <a
            className="btn btn-primary"
            href={`${MAIN_SITE_URL}/agent-entry?redirect=${encodeURIComponent(
              location.pathname,
            )}`}
          >
            返回主站
          </a>
        </div>
      </div>
    )
  }
  return <>{children}</>
}

export default function App() {
  return (
    <Routes>
      <Route path="/sso" element={<SsoView />} />
      <Route
        path="/"
        element={
          <RequireAuth>
            <ChatView />
          </RequireAuth>
        }
      />
      <Route
        path="/c/:id"
        element={
          <RequireAuth>
            <ChatView />
          </RequireAuth>
        }
      />
      <Route
        path="/memories"
        element={
          <RequireAuth>
            <MemoryView />
          </RequireAuth>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
