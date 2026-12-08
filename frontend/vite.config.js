import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_')
  const apiBaseUrl = env.VITE_API_BASE_URL || '/api'

  return {
    plugins: [react()],
    server: {
      port: 3000,
      proxy: apiBaseUrl.startsWith('/api')
        ? {
            '/api': {
              target: 'http://127.0.0.1:8000',
              changeOrigin: true,
              rewrite: path => path.replace(/^\/api/, ''),
            },
          }
        : undefined,
    }
  }
})
