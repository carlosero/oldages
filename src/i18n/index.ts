import type { Texts } from './es';

/** Idiomas del sitio, cada uno con su propio nombre. */
export const LANGUAGES = { es: 'Español', en: 'English' };
export type Lang = keyof typeof LANGUAGES;

/** Todo lo escrito en un idioma. Cada página baja solo el suyo. */
export interface Pack {
  t: Texts;
  worlds: unknown;
  /** Las maquetas van aparte: se piden al entrar en la primera. */
  scenes: () => Promise<{ default: unknown }>;
}

const packs: Record<Lang, () => Promise<{ default: Pack }>> = {
  es: () => import('./packs/es'),
  en: () => import('./packs/en'),
};

export let lang: Lang = 'es';
export let t: Texts;
export let worlds: unknown;
export let scenes: unknown;
let openScenes: Pack['scenes'];

/** Carga los textos de un idioma. El resto de la página los lee al arrancar, así que esto va antes. */
export async function speak(code: string) {
  lang = code in packs ? (code as Lang) : 'es';
  ({ t, worlds, scenes: openScenes } = (await packs[lang]()).default);
}

export async function loadScenes() {
  scenes ??= (await openScenes()).default;
}

/** Carpeta del sitio vista desde una página. El español está en ella y los demás en la suya: /en/. */
export const rootFrom = (page: string, code: Lang = lang) => new URL(code === 'es' ? '.' : '..', page).href;

/** Dirección de un archivo del sitio. Los mapas y las maquetas son los mismos en todos los idiomas. */
export const siteUrl = (path: string) => new URL(path, rootFrom(document.baseURI)).href;

/** Dirección de la página en otro idioma. */
export const pageIn = (code: Lang) => siteUrl(code === 'es' ? '.' : `${code}/`);

/** La lee también index.html, que decide a dónde va quien llega por primera vez. */
const CHOICE = 'oldages:idioma';

export function remember(code: Lang) {
  try {
    localStorage.setItem(CHOICE, code);
  } catch {
    // Sin permiso para guardar, la página funciona igual: solo no se acuerda la próxima vez.
  }
}
