import { chromium } from 'playwright'
import { mkdir } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

// 帮助手册截图脚本。
//
// 真实截图（需要后端 8100、前端 5173、演示账号）：
//   HELP_USERNAME=help_demo HELP_PASSWORD=*** npm run capture-help
//
// 只生成占位图（前后端都不需要）：
//   HELP_PLACEHOLDER=1 npm run capture-help
//
// 可选环境变量：
//   HELP_BASE_URL   默认 http://127.0.0.1:5173
//   PLAYWRIGHT_CHANNEL  默认 chrome，失败时回退到内置 chromium

const scriptDir = path.dirname(fileURLToPath(import.meta.url))
const outputDir = path.resolve(scriptDir, '../public/help/images')

const baseUrl = (
  process.env.HELP_BASE_URL || 'http://127.0.0.1:5173'
).replace(/\/$/, '')
const username = process.env.HELP_USERNAME || ''
const password = process.env.HELP_PASSWORD || ''
const placeholderMode = process.env.HELP_PLACEHOLDER === '1'

const desktop = { width: 1440, height: 900 }
const mobile = { width: 390, height: 844 }

const shots = [
  {
    file: '01-login.png',
    title: '登录页',
    description: '输入用户名和密码后点击“登录”',
    route: '/login',
    size: desktop,
    auth: false,
    highlight: '.auth-submit',
  },
  {
    file: '02-register.png',
    title: '注册页',
    description: '填写用户名、密码和确认密码，展示名称可选',
    route: '/register',
    size: desktop,
    auth: false,
    highlight: '.auth-submit',
  },
  {
    file: '03-survey-list.png',
    title: '我的问卷列表',
    description: '右上角“新建”创建内容，每行是常用操作',
    route: '/surveys',
    size: desktop,
    auth: true,
    highlight: '.page-heading .el-button--primary',
  },
  {
    file: '04-create.png',
    title: '新建内容',
    description: '先选择类型，再填写标题和说明',
    route: '/surveys/new',
    size: desktop,
    auth: true,
    highlight: '.type-card.active',
  },
  {
    file: '05-survey-edit.png',
    title: '普通问卷编辑器',
    description: '顶部可以预览、保存和发布，下方是题目列表',
    route: 'normal-edit',
    size: desktop,
    auth: true,
    highlight: '.editor-topbar',
  },
  {
    file: '06-publish-confirm.png',
    title: '发布确认弹窗',
    description: '发布前确认题目，发布后普通问卷题目结构锁定',
    route: 'publish-confirm',
    size: desktop,
    auth: true,
  },
  {
    file: '07-stats.png',
    title: '统计页',
    description: '顶部是概览，下方按题目展示统计和导出入口',
    route: 'normal-stats',
    size: desktop,
    auth: true,
    highlight: '.stats-actions',
  },
  {
    file: '08-webpage-edit.png',
    title: '网页编辑器',
    description: '左侧编辑 HTML，右侧实时预览',
    route: 'webpage-edit',
    size: desktop,
    auth: true,
    highlight: '.webpage-editor-grid',
  },
  {
    file: '09-ai-points.png',
    title: 'AI 点数页',
    description: '上方显示余额，下方是消费记录',
    route: '/ai-points',
    size: desktop,
    auth: true,
    highlight: '.ai-points-summary',
  },
  {
    file: '10-help.png',
    title: '帮助中心',
    description: '左侧目录，右侧正文；顶部可以搜索',
    route: '/help',
    size: desktop,
    auth: false,
    highlight: '.help-nav',
  },
  {
    file: '11-answer.png',
    title: '公开答题页',
    description: '带红色星号的题目必须填写，底部是提交按钮',
    route: 'answer',
    size: desktop,
    auth: false,
    highlight: '.public-submit',
  },
  {
    file: '12-answer-mobile.png',
    title: '手机答题页',
    description: '手机上的单列布局，适合在微信中填写',
    route: 'answer',
    size: mobile,
    auth: false,
    highlight: '.public-submit',
  },
]

