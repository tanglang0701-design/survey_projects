// 开发环境演示数据脚本：创建 help_demo 账号、一份已发布问卷（含示例答卷）、
// 一个已发布网页和一份草稿，供 capture-help.mjs 生成帮助截图。
// 会向当前后端连接的数据库写入数据，请勿在生产环境随意运行。
// 用法：node scripts/seed-help-demo.mjs

import crypto from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'

const BASE = 'http://127.0.0.1:8100'
const statePath = path.join(os.tmpdir(), 'survey_help_demo_seed.json')
const tokenPath = path.join(os.tmpdir(), 'survey_help_demo_token.txt')

async function request(pathname, { method = 'GET', token, body } = {}) {
  const response = await fetch(`${BASE}${pathname}`, {
    method,
    headers: {
      ...(body ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  })
  const text = await response.text()
  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = text
  }
  if (!response.ok) {
    const error = new Error(
      `${method} ${pathname} -> ${response.status}: ${
        typeof data === 'string' ? data : JSON.stringify(data)
      }`,
    )
    error.status = response.status
    throw error
  }
  return data
}

async function ensureUser() {
  const username = 'help_demo'
  const password = `Hd-${crypto.randomBytes(18).toString('base64url')}`
  try {
    const data = await request('/api/auth/register', {
      method: 'POST',
      body: { username, password, display_name: '帮助演示账号' },
    })
    await writeFile(statePath, JSON.stringify({ username, password }), 'utf8')
    return data.access_token
  } catch (error) {
    if (error.status !== 409) throw error
  }

  try {
    const state = JSON.parse(await readFile(statePath, 'utf8'))
    const data = await request('/api/auth/login', {
      method: 'POST',
      body: { username: state.username, password: state.password },
    })
    return data.access_token
  } catch {
    throw new Error(
      'help_demo 已存在，但本地没有可用密码。请先处理该账号（停用或改密）后重试。',
    )
  }
}

const questions = [
  {
    type: 'single_choice',
    title: '你所在的部门',
    description: '',
    required: true,
    settings: {},
    options: [
      { label: '研发' },
      { label: '产品' },
      { label: '运营' },
      { label: '其他' },
    ],
  },
  {
    type: 'multiple_choice',
    title: '你最关注哪些方面',
    description: '最多选择 3 项',
    required: true,
    settings: { min_selected: 1, max_selected: 3 },
    options: [
      { label: '工作氛围' },
      { label: '成长空间' },
      { label: '薪酬福利' },
      { label: '工作强度' },
    ],
  },
  {
    type: 'rating',
    title: '整体满意度',
    description: '',
    required: true,
    settings: { max: 5, min_label: '非常不满意', max_label: '非常满意' },
    options: [],
  },
  {
    type: 'text',
    title: '还有什么建议？',
    description: '选填',
    required: false,
    settings: {
      multiline: true,
      max_length: 500,
      placeholder: '欢迎补充',
    },
    options: [],
  },
]

const sampleAnswers = [
  { department: 0, focus: [0, 1], rating: 5, text: '希望多一些跨部门交流。' },
  { department: 1, focus: [1, 2], rating: 4, text: '流程可以再简化一些。' },
  { department: 2, focus: [0, 3], rating: 5, text: '整体氛围不错，继续保持。' },
  { department: 0, focus: [1], rating: 4, text: '培训机会可以再多一点。' },
  { department: 3, focus: [2, 3], rating: 3, text: '希望优化会议节奏。' },
]

const webpageHtml = `<!DOCTYPE html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>产品介绍</title>
    <style>
      * { box-sizing: border-box; }
      body { margin: 0; font-family: system-ui, "PingFang SC", "Microsoft YaHei", sans-serif; color: #1f2937; background: #f8fafc; }
      header { padding: 64px 24px; text-align: center; background: linear-gradient(135deg, #dbeafe, #eef2ff); }
      h1 { margin: 0 0 12px; font-size: 40px; letter-spacing: -0.03em; }
      header p { margin: 0; color: #475569; font-size: 18px; }
      main { max-width: 960px; margin: 0 auto; padding: 48px 24px; }
      .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 20px; }
      .card { padding: 24px; background: #fff; border: 1px solid #e5e7eb; border-radius: 16px; }
      .card h2 { margin: 0 0 8px; font-size: 18px; }
      .card p { margin: 0; color: #64748b; line-height: 1.7; }
      footer { padding: 24px; text-align: center; color: #94a3b8; font-size: 14px; }
    </style>
  </head>
  <body>
    <header>
      <h1>轻量问卷平台</h1>
      <p>创建、发布和分析问卷，也可以发布一整段网页。</p>
    </header>
    <main>
      <div class="grid">
        <section class="card"><h2>快速创建</h2><p>四种题型、拖拽式排序，几分钟完成一份问卷。</p></section>
        <section class="card"><h2>匿名收集</h2><p>分享链接即可填写，答题者无需注册。</p></section>
        <section class="card"><h2>实时统计</h2><p>回收数量、选项分布和评分均值一目了然。</p></section>
        <section class="card"><h2>一键导出</h2><p>支持 CSV 和 XLSX，中文不乱码。</p></section>
      </div>
    </main>
    <footer>本页面由帮助手册演示数据生成，仅用于截图。</footer>
  </body>
</html>`

async function main() {
  const token = await ensureUser()
  const list = await request('/api/surveys?page=1&page_size=50', { token })

  let survey = list.items.find((item) => item.title === '员工满意度调查')
  if (!survey) {
    survey = await request('/api/surveys', {
      method: 'POST',
      token,
      body: {
        type: 'normal',
        title: '员工满意度调查',
        description: '匿名填写，约 2 分钟',
      },
    })
  }

  let detail = await request(`/api/surveys/${survey.id}`, { token })
  if (detail.status === 'draft') {
    detail = await request(`/api/surveys/${survey.id}`, {
      method: 'PUT',
      token,
      body: {
        title: '员工满意度调查',
        description: '匿名填写，约 2 分钟',
        closes_at: null,
        settings: {
          thank_you_text: '感谢你的反馈！',
          footer_text: '本问卷匿名收集，仅用于统计分析',
        },
        questions,
      },
    })
    detail = await request(`/api/surveys/${survey.id}/publish`, {
      method: 'POST',
      token,
    })
  }

  const single = detail.questions.find((q) => q.type === 'single_choice')
  const multi = detail.questions.find((q) => q.type === 'multiple_choice')
  const rating = detail.questions.find((q) => q.type === 'rating')
  const text = detail.questions.find((q) => q.type === 'text')

  if (single && multi && rating && text) {
    for (let i = 0; i < sampleAnswers.length; i += 1) {
      const sample = sampleAnswers[i]
      await request(`/api/public/surveys/${detail.slug}/responses`, {
        method: 'POST',
        body: {
          submission_token: `00000000-0000-4000-8000-00000000000${i + 1}`,
          duration_seconds: 60 + i * 15,
          answers: [
            {
              question_id: single.id,
              option_ids: [single.options[sample.department].id],
            },
            {
              question_id: multi.id,
              option_ids: sample.focus.map((index) => multi.options[index].id),
            },
            { question_id: rating.id, number_value: sample.rating },
            { question_id: text.id, text_value: sample.text },
          ],
        },
      })
    }
  }

  let webpage = list.items.find((item) => item.title === '产品介绍页')
  if (!webpage) {
    webpage = await request('/api/surveys', {
      method: 'POST',
      token,
      body: {
        type: 'webpage',
        title: '产品介绍页',
        description: '帮助手册演示网页',
      },
    })
    let pageDetail = await request(`/api/surveys/${webpage.id}`, { token })
    if (pageDetail.status === 'draft') {
      pageDetail = await request(`/api/surveys/${webpage.id}`, {
        method: 'PUT',
        token,
        body: {
          title: '产品介绍页',
          description: '帮助手册演示网页',
          closes_at: null,
          settings: { thank_you_text: '', footer_text: '' },
          html_content: webpageHtml,
        },
      })
      await request(`/api/surveys/${webpage.id}/publish`, {
        method: 'POST',
        token,
      })
    }
  }

  const draftTitle = '活动报名表（草稿）'
  let draft = list.items.find((item) => item.title === draftTitle)
  if (!draft) {
    draft = await request('/api/surveys', {
      method: 'POST',
      token,
      body: {
        type: 'normal',
        title: draftTitle,
        description: '用于演示草稿状态和发布确认',
      },
    })
  }

  await writeFile(tokenPath, token, 'utf8')
  console.log(`演示账号：help_demo`)
  console.log(`普通问卷 id=${survey.id}，slug=${detail.slug}`)
  console.log(`网页 id=${webpage.id}`)
  console.log(`草稿 id=${draft.id}`)
  console.log(`token 已写入临时文件：${tokenPath}`)
}

main().catch((error) => {
  console.error(error)
  process.exitCode = 1
})
