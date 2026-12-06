import { useState } from 'react'
import {
  ChevronDown,
  ChevronRight,
  Download,
  ExternalLink,
  FileText,
  LoaderCircle,
  Wrench,
} from 'lucide-react'

import { MAIN_SITE_URL, downloadArtifact } from '../api/client'
import type { ToolCall } from '../types'

function parseResult(tool: ToolCall): any {
  if (!tool.result) return null
  if (typeof tool.result !== 'string') return tool.result
  try {
    return JSON.parse(tool.result)
  } catch {
    return tool.result
  }
}

function surveyLinks(result: any) {
  if (!result || typeof result !== 'object' || !result.id) return null
  const id = result.id
  const type = result.type
  const links = []
  if (type === 'webpage') {
    links.push({ label: '编辑网页', href: `${MAIN_SITE_URL}/surveys/${id}/webpage` })
  } else {
    links.push({ label: '编辑问卷', href: `${MAIN_SITE_URL}/surveys/${id}/edit` })
    links.push({ label: '查看统计', href: `${MAIN_SITE_URL}/surveys/${id}/stats` })
  }
  if (result.public_url) {
    links.push({
      label: type === 'webpage' ? '访问网页' : '作答链接',
      href: result.public_url,
    })
  }
  return links
}

export function ToolCard({ tool }: { tool: ToolCall }) {
  const [open, setOpen] = useState(false)
  const result = parseResult(tool)
  const running = tool.status === 'running'
  const failed = tool.status === 'error'
  const pending = tool.status === 'pending_confirmation'
  const statusLabel = running
    ? '执行中'
    : pending
      ? '待确认'
      : tool.status === 'approved'
        ? '已确认'
        : tool.status === 'answered'
          ? '已回答'
          : tool.status === 'rejected'
            ? '已取消'
            : failed
              ? '失败'
              : '完成'
  const links = surveyLinks(result)
  const artifact =
    tool.name === 'save_artifact' && result && typeof result === 'object'
      ? result
      : null

  return (
    <div className={`tool-card ${failed ? 'tool-card-error' : ''}`}>
      <button className="tool-card-head" onClick={() => setOpen((value) => !value)}>
        {running ? (
          <LoaderCircle size={15} className="spin" />
        ) : (
          <Wrench size={15} />
        )}
        <span className="tool-name">{tool.name}</span>
        <span className={`tool-status ${running ? 'is-running' : ''}`}>
          {statusLabel}
        </span>
        {open ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
      </button>
      {links && links.length > 0 && (
        <div className="tool-actions">
          {links.map((link) => (
            <a
              key={link.href}
              href={link.href}
              target="_blank"
              rel="noopener noreferrer"
            >
              <ExternalLink size={14} /> {link.label}
            </a>
          ))}
        </div>
      )}
      {artifact && (
        <div className="artifact-inline">
          <FileText size={16} />
          <span>{artifact.name || '工件'}</span>
          <button
            onClick={() => downloadArtifact(artifact.id, artifact.name)}
            title="下载"
          >
            <Download size={14} /> 下载
          </button>
        </div>
      )}
      {open && (
        <div className="tool-detail">
          <div>
            <strong>参数</strong>
            <pre>{JSON.stringify(tool.args || {}, null, 2)}</pre>
          </div>
          {tool.result && (
            <div>
              <strong>结果</strong>
              <pre>
                {typeof result === 'string'
                  ? result.slice(0, 4000)
                  : JSON.stringify(result, null, 2).slice(0, 4000)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