async function launchBrowser() {
  const channel = process.env.PLAYWRIGHT_CHANNEL || 'chrome'
  try {
    return await chromium.launch({ channel, headless: true })
  } catch (error) {
    console.warn(`无法启动 ${channel}，回退到内置 chromium：${error.message}`)
    return chromium.launch({ headless: true })
  }
}

async function settle(page) {
  await page.waitForLoadState('domcontentloaded').catch(() => {})
  await page.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {})
  await page.waitForTimeout(700)
}

async function highlight(page, selector) {
  if (!selector) return
  await page
    .addStyleTag({
      content: `${selector} {
        outline: 3px solid #f56c6c !important;
        outline-offset: 3px;
        border-radius: 6px;
      }`,
    })
    .catch(() => {})
}

async function capturePlaceholder(browser, shot) {
  const context = await browser.newContext({
    viewport: shot.size,
    deviceScaleFactor: 2,
  })
  const page = await context.newPage()
  const isMobile = shot.size.width < 600

  await page.setContent(`<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <style>
      * { box-sizing: border-box; }
      body {
        margin: 0;
        min-height: 100vh;
        display: grid;
        place-items: center;
        background: #f5f7fb;
        color: #1f2937;
        font-family: system-ui, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
      }
      .card {
        width: ${isMobile ? '86%' : 'min(680px, 78%)'};
        padding: ${isMobile ? '28px 24px' : '48px 52px'};
        background: #fff;
        border: 1px solid #e5e7eb;
        border-radius: 18px;
        box-shadow: 0 20px 60px rgba(15, 23, 42, 0.08);
      }
      .tag {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 999px;
        background: #eff6ff;
        color: #2563eb;
        font-size: 13px;
        font-weight: 600;
      }
      h1 { margin: 18px 0 10px; font-size: 28px; letter-spacing: -0.02em; }
      p { margin: 0 0 8px; color: #6b7280; font-size: 15px; line-height: 1.7; }
      .route { margin-top: 22px; font-family: ui-monospace, Menlo, Consolas, monospace; font-size: 13px; color: #94a3b8; }
      .hint { margin-top: 26px; padding-top: 18px; border-top: 1px dashed #e5e7eb; font-size: 12px; color: #94a3b8; }
    </style>
  </head>
  <body>
    <div class="card">
      <span class="tag">帮助手册示意图</span>
      <h1>${shot.title}</h1>
      <p>${shot.description}</p>
      <p class="route">${shot.route.startsWith('/') ? shot.route : '登录后的页面'}</p>
      <p class="hint">这是占位图。启动前后端并提供演示账号后，运行 npm run capture-help 可替换为真实截图。</p>
    </div>
  </body>
</html>`)

  await page.screenshot({ path: path.join(outputDir, shot.file) })
  await context.close()
}

async function resolveToken() {
  if (process.env.HELP_TOKEN) return process.env.HELP_TOKEN
  return login()
}

