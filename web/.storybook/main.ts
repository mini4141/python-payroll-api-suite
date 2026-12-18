import type { StorybookConfig } from '@storybook/react-vite'
import path from 'path'

const config: StorybookConfig = {
  stories: ['../components/**/*.stories.tsx'],
  framework: { name: '@storybook/react-vite', options: {} },
  core: { disableTelemetry: true },
  viteFinal: async (cfg) => {
    cfg.resolve = cfg.resolve || {}
    cfg.resolve.alias = { ...(cfg.resolve.alias || {}), '@': path.resolve(__dirname, '..') }
    // tsconfig keeps `jsx: preserve` for Next.js; Storybook needs the automatic React runtime
    cfg.esbuild = { ...(cfg.esbuild || {}), jsx: 'automatic' }
    return cfg
  },
}
export default config
