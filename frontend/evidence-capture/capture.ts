import { expect, Page, TestInfo } from '@playwright/test'
import { mkdir, readFile, copyFile } from 'node:fs/promises'
import { basename, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const screenshotsRoot = fileURLToPath(new URL('../../evidence/screenshots/', import.meta.url))

export function createGallery(stage: string, testInfo: TestInfo) {
  if (!/^[a-z0-9-]+$/.test(stage)) throw new Error('Invalid evidence stage name.')
  const captured: string[] = []

  async function capture(page: Page, filename: string, fullPage = false, expectedAlert?: string) {
    if (!/^\d{2}-[a-z0-9-]+\.png$/.test(filename) || captured.includes(filename)) {
      throw new Error('Invalid or duplicate screenshot name.')
    }
    await expect(page.locator('body')).toBeVisible()
    if (expectedAlert) await expect(page.getByRole('alert')).toHaveText(expectedAlert)
    else await expect(page.getByRole('alert')).toHaveCount(0)
    await page.evaluate(async () => {
      await document.fonts.ready
      if (document.activeElement instanceof HTMLElement) document.activeElement.blur()
      window.scrollTo(0, 0)
    })
    const path = testInfo.outputPath(filename)
    await page.screenshot({ path, fullPage, animations: 'disabled', caret: 'hide' })
    const png = await readFile(path)
    expect(png.subarray(0, 8).toString('hex')).toBe('89504e470d0a1a0a')
    expect(png.readUInt32BE(16)).toBe(1440)
    if (fullPage) expect(png.readUInt32BE(20)).toBeGreaterThanOrEqual(900)
    else expect(png.readUInt32BE(20)).toBe(900)
    expect(png.length).toBeGreaterThan(10_000)
    captured.push(filename)
  }

  // Publish only after every screenshot and application assertion passed.
  async function publish(expectedNames: readonly string[]) {
    expect([...captured].sort()).toEqual([...expectedNames].sort())
    const output = join(screenshotsRoot, stage)
    await mkdir(output, { recursive: true })
    for (const name of captured) {
      await copyFile(testInfo.outputPath(name), join(output, basename(name)))
    }
    console.log(`Published ${captured.length} verified screenshots for ${stage}.`)
  }

  return { capture, publish }
}
