import { expect, test, APIRequestContext, Page } from '@playwright/test'
import { isolatedApiOrigin } from '../playwright.local'
import { createGallery } from './capture'

const filenames = [
  '01-language-dashboard.png', '02-teaching-options.png', '03-teach-word.png',
  '04-review-contribution.png', '05-vocabulary-list.png', '06-sentence-list.png',
  '07-grammar-rule.png', '08-self-confirmed.png', '09-gender-variation.png',
  '10-revision-history.png', '11-swagger-api.png',
] as const

const languageName = 'Fictional Willow'
const fixtureSource = { source_name: 'Synthetic evidence fixture' }
const vocabulary = [
  ['veko', 'river'], ['noru', 'tree'], ['sela', 'sky'], ['tavin', 'sun'],
] as const
const sentences = [
  { text: 'Nela vor ti', meaning: 'I am walking.', attributes: { speaker_gender: 'Female', subject_gender: 'Female' } },
  { text: 'Nelo vor ti', meaning: 'I am walking.', attributes: { speaker_gender: 'Male', subject_gender: 'Male' } },
  { text: 'Telu vo marn', meaning: 'He is walking.', attributes: { speaker_gender: 'Female', subject_gender: 'Male' },
    context: 'Fictional example of describing someone else.', variants: [{ kind: 'expression', text: 'Telu marn', meaning: 'He is walking.' }] },
  { text: 'Veko lu', meaning: 'The river flows.' },
  { text: 'Sela ven', meaning: 'The sky is bright.' },
]

async function checkedPost(request: APIRequestContext, path: string, data: unknown) {
  const response = await request.post(isolatedApiOrigin + path, { data })
  expect(response.status()).toBe(201)
  return response.json()
}

async function openPage(page: Page, route: string, apiPath: string) {
  await Promise.all([
    page.waitForResponse(response => response.url().startsWith(isolatedApiOrigin) &&
      new URL(response.url()).pathname === apiPath && response.status() === 200),
    page.goto(route),
  ])
}

