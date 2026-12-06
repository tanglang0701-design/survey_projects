import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Plus, Save, Trash2 } from 'lucide-react'

import { api } from '../api/client'

interface Memory {
  id: number
  key: string
  value: string
  category: string
  updated_at: string
  expires_at: string
  source_conversation_id?: number | null
}

const CATEGORIES = [
  { value: 'preference', label: '偏好' },
  { value: 'style', label: '风格' },
  { value: 'fact', label: '事实' },
  { value: 'other', label: '其他' },
]

export function MemoryView() {
  const [items, setItems] = useState<Memory[]>([])
  const [maxItems, setMaxItems] = useState(50)
  const [error, setError] = useState('')
  const [key, setKey] = useState('')
  const [value, setValue] = useState('')
  const [category, setCategory] = useState('preference')
  const [editing, setEditing] = useState<number | null>(null)
  const [editValue, setEditValue] = useState('')

  const load = async () => {
    try {
      const data = await api<{ items: Memory[]; max_items: number }>('/api/memories')
      setItems(data.items)
      setMaxItems(data.max_items)
    } catch (err: any) {
      setError(err?.message || '加载失败')
    }
  }

  useEffect(() => {
    load()
  }, [])

  const add = async () => {
    if (!key.trim() || !value.trim()) return
    setError('')
    try {
      await api('/api/memories', {
        method: 'POST',
        body: JSON.stringify({ key, value, category }),
      })
      setKey('')
      setValue('')
      await load()
    } catch (err: any) {
      setError(err?.message || '保存失败')
    }
  }

  const save = async (item: Memory) => {
    try {
      await api(`/api/memories/${item.id}`, {
        method: 'PUT',
        body: JSON.stringify({ value: editValue }),
      })
      setEditing(null)
      await load()
    } catch (err: any) {
      setError(err?.message || '保存失败')
    }
  }

  const remove = async (item: Memory) => {
    if (!window.confirm(`删除记忆「${item.key}」？`)) return
    await api(`/api/memories/${item.id}`, { method: 'DELETE' })
    await load()
  }

  const clear = async () => {
    if (!window.confirm('清空全部记忆？此操作不可撤销。')) return
    await api('/api/memories/clear', {
      method: 'POST',
      body: JSON.stringify({ confirm: true }),
    })
    await load()
  }

  return (
    <div className="page-shell">
      <header className="app-header">
        <Link className="brand" to="/">
          <ArrowLeft size={17} /> 返回对话
        </Link>
        <span className="points">{items.length}/{maxItems} 条</span>
      </header>
      <main className="memory-page">
        <div className="page-title">
          <div>
            <h1>长期记忆</h1>
            <p>只有你明确要求记住的内容才会出现在这里；可随时删除。</p>
          </div>
          {items.length > 0 && (
            <button className="btn btn-ghost danger" onClick={clear}>
              清空全部
            </button>
          )}
        </div>

        {error && <div className="error-banner">{error}</div>}

        <div className="memory-add">
          <input
            placeholder="key，例如 report_tone"
            value={key}
            onChange={(event) => setKey(event.target.value)}
          />
          <input
            placeholder="要记住的内容"
            value={value}
            onChange={(event) => setValue(event.target.value)}
          />
          <select value={category} onChange={(event) => setCategory(event.target.value)}>
            {CATEGORIES.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
          <button className="btn btn-primary" onClick={add}>
            <Plus size={15} /> 添加
          </button>
        </div>

        <div className="memory-list">
          {items.map((item) => (
            <div className="memory-card" key={item.id}>
              <div className="memory-card-head">
                <strong>{item.key}</strong>
                <span className="memory-category">
                  {CATEGORIES.find((c) => c.value === item.category)?.label ||
                    item.category}
                </span>
                <span className="memory-time">
                  {new Date(item.updated_at).toLocaleString()}
                </span>
              </div>
              {editing === item.id ? (
                <div className="memory-edit">
                  <textarea
                    value={editValue}
                    onChange={(event) => setEditValue(event.target.value)}
                    rows={3}
                  />
                  <div className="memory-actions">
                    <button className="btn btn-ghost" onClick={() => setEditing(null)}>
                      取消
                    </button>
                    <button className="btn btn-primary" onClick={() => save(item)}>
                      <Save size={14} /> 保存
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <p>{item.value}</p>
                  <div className="memory-actions">
                    <button
                      className="btn btn-ghost"
                      onClick={() => {
                        setEditing(item.id)
                        setEditValue(item.value)
                      }}
                    >
                      编辑
                    </button>
                    <button className="btn btn-ghost danger" onClick={() => remove(item)}>
                      <Trash2 size={14} /> 删除
                    </button>
                  </div>
                </>
              )}
            </div>
          ))}
          {items.length === 0 && (
            <div className="empty-card">还没有记忆。在对话中说“记住……”即可添加。</div>
          )}
        </div>
      </main>
    </div>
  )
}
