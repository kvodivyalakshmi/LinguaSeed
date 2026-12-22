import { defineConfig, devices } from '@playwright/test'
import { backendPort, frontendPort, isolatedApiOrigin, isolatedFrontendOrigin } from './playwright.local'

export default defineConfig({
  testDir: './tests',
  testMatch: '*.spec.ts',
  workers: 1,
  use: { ...devices['Desktop Edge'], channel: 'msedge', baseURL: isolatedFrontendOrigin },
  webServer: [
    {
      command: `npm.cmd run dev -- --host 127.0.0.1 --port ${frontendPort}`,
      url: isolatedFrontendOrigin,
      env: { VITE_API_URL: isolatedApiOrigin },
      reuseExistingServer: false,
    },
    {
      command: `.venv\\Scripts\\python.exe tests\\serve_e2e.py --port ${backendPort} --frontend-origin ${isolatedFrontendOrigin}`,
      cwd: '../backend',
      url: isolatedApiOrigin + '/api/health',
      reuseExistingServer: false,
    },
  ],
})
