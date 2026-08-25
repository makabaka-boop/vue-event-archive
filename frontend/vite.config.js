import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 8230,
    host: true,
    proxy: {
      '/api': {
        target: 'http://localhost:8131',
        changeOrigin: true,
      },
    },
  },
})
