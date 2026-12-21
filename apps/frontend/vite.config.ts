import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  // Default targets a locally-run uvicorn backend on :8001. To develop against
  // the Docker Compose stack instead, set VITE_API_PROXY_TARGET=http://localhost:8080
  // in apps/frontend/.env (nginx proxies /api to the backend there).
  const apiProxyTarget = env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8001'

  return {
    plugins: [react()],
    server: {
      proxy: {
        '/api': {
          target: apiProxyTarget,
          changeOrigin: true,
        },
      },
    },
  }
})
