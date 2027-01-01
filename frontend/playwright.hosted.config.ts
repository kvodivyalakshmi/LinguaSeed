import { defineConfig, devices } from '@playwright/test'

const windows = process.platform === 'win32'
const python = windows ? '.venv-host\\Scripts\\python.exe' : './.venv/bin/python'
const baseURL = 'http://127.0.0.1:5195'

export default defineConfig({
  testDir: './hosted-tests',
  workers: 1,
  use: {
    ...devices[windows ? 'Desktop Edge' : 'Desktop Chrome'],
    channel: windows ? 'msedge' : 'chromium',
    viewport: { width: 1440, height: 900 },
    baseURL,
  },
  webServer: {
    command: python + ' -m uvicorn app.main:app --host 127.0.0.1 --port 5195 --no-access-log',
    cwd: '../backend',
    env: { LINGUASEED_HOSTED: 'true', LINGUASEED_ORIGIN: baseURL, RENDER_EXTERNAL_URL: '', GROQ_API_KEY: '' },
    url: baseURL + '/api/health',
    reuseExistingServer: false,
  },
})
