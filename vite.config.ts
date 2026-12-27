import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [react()],
  // Rutas relativas: el mismo compilado sirve en un dominio propio o en una subcarpeta.
  base: './',
  build: { target: 'es2023', chunkSizeWarningLimit: 900 },
  worker: { format: 'es' },
});
