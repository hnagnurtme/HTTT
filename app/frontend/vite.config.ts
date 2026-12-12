/// <reference types="vitest/config" />
import path from 'node:path';
import { defineConfig } from 'vite';
import react, { reactCompilerPreset } from '@vitejs/plugin-react';
import babel from '@rolldown/plugin-babel';
import tailwindcss from '@tailwindcss/vite';

const rootDir = process.cwd();
const frappeOrigin = process.env.VITE_FRAPPE_PROXY_TARGET ?? 'http://localhost:8080';
// Multi-site: giữ nguyên Host của trình duyệt (vd nam-phuoc.localhost) để nginx/Frappe chọn đúng site.
// Đặt VITE_PROXY_CHANGE_ORIGIN=true khi trỏ thẳng vào 1 site cố định.
const changeOrigin = process.env.VITE_PROXY_CHANGE_ORIGIN === 'true';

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
      '/api': { target: frappeOrigin, changeOrigin },
      '/assets': { target: frappeOrigin, changeOrigin },
      '/files': { target: frappeOrigin, changeOrigin },
      '/private': { target: frappeOrigin, changeOrigin },
      '/socket.io': { target: frappeOrigin, changeOrigin, ws: true },
    },
  },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
    setupFiles: ['./vitest.setup.ts'],
  },
});
