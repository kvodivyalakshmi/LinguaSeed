import { expect, test, type Page } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'
import { createGallery } from './capture'

const files = ['01-validation.png', '02-preview.png', '03-import.png', '04-export.png', '05-archive.png', '06-reader.png']
const python = resolve('../backend/.venv/Scripts/python.exe')

async function showOutput(page: Page, title: string, output: string) {
  await page.setContent('<main><h1></h1><pre></pre></main><style>body{background:#f8f6ee;color:#16372b;font:18px system-ui}main{max-width:1100px;margin:42px auto}pre{background:#16372b;color:#fffdf7;padding:28px;border-radius:12px;font:15px/1.27 Consolas,monospace}</style>')
  await page.locator('h1').evaluate((node, text) => { node.textContent = text }, title)
  await page.locator('pre').evaluate((node, text) => { node.textContent = text }, output)
}

test('Review, trust and export a fictional pack and inspect the downloaded ZIP', async ({ page }, testInfo) => {
  const { capture, publish } = createGallery('stage-04', testInfo)
  const button = (name: string) => page.getByRole('button', { name })
  await page.goto('/languages')
  await button('Import Language Pack').click()
  const upload = page.locator('input[type=file]')
  await upload.setInputFiles({ name: 'broken.zip', mimeType: 'application/zip', buffer: Buffer.from('Invalid fixture') })
  await capture(page, files[0], false, 'Choose a valid ZIP language pack.')
  await upload.setInputFiles('../language-packs/fictional-meadow.zip')
  await expect(page.getByText('4 new · 0 duplicates · 0 conflicts')).toBeVisible()
  await page.getByRole('checkbox').check()
  await capture(page, files[1])
  await button('Confirm Import').click()
  await expect(page.getByText('Import complete')).toBeVisible()
  const meadow = page.getByRole('heading', { name: 'Fictional Meadow', exact: true })
  await expect(page.getByRole('article').filter({ has: meadow })).toHaveCount(1)
  await capture(page, files[2])
  await button('Close').click()
  await page.getByRole('link', { name: 'View Language: Fictional Meadow', exact: true }).click()
  await button('Export Language Pack').click()
  await page.getByLabel('Author (optional)').fill('Fictional Meadow workshop')
  await expect(page.getByLabel('Sharing permissions')).toHaveValue('private')
  await capture(page, files[3])
  const download = page.waitForEvent('download')
  await button('Download ZIP').click()
  const zip = testInfo.outputPath('fictional-meadow.zip')
  await (await download).saveAs(zip)
  const inspect = (...args: string[]) => execFileSync(python, ['-I', '-S', '-X', 'utf8', ...args], { encoding: 'utf8' })
  const listing = inspect('-m', 'zipfile', '-l', zip)
  expect(listing).toContain('alternative_forms.json')
  await showOutput(page, 'Downloaded ZIP · Python zipfile -l', listing)
  await capture(page, files[4])
  const output = inspect(resolve('../backend/linguaseed_pack.py'), zip, '--word', 'nóru')
  const result = JSON.parse(output)
  expect(result.vocabulary[0].meaning).toBe('tree')
  expect(result.sentences).toHaveLength(1)
  expect(result.grammar).toHaveLength(1)
  await showOutput(page, 'Standalone reader · --word nóru', output)
  await capture(page, files[5], true)
  await publish(files)
})
