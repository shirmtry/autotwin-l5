import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  base: '/autotwin-l5/',
  plugins: [react()],
  build: { license: { fileName: 'third-party-licenses.txt' } },
})
