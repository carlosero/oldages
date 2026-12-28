// Une content/compendio.md (los textos) con content/mundos.json (lugares, fechas y
// versiones) y escribe src/generated/es/worlds.json, que es lo que lee el sitio.
// Las maquetas de content/escenas/ van aparte, a src/generated/es/scenes.json.
// Los otros idiomas salen de lo mismo, con los textos de content/<idioma>/.
//
// Si una ficha cambia de nombre o falta un dato, el proceso se detiene y dice cuál.

import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { translate } from './translate-content.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
export const LEVELS = ['comprobado', 'posible', 'especulativo', 'relato'];

/** Convierte **negrita**, *cursiva*, [enlaces](url) y menciones como E15 en trozos que el sitio puede pintar. */
export function inline(source) {
  const out = [];
  const token = /\[([^\]]+)\]\(<?([^)>\s]+)>?\)|\*\*([^*]+)\*\*|\*([^*]+)\*|\b([EM]\d\d)\b/g;
  let last = 0;
  for (const match of source.matchAll(token)) {
    if (match.index > last) out.push(source.slice(last, match.index));
    if (match[1] !== undefined) out.push({ text: match[1].replace(/\*/g, ''), href: match[2] });
    else if (match[3] !== undefined) out.push({ text: match[3], strong: true });
    else if (match[4] !== undefined) out.push({ text: match[4], em: true });
    else out.push({ text: match[5], world: match[5] });
    last = match.index + match[0].length;
  }
  if (last < source.length) out.push(source.slice(last));
  return out;
}

const cells = (row) => row.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map((cell) => cell.trim());

/** Lee los bloques de una ficha: viñetas con etiqueta, párrafos, tablas y subtítulos. */
export function parseSection(lines) {
  const notes = [];
  const extras = [];
  let extra = null;

  const push = (block) => {
    if (!extra) extras.push((extra = { title: null, blocks: [] }));
    extra.blocks.push(block);
  };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line.trim()) continue;

    const heading = line.match(/^####\s+(.*)$/);
    if (heading) {
      extras.push((extra = { title: heading[1].trim(), blocks: [] }));
      continue;
    }

    if (line.startsWith('|')) {
      const rows = [];
      while (i < lines.length && lines[i].startsWith('|')) rows.push(cells(lines[i++]));
      i--;
      const table = { head: rows[0].map(inline), rows: rows.slice(2).map((row) => row.map(inline)) };
      // Si la viñeta anterior termina en dos puntos, la tabla es su continuación.
      const last = extra ? null : notes.at(-1);
      const ending = last?.text.at(-1);
      if (typeof ending === 'string' && ending.trimEnd().endsWith(':')) last.table = table;
      else push({ kind: 'table', ...table });
      continue;
    }

    const bullet = line.match(/^[-*]\s+(.*)$/);
    if (bullet) {
      const labelled = bullet[1].match(/^\*\*(.+?):\*\*\s*(.*)$/);
      const note = labelled
        ? // «libre.» le habla a quien diseñe la escena, no a quien visita el sitio.
          { label: labelled[1], text: inline(labelled[2].replace(/^libre\.\s+/i, '')) }
        : { label: null, text: inline(bullet[1]) };
      const items = [];
      while (/^\s+[-*]\s+/.test(lines[i + 1] ?? '')) items.push(inline(lines[++i].replace(/^\s+[-*]\s+/, '')));
      if (items.length) note.items = items;
      if (extra?.title) extra.blocks.push({ kind: 'note', ...note });
      else notes.push(note);
      continue;
    }

    // «está en la pestaña X» habla del documento original, no del sitio.
    if (!/\bpestaña\b/.test(line)) push({ kind: 'text', text: inline(line.trim()) });
  }
  return { notes, extras };
}

