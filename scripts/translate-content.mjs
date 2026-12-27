// Cambia los textos del sitio por los de otro idioma, que están en content/<idioma>/:
//
//     fichas.md             las fichas de content/compendio.md, viñeta por viñeta
//     mundos.json           los nombres, notas y avisos de content/mundos.json
//     escenas/<lugar>.json  los textos de cada maqueta
//
// Lo demás (mundos, fechas, niveles, coordenadas) sale siempre del español. Un texto sin traducir
// se queda en español y se apunta como problema: el sitio funciona, pero las pruebas no pasan.

/** Cambia las fichas enteras. Las viñetas se corresponden por su orden. */
function translateCards(worlds, { summary, sections }, problems) {
  const note = (message) => problems.push(`fichas.md: ${message}`);
  for (const world of worlds) {
    const row = summary[world.id];
    const section = sections[world.id];
    if (!row || !section) {
      note(`falta ${world.id}${row ? '' : ' en la tabla'}`);
      continue;
    }
    if (section.notes.length !== world.notes.length) {
      note(`${world.id} tiene ${section.notes.length} viñetas y en español son ${world.notes.length}`);
      continue;
    }
    const labels = new Map(world.notes.map(({ label }, at) => [label, section.notes[at].label]));
    if (new Set(labels.values()).size !== labels.size) note(`${world.id} repite el nombre de una viñeta`);
    if (row.level !== world.level) note(`${world.id} no tiene el mismo nivel que en español`);
    for (const version of world.versions) {
      version.scene = labels.get(version.scene);
      if (version.against) version.against = version.against.map((label) => labels.get(label));
    }
    const { name, when, glimpse } = row;
    Object.assign(world, { name, when, glimpse, ...section });
  }
  for (const id of new Set([...Object.keys(summary), ...Object.keys(sections)])) {
    if (!worlds.some((world) => world.id === id)) note(`sobra ${id}`);
  }
}

// Lo que sigue dice, para cada texto, su sitio en el archivo traducido y el objeto donde va.

function* textsOfWorlds(worlds) {
  for (const world of worlds) {
    yield [[world.id, 'place'], world.place, 'name'];
    yield [[world.id, 'caveat'], world, 'caveat'];
    for (const version of world.versions) {
      yield [[world.id, 'versions', version.id, 'name'], version, 'name'];
      yield [[world.id, 'versions', version.id, 'place'], version.place, 'name'];
    }
    for (const spot of world.spots ?? []) {
      const at = [world.id, 'spots', spot.name];
      yield [[...at, 'name'], spot, 'name'];
      yield [[...at, 'note'], spot, 'note'];
    }
  }
}

function* textsOfScene(scene) {
  yield [['title'], scene, 'title'];
  for (const [id, version] of Object.entries(scene.versions)) {
    const at = ['versions', id];
    for (const field of ['when', 'intro', 'missing']) yield [[...at, field], version, field];
    yield [[...at, 'against'], version.against, 'text'];
    for (const [index, stop] of (version.sea?.stops ?? []).entries()) {
      for (const field of ['label', 'note']) yield [[...at, 'sea', index, field], stop, field];
    }
    for (const piece of version.pieces) {
      for (const field of ['name', 'text', 'against']) yield [[...at, 'pieces', piece.id, field], piece, field];
    }
    // Muchas fuentes se llaman igual en los dos idiomas: solo se escriben las que cambian.
    for (const owner of [version.against, ...version.pieces]) {
      for (const source of [...(owner?.sources ?? []), ...(owner?.againstSources ?? [])]) {
        yield [['sources', source.name], source, 'name', 'opcional'];
      }
    }
  }
}

const paths = (node, path = []) =>
  node && typeof node === 'object' ? Object.entries(node).flatMap(([key, value]) => paths(value, [...path, key])) : [path.join('/')];

function fill(places, texts, file, problems) {
  const known = new Set();
  for (const [path, owner, field, optional] of places) {
    if (!owner?.[field]) continue;
    known.add(path.join('/'));
    const text = path.reduce((at, key) => at?.[key], texts);
    if (typeof text === 'string' && text.trim()) owner[field] = text;
    else if (!optional) problems.push(`${file}: falta ${path.join('/')}`);
  }
  for (const path of paths(texts)) if (!known.has(path)) problems.push(`${file}: sobra ${path}`);
}

/** Devuelve los mundos y las maquetas con los textos de otro idioma, y lo que falta o sobra en ellos. */
export function translate({ content, scenes }, texts) {
  const problems = [];
  const levels = { ...content.levels, ...texts.cards.levels };
  if (Object.keys(texts.cards.levels).length !== Object.keys(content.levels).length) problems.push('fichas.md: faltan los niveles');

  const worlds = structuredClone(content.worlds);
  translateCards(worlds, texts.cards, problems);
  fill(textsOfWorlds(worlds), texts.worlds, 'mundos.json', problems);

  const maquettes = structuredClone(scenes);
  for (const name of new Set([...Object.keys(scenes), ...Object.keys(texts.scenes)])) {
    const file = `escenas/${name}.json`;
    if (!texts.scenes[name]) problems.push(`falta ${file}`);
    else if (!scenes[name]) problems.push(`sobra ${file}`);
    else fill(textsOfScene(maquettes[name]), texts.scenes[name], file, problems);
  }
  return { content: { levels, worlds }, scenes: maquettes, problems };
}
