import { defineConfig, devices } from '@playwright/test'
import { backendPort, frontendPort, isolatedApiOrigin, isolatedFrontendOrigin } from './playwright.local'

const windows = process.platform === 'win32'
const npm = windows ? 'npm.cmd' : 'npm'
const python = process.env.LINGUASEED_BROWSER_PYTHON ?? (windows ? '.venv\\Scripts\\python.exe' : './.venv/bin/python')

export default defineConfig({
  testDir: './tests',
  testMatch: 'workflow.spec.ts',
  workers: 1,
  use: {
    ...(windows ? devices['Desktop Edge'] : devices['Desktop Chrome']),
    channel: windows ? 'msedge' : 'chromium',
    baseURL: isolatedFrontendOrigin,
  },
  webServer: [
    {
      command: `${npm} run dev -- --host 127.0.0.1 --port ${frontendPort}`,
      url: isolatedFrontendOrigin,
      env: { VITE_API_URL: isolatedApiOrigin, VITE_DEMO_MODE: 'false' },
      reuseExistingServer: false,
    },
    {
      command: `${python} tests/serve_e2e.py --port ${backendPort} --frontend-origin ${isolatedFrontendOrigin}`,
      cwd: '../backend',
      url: isolatedApiOrigin + '/api/health',
      reuseExistingServer: false,
    },
  ],
})
