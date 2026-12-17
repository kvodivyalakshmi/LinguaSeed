import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  testMatch: '*.spec.ts',
  use: { ...devices['Desktop Edge'], channel: 'msedge', baseURL: 'http://127.0.0.1:5173' },
  webServer: [
    { command: 'npm.cmd run dev -- --host 127.0.0.1', url: 'http://127.0.0.1:5173', env: { VITE_API_URL: 'http://127.0.0.1:8012' } },
    {
      command: '.venv\\Scripts\\python.exe tests\\serve_e2e.py',
      cwd: '../backend',
      url: 'http://127.0.0.1:8012/api/health',
    },
  ],
})
