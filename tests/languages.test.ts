import { readFileSync } from 'node:fs';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { languages, readTexts } from '../scripts/build-content.mjs';
import { translate } from '../scripts/translate-content.mjs';
import enScenes from '../src/generated/en/scenes.json';
import enContent from '../src/generated/en/worlds.json';
import esScenes from '../src/generated/es/scenes.json';
import esContent from '../src/generated/es/worlds.json';
import { LANGUAGES } from '../src/i18n';
import { en } from '../src/i18n/en';
import { es } from '../src/i18n/es';

const spanish = { content: esContent, scenes: esScenes, interface: es };
const english = { content: enContent, scenes: enScenes, interface: en };

type Part = string | { text: string; href?: string; world?: string };

/** Un texto con enlaces: una lista de trozos. Las piezas de una maqueta también tienen `text`, pero llevan id. */
const isRich = (node: unknown[]): node is Part[] =>
  node.every((part) => typeof part === 'string' || (typeof (part as { text?: unknown }).text === 'string' && !('id' in (part as object))));

/** Lo que no se traduce: la forma, los ids, los niveles, las coordenadas y, viñeta por viñeta, los enlaces. */
const SAME_FIELDS = new Set(['id', 'level', 'kind', 'world', 'version', 'file', 'folder', 'images', 'cover', 'url', 'locale']);
function bones(node: unknown): unknown {
  if (typeof node === 'string') return 'texto';
  if (Array.isArray(node)) {
    if (isRich(node)) return node.flatMap((part) => (typeof part === 'string' ? [] : (part.href ?? part.world ?? []))).toSorted();
    return node.map(bones);
  }
  if (node === null || typeof node !== 'object') return node;
  return Object.fromEntries(Object.entries(node).map(([key, value]) => [key, SAME_FIELDS.has(key) ? value : bones(value)]));
}

/** Todos los textos que se leen en la página, con el camino que lleva a cada uno. */
function* textsOf(node: unknown, path = ''): Generator<[path: string, text: string]> {
  if (typeof node === 'string') yield [path, node];
  else if (Array.isArray(node) && node.length && isRich(node)) {
    // Una mención como E15 se ve como el nombre de ese mundo, que ya se revisa aparte.
    yield [path, node.map((part) => (typeof part === 'string' ? part : part.world ? '' : part.text)).join('')];
  } else if (node && typeof node === 'object') {
    for (const [key, value] of Object.entries(node)) {
      const name = (value as { id?: string } | null)?.id ?? key;
      if (!SAME_FIELDS.has(key)) yield* textsOf(value, path ? `${path}/${name}` : name);
    }
  }
}

const inSpanish = new Map(textsOf(spanish));
const inEnglish = new Map(textsOf(english));
/** Los que cambian de un idioma a otro. Los demás son nombres. */
const translated = [...inEnglish].filter(([path, text]) => text !== inSpanish.get(path));

/** Nombres que se escriben igual en los dos idiomas. */
const SAME_TEXTS = new Set([
  'Alterwelt', 'Roraima', 'Yggdrasil', 'Mexica', 'Inca', 'Hopi', 'Maui', 'Lanka', 'Popol Vuh', 'Jaguar', 'Sahara', 'Doggerland', 'Anamash', 'Numash', 'Karahan Tepe',
  'Budj Bim, Australia', 'Kalambo, Zambia', 'Flores, Indonesia', 'Xi’an, China', 'Xianyang, China', 'Pumapunku, Bolivia', 'Llanos de Mojos, Bolivia',
  'Ilopango, El Salvador', 'Delhi, India', 'Nalanda, India', 'Incas, Sarmiento', 'Mesopotamia, Atrahasis', '130 m', '400 m', 'CC BY 4.0', 'Xeste 3', 'Xeste 4', 'Burj Khalifa',
  'Rhynia', 'Aglaophyton', 'Horneophyton',
]);

