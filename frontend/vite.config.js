import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '127.0.0.1',
    // Send /api calls to the FastAPI backend while developing.
    proxy: { '/api': process.env.API_URL || 'http://127.0.0.1:8000' },
  },
})
