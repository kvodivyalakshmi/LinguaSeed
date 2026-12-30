import { defineConfig } from '@playwright/test'
import evidence from './playwright.evidence.config'

export default defineConfig({
  ...evidence,
  testMatch: 'stage-04a.spec.ts',
  testIgnore: [],
  use: { ...evidence.use, baseURL: 'http://127.0.0.1:7861' },
  webServer: {
    command: '.venv\\Scripts\\python.exe capture_fixture.py',
    cwd: '../examples/language-playground',
    url: 'http://127.0.0.1:7861',
    reuseExistingServer: false,
    timeout: 120_000,
  },
})
