import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/scans': 'http://localhost:8000',
      '/badge': 'http://localhost:8000',
      '/verify': 'http://localhost:8000',
    },
  },
  test: {
    environment: 'node',
    globals: true,
  },
});
