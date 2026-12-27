import { readFileSync } from 'node:fs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { LANGUAGES, remember, rootFrom, type Lang } from '../src/i18n';
import { en } from '../src/i18n/en';
import { es } from '../src/i18n/es';

const SITE = 'https://carlosero.github.io/oldages/';
const read = (file: string) => readFileSync(file, 'utf8');
const pages: Record<Lang, { html: string; url: string; title: string }> = {
  es: { html: read('index.html'), url: SITE, title: es.title },
  en: { html: read('en/index.html'), url: `${SITE}en/`, title: en.title },
};

describe('una página por idioma', () => {
  const find = (html: string, pattern: RegExp) => [...html.matchAll(pattern)].map((match) => match.slice(1).join(' '));
  const meta = (html: string, name: string) => find(html, new RegExp(`<meta\\s+(?:name|property)="${name}"\\s+content="([^"]+)"`, 'g'));

  it.each(Object.keys(LANGUAGES) as Lang[])('la página «%s» se presenta en su idioma', (lang) => {
    const { html, url, title } = pages[lang];
    expect(find(html, /<html lang="(.+?)">/g)).toEqual([lang]);
    expect(find(html, /<title>(.+?)<\/title>/g)).toEqual([title]);
    expect(find(html, /<link rel="canonical" href="(.+?)"/g)).toEqual([url]);
    expect(meta(html, 'og:title')).toEqual([title]);
    expect(meta(html, 'og:url')).toEqual([url]);
    expect(meta(html, 'og:locale')[0]).toMatch(new RegExp(`^${lang}_`));
  });

  it('cada una apunta a todas, y nada quedó sin traducir', () => {
    const others = pages.es.html.match(/<link rel="alternate".+/g);
    expect(others).toHaveLength(3);
    expect(pages.en.html.match(/<link rel="alternate".+/g)).toEqual(others);
    for (const { url } of Object.values(pages)) expect(others!.join()).toContain(`href="${url}"`);
    for (const name of ['description', 'og:description']) {
      const [one, other] = [meta(pages.es.html, name), meta(pages.en.html, name)];
      expect([one.length, other.length]).toEqual([1, 1]);
      expect(one).not.toEqual(other);
    }
  });
});

describe('rutas desde cada página', () => {
  afterEach(() => vi.unstubAllGlobals());

  it.each([
    ['https://carlosero.github.io/oldages/', 'es', SITE],
    ['https://carlosero.github.io/oldages/index.html', 'es', SITE],
    ['https://carlosero.github.io/oldages/en/', 'en', SITE],
    ['https://carlosero.github.io/oldages/en/index.html', 'en', SITE],
    ['http://localhost:5173/', 'es', 'http://localhost:5173/'],
    ['http://localhost:5173/en/', 'en', 'http://localhost:5173/'],
    ['https://example.org/a/b/en/#/E10/maqueta', 'en', 'https://example.org/a/b/'],
  ] as const)('desde %s', (page, lang, root) => {
    expect(rootFrom(page, lang)).toBe(root);
  });

  it('los mapas y las maquetas son los mismos en los dos idiomas', async () => {
    for (const lang of Object.keys(LANGUAGES) as Lang[]) {
      vi.stubGlobal('document', { baseURI: pages[lang].url });
      vi.resetModules();
      const i18n = await import('../src/i18n');
      await i18n.speak(lang);
      expect(i18n.siteUrl('maps/')).toBe(`${SITE}maps/`);
      expect(i18n.siteUrl('scenes/giza/')).toBe(`${SITE}scenes/giza/`);
      expect(i18n.pageIn('es')).toBe(pages.es.url);
      expect(i18n.pageIn('en')).toBe(pages.en.url);
    }
  });
});

describe('a qué idioma llega quien entra', () => {
  const script = pages.es.html.match(/<script>([\s\S]+?)<\/script>/)![1];

  interface Visit {
    languages?: string[];
    choice?: string;
    address?: string;
    from?: string;
    type?: string;
    agent?: string;
    blocked?: boolean;
  }

  /** Corre lo que index.html hace al abrirse y devuelve a dónde manda, o null si se queda. */
  function arrive({ languages = ['es-VE', 'en'], choice, address = SITE, from = '', type = 'navigate', agent = 'Mozilla/5.0', blocked = false }: Visit) {
    let target: string | null = null;
    const url = new URL(address);
    const globals = {
      location: { href: address, search: url.search, hash: url.hash, replace: (to: string) => (target = to) },
      performance: { getEntriesByType: () => [{ type }] },
      document: { referrer: from },
      navigator: { languages, userAgent: agent },
      localStorage: {
        getItem(key: string) {
          if (blocked) throw new Error('sin permiso');
          return key === 'oldages:idioma' ? (choice ?? null) : null;
        },
      },
      window: { stop() {} },
    };
    new Function(...Object.keys(globals), script)(...Object.values(globals));
    return target;
  }

  it.each<[string, Visit, string | null]>([
    ['lee español', { languages: ['es-VE', 'es', 'en'] }, null],
    ['el español no es su primer idioma, pero lo tiene', { languages: ['en-US', 'en', 'es'] }, null],
    ['no lee español', { languages: ['en-US', 'en'] }, `${SITE}en/`],
    ['tiene un idioma que solo empieza parecido', { languages: ['est'] }, `${SITE}en/`],
    ['llega a una vista compartida', { languages: ['fr'], address: `${SITE}?de=correo#/E10/maqueta/rampas` }, `${SITE}en/?de=correo#/E10/maqueta/rampas`],
    ['abre index.html', { languages: ['fr'], address: `${SITE}index.html#/mitos` }, `${SITE}en/#/mitos`],
    ['ya eligió español', { languages: ['en'], choice: 'es' }, null],
    ['ya eligió inglés', { languages: ['es'], choice: 'en' }, `${SITE}en/`],
    ['vuelve con «atrás» después de elegir inglés', { choice: 'en', type: 'back_forward' }, null],
    ['recarga la página', { languages: ['en'], type: 'reload' }, null],
    ['viene de la página en inglés y no puede guardar', { languages: ['en'], from: `${SITE}en/`, blocked: true }, null],
    ['no puede guardar y no lee español', { languages: ['en'], blocked: true }, `${SITE}en/`],
    ['es un buscador', { languages: ['en-US'], agent: 'Mozilla/5.0 (compatible; Googlebot/2.1)' }, null],
  ])('%s', (_, visit, target) => {
    expect(arrive(visit)).toBe(target);
  });

  it('lo que se elige con el botón es lo que lee index.html', () => {
    const saved: Record<string, string> = {};
    vi.stubGlobal('localStorage', { setItem: (key: string, value: string) => (saved[key] = value) });
    remember('en');
    vi.unstubAllGlobals();
    expect(saved).toEqual({ 'oldages:idioma': 'en' });
    expect(script).toContain("getItem('oldages:idioma')");
  });

  it('la página en inglés no manda a nadie a otro lado', () => {
    expect(pages.en.html).not.toMatch(/<script>|location/);
  });
});
