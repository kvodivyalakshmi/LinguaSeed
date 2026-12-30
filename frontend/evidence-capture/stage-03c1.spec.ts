import { expect, test } from '@playwright/test'
import { isolatedApiOrigin } from '../playwright.local'
import { createGallery } from './capture'

const files = ['01-specific-word.png', '02-follow-up.png', '03-explanation.png', '04-translation.png']

test('Stage 03C.1 contextual reasoning with fictional lessons', async ({ page, request }, testInfo) => {
  const { capture, publish } = createGallery('stage-03c1', testInfo)
  const response = await request.post(isolatedApiOrigin + '/api/languages', {
    data: { name: 'Fictional Meadow Context', scripts: ['Latin'], description: 'Synthetic teaching exercise' },
  })
  expect(response.status()).toBe(201)
  const language = await response.json()
  const path = '/languages/' + language.id
  const api = isolatedApiOrigin + '/api' + path
  for (const [kind, data] of [
    ['vocabulary', { text: 'noru', meaning: 'tree', category: 'Noun' }],
    ['grammar', { text: 'Fictional observation', category: 'Word order', pattern: 'ra + [noun] + di',
      explanation: 'The noun appears between two fixed words.', meaning: 'I see the [noun]' }],
    ['sentences', { text: 'sela ven', meaning: 'The sky is bright' }],
  ] as const) {
    const saved = await request.post(api + '/knowledge/' + kind, { data: { ...data, script: 'Latin' } })
    expect(saved.status()).toBe(201)
  }
  await page.goto(path + '/conversation')
  const input = page.getByRole('textbox', { name: 'Message' })
  async function send(text: string) {
    await input.fill(text)
    const done = page.waitForResponse(r => r.url().startsWith(api + '/conversations/') && r.url().endsWith('/messages'))
    await input.press('Enter')
    const result = await done
    expect(result.status()).toBe(200)
    const state = await result.json()
    expect(state.drafts).toHaveLength(0)
    return state
  }
  const first = await send('Can you frame a sentence with noru?')
  expect(first.origin).toBe('rules')
  await expect(page.getByText('ra noru di', { exact: true })).toBeVisible()
  await capture(page, files[0])
  const again = await send('I wanted to learn one sentence')
  expect(again.predictions[1].content).toEqual(first.predictions[0].content)
  await expect(page.getByText('ra noru di', { exact: true })).toHaveCount(2)
  await capture(page, files[1])
  const why = await send('Why did you use ra instead of ka?')
  expect(why.intent).toBe('explanation')
  expect(why.predictions[0].feedback).toHaveLength(0)
  await expect(page.locator('.chat-message.assistant').last().getByText(/Fictional observation/)).toBeVisible()
  await capture(page, files[2])
  await page.getByRole('button', { name: 'New conversation' }).click()
  const translated = await send('how to i say the sky is bright in fictional meadow context')
  expect(translated.origin).toBe('retrieval')
  await expect(page.getByText('sela ven', { exact: true })).toBeVisible()
  await capture(page, files[3])
  expect((await (await request.get(api + '/knowledge-stats')).json()).ready_count).toBe(3)
  await publish(files)
})
