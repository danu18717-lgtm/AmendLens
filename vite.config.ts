import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'
import { env } from 'node:process'

const port = Number(env.AMENDLENS_DEV_PORT ?? 5173)
const apiPort = Number(env.AMENDLENS_DEV_API_PORT ?? 8000)

export default defineConfig({
  base: './',
  optimizeDeps: { entries: ['index.html'] },
  plugins: [
    react(),
    tailwind(),
    {
      name: 'amendlens-startup',
      configureServer(server) {
        server.middlewares.use('/__amendlens_dev', (_request, response) => {
          response.setHeader('Content-Type', 'application/json')
          response.end(JSON.stringify({ instance: env.AMENDLENS_STARTUP_ID ?? null }))
        })
      },
    },
  ],
  server: {
    host: env.AMENDLENS_STARTUP_ID ? '127.0.0.1' : 'localhost',
    port,
    strictPort: true,
    watch: { ignored: ['**/.pytest_cache/**', '**/.venv/**', '**/artifacts/**', '**/data/**'] },
    hmr: { clientPort: port },
    proxy: { '/api': `http://127.0.0.1:${apiPort}` },
  },
})
