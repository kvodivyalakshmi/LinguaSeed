import { defineConfig } from '@playwright/test'
import isolated from './playwright.config'

export default defineConfig({
  ...isolated,
  testDir: './evidence-capture',
  testMatch: '*.spec.ts',
  testIgnore: 'stage-04a.spec.ts',
  workers: 1,
  retries: 0,
  timeout: 120_000,
  use: {
    ...isolated.use,
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 1,
    contextOptions: { reducedMotion: 'reduce' },
  },
})
