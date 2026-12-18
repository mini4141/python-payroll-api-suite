import { defineConfig } from '@playwright/test'

const out = process.env.PROOF_TESTS || 'reports'

export default defineConfig({
  testDir: '.',
  testMatch: /.*\.e2e\.ts/,
  timeout: 120_000,
  workers: 1,
  retries: 0,
  reporter: [['list'], ['junit', { outputFile: `${out}/playwright.xml` }], ['html', { outputFolder: `${out}/playwright-report`, open: 'never' }]],
  use: {
    baseURL: process.env.BASE_URL || 'http://localhost:3410',
    viewport: { width: 1366, height: 900 },
    trace: 'retain-on-failure',
  },
})
