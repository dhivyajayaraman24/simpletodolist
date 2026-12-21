import { defineConfig, devices } from '@playwright/test';

const databaseUrl = 'sqlite:///../e2e/.tmp/playwright-feat-001.db';

export default defineConfig({
  testDir: './tests',
  workers: 1,
  fullyParallel: false,
  retries: 0,
  use: {
    baseURL: 'http://127.0.0.1:8000',
    headless: true,
    trace: 'on',
    screenshot: 'on',
    video: 'on',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  webServer: [
    {
      command: 'bash -lc "if [ ! -d .venv ]; then python -m venv .venv; fi; .venv/bin/pip install -r requirements.txt; (cd ../frontend && if [ ! -d node_modules ]; then npm install; fi && npm run build); DATABASE_URL=\\"sqlite:///../e2e/.tmp/playwright-feat-001.db\\" .venv/bin/uvicorn api.main:app --host 127.0.0.1 --port 8000"',
      cwd: '../backend',
      url: 'http://127.0.0.1:8000/api/health',
      reuseExistingServer: false,
      timeout: 180000,
    },
  ],
  metadata: {
    databaseUrl,
  },
});
