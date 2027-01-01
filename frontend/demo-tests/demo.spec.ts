import { expect, test as base, type Page } from '@playwright/test'
import { readFile } from 'node:fs/promises'
import { createGallery } from '../evidence-capture/capture'

const test = base.extend<{ staticOnly: void }>({
  staticOnly: [async ({ context, baseURL }, use) => {
    const unexpected: string[] = []
    await context.route('**/*', route => {
      const request = route.request()
      const url = new URL(request.url())
      if (url.origin === baseURL && request.method() === 'GET' &&
        ['document', 'script', 'stylesheet', 'image', 'other'].includes(request.resourceType()) &&
        !url.pathname.startsWith('/api/')) return route.continue()
      unexpected.push(request.url())
      return route.abort()
    })
    context.on('page', page => page.on('pageerror', error => unexpected.push(error.message)))
    await use()
    expect(unexpected).toEqual([])
  }, { auto: true }],
})

async function click(page: Page, name: string) {
  await page.getByRole('button', { name, exact: true }).click()
}

test('teach, review, search, isolate and reset temporary lessons', async ({ page, context }, info) => {
  const gallery = createGallery('stage-08a', info)
  await page.goto('/')
  await expect(page.getByText('Demo mode')).toBeVisible()
  await gallery.capture(page, '01-home.png', true)
  await page.getByRole('link', { name: 'Try Interactive Demo' }).click()
  await page.getByLabel('Language name').fill('Fictional Vale')
  await click(page, 'Register language')
  const url = page.url()
  for (const [title, field, text, meaning] of [
    ['Teach a Word', 'Word', 'pona', 'leaf'],
    ['Teach a Sentence', 'Sentence', 'mi pona', 'My leaf'],
    ['Teach a Grammar Rule', 'Rule title', 'Possession', 'Put mi before a noun.'],
  ]) {
    await click(page, title)
    await page.getByLabel(field, { exact: true }).fill(text)
    await page.getByLabel(field === 'Rule title' ? 'Explanation' : 'English meaning').fill(meaning)
    await click(page, 'Review and Save')
    await expect(page.locator('.counts dd')).toHaveText(field === 'Word' ? ['0', '0', '0'] :
      field === 'Sentence' ? ['1', '0', '0'] : ['1', '1', '0'])
    if (field === 'Word') {
      await gallery.capture(page, '02-review.png', true)
      await click(page, 'Edit')
      await click(page, 'Review and Save')
    }
    await click(page, 'Confirm and Save')
  }
  await expect(page.getByText('Self-confirmed')).toHaveCount(3)
  await page.getByRole('searchbox').fill('leaf')
  await expect(page.getByText('Self-confirmed')).toHaveCount(2)
  await page.getByRole('searchbox').fill('unknown')
  await expect(page.getByText('No matching lessons.')).toBeVisible()
  await page.getByRole('link', { name: 'All languages' }).click()
  await expect(page.locator('article').filter({ hasText: 'Fictional Vale' }).locator('dd')).toHaveText(['1', '1', '1'])
  await gallery.capture(page, '03-dashboard.png', true)
  const other = await context.newPage()
  await other.goto(url)
  await expect(other.getByText('This language is unavailable')).toBeVisible()
  await other.goto('/languages')
  await expect(other.getByText('Fictional Vale')).toHaveCount(0)
  await expect(page.getByText('Fictional Vale', { exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Explore Fictional Vale' }).click()
  await page.reload()
  await expect(page.getByText('This language is unavailable')).toBeVisible()
  await page.goto('/languages/new')
  await page.getByLabel('Language name').fill('Fictional Vale')
  await click(page, 'Register language')
  await click(page, 'Reset Demo')
  await click(page, 'Reset Demo')
  await page.goto('/languages')
  await expect(page.getByText('Fictional Vale')).toHaveCount(0)
  expect(await page.evaluate(() => [localStorage.length, sessionStorage.length, document.cookie])).toEqual([0, 0, ''])
  if (process.env.CAPTURE_DEMO === 'true') await gallery.publish(['01-home.png', '02-review.png', '03-dashboard.png'])
})

test('sample download, scripted correction and MCP examples', async ({ page }, info) => {
  const gallery = createGallery('stage-08a', info)
  await page.goto('/languages/meadow')
  await page.reload()
  await expect(page.locator('meta[http-equiv="Content-Security-Policy"]')).toHaveAttribute('content', /connect-src 'none'/)
  await expect(page.locator('.counts dd')).toHaveText(['2', '1', '1'])
  await expect(page.getByText('ra nóru di', { exact: true })).toBeVisible()
  await expect(page.getByRole('listitem').filter({ hasText: 'ra nóru di' })).toBeVisible()
  await expect(page.getByRole('listitem').filter({ hasText: 'noru' })).toBeVisible()
  await expect(page.getByText('ra + [noun] + di')).toBeVisible()
  await gallery.capture(page, '04-sample.png', true)
  const pending = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Download sample ZIP' }).click()
  const download = await pending
  expect(await readFile(await download.path())).toEqual(await readFile('../language-packs/fictional-meadow.zip'))
  await click(page, 'Teach a Word')
  await page.getByLabel('Word', { exact: true }).fill('pona')
  await page.getByLabel('English meaning').fill('leaf')
  await click(page, 'Review and Save')
  await click(page, 'Confirm and Save')
  await expect(page.locator('.counts dd')).toHaveText(['3', '1', '1'])
  await click(page, 'Reset Demo')
  await page.goto('/languages/meadow')
  await expect(page.locator('.counts dd')).toHaveText(['2', '1', '1'])
  await page.goto('/conversation')
  await click(page, 'Teach this word')
  await expect(page.getByText('Waiting for your confirmation')).toBeVisible()
  await click(page, 'Confirm and Save')
  await click(page, 'Ask what lumi means')
  await expect(page.getByText(/confirmed lesson says lumi means light/)).toBeVisible()
  await click(page, 'Correct the meaning')
  await gallery.capture(page, '05-conversation.png', true)
  await click(page, 'Confirm correction')
  await click(page, 'Look up lumi again')
  await expect(page.getByText(/updated lesson says lumi means daylight/)).toBeVisible()
  await page.goto('/integrate')
  await expect(page.getByText('nóru · word-1')).toBeVisible()
  await gallery.capture(page, '06-integration.png', true)
  await page.getByRole('combobox').selectOption({ label: 'get_grammar_rules' })
  await expect(page.getByText('ra + [noun] + di · rule-1')).toBeVisible()
  if (process.env.CAPTURE_DEMO === 'true') await gallery.publish(['04-sample.png', '05-conversation.png', '06-integration.png'])
})

test('mobile navigation and layout', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  for (const path of ['/', '/languages/new', '/languages', '/languages/meadow', '/conversation', '/integrate']) {
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390)
    if (path === '/' && process.env.CAPTURE_DEMO === 'true') {
      await page.screenshot({ path: '../evidence/screenshots/stage-08a/07-mobile.png', fullPage: true })
    }
  }
})
