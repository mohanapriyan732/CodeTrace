import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  timeout: 120000,
  // AI-dependent specs hit free-tier provider outages; retry once rather than
  // weakening the assertions.
  retries: 1,
  use: {
    // Keep the page on the same hostname as VITE_API_BASE_URL (localhost) so the
    // HttpOnly owner cookie is first-party during local E2E runs.
    baseURL: 'http://localhost:5173',
    headless: true,
  },
  reporter: 'line',
})
