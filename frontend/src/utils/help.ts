import MarkdownIt from 'markdown-it'

export interface HelpDoc {
  slug: string
  title: string
  order: number
  audience: 'creator' | 'respondent' | 'all'
  summary: string
  keywords: string[]
  updated: string
  relatedRoutes: string[]
  content: string
  searchText: string
}

const md = new MarkdownIt({
  // 帮助内容来自仓库内的受控 Markdown，仍然关闭原始 HTML，避免误注入。
  html: false,
  linkify: false,
  breaks: false,
})

const defaultImageRenderer = md.renderer.rules.image

md.renderer.rules.image = (tokens, idx, options, env, self) => {
  const token = tokens[idx]
  token.attrSet('loading', 'lazy')
  token.attrSet('class', 'help-image')
  if (defaultImageRenderer) {
    return defaultImageRenderer(tokens, idx, options, env, self)
  }
  return self.renderToken(tokens, idx, options)
}

md.renderer.rules.link_open = (tokens, idx, options, env, self) => {
  const href = String(tokens[idx].attrGet('href') ?? '')
  if (/^https?:\/\//i.test(href)) {
    tokens[idx].attrSet('target', '_blank')
    tokens[idx].attrSet('rel', 'noopener noreferrer')
  }
  return self.renderToken(tokens, idx, options)
}

function parseFrontmatter(source: string): {
  data: Record<string, string>
  body: string
} {
  const match = source.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?/)
  if (!match) {
    return { data: {}, body: source }
  }

  const data: Record<string, string> = {}
  for (const line of match[1].split(/\r?\n/)) {
    const separator = line.indexOf(':')
    if (separator <= 0) continue
    const key = line.slice(0, separator).trim()
    if (!key) continue
    let value = line.slice(separator + 1).trim()
    if (
      (value.startsWith('"') && value.endsWith('"')) ||
      (value.startsWith("'") && value.endsWith("'"))
    ) {
      value = value.slice(1, -1)
    }
    data[key] = value
  }

  return { data, body: source.slice(match[0].length) }
}

function splitList(value: string | undefined): string[] {
  if (!value) return []
  return value
    .split(/[,，]/)
    .map((item) => item.trim())
    .filter(Boolean)
}

function parseDoc(path: string, source: string): HelpDoc {
  const { data, body } = parseFrontmatter(source)
  const fileSlug = path.split('/').pop()?.replace(/\.md$/i, '') ?? ''
  const slug = (data.slug || fileSlug).trim()
  const title = (data.title || slug).trim()
  const summary = (data.summary || '').trim()
  const keywords = splitList(data.keywords)
  const audience =
    data.audience === 'creator' ||
    data.audience === 'respondent' ||
    data.audience === 'all'
      ? data.audience
      : 'all'
  const order = Number.parseInt(data.order || '', 10)

  return {
    slug,
    title,
    order: Number.isFinite(order) ? order : 999,
    audience,
    summary,
    keywords,
    updated: (data.updated || '').trim(),
    relatedRoutes: splitList(data.related_routes),
    // 页面头部已经展示 frontmatter 标题，去掉正文开头重复的一级标题。
    content: body.trim().replace(/^#\s+[^\n]*\n+/, ''),
    searchText: [title, summary, keywords.join(' '), body]
      .join('\n')
      .toLowerCase(),
  }
}

const rawModules = import.meta.glob('../../../content/help/*.md', {
  query: '?raw',
  import: 'default',
  eager: true,
}) as Record<string, string>

export const helpDocs: HelpDoc[] = Object.entries(rawModules)
  .map(([path, source]) => parseDoc(path, source))
  .sort((a, b) => a.order - b.order || a.title.localeCompare(b.title, 'zh-CN'))

export function renderMarkdown(source: string): string {
  return md.render(source)
}

export function getHelpDoc(slug: string | undefined): HelpDoc | undefined {
  if (!slug) return helpDocs[0]
  return helpDocs.find((doc) => doc.slug === slug)
}
