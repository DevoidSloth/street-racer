import { defineConfig } from 'vite';
export default defineConfig({
  server: { hmr: process.env.NO_HMR ? false : undefined, port: 5173, proxy: { '/ws': { target: 'ws://localhost:8787', ws: true } } },
  build: { target: 'esnext', chunkSizeWarningLimit: 4000, assetsInlineLimit: 0, cssMinify: false /* the minifier writes `font: 600 50% ...`, which browsers reject */ },
});
