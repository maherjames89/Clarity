import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The Clarity API (FastAPI) runs on port 8000: `.venv/bin/uvicorn clarity.api:app --port 8000` from the repo root.
// The proxy keeps the browser on one origin, so streaming responses and AbortController work without CORS.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': { target: 'http://localhost:8000', changeOrigin: true },
    },
  },
})
