// Junta lo que sale de Blender en un solo archivo ligero para la página.
//
//   node scripts/pack-scene.mjs giza measured [carpeta de intermedios] [carpeta de salida]
//
// - Quita lo que la página no usa y reduce la precisión de los números.
// - Convierte las copias (gente, palmeras, bloques) en instancias: cada modelo se guarda una vez.
// - Guarda junto a la escena sus medidas, su luz, los recorridos, las zonas, los emisores y qué imágenes usa.
// - Comprime con meshopt.
//
// Va después de las imágenes: las busca en la carpeta de salida y se detiene si falta alguna.
// Las claves del raw.json están explicadas en docs/maquetas.md.

import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { Document, NodeIO } from '@gltf-transform/core'
import { EXTMeshGPUInstancing, EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions'
import { dedup, prune, reorder, weld } from '@gltf-transform/functions'
import { MeshoptEncoder } from 'meshoptimizer'

const [scene = 'giza', version = 'measured', from = `data/${scene}`, to = `public/scenes/${scene}`] = process.argv.slice(2)
const source = `${from}/${version}`
const target = `${to}/${version}.glb`

/** Lo que puede pesar y dibujar una versión para que un teléfono la mueva bien. */
const LIMITS = { megabytes: 5, triangles: 1.2e6 }

const stop = (message) => {
  console.error(`${scene}/${version}: ${message}`)
  process.exit(1)
}

await MeshoptEncoder.ready
const io = new NodeIO()
  .registerExtensions([EXTMeshGPUInstancing, EXTMeshoptCompression, KHRMeshQuantization])
  .registerDependencies({ 'meshopt.encoder': MeshoptEncoder })

/** @type {Document} */
const doc = await io.read(`${source}-raw.glb`)
const raw = JSON.parse(readFileSync(`${source}-raw.json`, 'utf8'))
const { top } = JSON.parse(readFileSync(`${source}-light.json`, 'utf8'))
const root = doc.getRoot()
const main = root.listScenes()[0]
const buffer = root.listBuffers()[0]
for (const key of ['stage', 'mood']) if (!raw[key]) stop(`al raw.json le falta «${key}»`)

// El canto del agua lo dibuja la página a partir del corte del disco, a cualquier altura.
for (const node of root.listNodes()) if (materialOf(node) === 'water-edge') node.dispose()

function materialOf(node) {
  return node.getMesh()?.listPrimitives()[0]?.getMaterial()?.getName() ?? ''
}

const KEEP = {
  ground: ['POSITION'],
  water: ['POSITION'],
  edge: ['POSITION', 'TEXCOORD_0'],
  model: ['POSITION', 'COLOR_0'],
  works: ['POSITION', 'COLOR_0', 'TEXCOORD_0', 'TEXCOORD_1'],
}

const familyOf = (name) => (name.startsWith('ground') ? 'ground' : KEEP[name] && name !== 'model' && name !== 'works' ? name : 'works')

const models = new Map()
const stones = new Set()
const works = []
let hasEdge = false
let hasWater = false
for (const node of root.listNodes()) {
  const mesh = node.getMesh()
  if (!mesh) continue
  const { model } = node.getExtras()
  if (!model && !node.getExtras().piece) stop(`«${node.getName()}» no dice de qué pieza es`)
  if (mesh.listPrimitives().length > 1) stop(`«${node.getName()}» lleva más de un material: tiene que ir en objetos separados`)
  for (const p of mesh.listPrimitives()) {
    const name = p.getMaterial()?.getName() ?? ''
    const family = model ? 'model' : familyOf(name)
    for (const key of p.listSemantics()) if (!KEEP[family].includes(key)) p.setAttribute(key, null)
    if (family === 'works') {
      works.push(p)
      if (name && name !== 'plain') stones.add(name)
      if (!p.getAttribute('TEXCOORD_1')) stop(`«${node.getName()}» no trae su sitio en la imagen de luz`)
    }
    hasEdge ||= family === 'edge'
    hasWater ||= family === 'water'
    if (family === 'edge') continue
    shrinkColor(p)
  }
  if (model) models.set(model, node)
}

/**
 * La piedra se repite: da igual empezar a contar en la vuelta 0 que en la 500. Cada trozo suelto empieza
 * cerca de cero, y así una ciudad de kilómetros guarda sus coordenadas con la misma precisión que una casa.
 */
function nearZero(p) {
  const uv = p.getAttribute('TEXCOORD_0')
  const index = p.getIndices()
  if (!uv || !index) return
  const list = Float32Array.from(uv.getArray())
  const chief = Int32Array.from({ length: uv.getCount() }, (_, i) => i)
  const find = (i) => {
    while (chief[i] !== i) i = chief[i] = chief[chief[i]]
    return i
  }
  const corners = index.getArray()
  for (let i = 0; i < corners.length; i += 3) for (const k of [1, 2]) chief[find(corners[i + k])] = find(corners[i])
  const start = new Map()
  for (let i = 0; i < chief.length; i++) {
    const at = start.get(find(i))
    if (at) [at[0], at[1]] = [Math.min(at[0], list[i * 2]), Math.min(at[1], list[i * 2 + 1])]
    else start.set(find(i), [list[i * 2], list[i * 2 + 1]])
  }
  for (let i = 0; i < list.length; i++) list[i] -= Math.floor(start.get(find(i >> 1))[i % 2])
  p.setAttribute('TEXCOORD_0', uv.clone().setArray(list))
}
for (const p of works) nearZero(p)

/** Copias quietas con una imagen que se repite, según cómo empieza su nombre: `{ "crown": ["follaje", 560] }`, cuál y cuántos metros cubre. */
const still = [...new Set(raw.items.map(({ kind }) => kind))]
const skins = Object.fromEntries(Object.entries(raw.skins ?? {}).filter(([name]) => still.some((kind) => kind === name || kind.startsWith(`${name}-`))))
for (const [kind, [name, metres]] of Object.entries(skins)) {
  if (!name || !(metres > 0)) stop(`«skins» de «${kind}» necesita una imagen y los metros que cubre`)
  stones.add(name)
}

/** Las coordenadas de las piedras pasan de una vuelta: se guardan divididas entre esto, una potencia de dos. */
const tiles = works.map((p) => p.getAttribute('TEXCOORD_0')).filter(Boolean)
const widest = tiles.reduce((most, uv) => uv.getArray().reduce((max, v) => Math.max(max, Math.abs(v)), most), 0)
const tileRange = 2 ** Math.max(4, Math.ceil(Math.log2(widest || 1)))
/** Imágenes que la página usa para otra cosa. */
const TAKEN = ['ground', 'groundA', 'groundB', 'lightA', 'lightB', 'layers', 'edge', 'waves', 'gravel', 'plain']
for (const name of stones) if (TAKEN.includes(name)) stop(`«${name}» no puede ser una piedra: la página usa ese nombre para otra cosa`)
if (tileRange > 256) stop(`una piedra se repite ${Math.round(widest)} veces: hacen falta coordenadas más cortas`)
for (const uv of new Set(tiles)) {
  uv.setArray(Int16Array.from(uv.getArray(), (v) => Math.round((v / tileRange) * 32767))).setNormalized(true)
}

// --- Imágenes ---------------------------------------------------------------------------------
// La propia de esta versión, si la hay, gana a la común de la maqueta.
const find = (name) => [`${version}-${name}`, name].find((file) => existsSync(`${to}/${file}.webp`))
const need = (name) => find(name) ?? stop(`falta la imagen ${to}/${name}.webp`)
const own = (name) => (existsSync(`${to}/${version}-${name}.webp`) ? `${version}-${name}` : stop(`falta la imagen ${to}/${version}-${name}.webp`))
const maybe = (name) => (existsSync(`${to}/${version}-${name}.webp`) ? `${version}-${name}` : undefined)
const images = {
  ground: own('ground'),
  groundA: own('ground-a'),
  groundB: maybe('ground-b') ?? own('ground-a'),
  ...(works.length && { lightA: own('works-a'), lightB: maybe('works-b') ?? own('works-a') }),
  ...(hasEdge && { layers: need('edge') }),
  ...(hasWater && { waves: need('waves') }),
  gravel: need('gravel'),
  rock: need('rock'),
  ...Object.fromEntries([...stones].map((name) => [name, need(name)])),
}

/** Los colores llegan en 16 bits y bastan 8. La transparencia dice cuánta luz ajena recibe: 0 es luz propia. */
function shrinkColor(p) {
  const color = p.getAttribute('COLOR_0')
  if (!color) return
  const n = color.getCount()
  const out = new Uint8Array(n * 4)
  const c = []
  for (let i = 0; i < n; i++) {
    color.getElement(i, c)
    // Raíz cuadrada: reparte mejor los 256 pasos en los tonos oscuros. La página lo deshace.
    for (let k = 0; k < 3; k++) out[i * 4 + k] = Math.round(Math.sqrt(Math.min(1, Math.max(0, c[k] / 1.6))) * 255)
    out[i * 4 + 3] = Math.round((c[3] ?? 1) * 255)
  }
  p.setAttribute('COLOR_0', doc.createAccessor().setType('VEC4').setArray(out).setNormalized(true).setBuffer(buffer))
}

// --- Copias ---------------------------------------------------------------------------------
const instancing = doc.createExtension(EXTMeshGPUInstancing).setRequired(true)
const groups = new Map()
for (const item of raw.items) {
  const key = `${item.kind} ${item.piece}`
  if (!groups.has(key)) groups.set(key, [])
  groups.get(key).push(item)
}
const light = (v) => Math.round(Math.sqrt(Math.min(1, Math.max(0, v / top))) * 255)
for (const [key, items] of groups) {
  const [kind, piece] = key.split(' ')
  const mesh = models.get(kind)?.getMesh() ?? stop(`no viene el modelo «${kind}»`)
  const n = items.length
  const at = new Float32Array(n * 3)
  const turn = new Float32Array(n * 4)
  const size = new Float32Array(n * 3)
  const a = new Uint8Array(n * 4)
  const b = new Uint8Array(n * 4)
  items.forEach((it, i) => {
    // Blender mira hacia arriba con Z y glTF con Y.
    at.set([it.at[0], it.at[2], -it.at[1]], i * 3)
    const half = (it.turn * Math.PI) / 360
    turn.set([0, Math.sin(half), 0, Math.cos(half)], i * 4)
    size.set([it.scale[0], it.scale[2], it.scale[1]], i * 3)
    a.set([...it.a.map(light), Math.round(Math.min(1, it.tint / 1.6) * 255)], i * 4)
    b.set([...it.b.map(light), (i * 97) % 256], i * 4)
  })
  const make = (type, array, normalized = false) =>
    doc.createAccessor().setType(type).setArray(array).setNormalized(normalized).setBuffer(buffer)
  const batch = instancing
    .createInstancedMesh()
    .setAttribute('TRANSLATION', make('VEC3', at))
    .setAttribute('ROTATION', make('VEC4', turn))
    .setAttribute('SCALE', make('VEC3', size))
    .setAttribute('_LIGHT_A', make('VEC4', a, true))
    .setAttribute('_LIGHT_B', make('VEC4', b, true))
  main.addChild(doc.createNode(`${kind}-${piece}`).setMesh(mesh).setExtras({ piece, copies: kind }).setExtension('EXT_mesh_gpu_instancing', batch))
}

// Solo quedan sueltos los modelos que se mueven: la página los copia ella misma.
const moving = new Set(raw.movers.map((m) => m.kind))
for (const { kind, path } of raw.movers) {
  if (!models.has(kind)) stop(`no viene el modelo «${kind}»`)
  if (!raw.paths[path]) stop(`«${kind}» sigue un recorrido que no existe: ${path}`)
}
for (const [kind, node] of models) if (!moving.has(kind)) node.dispose()

const flip = (p) => [p[0], p[2], -p[1]]
const PLACES = ['at', 'from', 'to']
const turnSpot = (spot) => Object.fromEntries(Object.entries(spot).map(([k, v]) => [k, PLACES.includes(k) ? flip(v) : v]))
const KINDS = ['smoke', 'steam', 'ash', 'fire', 'mist', 'fall', 'spray', 'surge', 'rain']
const { smoke = [], emitters = [], beams = [], rays = [], halos = [] } = raw.spots
for (const { kind, boltsPiece } of emitters) {
  if (!KINDS.includes(kind)) stop(`no conozco el emisor «${kind}»: hay ${KINDS.join(', ')}`)
  if (boltsPiece && kind !== 'ash') stop(`«boltsPiece» es de la ceniza, y lo lleva un emisor «${kind}»`)
}
if (emitters.filter(({ kind }) => kind === 'rain').length > 1) stop('hay más de un emisor «rain»: solo puede llover en un sitio')
for (const spot of [...beams, ...rays, ...halos]) if (!spot.piece) stop('hay columnas, rayos o halos sin «piece»')
const spots = {
  emitters: [...smoke.map((at) => ({ kind: 'smoke', at })), ...emitters].map(turnSpot),
  beams: beams.map(turnSpot),
  rays: rays.map(turnSpot),
  halos: halos.map(turnSpot),
}
/** Una zona es un contorno o varios. */
const rings = (zone) => (Array.isArray(zone[0][0]) ? zone : [zone]).map((ring) => ring.map(([x, y]) => [x, -y]))
const { stage, mood, motions, green, metals = {} } = raw
/** Piedras de metal de esta versión, con su aspereza. */
const shiny = Object.fromEntries(Object.entries(metals).filter(([name]) => stones.has(name)))
main.setExtras({
  stage,
  mood,
  lightTop: top,
  tileRange,
  images,
  ...(motions && { motions }),
  ...(green && { green }),
  ...(Object.keys(shiny).length && { metals: shiny }),
  ...(Object.keys(skins).length && { skins }),
  paths: Object.fromEntries(Object.entries(raw.paths).map(([name, p]) => [name, { points: p.points.map(flip), a: p.a, b: p.b }])),
  movers: raw.movers,
  zones: Object.fromEntries(Object.entries(raw.zones ?? {}).map(([name, zone]) => [name, rings(zone)])),
  spots: Object.fromEntries(Object.entries(spots).filter(([, list]) => list.length)),
})

for (const m of root.listMaterials()) m.setDoubleSided(true)
await doc.transform(
  dedup({ propertyTypes: ['Accessor', 'Mesh'] }),
  weld(),
  prune({ keepExtras: true, keepAttributes: true }),
  reorder({ encoder: MeshoptEncoder, target: 'size' }),
)
// Las piezas fijas guardan sus puntos en 16 bits y su nodo lleva la escala que los devuelve a metros.
// Los modelos que se repiten se quedan en metros: la página mueve piernas y ramas según la altura.
for (const node of root.listNodes()) {
  const { model, copies } = node.getExtras()
  if (!node.getMesh() || model || copies) continue
  shrinkPoints(node)
}

function shrinkPoints(node) {
  const [p] = node.getMesh().listPrimitives()
  const points = p.getAttribute('POSITION')
  const low = points.getMin([])
  const high = points.getMax([])
  const middle = low.map((v, i) => (v + high[i]) / 2)
  // Cada eje con su escala: en un disco de 10 kilómetros, la altura no puede perder precisión por lo ancho que es.
  // En lo pequeño, las centésimas de milímetro son ruido que no se comprime: basta con la seiscientosava parte
  // de lo que mide, y nunca más de 3 milímetros.
  const step = Math.min(0.003, Math.max(...low.map((v, i) => high[i] - v)) / 600)
  const half = low.map((v, i) => Math.max((high[i] - v) / 2, step * 32767) || 1)
  const a = points.getArray()
  p.setAttribute('POSITION', points.clone().setArray(Int16Array.from(a, (v, i) => Math.round(((v - middle[i % 3]) / half[i % 3]) * 32767))).setNormalized(true))
  node.setTranslation(middle).setScale(half)
  const light = p.getAttribute('TEXCOORD_1')
  if (light) p.setAttribute('TEXCOORD_1', light.clone().setArray(Uint16Array.from(light.getArray(), (v) => Math.round(v * 65535))).setNormalized(true))
}

doc.createExtension(KHRMeshQuantization).setRequired(true)
await doc.transform(prune({ keepExtras: true, keepAttributes: true }))
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER })
await io.write(target, doc)

