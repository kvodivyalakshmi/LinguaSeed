import { expect, test } from '@playwright/test'
import { isolatedApiOrigin } from '../playwright.local'
import { createGallery } from './capture'

const files = [
  '01-teaching-question.png', '02-short-answer.png', '03-multiple-drafts.png',
  '04-confirmed.png', '05-recall.png', '06-dashboard.png',
]

test('Stage 03B.1 short answers, multiple cards and recall with fictional data', async ({ page, request }, testInfo) => {
  const { capture, publish } = createGallery('stage-03b1', testInfo)
  const response = await request.post(isolatedApiOrigin + '/api/languages', {
    data: { name: 'Fictional Meadow Lessons', scripts: ['Latin'], description: 'Synthetic teaching example' },
  })
  expect(response.status()).toBe(201)
  const language = await response.json()
  const path = '/languages/' + language.id
  const api = isolatedApiOrigin + '/api' + path
  await page.goto(path + '/conversation')
  const input = page.getByRole('textbox', { name: 'Message' })
  async function send(text: string) {
    await input.fill(text)
    const done = page.waitForResponse(r => r.url().startsWith(api + '/conversations/') && r.url().endsWith('/messages'))
    await input.press('Enter')
    expect((await done).status()).toBe(200)
  }
  await send('I want to teach you a word')
  await expect(page.getByText('How do you say food in your language?')).toBeVisible()
  await capture(page, files[0])
  await send('móva')
  await expect(page.getByText('food', { exact: true })).toBeVisible()
  await capture(page, files[1])
  await page.getByRole('button', { name: 'Cancel' }).click()
  await expect(page.getByText('Draft discarded.')).toBeVisible()
  await send('veko means river, noru means tree and sela means sky')
  await expect(page.getByRole('button', { name: 'Confirm individually' })).toHaveCount(3)
  await expect(page.getByRole('button', { name: 'Confirm All' })).toBeVisible()
  await expect(page.getByText('veko', { exact: true })).toBeVisible()
  await expect(page.getByText('noru', { exact: true })).toBeAttached()
  await expect(page.getByText('sela', { exact: true })).toBeAttached()
  expect((await (await request.get(api + '/knowledge-stats')).json()).ready_count).toBe(0)
  await capture(page, files[2])
  await page.getByRole('button', { name: 'Confirm All' }).click()
  await expect(page.getByText(/3 saved/)).toBeVisible()
  const saved = (await (await request.get(api + '/knowledge/vocabulary')).json()).items
  expect(saved).toHaveLength(3)
  expect(saved.every((item: { revision: { status: string } }) => item.revision.status === 'self_confirmed')).toBeTruthy()
  await capture(page, files[3])
  await page.getByRole('button', { name: 'New conversation' }).click()
  await send('What have I taught you so far?')
  await expect(page.getByText(/veko — river/)).toBeVisible()
  await expect(page.getByText(/sela — sky/)).toBeVisible()
  await capture(page, files[4])
  await page.getByRole('link', { name: 'Languages', exact: true }).click()
  await expect(page.getByText(/You have taught 3 words/)).toBeVisible()
  await capture(page, files[5])
  await publish(files)
})
