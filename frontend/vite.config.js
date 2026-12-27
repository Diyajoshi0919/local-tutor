import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ mode }) => {
  // Where the backend runs. Change it with VITE_API_URL in frontend/.env.local
  const backend = loadEnv(mode, '.').VITE_API_URL || 'http://127.0.0.1:8000'
  const onWindowsDrive = import.meta.dirname.startsWith('/mnt/') // opened from WSL

  return {
    plugins: [react(), tailwindcss()],
    server: {
      port: 5173,
      strictPort: true, // say so when an old copy is still running, instead of using 5174
      // The page calls /api/..., and Vite passes it on to the backend
      proxy: {
        '/api': { target: backend, changeOrigin: true, rewrite: (path) => path.replace(/^\/api/, '') },
      },
      // WSL gets no file change events from Windows drives, so look for changes instead
      watch: onWindowsDrive ? { usePolling: true, interval: 500 } : undefined,
    },
  }
})