async function login() {
  if (!username || !password) return ''
  const response = await fetch(`${baseUrl}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
  if (!response.ok) {
    throw new Error(`登录失败：HTTP ${response.status}`)
  }
  const data = await response.json()
  return data.access_token || ''
}

async function fetchSurveys(token) {
  if (!token) return []
  const response = await fetch(`${baseUrl}/api/surveys?page=1&page_size=50`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!response.ok) {
    throw new Error(`获取问卷列表失败：HTTP ${response.status}`)
  }
  const data = await response.json()
  return data.items || []
}

function publicPath(item) {
  if (!item?.public_url) return ''
  try {
    return new URL(item.public_url).pathname
  } catch {
    return item.public_url
  }
}

async function captureLive(browser, shot, context, routes) {
  const page = await context.newPage()
  try {
    if (shot.route === 'publish-confirm') {
      await page.goto(`${baseUrl}/surveys`)
      await settle(page)
      const draft = routes.draft
      if (!draft) {
        console.log(`跳过 ${shot.file}：没有草稿可用于发布确认`)
        return false
      }
      const row = page
        .locator('.el-table__row', { hasText: draft.title })
        .first()
      await row.getByRole('button', { name: '发布' }).click()
      await page.waitForSelector('.el-message-box', { timeout: 5000 })
      await page.waitForTimeout(300)
      await page.screenshot({ path: path.join(outputDir, shot.file) })
      await page.getByRole('button', { name: '取消' }).click()
      return true
    }

    let pathname = shot.route
    if (shot.route === 'normal-edit') {
      if (!routes.normal) {
        console.log(`跳过 ${shot.file}：没有普通问卷`)
        return false
      }
      pathname = `/surveys/${routes.normal.id}/edit`
    } else if (shot.route === 'normal-stats') {
      if (!routes.normal) {
        console.log(`跳过 ${shot.file}：没有普通问卷`)
        return false
      }
      pathname = `/surveys/${routes.normal.id}/stats`
    } else if (shot.route === 'webpage-edit') {
      if (!routes.webpage) {
        console.log(`跳过 ${shot.file}：没有网页内容`)
        return false
      }
      pathname = `/surveys/${routes.webpage.id}/webpage`
    } else if (shot.route === 'answer') {
      if (!routes.publishedNormal) {
        console.log(`跳过 ${shot.file}：没有已发布的普通问卷`)
        return false
      }
      pathname = publicPath(routes.publishedNormal)
    }

    await page.goto(`${baseUrl}${pathname}`)
    await settle(page)
    await highlight(page, shot.highlight)
    await page.screenshot({ path: path.join(outputDir, shot.file) })
    return true
  } finally {
    await page.close()
  }
}

async function main() {
  await mkdir(outputDir, { recursive: true })
  const browser = await launchBrowser()

  try {
    if (placeholderMode) {
      for (const shot of shots) {
        await capturePlaceholder(browser, shot)
        console.log(`已生成占位图：${shot.file}`)
      }
      console.log(`\n占位图输出目录：${outputDir}`)
      return
    }

    let token = ''
    try {
      token = await resolveToken()
    } catch (error) {
      console.warn(`${error.message}，将只截取公开页面`)
    }

    const surveys = await fetchSurveys(token).catch((error) => {
      console.warn(`${error.message}，将跳过登录后的页面`)
      return []
    })

    const routes = {
      normal:
        surveys.find(
          (item) => item.type === 'normal' && item.status === 'published',
        ) || surveys.find((item) => item.type === 'normal'),
      publishedNormal: surveys.find(
        (item) => item.type === 'normal' && item.status === 'published',
      ),
      webpage: surveys.find((item) => item.type === 'webpage'),
      draft: surveys.find((item) => item.status === 'draft'),
    }

    const publicContext = await browser.newContext({
      viewport: desktop,
      deviceScaleFactor: 2,
    })
    const mobileContext = await browser.newContext({
      viewport: mobile,
      deviceScaleFactor: 2,
    })
    const authContext = await browser.newContext({
      viewport: desktop,
      deviceScaleFactor: 2,
    })
    if (token) {
      await authContext.addInitScript((value) => {
        window.localStorage.setItem('survey_token', value)
      }, token)
    }

    let captured = 0
    for (const shot of shots) {
      const isMobileShot = shot.size.width < 600
      const context = shot.auth
        ? authContext
        : isMobileShot
          ? mobileContext
          : publicContext
      if (shot.auth && !token) {
        console.log(`跳过 ${shot.file}：没有登录凭证`)
        continue
      }
      try {
        const ok = await captureLive(browser, shot, context, routes)
        if (ok) {
          captured += 1
          console.log(`已截图：${shot.file}`)
        }
      } catch (error) {
        console.warn(`截图失败 ${shot.file}：${error.message}`)
      }
    }

    await publicContext.close()
    await mobileContext.close()
    await authContext.close()
    console.log(`\n完成 ${captured}/${shots.length} 张，输出目录：${outputDir}`)
  } finally {
    await browser.close()
  }
}

main().catch((error) => {
  console.error(error)
  process.exitCode = 1
})
