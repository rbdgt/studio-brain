import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The Python side is `python viewer.py --api-only`. The dev server proxies /api to it, so
// the browser needs no CORS and the production build has exactly one origin.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': 'http://127.0.0.1:8765' },
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
});