// --- Cuenta final -------------------------------------------------------------------------------
let triangles = 0
for (const node of root.listNodes()) {
  const batch = node.getExtension('EXT_mesh_gpu_instancing')
  const { model } = node.getExtras()
  const copies = batch ? batch.getAttribute('TRANSLATION').getCount() : model ? raw.movers.filter((m) => m.kind === model).length : 1
  for (const p of node.getMesh()?.listPrimitives() ?? []) triangles += (copies * (p.getIndices()?.getCount() ?? 0)) / 3
}
const weight = [`${version}.glb`, ...new Set(Object.values(images).map((name) => `${name}.webp`))].reduce((sum, name) => sum + statSync(`${to}/${name}`).size, 0) / 1e6
console.log(target, `${Math.round(statSync(target).size / 1000)} KB; con sus ${new Set(Object.values(images)).size} imágenes, ${weight.toFixed(2)} MB`)
console.log(`${Math.round(triangles).toLocaleString('es')} triángulos, ${groups.size} grupos de copias quietas y ${moving.size} modelos que se mueven`)
if (weight > LIMITS.megabytes) console.warn(`AVISO: pasa de ${LIMITS.megabytes} MB`)
if (triangles > LIMITS.triangles) console.warn(`AVISO: pasa de ${LIMITS.triangles.toLocaleString('es')} triángulos`)
const dull = Object.keys(metals).filter((name) => !stones.has(name))
if (dull.length) console.warn(`AVISO: «metals» nombra piedras que ninguna obra usa: ${dull.join(', ')}`)
const bare = Object.keys(raw.skins ?? {}).filter((name) => !skins[name])
if (bare.length) console.warn(`AVISO: «skins» nombra copias que no hay, o que solo se mueven: ${bare.join(', ')}`)
const spare = readdirSync(to).filter((name) => name.startsWith(`${version}-`) && !Object.values(images).includes(name.replace('.webp', '')))
if (spare.length) console.warn(`AVISO: no se usan y se pueden borrar: ${spare.join(', ')}`)
