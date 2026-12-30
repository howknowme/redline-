import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  base: './',
  plugins: [react()],
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 1200,
    rollupOptions: { output: { manualChunks: (id: string) => (/node_modules\/(three|@react-three)/.test(id) ? 'three' : /node_modules/.test(id) ? 'vendor' : undefined) } },
  },
});
