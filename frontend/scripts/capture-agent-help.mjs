// 生成 AI 助手与 MCP 帮助文档截图。
//
// 前置条件：
//   - 后端 http://127.0.0.1:8100
//   - 主站前端 http://127.0.0.1:5173
//   - Agent 前端 http://127.0.0.1:5174
//   - 演示账号 Token（HELP_TOKEN，或 seed-help-demo.mjs 生成的临时文件）
//
// 用法：
//   HELP_TOKEN=xxx node scripts/capture-agent-help.mjs

import { chromium } from 'playwright'
import { mkdir, readFile } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const scriptDir = path.dirname(fileURLToPath(import.meta.url))
const outputDir = path.resolve(scriptDir, '../public/help/images')
const baseUrl = (process.env.HELP_BASE_URL || 'http://127.0.0.1:5173').replace(
  /\/$/,
  '',
)
const agentUrl = (
  process.env.HELP_AGENT_URL ||
  process.env.VITE_AGENT_URL ||
  'http://127.0.0.1:5174'
).replace(/\/$/, '')

async function resolveToken() {
  if (process.env.HELP_TOKEN) return process.env.HELP_TOKEN.trim()
  try {
    const token = await readFile(
      path.join(os.tmpdir(), 'survey_help_demo_token.txt'),
      'utf8',
    )
    return token.trim()
  } catch {
    return ''
  }
}

async function settle(page, selector) {
  await page.waitForLoadState('domcontentloaded').catch(() => {})
  if (selector) {
    await page.waitForSelector(selector, { timeout: 15000 })
  }
  await page.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {})
  await page.waitForTimeout(800)
}

async function shoot(page, file) {
  await page.screenshot({
    path: path.join(outputDir, file),
    timeout: 60000,
    animations: 'disabled',
  })
}

// 用红色描边标出文档要强调的入口。
async function highlight(page, selector) {
  await page
    .addStyleTag({
      content: `${selector} {
        outline: 3px solid #f56c6c !important;
        outline-offset: 4px;
        border-radius: 999px;
      }`,
    })
    .catch(() => {})
}

async function main() {
  const token = await resolveToken()
  if (!token) {
    throw new Error('缺少 HELP_TOKEN，无法截取登录后的页面')
  }

  await mkdir(outputDir, { recursive: true })
  const browser = await chromium.launch({
    channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome',
    headless: true,
  })
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 2,
    reducedMotion: 'reduce',
  })
  await context.addInitScript((value) => {
    window.localStorage.setItem('survey_token', value)
  }, token)

  const page = await context.newPage()

  try {
    // 主站顶栏的 AI 助手入口
    await page.goto(`${baseUrl}/surveys`)
    await settle(page, '.app-header')
    await highlight(page, '.agent-entry-link')
    await shoot(page, 'agent-01-entry.png')
    console.log('已截图：agent-01-entry.png')

    // API Token 页面（MCP 文档）
    await page.goto(`${baseUrl}/tokens`)
    await settle(page, '.page-heading')
    await highlight(page, '.page-heading .el-button--primary')
    await shoot(page, 'mcp-01-token.png')
    console.log('已截图：mcp-01-token.png')

    // 通过主站单点登录进入 Agent，截取首页空状态
    await page.goto(`${baseUrl}/agent-entry`)
    await page.waitForURL(/127\.0\.0\.1:5174|localhost:5174/, {
      timeout: 15000,
    })
    await settle(page, '.empty-state')
    await shoot(page, 'agent-02-home.png')
    console.log('已截图：agent-02-home.png')

    // 记忆页面
    await page.goto(`${agentUrl}/memories`)
    await settle(page, '.app-header')
    await shoot(page, 'agent-03-memories.png')
    console.log('已截图：agent-03-memories.png')
  } finally {
    await context.close()
    await browser.close()
  }
}

main().catch((error) => {
  console.error(error)
  process.exitCode = 1
})