/** Devuelve las fichas (E01, M01...) y la tabla maestra del compendio. */
export function parseCompendium(markdown) {
  const lines = markdown.split(/\r?\n/);

  // Las primeras viñetas definen los niveles, en el orden de LEVELS y con su nombre en cada idioma.
  const legend = lines.map((line) => line.match(/^- \*\*(.+?):\*\*\s*(.+)$/)).filter(Boolean).slice(0, LEVELS.length);
  const levels = Object.fromEntries(legend.map(([, , meaning], at) => [LEVELS[at], meaning]));
  const levelOf = (name) => LEVELS[legend.findIndex((row) => row[1] === name)] ?? name;

  const summary = {};
  for (const line of lines) {
    const row = line.match(/^\|\s*([EM]\d\d)\s+(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|$/);
    if (row) summary[row[1]] = { name: row[2], when: row[3], glimpse: row[4], level: levelOf(row[5]) };
  }

  const sections = {};
  for (let i = 0; i < lines.length; i++) {
    const heading = lines[i].match(/^###\s+([EM]\d\d)\s+·\s+(.+)$/);
    if (!heading) continue;
    const body = [];
    while (i + 1 < lines.length && !/^#{1,3}\s/.test(lines[i + 1])) body.push(lines[++i]);
    const subtitle = body.findIndex((line) => /^\*\*.+\*\*$/.test(line.trim()));
    sections[heading[1]] = { title: heading[2].trim(), ...parseSection(body.filter((_, at) => at !== subtitle)) };
  }
  return { summary, levels, sections };
}

export function build(markdown, places) {
  const { summary, levels, sections } = parseCompendium(markdown);
  const problems = [];
  const need = (ok, message) => ok || problems.push(message);

  for (const level of LEVELS) need(levels[level], `falta la definición del nivel «${level}»`);
  for (const id of Object.keys(places)) need(summary[id], `${id} está en mundos.json pero no en la tabla del compendio`);

  const worlds = Object.entries(summary).map(([id, row]) => {
    const section = sections[id];
    const place = places[id];
    if (!need(section, `${id} no tiene ficha en el compendio`) || !need(place, `${id} no está en mundos.json`)) return null;
    need(LEVELS.includes(row.level), `${id}: el nivel «${row.level}» no se usa en el sitio`);

    const labels = new Set(section.notes.map((note) => note.label));
    const dated = id.startsWith('E');
    if (dated) need(place.from > place.to && place.moment <= place.from && place.moment >= place.to, `${id}: fechas en desorden`);

    for (const version of place.versions) {
      const at = `${id}/${version.id}`;
      need(LEVELS.includes(version.level), `${at}: nivel desconocido «${version.level}»`);
      need(labels.has(version.scene), `${at}: no encuentro la viñeta «${version.scene}»`);
      for (const label of version.against ?? []) need(labels.has(label), `${at}: no encuentro la viñeta «${label}»`);
    }
    // Decisión del proyecto: Alterwelt se muestra siempre con lo que tiene en contra.
    for (const version of place.versions.filter((option) => option.id === 'alterwelt')) {
      need(version.against?.length, `${id}/alterwelt: falta lo que tiene en contra`);
    }
    for (const spot of [place.place, ...(place.spots ?? []), ...place.versions.map((version) => version.place)]) {
      if (spot) need(Math.abs(spot.lat) <= 90 && Math.abs(spot.lon) <= 180, `${id}: coordenadas imposibles en ${spot.name}`);
    }
    for (const spot of place.spots ?? []) {
      need(LEVELS.includes(spot.level), `${id}: nivel desconocido en ${spot.name}`);
      need(!spot.version || place.versions.some((version) => version.id === spot.version), `${id}: ${spot.name} apunta a una versión que no existe`);
    }

    return { id, dated, ...row, title: section.title, ...place, notes: section.notes, extras: section.extras };
  });

  need(worlds.length === 25, `esperaba 25 mundos y hay ${worlds.length}`);
  if (problems.length) throw new Error(`El contenido no cuadra:\n  - ${problems.join('\n  - ')}`);
  return { levels, worlds };
}

const isNumber = (value) => typeof value === 'number' && Number.isFinite(value);

/** Revisa las maquetas y apunta en cada mundo qué versiones se pueden visitar por dentro. Se explican en docs/maquetas.md. */
export function buildScenes(scenes, worlds) {
  const problems = [];
  const visitable = [];
  const need = (ok, message) => ok || problems.push(message);

  for (const [name, scene] of Object.entries(scenes)) {
    const world = worlds.find(({ id }) => id === scene.world);
    if (!need(world, `la maqueta «${name}» habla de un mundo que no existe: ${scene.world}`)) continue;
    for (const [id, version] of Object.entries(scene.versions)) {
      const at = `${name}/${id}`;
      const option = world.versions.find((other) => other.id === id);
      if (need(option, `${at}: ${scene.world} no tiene esa versión`)) visitable.push(option);
      need(version.when && version.intro && version.view, `${at}: falta la fecha, el texto o el encuadre`);
      // El centro y el radio pueden ir una vez para toda la escena o en cada versión.
      version.center ??= scene.center;
      version.radius ??= scene.radius;
      const { center: [east, north] = [], radius, sea } = version;
      if (!need(isNumber(east) && isNumber(north) && isNumber(radius), `${at}: falta el centro o el radio`)) continue;
      need(radius >= 40 && radius <= 15000, `${at}: el radio tiene que ir de 40 a 15.000 metros, y es ${radius}`);
      if (sea) {
        need(sea.stops?.length >= 2, `${at}: el mar necesita al menos dos paradas`);
        for (const stop of sea.stops ?? []) need(stop.label && stop.note && isNumber(stop.level), `${at}: a una parada del mar le falta el nombre, la altura o el texto`);
        need(Number.isInteger(sea.start ?? 0) && (sea.start ?? 0) >= 0 && (sea.start ?? 0) < sea.stops?.length, `${at}: el mar empieza en una parada que no existe`);
      }
      const ids = version.pieces.map((piece) => piece.id);
      need(new Set(ids).size === ids.length, `${at}: hay piezas repetidas`);
      // Decisión del proyecto: un relato se muestra siempre con lo que tiene en contra.
      if (option?.level === 'relato') need(version.against?.text && version.against.sources.length, `${at}: falta lo que tiene en contra`);
      for (const piece of version.pieces) {
        const which = `${at}/${piece.id}`;
        piece.sources ??= [];
        // Lo que solo está para comparar tamaños no afirma nada de aquel lugar: se queda sin nivel.
        if (piece.compare) delete piece.level;
        else need(LEVELS.includes(piece.level), `${which}: nivel desconocido «${piece.level}»`);
        need(piece.name && piece.text, `${which}: falta el nombre o el texto`);
        // Solo Alterwelt se cita sin enlace, y entonces lleva al lado lo que tiene en contra.
        if (piece.level === 'relato' && id === 'alterwelt') need(piece.against, `${which}: falta su fuente o lo que tiene en contra`);
        else need(piece.sources.length, `${which}: falta su fuente`);
        for (const source of [...piece.sources, ...(piece.againstSources ?? [])]) {
          need(source.name && /^https:\/\//.test(source.url), `${which}: fuente incompleta`);
        }
        need(!piece.againstSources || piece.against, `${which}: hay fuentes en contra, pero no dice qué tiene en contra`);
        need(piece.pins?.length && piece.from?.length === 3, `${which}: falta su marca o su encuadre`);
        need(!piece.buoy || sea, `${which}: tiene «buoy», pero esa versión no tiene mar`);
        for (const [e, n] of piece.pins ?? []) need(Math.hypot(e - east, n - north) < radius, `${which}: la marca cae fuera de la maqueta`);
        if (piece.span) {
          const [from, to] = piece.span;
          need(sea, `${which}: tiene «span», pero esa versión no tiene mar`);
          need(from >= 0 && from < to && to <= (sea?.stops?.length ?? 0) - 1, `${which}: «span» se sale de las paradas del mar`);
          // El mar solo descansa en las paradas: lo que existe entre dos no llegaría a verse.
          need(Math.ceil(from) <= Math.floor(to), `${which}: «span» no incluye ninguna parada del mar`);
        }
      }
    }
  }
  if (problems.length) throw new Error(`Las maquetas no cuadran:\n  - ${problems.join('\n  - ')}`);
  for (const option of visitable) option.maquette = true;
  return scenes;
}

/** Lo que guardó el empaquetador dentro del modelo: medidas, luz, recorridos y qué imágenes usa. */
export function readModel(path) {
  const data = readFileSync(path);
  return JSON.parse(data.toString('utf8', 20, 20 + data.readUInt32LE(12)));
}

/** Añade a cada versión qué imágenes baja. Si le falta algún archivo, se detiene y dice cuál. */
export function addFiles(name, scene, folder) {
  for (const version of Object.values(scene.versions)) {
    const path = join(folder, `${version.file}.glb`);
    if (!existsSync(path)) throw new Error(`Falta public/scenes/${name}/${version.file}.glb: se hace con blender/README.md`);
    const { images } = readModel(path).scenes[0].extras;
    if (!images) throw new Error(`public/scenes/${name}/${version.file}.glb es de antes: vuelve a pasar scripts/pack-scene.mjs`);
    for (const file of Object.values(images)) {
      if (!existsSync(join(folder, `${file}.webp`))) throw new Error(`Falta public/scenes/${name}/${file}.webp`);
    }
    version.images = images;
  }
  return Object.assign(scene, { folder: name, version: stamp(folder) });
}

/** Foto de cada maqueta para la lista de visitas: 640 × 400. */
const COVER = 'portada.webp';

/** Marca de los archivos de una maqueta: cambia cuando cambian, para que nadie se quede con los viejos. */
function stamp(folder) {
  const hash = createHash('sha1');
  for (const file of readdirSync(folder).sort()) hash.update(file).update(readFileSync(join(folder, file)));
  return hash.digest('hex').slice(0, 10);
}

/** Los idiomas además del español: cada carpeta de content/ que tiene fichas. */
export const languages = () => readdirSync(join(ROOT, 'content')).filter((name) => existsSync(join(ROOT, 'content', name, 'fichas.md')));

export function readTexts(lang) {
  const folder = join(ROOT, 'content', lang);
  const read = (file) => readFileSync(join(folder, file), 'utf8');
  const scenes = readdirSync(join(folder, 'escenas')).filter((file) => file.endsWith('.json'));
  return {
    cards: parseCompendium(read('fichas.md')),
    worlds: JSON.parse(read('mundos.json')),
    scenes: Object.fromEntries(scenes.map((file) => [file.replace('.json', ''), JSON.parse(read(`escenas/${file}`))])),
  };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const markdown = readFileSync(join(ROOT, 'content/compendio.md'), 'utf8');
  const places = JSON.parse(readFileSync(join(ROOT, 'content/mundos.json'), 'utf8'));
  const content = build(markdown, places);
  const folder = join(ROOT, 'content/escenas');
  const scenes = {};
  for (const file of readdirSync(folder).filter((entry) => entry.endsWith('.json')).sort()) {
    const name = file.replace('.json', '');
    try {
      const scene = addFiles(name, JSON.parse(readFileSync(join(folder, file), 'utf8')), join(ROOT, 'public/scenes', name));
      Object.assign(scenes, buildScenes({ [name]: scene }, content.worlds));
      const cover = `scenes/${name}/${COVER}`;
      if (existsSync(join(ROOT, 'public', cover))) content.worlds.find(({ id }) => id === scene.world).cover = `${cover}?v=${scene.version}`;
    } catch (error) {
      // Una maqueta a medias no puede dejar sin sitio a quien trabaja en otra cosa. Las pruebas y la compilación sí la rechazan.
      if (process.argv.includes('--estricto') || process.env.CI) throw error;
      console.warn(`\n*** La maqueta «${name}» queda fuera hasta que se arregle esto: ***\n${error.message}\n`);
    }
  }
  const save = (lang, texts) => {
    const target = join(ROOT, 'src/generated', lang);
    mkdirSync(target, { recursive: true });
    // De una vez: si otro proceso lo está leyendo, ve el archivo de antes o el nuevo, nunca uno a medias.
    for (const [name, data] of Object.entries({ worlds: texts.content, scenes: texts.scenes })) {
      const draft = join(target, `.${name}-${process.pid}.json`);
      writeFileSync(draft, `${JSON.stringify(data)}\n`);
      renameSync(draft, join(target, `${name}.json`));
    }
  };
  save('es', { content, scenes });
  for (const lang of languages()) {
    const translated = translate({ content, scenes }, readTexts(lang));
    save(lang, translated);
    if (translated.problems.length) console.warn(`content/${lang} no está al día:\n  - ${translated.problems.join('\n  - ')}`);
  }
  const versions = content.worlds.reduce((total, world) => total + world.versions.length, 0);
  console.log(`contenido: ${content.worlds.length} mundos, ${versions} versiones y maquetas de ${Object.keys(scenes).join(', ') || 'ningún mundo'}`);
}
