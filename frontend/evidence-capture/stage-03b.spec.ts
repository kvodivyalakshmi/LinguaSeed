import { expect, test } from '@playwright/test'
import { isolatedApiOrigin } from '../playwright.local'
import { createGallery } from './capture'

const files = [
  '01-welcome.png', '02-clarification.png', '03-review.png', '04-edit.png',
  '05-confirmed.png', '06-history.png', '07-dashboard.png',
]

test('Stage 03B teaching with a fictional language and mocked provider', async ({ page, request }, testInfo) => {
  const { capture, publish } = createGallery('stage-03b', testInfo)
  const response = await request.post(isolatedApiOrigin + '/api/languages', {
    data: { name: 'Fictional Cloud', scripts: ['Latin'], description: 'Synthetic demonstration language' },
  })
  expect(response.status()).toBe(201)
  const language = await response.json()
  const path = '/languages/' + language.id
  const api = isolatedApiOrigin + '/api' + path
  await page.goto(path)
  await page.getByRole('link', { name: 'Teach through Conversation' }).click()
  await expect(page.getByRole('heading', { name: 'What can you teach me today?' })).toBeVisible()
  await capture(page, files[0])
  const input = page.getByRole('textbox', { name: 'Message' })
  async function send(text: string) {
    await input.fill(text)
    const result = page.waitForResponse(r => r.url().startsWith(api + '/conversations/') && r.url().endsWith('/messages'))
    await input.press('Enter')
    expect((await result).status()).toBe(200)
  }
  await send('In my language, we say zélu.')
  await expect(page.getByText(/What does that mean in English[?]/)).toBeVisible()
  await capture(page, files[1])
  await send('cloud')
  await expect(page.getByRole('button', { name: 'Confirm and Save' })).toBeVisible()
  await expect(page.getByText('zélu', { exact: true })).toBeVisible()
  await capture(page, files[2])
  await page.getByRole('button', { name: 'Edit' }).click()
  await page.getByLabel(/What does this word mean/).fill('a cloud')
  await expect(page.getByLabel(/How do you say this/)).toHaveValue('zélu')
  await capture(page, files[3])
  await page.getByRole('button', { name: 'Review and Save' }).click()
  await expect(page.getByText('a cloud', { exact: true })).toBeVisible()
  expect((await (await request.get(api + '/knowledge-stats')).json()).ready_count).toBe(0)
  await page.getByRole('button', { name: 'Confirm and Save' }).click()
  await expect(page.getByText(/Saved to your knowledge base/)).toBeVisible()
  const saved = (await (await request.get(api + '/knowledge/vocabulary')).json()).items[0].revision
  expect(saved).toMatchObject({ text: 'zélu', meaning: 'a cloud', status: 'self_confirmed', source: { source_type: 'conversation' } })
  await capture(page, files[4])
  await page.getByRole('button', { name: 'New conversation' }).click()
  await send('zélu means cloud')
  await expect(page.getByRole('button', { name: 'Confirm and Save' })).toBeVisible()
  await page.getByRole('button', { name: 'Cancel' }).click()
  await expect(page.getByText(/Draft discarded/)).toBeVisible()
  await page.reload()
  await expect(page.getByText(/Draft discarded/)).toBeVisible()
  await capture(page, files[5])
  await page.getByRole('link', { name: 'Languages', exact: true }).click()
  await expect(page.getByText(/You have taught 1 word/)).toBeVisible()
  await capture(page, files[6])
  await publish(files)
})
