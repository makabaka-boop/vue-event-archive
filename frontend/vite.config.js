import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Frontend dev server on 8230; API calls proxied to the Python backend on 8131.
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 8230,
    host: true,
    proxy: {
      '/api': {
        target: 'http://localhost:8131',
        changeOrigin: true
      }
    }
  }
})
