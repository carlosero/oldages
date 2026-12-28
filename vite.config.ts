import { posix } from 'node:path';
import react from '@vitejs/plugin-react';
import type { Plugin } from 'vite';
import { defineConfig } from 'vitest/config';

/** Una página por idioma. */
const PAGES = { es: 'index.html', en: 'en/index.html' };

/**
 * La aplicación espera a los textos de su idioma (src/main.tsx). Aquí se avisa al navegador
 * para que pida las dos cosas desde el principio, y solo las de ese idioma.
 */
function preloadLanguage(): Plugin {
  return {
    name: 'preload-language',
    transformIndexHtml: {
      order: 'post',
      handler(html, { bundle, path }) {
        if (!bundle) return;
        const [lang, page] = Object.entries(PAGES).find(([, file]) => path === `/${file}`)!;
        const chunks = Object.values(bundle).filter((output) => output.type === 'chunk');
        const wanted = ['/src/App.tsx', `/src/i18n/packs/${lang}.ts`].map((module) => {
          const chunk = chunks.find(({ facadeModuleId }) => facadeModuleId?.endsWith(module));
          if (!chunk) throw new Error(`no encuentro el archivo compilado de ${module}`);
          return chunk;
        });
        const files = new Set(wanted.flatMap(({ fileName, imports }) => [fileName, ...imports]));
        return [...files].filter((file) => !html.includes(file)).map((file) => ({
          tag: 'link',
          attrs: { rel: 'modulepreload', crossorigin: true, href: posix.relative(posix.dirname(page), file) },
          injectTo: 'head',
        }));
      },
    },
  };
}

export default defineConfig({
  plugins: [react(), preloadLanguage()],
  // Rutas relativas: el mismo compilado sirve en un dominio propio o en una subcarpeta.
  base: './',
  // Las licencias MIT y OFL piden que su aviso viaje con la página.
  build: { target: 'es2023', license: { fileName: 'licencias.md' }, chunkSizeWarningLimit: 900, rolldownOptions: { input: Object.values(PAGES) } },
  worker: { format: 'es' },
  test: { setupFiles: ['tests/setup.ts'] },
});
