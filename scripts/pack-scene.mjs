// Junta lo que sale de Blender en un solo archivo ligero para la página.
//
//   node scripts/pack-scene.mjs giza measured
//
// - Quita lo que la página no usa y reduce la precisión de los números.
// - Convierte las copias (gente, palmeras, bloques) en instancias: cada modelo se guarda una vez.
// - Guarda los recorridos, las zonas y el máximo de luz junto a la escena.
// - Comprime con meshopt.

import { readFileSync, statSync } from 'node:fs'
import { Document, NodeIO } from '@gltf-transform/core'
import { EXTMeshGPUInstancing, EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions'
import { dedup, prune, reorder, weld } from '@gltf-transform/functions'
import { MeshoptEncoder } from 'meshoptimizer'

const [scene = 'giza', version = 'measured'] = process.argv.slice(2)
const source = `data/${scene}/${version}`
const target = `public/scenes/${scene}/${version}.glb`

/** Las coordenadas de las piedras pasan de una vuelta: se guardan divididas entre esto. */
const TILE_RANGE = 16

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

const KEEP = {
  ground: ['POSITION'],
  water: ['POSITION'],
  'water-edge': ['POSITION'],
  edge: ['POSITION', 'TEXCOORD_0'],
  model: ['POSITION', 'COLOR_0'],
  works: ['POSITION', 'COLOR_0', 'TEXCOORD_0', 'TEXCOORD_1'],
}

const models = new Map()
for (const node of root.listNodes()) {
  const mesh = node.getMesh()
  if (!mesh) continue
  const { model } = node.getExtras()
  for (const p of mesh.listPrimitives()) {
    const name = p.getMaterial()?.getName() ?? ''
    const family = model ? 'model' : name.startsWith('ground') ? 'ground' : KEEP[name] ? name : 'works'
    for (const key of p.listSemantics()) if (!KEEP[family].includes(key)) p.setAttribute(key, null)
    if (family === 'works') shrinkTiles(p)
    if (family === 'edge') continue
    shrinkColor(p)
  }
  if (model) models.set(model, node)
}

/** Las coordenadas de la imagen repetida caben en 16 bits si se dividen entre TILE_RANGE. */
function shrinkTiles(p) {
  const uv = p.getAttribute('TEXCOORD_0')
  const a = uv.getArray()
  const out = new Int16Array(a.length)
  for (let i = 0; i < a.length; i++) {
    const v = a[i] / TILE_RANGE
    if (Math.abs(v) > 1) throw new Error(`Coordenada fuera de rango: ${a[i]}`)
    out[i] = Math.round(v * 32767)
  }
  uv.setArray(out).setNormalized(true)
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
  const mesh = models.get(kind).getMesh()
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
for (const [kind, node] of models) if (!moving.has(kind)) node.dispose()

const flip = (p) => [p[0], p[2], -p[1]]
/** Un sitio suelto, o algo con sitios dentro: { from, to, width }. */
const turnSpot = (spot) =>
  Array.isArray(spot) ? flip(spot) : Object.fromEntries(Object.entries(spot).map(([k, v]) => [k, Array.isArray(v) ? flip(v) : v]))
main.setExtras({
  lightTop: top,
  tileRange: TILE_RANGE,
  paths: Object.fromEntries(
    Object.entries(raw.paths).map(([name, p]) => [name, { points: p.points.map(flip), a: p.a, b: p.b }]),
  ),
  movers: raw.movers,
  zones: Object.fromEntries(Object.entries(raw.zones).map(([name, ring]) => [name, ring.map(([x, y]) => [x, -y])])),
  spots: Object.fromEntries(Object.entries(raw.spots).map(([k, list]) => [k, list.map(turnSpot)])),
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
  const half = Math.max(...low.map((v, i) => (high[i] - v) / 2))
  const a = points.getArray()
  p.setAttribute('POSITION', points.clone().setArray(Int16Array.from(a, (v, i) => Math.round(((v - middle[i % 3]) / half) * 32767))).setNormalized(true))
  node.setTranslation(middle).setScale([half, half, half])
  const light = p.getAttribute('TEXCOORD_1')
  if (light) p.setAttribute('TEXCOORD_1', light.clone().setArray(Uint16Array.from(light.getArray(), (v) => Math.round(v * 65535))).setNormalized(true))
}

doc.createExtension(KHRMeshQuantization).setRequired(true)
await doc.transform(prune({ keepExtras: true, keepAttributes: true }))
doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER })
await io.write(target, doc)

let triangles = 0
for (const node of root.listNodes()) {
  const batch = node.getExtension('EXT_mesh_gpu_instancing')
  const copies = batch ? batch.getAttribute('TRANSLATION').getCount() : node.getExtras().model ? 0 : 1
  for (const p of node.getMesh()?.listPrimitives() ?? []) triangles += (copies * (p.getIndices()?.getCount() ?? 0)) / 3
}
console.log(target, Math.round(statSync(target).size / 1024), 'KB', Math.round(triangles), 'triángulos', groups.size, 'grupos de copias')