describe('el inglés dice lo mismo que el español', () => {
  it('no falta ni sobra ningún texto', () => {
    expect(['es', ...languages()].toSorted()).toEqual(Object.keys(LANGUAGES).toSorted());
    const { problems } = translate({ content: esContent, scenes: esScenes }, readTexts('en'));
    expect(problems).toEqual([]);
  });

  it.each(esContent.worlds.map((world, at) => [world.id, world, enContent.worlds[at]] as const))(
    '%s tiene las mismas versiones, viñetas y tablas, con los mismos enlaces',
    (_, one, other) => expect(bones(other)).toEqual(bones(one)),
  );

  it('las maquetas tienen las mismas piezas y fuentes', () => {
    expect(bones(enScenes)).toEqual(bones(esScenes));
  });

  it('ningún texto está vacío ni se quedó en español', () => {
    expect([...inEnglish.keys()].toSorted()).toEqual([...inSpanish.keys()].toSorted());
    const wrong = [...inEnglish].filter(([path, text]) => {
      if (!text.trim()) return true;
      // Una fuente solo se traduce si cambia de nombre: content/en/escenas/ trae las que cambian.
      return text === inSpanish.get(path) && !SAME_TEXTS.has(text) && !/sources\/\d+\/name$/i.test(path);
    });
    expect(wrong, 'Si un nombre se escribe igual en los dos idiomas, apúntalo en SAME_TEXTS').toEqual([]);
  });

  it('no quedan palabras, signos ni números escritos como en español', () => {
    const leftovers =
      /[«»¿¡]|\b[ad]\.\s?C\.|\d\.\d{3}\b(?! [mb]illion)|\b\d+,\d{1,2}\b|\d %|\b(?:el(?!-)|los|las|una|que|por|para|con|más|hace|años|según|está|también|entre|sobre|desde|y|en)\b/;
    expect(translated.filter(([, text]) => leftovers.test(text))).toEqual([]);
  });

  it('usa el inglés de Estados Unidos en todas partes', () => {
    const british = /\b\w*(?:metre|colour|harbour|favour|neighbour|labour)(?:s|ed)?\b|\b(?:grey|storeys?|tonnes?|ploughs?|moulds?)\b/i;
    expect(translated.filter(([, text]) => british.test(text)), 'Aquí se escribe meter, color, harbor, gray').toEqual([]);
  });

  it('da las mismas cifras en cada texto', () => {
    const different = translated.flatMap(([path, text]) => {
      const original = inSpanish.get(path)!;
      return numbersIn(original, 'es').join() === numbersIn(text, 'en').join() ? [] : [[path, original, text]];
    });
    expect(different).toEqual([]);
  });

  it('llama a los niveles igual en las fichas y en la página', () => {
    const legend = (file: string) => [...readFileSync(file, 'utf8').matchAll(/^- \*\*(.+?):\*\*/gm)].slice(0, 4).map(([, name]) => name);
    expect(legend('content/compendio.md')).toEqual(Object.values(es.levels));
    expect(legend('content/en/fichas.md')).toEqual(Object.values(en.levels));
  });
});

const ROMAN = 'I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI'.split(' ');

/** Cifras de un texto, de menor a mayor. «1.800 millones» y «1.8 billion» son la misma, y «siglo III» y «3rd century» también. */
function numbersIn(text: string, lang: 'es' | 'en'): number[] {
  const plain = text
    // Es un nombre, con su punto en los dos idiomas.
    .replace('PaleoMIST 1.0', '')
    .replace(/(?:siglo|dinastía|milenio)s? [IVX]+(?:(?:, | y | o | a | al )[IVX]+)*\b|[IVX]+ milenio/gi, (dated) =>
      dated.replace(/\b[IVX]+\b/g, (letters) => `${ROMAN.indexOf(letters) + 1}`),
    );
  const [thousands, decimal] = lang === 'es' ? ['.', ','] : [',', '.'];
  const scales: Record<string, number> = { millón: 1e6, millones: 1e6, million: 1e6, billion: 1e9 };
  const pattern = new RegExp(`(\\d{1,3}(?:\\${thousands}\\d{3})+|\\d+)(\\${decimal}\\d+)?(?: (millón|millones|million|billion)\\b)?`, 'g');
  return [...plain.matchAll(pattern)]
    .map(([, whole, fraction = '', scale]) => Math.round(Number(whole.replaceAll(thousands, '') + fraction.replace(',', '.')) * (scales[scale] ?? 1) * 1e3) / 1e3)
    .toSorted((a, b) => a - b);
}

