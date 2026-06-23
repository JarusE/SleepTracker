import { defineConfig, devices } from '@playwright/test'

const backendStartCommand =
  process.platform === 'win32'
    ? 'powershell -NoProfile -Command "Remove-Item -Force -ErrorAction SilentlyContinue e2e_test.db,e2e_test.db-shm,e2e_test.db-wal; python -m uvicorn app.main:app --host 127.0.0.1 --port 8001"'
    : 'rm -f e2e_test.db e2e_test.db-shm e2e_test.db-wal && python -m uvicorn app.main:app --host 127.0.0.1 --port 8001'

const backendEnv = {
  PYTHONPATH: process.cwd(),
  DATABASE_URL: 'sqlite:///./e2e_test.db',
  JWT_SECRET: 'test-secret-key-for-e2e-min-32-chars!!',
  DEBUG: 'True',
  GCP_PROJECT: 'e2e',
  GCP_LOCATION: 'us-central1',
  REDIS_HOST: '',
  REDIS_URL: '',
}

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: 1,
  reporter: process.env.CI ? 'github' : 'list',
  globalSetup: require.resolve('./e2e/global-setup'),
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'on-first-retry',
    actionTimeout: 15000,
  },
  webServer: [
    {
      command: backendStartCommand,
      url: 'http://127.0.0.1:8001/health',
      reuseExistingServer: !process.env.CI,
      timeout: 180000,
      env: backendEnv,
    },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 3000',
      cwd: './frontend',
      url: 'http://127.0.0.1:3000',
      reuseExistingServer: !process.env.CI,
      timeout: 180000,
    },
  ],
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
})
