import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/auth':     'http://localhost:7001',
      '/cameras':  'http://localhost:7001',
      '/analysis': 'http://localhost:7001',
      '/ws': { target: 'ws://localhost:7001', ws: true },
    },
  },
})