describe('al construir otro idioma', () => {
  const source = () => ({ content: structuredClone(esContent), scenes: structuredClone(esScenes) });

  it('lo que falta se queda en español y se apunta', () => {
    const texts = readTexts('en');
    delete texts.worlds.E10.place;
    delete texts.scenes.giza.versions.evidencia.pieces.rampas;
    delete (texts.cards.sections as Record<string, unknown>).E15;
    const { content, scenes, problems } = translate(source(), texts);
    expect(content.worlds.find(({ id }: { id: string }) => id === 'E10').place.name).toBe('Giza, Egipto');
    expect(content.worlds.find(({ id }: { id: string }) => id === 'E15').title).toBe('Santorini, la isla que explotó');
    expect(scenes.giza.versions.evidencia.pieces.find(({ id }: { id: string }) => id === 'rampas').name).toBe('Rampas');
    expect(problems).toEqual([
      'fichas.md: falta E15',
      'mundos.json: falta E10/place',
      'escenas/giza.json: falta versions/evidencia/pieces/rampas/name',
      'escenas/giza.json: falta versions/evidencia/pieces/rampas/text',
    ]);
  });

  it('lo que sobra también se apunta', () => {
    const texts = readTexts('en');
    texts.worlds.E01.caveat = 'Extra';
    texts.scenes.giza.sources['Fuente vieja'] = 'Old source';
    texts.scenes.otra = {};
    expect(translate(source(), texts).problems).toEqual([
      'mundos.json: sobra E01/caveat',
      'escenas/giza.json: sobra sources/Fuente vieja',
      'sobra escenas/otra.json',
    ]);
  });

  it('una maqueta sin traducir no rompe nada', () => {
    const texts = readTexts('en');
    delete texts.scenes.giza;
    const { scenes, problems } = translate(source(), texts);
    expect(problems).toEqual(['falta escenas/giza.json']);
    expect(scenes.giza.title).toBe('Giza en plena construcción');
  });

  it('traduce también las paradas del mar y las fuentes de lo que hay en contra', () => {
    const { content, scenes } = source();
    const { evidencia, alterwelt } = scenes.giza.versions;
    Object.assign(evidencia, { sea: { stops: [{ label: 'Hace 14.700 años', level: -95, note: 'El mar sube' }] } });
    const piece: { id: string; againstSources?: { name: string; url: string }[] } = alterwelt.pieces[0];
    piece.againstSources = [{ name: 'Una fuente', url: 'https://example.org' }, ...(piece.againstSources ?? [])];
    const texts = readTexts('en');
    texts.scenes.giza.versions.evidencia.sea = [{ label: '14,700 years ago', note: 'The sea rises' }];
    texts.scenes.giza.sources['Una fuente'] = 'A source';
    const { problems, scenes: maquettes } = translate({ content, scenes }, texts);
    expect(problems).toEqual([]);
    expect(maquettes.giza.versions.evidencia.sea.stops).toEqual([{ label: '14,700 years ago', level: -95, note: 'The sea rises' }]);
    expect(maquettes.giza.versions.alterwelt.pieces[0].againstSources[0].name).toBe('A source');
  });
});

describe('fechas y números en inglés', () => {
  let time: typeof import('../src/lib/time');
  beforeAll(async () => {
    vi.resetModules();
    await (await import('../src/i18n')).speak('en');
    time = await import('../src/lib/time');
  });

  it('escribe los años como en inglés', () => {
    expect(time.formatAgo(12600)).toBe('12,600 years ago');
    expect(time.formatAgo(4560)).toBe('4,560 years ago');
    expect(time.formatAgo(1e6)).toBe('1 million years ago');
    expect(time.formatAgo(2.5e6)).toBe('2.5 million years ago');
    expect(time.formatAgo(400e6)).toBe('400 million years ago');
    expect(time.formatCalendar(4560)).toBe('2550 BC');
    expect(time.formatCalendar(1464)).toBe('536 AD');
    expect(time.formatNumber(1234)).toBe('1,234');
  });

  it('rotula igual la línea de tiempo', () => {
    expect(time.TICKS.map(([, label]) => label)).toEqual(expect.arrayContaining(['400 M', '80,000', '1,000']));
    expect(time.periodAt(400e6)).toBe('Devonian');
    expect(time.periodAt(66e6)).toBe('Paleogene');
  });
});
