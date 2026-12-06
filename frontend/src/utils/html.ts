/**
 * 给预览 HTML 注入 <base target="_blank">，让外部链接默认在新标签页打开。
 * 与后端 prepare_public_html 保持一致；不改变相对 URL 的解析规则。
 */
export function withBaseTarget(html: string): string {
  if (!html) return html
  if (/<base\b[^>]*\btarget\s*=/i.test(html)) return html

  const baseTag = '<base target="_blank">'
  const head = /<head\b[^>]*>/i.exec(html)
  if (head) {
    const index = head.index + head[0].length
    return html.slice(0, index) + baseTag + html.slice(index)
  }

  const htmlTag = /<html\b[^>]*>/i.exec(html)
  if (htmlTag) {
    const index = htmlTag.index + htmlTag[0].length
    return html.slice(0, index) + baseTag + html.slice(index)
  }

  return baseTag + html
}
