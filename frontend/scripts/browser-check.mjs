import { chromium } from 'playwright'

// 用法（后端 8100、前端 5173 已启动）：
//   npm run browser-check
// 默认针对当前示例网页；可用环境变量覆盖：
//   WEBPAGE_URL / RAW_URL / SURVEY_TITLE / LINK_NAME / PLAYWRIGHT_CHANNEL
const WEBPAGE_URL =
  process.env.WEBPAGE_URL || 'http://127.0.0.1:5173/s/oFFuz_bI'
const RAW_URL =
  process.env.RAW_URL ||
  'http://127.0.0.1:8100/api/public/pages/oFFuz_bI/raw'
const SURVEY_TITLE = process.env.SURVEY_TITLE || '活动满意度调查'
const LINK_NAME = process.env.LINK_NAME || '作答'

async function main() {
  const raw = await fetch(RAW_URL)
  const csp = raw.headers.get('content-security-policy') || ''
  console.log('CSP:', csp)
  console.log(
    'CSP_HAS_ESCAPE:',
    csp.includes('allow-popups-to-escape-sandbox'),
  )

  const browser = await chromium.launch({
    channel: process.env.PLAYWRIGHT_CHANNEL || 'chrome',
    headless: true,
  })
  const context = await browser.newContext()
  const page = await context.newPage()
  const pageErrors = []
  page.on('pageerror', (error) => pageErrors.push(`pageerror: ${error.message}`))
  page.on('console', (message) => {
    if (message.type() === 'error') {
      pageErrors.push(`console: ${message.text()}`)
    }
  })
  page.on('response', (response) => {
    if (response.status() === 404) {
      pageErrors.push(`404: ${response.url()}`)
    }
  })

  await page.goto(WEBPAGE_URL, { waitUntil: 'domcontentloaded' })
  const iframe = page.locator('iframe')
  await iframe.waitFor({ timeout: 15000 })
  const sandbox = await iframe.getAttribute('sandbox')
  console.log('IFRAME_SANDBOX:', sandbox)
  console.log(
    'IFRAME_SANDBOX_HAS_ESCAPE:',
    Boolean(sandbox?.includes('allow-popups-to-escape-sandbox')),
  )

  const frame = page.frameLocator('iframe')
  const link = frame.getByRole('link', { name: LINK_NAME })
  await link.waitFor({ timeout: 15000 })
  console.log('LINK_HREF:', await link.getAttribute('href'))
  console.log('LINK_TARGET:', await link.getAttribute('target'))

  const popupPromise = page.waitForEvent('popup', { timeout: 15000 })
  await link.click()
  const popup = await popupPromise
  await popup.waitForLoadState('domcontentloaded')
  console.log('POPUP_URL:', popup.url())

  const popupErrors = []
  popup.on('pageerror', (error) =>
    popupErrors.push(`pageerror: ${error.message}`),
  )
  popup.on('console', (message) => {
    if (message.type() === 'error') {
      popupErrors.push(`console: ${message.text()}`)
    }
  })

  await popup.getByText(SURVEY_TITLE).waitFor({ timeout: 20000 })
  console.log('SURVEY_TITLE_VISIBLE: true')

  const storage = await popup.evaluate(() => {
    localStorage.setItem('__browser_check__', 'ok')
    return localStorage.getItem('__browser_check__')
  })
  console.log('LOCALSTORAGE_OK:', storage === 'ok')

  await popup.getByRole('button', { name: '提交' }).waitFor({ timeout: 5000 })
  console.log('SUBMIT_BUTTON_VISIBLE: true')

  await popup.screenshot({ path: 'browser-check-survey.png', fullPage: true })
  await page.screenshot({ path: 'browser-check-webpage.png', fullPage: true })

  console.log('POPUP_ERRORS:', popupErrors.length ? popupErrors : 'none')
  console.log('PAGE_ERRORS:', pageErrors.length ? pageErrors : 'none')
  await browser.close()
}

main().catch((error) => {
  console.error('BROWSER_CHECK_FAILED:', error)
  process.exit(1)
})
