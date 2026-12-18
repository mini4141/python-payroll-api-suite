import react from '@vitejs/plugin-react'
import path from 'path'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { '@': path.resolve(__dirname) } },
  test: {
    environment: 'jsdom',
    include: ['components/**/*.test.tsx'],
    reporters: ['default', 'junit'],
    outputFile: { junit: process.env.VITEST_JUNIT || 'test-results/vitest.xml' },
  },
})
