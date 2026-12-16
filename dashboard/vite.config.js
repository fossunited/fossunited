import path from 'path'

import vue from '@vitejs/plugin-vue'
import frappeui from 'frappe-ui/vite'
import { defineConfig } from 'vite'

const appName = 'fossunited'
const outDir = `../${appName}/public/dashboard`

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    frappeui({
      frappeProxy: true,
      // unused here, and its esbuild plugin crashes Vite 8 (rolldown) dep pre-bundling
      codeLanguages: false,
      // frappe-ui's buildConfig plugin requires indexHtmlPath in production
      buildConfig: {
        outDir,
        indexHtmlPath: `../${appName}/www/dashboard.html`,
      },
    }),
    vue(),
  ],
  resolve: {
    alias: {
      '@': path.resolve(import.meta.dirname, 'src'),
    },
  },
  build: {
    outDir,
    emptyOutDir: true,
  },
  optimizeDeps: {
    include: ['engine.io-client', 'highlight.js/lib/core'],
  },
})