test('Stage 03A.1 desktop evidence gallery (fictional fixtures only)', async ({ page, request }, testInfo) => {
  const { capture, publish } = createGallery('stage-03a1', testInfo)
  // Both servers are started by the isolated Playwright configuration.
  const registry = await request.get(isolatedApiOrigin + '/api/languages')
  expect(registry.ok()).toBeTruthy()
  expect(await registry.json()).toEqual([])
  const language = await checkedPost(request, '/api/languages', {
    name: languageName, scripts: ['Latin', 'Cyrillic'],
    region: 'Synthetic demonstration',
    description: 'Fictional language and examples created solely for public competition evidence.',
  })
  const id = language.id
  const route = '/languages/' + id
  const api = '/api' + route
  const path = route + '/knowledge'
  for (const [text, meaning] of vocabulary) {
    await checkedPost(request, api + '/knowledge/vocabulary', {
      text, meaning, script: 'Latin', category: 'Noun', source: fixtureSource,
    })
  }
  let genderEntryId = ''
  for (const sentence of sentences) {
    const result = await checkedPost(request, api + '/knowledge/sentences', {
      ...sentence, script: 'Latin', category: 'Statement', source: fixtureSource,
    })
    if (sentence.text === 'Telu vo marn') genderEntryId = result.id
  }
  const grammar = await checkedPost(request, api + '/knowledge/grammar', {
    text: 'Greeting order', script: 'Latin', category: 'Word order',
    explanation: 'In this fictional example, a formal greeting places the title before the name.',
    pattern: '[title] + [name]', exceptions: 'At home, omit the title.',
    context: 'Synthetic example of formal introductions.',
    examples: [
      { text: 'Tova Lem', meaning: 'Teacher Lem' },
      { text: 'Fira Sol', meaning: 'Captain Sol' },
    ],
    source: fixtureSource,
  })

  // Teach a new fictional word through the normal UI and capture its review.
  await openPage(page, route + '/teach', api)
  await expect(page.getByRole('heading', { name: 'Teach in ' + languageName })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Teach a Grammar Rule' })).toBeVisible()
  await capture(page, filenames[1])

  await page.getByRole('link', { name: 'Teach a Word' }).click()
  await page.getByLabel(/How do you say this/).fill('méra')
  await page.getByLabel(/What does this word mean/).fill('mist')
  await page.getByLabel('Writing script (required)').selectOption('Latin')
  await page.getByText('Alternative forms and examples', { exact: true }).click()
  await page.getByRole('button', { name: 'Add another meaning' }).click()
  await page.getByLabel('Meaning 2', { exact: true }).fill('haze')
  await page.getByRole('button', { name: 'Add alternative form' }).click()
  await page.getByLabel('Alternative text').fill('meera')
  await page.getByText('Source information', { exact: true }).click()
  await page.getByLabel('Source name').fill(fixtureSource.source_name)
  await page.getByText('Source information', { exact: true }).click()
  await expect(page.getByRole('button', { name: 'Review and Save' })).toBeEnabled()
  await capture(page, filenames[2], true)
  await page.getByRole('button', { name: 'Review and Save' }).click()
  await expect(page.getByRole('heading', { name: 'Review and Save' })).toBeVisible()
  await expect(page.getByText('haze', { exact: true })).toBeVisible()
  await capture(page, filenames[3], true)

  const savedWord = page.waitForResponse(response => response.url() === isolatedApiOrigin + api + '/knowledge/vocabulary' &&
    response.request().method() === 'POST' && response.status() === 201)
  await page.getByRole('button', { name: 'Confirm and Save' }).click()
  const word = await (await savedWord).json()
  await expect(page.getByRole('status')).toContainText('Word saved successfully. It is now available in your knowledge base.')
  await page.getByRole('link', { name: 'View saved entry' }).click()
  const current = page.getByRole('article')
  await expect(current.getByText('Self-confirmed', { exact: true })).toBeVisible()
  await expect(current.getByText('méra', { exact: true })).toBeVisible()
  await expect(page.getByText('Revision 1', { exact: false })).toBeVisible()
  await capture(page, filenames[7], true)

  await openPage(page, path + '/vocabulary', api + '/knowledge/vocabulary')
  await expect(page.getByRole('status')).toHaveText('5 entries')
  await expect(page.getByRole('article')).toHaveCount(5)
  await capture(page, filenames[4], true)
  await openPage(page, path + '/sentences', api + '/knowledge/sentences')
  await expect(page.getByRole('status')).toHaveText('5 entries')
  await expect(page.getByRole('article')).toHaveCount(5)
  await capture(page, filenames[5], true)

  await openPage(page, path + '/grammar/' + grammar.id, api + '/knowledge/grammar/' + grammar.id)
  await expect(page.getByRole('article').getByText('Greeting order', { exact: true })).toBeVisible()
  await expect(page.getByRole('article').getByText('[title] + [name]', { exact: true })).toBeVisible()
  await expect(page.getByText('Revision 1', { exact: false })).toBeVisible()
  await capture(page, filenames[6], true)

  expect(genderEntryId).not.toBe('')
  await openPage(page, path + '/sentences/' + genderEntryId, api + '/knowledge/sentences/' + genderEntryId)
  await expect(page.getByRole('article').getByText('Gender of the person speaking')).toBeVisible()
  await expect(page.getByRole('article').getByText('Gender of the person being described')).toBeVisible()
  await expect(page.getByRole('article').getByText('Female', { exact: true })).toBeVisible()
  await expect(page.getByRole('article').getByText('Male', { exact: true })).toBeVisible()
  await expect(page.getByText('Revision 1', { exact: false })).toBeVisible()
  await capture(page, filenames[8], true)

  // Exercise an actual correction in the disposable database and expand history.
  await openPage(page, path + '/vocabulary/' + word.id, api + '/knowledge/vocabulary/' + word.id)
  await page.getByRole('link', { name: 'Correct entry' }).click()
  await page.getByLabel(/What does this word mean/).fill('gentle mist')
  await page.getByLabel(/Why are you correcting/).fill('Synthetic correction for evidence.')
  await page.getByRole('button', { name: 'Review and Save' }).click()
  await page.getByRole('button', { name: 'Confirm and Save' }).click()
  await expect(page.getByRole('status')).toContainText('Word saved successfully.')
  await page.getByRole('link', { name: 'View saved entry' }).click()
  await expect(page.getByRole('article').getByText('gentle mist', { exact: true })).toBeVisible()
  await expect(page.getByText('Superseded', { exact: true })).toBeVisible()
  await page.getByText('Revision 1', { exact: false }).click()
  await expect(page.locator('details').filter({ hasText: 'Revision 1' }).getByText('mist', { exact: true })).toBeVisible()
  await capture(page, filenames[9], true)

  await openPage(page, '/languages', '/api/languages')
  await expect(page.getByRole('heading', { name: languageName, exact: true })).toBeVisible()
  await expect(page.getByText('You have taught 5 words, 5 sentences and 1 grammar rule.')).toBeVisible()
  const profile = page.locator('.panel').filter({ has: page.getByText(languageName, { exact: true }) })
  await expect(profile.locator('.counts div').filter({ hasText: 'Ready to use' }).locator('dd')).toHaveText('11')
  await capture(page, filenames[0])

  // Capture the real generated FastAPI documentation, served by the isolated API.
  await page.goto(isolatedApiOrigin + '/docs', { waitUntil: 'domcontentloaded' })
  await expect(page.locator('.swagger-ui .info .title')).toContainText('LinguaSeed AI', { timeout: 25_000 })
  const schema = await (await request.get(isolatedApiOrigin + '/openapi.json')).json()
  const operations = Object.values<Record<string, unknown>>(schema.paths).reduce(
    (total, path) => total + Object.keys(path).length, 0)
  await expect(page.locator('.opblock')).toHaveCount(operations)
  await expect(page.locator('.opblock').filter({ hasText: '/knowledge-stats' })).toBeVisible()
  await capture(page, filenames[10], true)
  await publish(filenames)
})
