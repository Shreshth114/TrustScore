import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/scans': 'https://trustscore-ai-1.onrender.com',
      '/badge': 'https://trustscore-ai-1.onrender.com',
      '/verify': 'https://trustscore-ai-1.onrender.com',
    },
  },
  test: {
    environment: 'node',
    globals: true,
  },
});
