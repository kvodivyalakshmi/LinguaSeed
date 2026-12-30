import { expect, test } from '@playwright/test'
import { isolatedApiOrigin } from '../playwright.local'
import { createGallery } from './capture'

const files = [
  '01-predictions.png', '02-references.png', '03-correction.png',
  '04-review.png', '05-feedback-history.png', '06-retrieval.png',
]

test('Stage 03C grounded generation and feedback in a fictional language', async ({ page, request }, testInfo) => {
  const { capture, publish } = createGallery('stage-03c', testInfo)
  const response = await request.post(isolatedApiOrigin + '/api/languages', {
    data: { name: 'Fictional Meadow Predictions', scripts: ['Latin'], description: 'Synthetic teaching exercise' },
  })
  expect(response.status()).toBe(201)
  const language = await response.json()
  const path = '/languages/' + language.id
  const api = isolatedApiOrigin + '/api' + path
  for (const [text, meaning] of [['noru', 'tree'], ['sela', 'sky'], ['veko', 'river'], ['móva', 'food'], ['tavin', 'sun']]) {
    const saved = await request.post(api + '/knowledge/vocabulary', {
      data: { text, meaning, script: 'Latin', category: 'Noun' },
    })
    expect(saved.status()).toBe(201)
  }
  const rule = await request.post(api + '/knowledge/grammar', {
    data: { text: 'Fictional wishes', script: 'Latin', category: 'Word order',
      explanation: 'The noun goes between two fixed words.', pattern: 'ra + [noun] + di', meaning: 'I see the [noun]' },
  })
  expect(rule.status()).toBe(201)
  await page.goto(path + '/conversation')
  const input = page.getByRole('textbox', { name: 'Message' })
  async function send(text: string) {
    await input.fill(text)
    const done = page.waitForResponse(r => r.url().startsWith(api + '/conversations/') && r.url().endsWith('/messages'))
    await input.press('Enter')
    expect((await done).status()).toBe(200)
  }
  await send('Create 5 new sentences from my lessons.')
  const cards = page.locator('.prediction-card')
  await expect(cards).toHaveCount(5)
  await expect(page.getByText('Rule-based prediction')).toHaveCount(5)
  await expect(page.getByText(/Here are 5 new sentences/)).toBeVisible()
  await capture(page, files[0])
  const first = cards.first()
  const original = await first.locator('.prediction-text').innerText()
  const gloss = await first.locator('.prediction-gloss').innerText()
  await first.getByText(/Supporting knowledge/).click()
  await expect(first.getByText(/Fictional wishes/)).toBeVisible()
  await capture(page, files[1])
  await first.getByText(/Supporting knowledge/).click()
  await first.getByRole('button', { name: 'Needs correction' }).click()
  await first.getByLabel('Your correction').fill('Remove the first word')
  await capture(page, files[2])
  await first.getByRole('button', { name: 'Review feedback' }).click()
  const corrected = original.split(' ').slice(1).join(' ')
  await expect(page.locator('.draft-card').getByText(corrected, { exact: true })).toBeVisible()
  expect((await (await request.get(api + '/knowledge-stats')).json()).sentence_count).toBe(0)
  await capture(page, files[3])
  await page.getByRole('button', { name: 'Confirm and Save' }).click()
  await expect(first.getByText(/Confirmed in revision 1/)).toBeVisible()
  await page.reload()
  await expect(first.getByText(/Confirmed in revision 1/)).toBeVisible()
  await first.scrollIntoViewIfNeeded()
  await capture(page, files[4])
  await page.getByRole('button', { name: 'New conversation' }).click()
  await send('Translate ' + gloss)
  await expect(page.getByText('Confirmed lesson', { exact: true })).toBeVisible()
  await expect(cards.first().locator('.prediction-text')).toHaveText(corrected)
  await capture(page, files[5])
  await publish(files)
})
