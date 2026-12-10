import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig({
  plugins: [react()],
  base: '/static/spa/',
  server: { proxy: { '/api': 'http://localhost:8000', '/media': 'http://localhost:8000' } },
  build: { outDir: '../backend/static/spa', emptyOutDir: true,
    rollupOptions: { output: { entryFileNames: 'app.js', chunkFileNames: 'app-[name].js', assetFileNames: 'app[extname]' } } }
})
