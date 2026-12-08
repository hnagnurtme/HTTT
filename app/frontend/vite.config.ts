/// <reference types="vitest/config" />
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';
import react, { reactCompilerPreset } from '@vitejs/plugin-react';
import babel from '@rolldown/plugin-babel';
import tailwindcss from '@tailwindcss/vite';

const rootDir = path.dirname(fileURLToPath(import.meta.url));
const frappeOrigin = process.env.VITE_FRAPPE_PROXY_TARGET ?? 'http://localhost:8080';

// https://vite.dev/config/
export default defineConfig({
  base: process.env.VITE_BASE_PATH ?? '/',
  plugins: [
    react(),
    // React Compiler (React 19) - auto-memoizes; prefer plain code over manual useMemo/useCallback.
    babel({ presets: [reactCompilerPreset()] }),
    tailwindcss(),
  ],
  resolve: {
    alias: { '@': path.resolve(rootDir, 'src') },
  },
  server: {
    host: true,
    port: 5174,
    proxy: {
      '/api': { target: frappeOrigin, changeOrigin: true },
      '/assets': { target: frappeOrigin, changeOrigin: true },
      '/files': { target: frappeOrigin, changeOrigin: true },
      '/private': { target: frappeOrigin, changeOrigin: true },
      '/socket.io': { target: frappeOrigin, changeOrigin: true, ws: true },
    },
  },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
    setupFiles: ['./vitest.setup.ts'],
  },
});
