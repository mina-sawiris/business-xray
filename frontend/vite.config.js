import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Local development: the AI assistant (chatbot_backend) on 8001, the dashboard API (src/app.py) on 8000.
    proxy: {
      '/api/chat': 'http://127.0.0.1:8001',
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
