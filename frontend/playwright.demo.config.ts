import { defineConfig, devices } from '@playwright/test'

const windows = process.platform === 'win32'
const baseURL = 'http://127.0.0.1:5194'

export default defineConfig({
  testDir: './demo-tests',
  workers: 1,
  use: {
    ...devices[windows ? 'Desktop Edge' : 'Desktop Chrome'],
    channel: windows ? 'msedge' : 'chromium',
    viewport: { width: 1440, height: 900 },
    baseURL,
    serviceWorkers: 'block',
  },
  webServer: {
    command: (windows ? 'npm.cmd' : 'npm') + ' run preview:demo -- --host 127.0.0.1 --port 5194',
    env: { VITE_DEMO_MODE: 'true' },
    url: baseURL,
    reuseExistingServer: false,
  },
})
