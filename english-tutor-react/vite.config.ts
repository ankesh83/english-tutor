import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      // Proxy API calls to FastAPI backend during development
      '/auth': 'http://localhost:8000',
      '/users': 'http://localhost:8000',
      '/pronunciation': 'http://localhost:8000',
      '/curriculum': 'http://localhost:8000',
      '/conversation': 'http://localhost:8000',
      '/health': 'http://localhost:8000',
    },
  },
})
