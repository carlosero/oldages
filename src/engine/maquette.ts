import {
  Box3,
  BufferAttribute,
  BufferGeometry,
  Color,
  DataTexture,
  DoubleSide,
  DynamicDrawUsage,
  Group,
  InstancedBufferAttribute,
  InstancedMesh,
  Matrix4,
  Mesh,
  NoColorSpace,
  RepeatWrapping,
  ShaderMaterial,
  Sphere,
  SRGBColorSpace,
  TextureLoader,
  Vector2,
  Vector3,
  Vector4,
  type Intersection,
  type Object3D,
  type Raycaster,
  type Texture,
  type WebGLRenderer,
  type WebGLRenderTarget,
} from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { drawBed, drawPiers, drawZones, slopesOf } from './bed';
import { drawClouds } from './clouds';
import { complete, Emitters, emptyFires, type Emitter, type Uniforms } from './emitters';
import { BEAM, buildGlow, type Beam, type Halo, type Ray } from './glow';
import { cellsFor, Heights, insideRing } from './heights';
import type { Extent } from './limits';
import {
  copyFragment,
  copyVertex,
  edgeFragment,
  edgeVertex,
  FIRES,
  groundFragment,
  groundVertex,
  soilVertex,
  veilFragment,
  waterEdgeFragment,
  waterFragment,
  worksFragment,
  worksVertex,
} from './maquette-shaders';
import { decimal, entryFor, motionOf, type Bulk, type Motion } from './motions';
import { roundOff } from './normals';
import { needsShade, shadeOf } from './shades';
import { airOf, glareOf, onGround, Sky, type Air } from './sky';
import { emptySpot, Track, type Mover, type TrackData } from './tracks';
import { levelAt, rimOf, sheetOf, shownAt, stopFor, WaterRim } from './water';

export interface PieceLook {
  id: string;
  supposed: boolean;
  color: string;
  /** Terreno o agua: si el dedo cae al lado de algo más pequeño, gana lo pequeño. */
  backdrop?: boolean;
  /** En qué parte del recorrido del mar existe, en paradas. */
  span?: readonly [number, number];
  /** Su marca no se hunde con el mar: se queda flotando encima. */
  buoy?: boolean;
}

type Triple = [number, number, number];

/** La luz con la que se calculó la maqueta en Blender: hacia dónde está el sol o la luna y cuánto alumbra. */
interface Mood {
  azimuth: number;
  height: number;
  sun: Triple;
  sky: Triple;
  spark: Triple;
  water?: { shallow?: Triple; deep?: Triple; clear?: number; rough?: number; waves?: number; foam?: number; surf?: number };
  /** Cielo y bruma. Lo que falte sale del sol y del cielo de arriba. */
  air?: Partial<Air>;
}

/** Agua turbia de crecida: lo que se pone si la maqueta no dice otra cosa. */
const WATER = { shallow: [0.12, 0.112, 0.062], deep: [0.036, 0.058, 0.046], clear: 2 / 3, rough: 0.34, foam: 0 } as const;

/** Lo que viaja dentro del modelo. Lo escribe `scripts/pack-scene.mjs`. */
interface Extras {
  /** Metros: lado de las imágenes del suelo, medio lado de la cuadrícula de alturas y radio del disco. */
  stage: { side: number; half: number; radius: number; grain?: number; cover?: string[] };
  mood: Mood;
  lightTop: number;
  tileRange: number;
  motions?: Record<string, Motion>;
  /** De qué pieza es el verde pintado en el suelo, y de qué color queda sin él. */
  green?: { piece: string; bare: Triple };
  /** Piedras que son de metal, con su aspereza. */
  metals?: Record<string, number>;
  /** Copias quietas con una imagen que se repite, según cómo empieza su nombre: cuál y cuántos metros cubre. */
  skins?: Record<string, [stone: string, metres: number]>;
  paths: Record<string, TrackData>;
  movers: Mover[];
  /** Trozos del agua que son otra pieza. */
  zones: Record<string, number[][][]>;
  spots: { emitters?: Emitter[]; beams?: Beam[]; rays?: Ray[]; halos?: Halo[] };
}

interface Piece {
  supposed: { value: number };
  tint: { value: Color };
  picked: { value: number };
  shown: { value: number };
  span?: readonly [number, number];
  backdrop: boolean;
  /** Su marca no se hunde: flota encima. */
  buoy: boolean;
  /** Solo cambian de altura con el mar las piezas que flotan y la propia agua. */
  afloat: boolean;
}

interface Troop {
  mesh: InstancedMesh;
  movers: Mover[];
  tilts: boolean;
}

export interface Touch {
  piece: string;
  point: Vector3;
}

export interface Source {
  base: string;
  file: string;
  version: string;
  /** Nombre de cada imagen y su archivo. */
  images: Record<string, string>;
  looks: PieceLook[];
  /** Altura del agua en cada parada, si el mar sube y baja. */
  sea?: number[];
}

/** A cuántas veces la distancia en que deja de verse el fondo empieza el agua honda. */
const ABYSS = 16;

/** Imágenes que son de una versión y no se repiten. */
const WHOLE = new Set(['ground', 'groundA', 'groundB', 'lightA', 'lightB']);
/** Imágenes que no son colores, sino medidas. */
const PLAIN = new Set(['waves', 'gravel']);

const radians = (degrees: number) => (degrees * Math.PI) / 180;
const clamp = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value));

/**
 * Ajusta la bola con la que se mira si una pieza se ve. Como cada eje lleva su propia escala, la que
 * calcula Three.js sale más grande de la cuenta y se dibujarían piezas que quedan fuera.
 */
function tighten(mesh: Mesh) {
  const { geometry, matrixWorld } = mesh;
  const position = geometry.getAttribute('position');
  const center = new Box3().setFromObject(mesh).getCenter(new Vector3());
  const point = new Vector3();
  let radius = 0;
  for (let i = 0; i < position.count; i++) radius = Math.max(radius, point.fromBufferAttribute(position, i).applyMatrix4(matrixWorld).distanceTo(center));
  const local = center.applyMatrix4(matrixWorld.clone().invert());
  Object.assign(mesh, { boundingSphere: new Sphere(local, radius / matrixWorld.getMaxScaleOnAxis()) });
}

/** Color medio del suelo, dentro del disco. */
function averageOf(ground: Texture, reach: number): Color {
  const SIZE = 32;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = SIZE;
  const context = canvas.getContext('2d', { willReadFrequently: true })!;
  context.drawImage(ground.image as CanvasImageSource, 0, 0, SIZE, SIZE);
  const { data } = context.getImageData(0, 0, SIZE, SIZE);
  const sum = new Color(0, 0, 0);
  let count = 0;
  for (let i = 0; i < SIZE * SIZE; i++) {
    if (Math.hypot((i % SIZE) + 0.5 - SIZE / 2, Math.floor(i / SIZE) + 0.5 - SIZE / 2) > reach * SIZE - 1) continue;
    sum.add(new Color().setRGB(data[i * 4] / 255, data[i * 4 + 1] / 255, data[i * 4 + 2] / 255, SRGBColorSpace));
    count++;
  }
  return sum.multiplyScalar(1 / count);
}

/** En un solo número van dos: lo propio de cada copia, en los decimales, y cuánto se ve, en los enteros, de 0 a 63. */
const ownAndShown = (phase: number, shown: number) => (phase / (2 * Math.PI)) * 0.999 + Math.round(shown * 63);

/** La maqueta de una versión: carga los modelos, les pone material y los mueve. */
export class Maquette {
  readonly root = new Group();
  readonly heights: Heights;
  readonly extent: Extent;

  private readonly shared: Uniforms;
  private readonly pieces = new Map<string, Piece>();
  private readonly tracks: Record<string, Track>;
  private readonly troops: Troop[] = [];
  private readonly veils: Mesh[] = [];
  private readonly touchable: Object3D[] = [];
  private readonly spanned: [mesh: Mesh, piece: Piece][] = [];
  private readonly spot = emptySpot();
  private readonly drawings: WebGLRenderTarget[] = [];
  /** Zonas del agua que existen en esta versión. */
  private readonly zones: [id: string, rings: number[][][]][];
  /** La lámina que sube y baja, con su gemelo si es supuesta. */
  private sheets: Mesh[] = [];
  private rim: WaterRim | null = null;
  private readonly sky: Sky;
  private emitters: Emitters | null = null;
  /** Altura a la que venía el agua en el modelo. */
  private resting = -Infinity;
  private position = 0;

  private constructor(
    private readonly extras: Extras,
    private readonly textures: Record<string, Texture>,
    looks: PieceLook[],
    private readonly sea: number[] | undefined,
  ) {
    const { mood, stage } = extras;
    this.heights = new Heights(stage.half, cellsFor(stage.radius), stage.radius);
    this.extent = { radius: stage.radius, reach: stage.radius, low: Infinity, high: -Infinity, ground: 0 };
    const flat = Math.cos(radians(mood.height));
    const toSun = new Vector3(
      Math.sin(radians(mood.azimuth)) * flat,
      Math.sin(radians(mood.height)),
      -Math.cos(radians(mood.azimuth)) * flat,
    );
    const water = { ...WATER, ...mood.water };
    const air = airOf(mood, stage.radius);
    // Lo que se repite crece con la maqueta: visto entero, un disco de 60 metros y otro de 10 kilómetros llenan lo mismo.
    const scale = stage.radius / 1200;
    const uniforms = {
      split: 0,
      time: 0,
      toSun,
      sun: new Color(...mood.sun),
      sky: new Color(...mood.sky),
      glint: new Color(...mood.spark),
      air: 0,
      zenith: new Color(...air.zenith),
      horizon: new Color(...air.horizon),
      glare: new Color(...glareOf(mood)),
      haze: air.haze,
      lens: 1,
      soil: 0,
      shaft: new Vector4(0, 0, 0, 1),
      shaftWay: new Vector4(0, 0, 1, 0),
      shaftHue: new Color(),
      lightTop: extras.lightTop,
      tileRange: extras.tileRange,
      side: stage.side,
      radius: stage.radius,
      grain: stage.grain ?? clamp(scale, 0.25, 8),
      bare: new Color(...(extras.green?.bare ?? ([0.36, 0.27, 0.15] as const))),
      bounce: averageOf(textures.ground, stage.radius / stage.side),
      shallow: new Color(...water.shallow),
      deep: new Color(...water.deep),
      clear: water.clear,
      surf: water.surf ?? water.clear * 0.45,
      rough: water.rough,
      swell: water.waves ?? 41 * clamp(Math.sqrt(scale), 0.2, 6),
      foam: water.foam,
      foot: 0,
      bed: null,
      clouds: null,
      bedBase: 0,
      level: -1e6,
      rise: 0,
      ...textures,
    };
    this.shared = Object.fromEntries(Object.entries(uniforms).map(([name, value]) => [name, { value }]));
    this.sky = new Sky(air, this.shared);
    this.root.add(...this.sky.shown);
    for (const { id, supposed, color, span, backdrop = false, buoy = false } of looks) {
      const piece = { supposed: { value: supposed ? 1 : 0 }, tint: { value: new Color(color) }, picked: { value: 0 }, shown: { value: 1 } };
      this.pieces.set(id, { ...piece, span, backdrop, buoy, afloat: false });
    }
    this.zones = Object.entries(extras.zones).filter(([id]) => this.pieces.has(id));
    this.tracks = Object.fromEntries(Object.entries(extras.paths).map(([name, data]) => [name, new Track(data)]));
  }

  static async load(renderer: WebGLRenderer, { base, file, version, images, looks, sea }: Source): Promise<Maquette> {
    const url = (name: string) => `${base}${name}?v=${version}`;
    const loader = new TextureLoader();
    // Un archivo puede servir para dos cosas: se baja una vez.
    const files = new Map<string, Promise<Texture>>();
    const image = async ([name, file]: [string, string]) => {
      if (!files.has(file)) files.set(file, loader.loadAsync(url(`${file}.webp`)));
      const texture = await files.get(file)!;
      texture.flipY = false;
      texture.colorSpace = PLAIN.has(name) ? NoColorSpace : SRGBColorSpace;
      texture.anisotropy = 8;
      if (!WHOLE.has(name)) texture.wrapS = texture.wrapT = RepeatWrapping;
      return [name, texture] as const;
    };
    const model = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url(`${file}.glb`));
    const [gltf, ...loaded] = await Promise.all([model, ...Object.entries(images).map(image)]);
    const white = new DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
    white.needsUpdate = true;
    // Si no hay obras, tampoco hay imagen con su luz.
    const textures: Record<string, Texture> = { plain: white, lightA: white, lightB: white, ...Object.fromEntries(loaded) };
    const maquette = new Maquette(gltf.scene.userData as Extras, textures, looks, sea);
    try {
      maquette.dress(gltf.scene, renderer);
    } catch (error) {
      maquette.dispose();
      throw error;
    }
    return maquette;
  }

  /** De 0 a 1: cuánto se separa lo supuesto. Cuando ya es más vidrio que piedra, ni tapa ni frena. */
  set split(value: number) {
    this.shared.split.value = value;
    this.heights.apart = value > 0.5;
    this.showVeils();
  }

  get split(): number {
    return this.shared.split.value as number;
  }

  /** En qué parada del mar se está. Entre dos paradas el agua queda a media altura. */
  set tide(position: number) {
    if (!this.sea) return;
    this.position = position;
    const level = levelAt(this.sea, position);
    this.shared.level.value = this.heights.level = level;
    this.shared.rise.value = level - this.resting;
    for (const sheet of this.sheets) sheet.matrix.elements[13] = sheet.matrixWorld.elements[13] = level;
    this.rim?.raise(level);
    for (const { span, shown } of this.pieces.values()) shown.value = shownAt(span, position);
    for (const [mesh, piece] of this.spanned) mesh.visible = piece.shown.value > 0;
    this.showVeils();
  }

  get tide(): number {
    return this.position;
  }

  /** De 0 a 1: cuánto cielo hay, y con él cuánta bruma a lo lejos. */
  set air(value: number) {
    this.shared.air.value = value;
  }

  get air(): number {
    return this.shared.air.value as number;
  }

  /**
   * Mueve a la gente, el agua y el humo. `time` son segundos desde que se entró; `pixel`, los puntos de la
   * pantalla por cada punto de la página, y `lens`, cuántas veces más cerca estaría la cámara en una pantalla ancha.
   */
  update(time: number, eye: Vector3, pixel = 1, lens = 1) {
    this.shared.time.value = time;
    this.shared.lens.value = lens;
    for (const troop of this.troops) if (troop.mesh.visible) this.march(troop, time);
    this.emitters?.update(time, eye, this.ground);
    this.sky.update(eye.y - this.extent.ground, pixel);
    this.markZones();
  }

  /** Alto del suelo o del agua en ese sitio. */
  private readonly ground = (x: number, z: number) => Math.max(this.heights.at(x, z), this.shared.level.value as number);

  /** Dice al agua cómo están sus zonas. */
  private markZones() {
    this.zones.forEach(([id], i) => {
      const { supposed, picked } = this.piece(id);
      (this.shared[`zoneState${i}`].value as Vector2).set(supposed.value, picked.value);
    });
  }

  /** Acerca el brillo de cada pieza al que le toca: `glow` a la elegida y nada a las demás. Devuelve si alguna sigue cambiando. */
  highlight(id: string | null, glow: number, step: number): boolean {
    let busy = false;
    for (const [name, { picked }] of this.pieces) {
      const goal = name === id ? glow : 0;
      if (picked.value === goal) continue;
      picked.value = Math.abs(goal - picked.value) <= step ? goal : picked.value + Math.sign(goal - picked.value) * step;
      busy ||= picked.value !== goal;
    }
    return busy;
  }

  isBackdrop(piece: string): boolean {
    return this.pieces.get(piece)?.backdrop ?? false;
  }

  /** Dónde va la marca de una pieza ahora, o nada si la pieza no existe todavía o está bajo el agua. */
  markerHeight(piece: string, height: number): number | null {
    const { shown, afloat, buoy, span } = this.pieces.get(piece) ?? {};
    if (shown && shown.value < 0.5) return null;
    if (!this.sea) return height;
    const level = this.shared.level.value as number;
    // La altura de lo que flota está escrita para la primera parada en la que sale.
    if (afloat) return height + level - (span ? levelAt(this.sea, Math.ceil(span[0])) : this.resting);
    if (buoy) return Math.max(height, level);
    return this.drowns(height, level) ? null : height;
  }

  /** ¿Tapa el agua de sobra una marca a esa altura? */
  private drowns(height: number, level: number): boolean {
    return height < level - Math.min(this.extent.radius * 0.002, 1);
  }

  /** La parada del mar más cercana en la que esa pieza existe y su marca no está bajo el agua. */
  stopFor(id: string, height: number, now: number): number {
    const { sea } = this;
    // Al volver atrás a otra versión se pregunta por su pieza cuando todavía se ve la maqueta anterior, que no la tiene.
    const piece = this.pieces.get(id);
    if (!sea || !piece) return now;
    const { span, afloat, buoy } = piece;
    return stopFor(sea, (at) => shownAt(span, at) === 1 && (afloat || buoy || !this.drowns(height, levelAt(sea, at))), now);
  }

  /** La pieza que toca ese rayo. Sin el fondo es unas diez veces más rápido: el terreno es lo que más cuesta. */
  touch(ray: Raycaster, backdrop = true): Touch | null {
    const among = backdrop ? this.touchable : this.touchable.filter(({ userData }) => !this.isBackdrop(userData.piece as string));
    const seen = this.cross(ray, among).filter(
      ({ object, instanceId }) => object.visible && this.piece(object.userData.piece as string).shown.value > 0.5 && this.stands(object, instanceId),
    );
    const [first] = seen;
    if (!first) return null;
    // El humo y la niebla dejan pasar el dedo si detrás hay algo hecho, pero ganan al terreno.
    const solid = seen.find(({ object }) => !object.userData.airy);
    const hit = first === solid || !solid || this.isBackdrop(solid.object.userData.piece as string) ? first : solid;
    let piece = hit.object.userData.piece as string;
    if (hit.object.userData.water) {
      piece = this.zones.find(([, rings]) => rings.some((ring) => insideRing(ring, hit.point.x, hit.point.z)))?.[0] ?? piece;
    }
    const cloud = this.emitters?.hiding(ray.ray, hit.distance, this.ground);
    return { piece: cloud ?? piece, point: hit.point };
  }

  /** Lo que cruza ese rayo, de cerca a lejos. A los barcos los sube el sombreador: para tocarlos se baja el rayo lo mismo. */
  private cross(ray: Raycaster, among: Object3D[]): Intersection[] {
    const rise = this.shared.rise.value as number;
    const [boats, rest] = [true, false].map((floats) => among.filter(({ userData }) => (rise !== 0 && userData.floats === true) === floats));
    const hits: Intersection[] = ray.intersectObjects(rest, false);
    if (!boats.length) return hits;
    ray.ray.origin.y -= rise;
    const above: Intersection[] = ray.intersectObjects(boats, false);
    ray.ray.origin.y += rise;
    for (const { point } of above) point.y += rise;
    return [...hits, ...above].sort((a, b) => a.distance - b.distance);
  }

  /** ¿Está ahora esa copia? Las que dependen de la orilla se van al ahogarse o al quedar en seco. */
  private stands(object: Object3D, copy?: number): boolean {
    const shore = object.userData.shore as number[] | undefined;
    if (!shore || copy === undefined) return true;
    const { instanceMatrix, matrixWorld } = object as InstancedMesh;
    const foot = new Vector3().fromArray(instanceMatrix.array, copy * 16 + 12).applyMatrix4(matrixWorld);
    const wet = (this.shared.level.value as number) - foot.y;
    return wet > shore[0] && wet < shore[1];
  }

  dispose() {
    this.root.traverse((object) => {
      if (!(object instanceof Mesh)) return;
      object.geometry.dispose();
      (object.material as ShaderMaterial).dispose();
      if (object instanceof InstancedMesh) object.dispose();
    });
    this.emitters?.dispose();
    this.sky.dispose();
    for (const drawing of this.drawings) drawing.dispose();
    for (const texture of Object.values(this.textures)) texture.dispose();
  }

  // --- Vestir los modelos ---------------------------------------------------------------------

  private dress(scene: Group, renderer: WebGLRenderer) {
    scene.updateMatrixWorld(true);
    const models = new Map<string, BufferGeometry>();
    const meshes: Mesh[] = [];
    scene.traverse((object) => object instanceof Mesh && meshes.push(object));
    const made = (mesh: Mesh) => (mesh.material as { name: string }).name;
    const solid = meshes.filter((mesh) => !(mesh.userData as { model?: string }).model && !(mesh instanceof InstancedMesh));
    const soils = solid.filter((mesh) => made(mesh).startsWith('ground'));
    const waters = solid.filter((mesh) => made(mesh) === 'water');
    this.measureAll(solid.filter((mesh) => !waters.includes(mesh)));
    this.fillWater(waters, solid.find((mesh) => made(mesh) === 'edge'));

    const { spots, mood, stage } = this.extras;
    // Una selva cerrada esconde el terreno: la niebla y la espuma se deshacen en ella.
    const covers = solid.filter((mesh) => stage.cover?.includes((mesh.userData as { piece: string }).piece));
    const bed = drawBed(renderer, [...soils, ...covers], this.sea ? [] : waters, stage.side, this.shared.bedBase.value as number);
    this.drawings.push(bed);
    this.shared.bed.value = bed.texture;
    if (!this.sea && waters.length) {
      const works = solid.filter((mesh) => !soils.includes(mesh) && !waters.includes(mesh) && made(mesh) !== 'edge');
      const piers = drawPiers(renderer, works, stage.side, this.resting);
      this.drawings.push(piers);
      this.shared.piers = { value: piers.texture };
    }
    if (this.zones.length) {
      const zones = drawZones(renderer, this.zones.map(([, rings]) => rings), stage.side);
      this.drawings.push(zones);
      this.shared.zones = { value: zones.texture };
      this.zones.forEach(([id], i) => {
        this.shared[`zoneTint${i}`] = this.piece(id).tint;
        // Si es supuesta y si está elegida.
        this.shared[`zoneState${i}`] = { value: new Vector2() };
      });
    }
    const emitters = spots.emitters ?? [];
    if (emitters.length) {
      const clouds = drawClouds(renderer);
      this.drawings.push(clouds);
      this.shared.clouds.value = clouds.texture;
      Object.assign(this.shared, emptyFires());
      const ambient = { supposed: { value: 0 }, tint: { value: new Color(...mood.sun) }, picked: { value: 0 }, shown: { value: 1 } };
      const stateOf = (id?: string | null) => (id ? this.piece(id) : undefined);
      this.emitters = new Emitters(emitters.map((emitter) => complete(emitter, stateOf(emitter.piece) ?? ambient, stateOf(emitter.boltsPiece))), this.shared);
    }

    for (const mesh of meshes) {
      const { model } = mesh.userData as { model?: string };
      if (model) models.set(model, mesh.geometry);
      else if (mesh instanceof InstancedMesh) this.addCopies(mesh);
      else this.addSolid(mesh, made(mesh));
    }
    this.addTroops(models);
    this.addGlow();
    if (this.emitters) {
      const { shown, touchable, bounds } = this.emitters;
      this.root.add(...shown);
      this.touchable.push(...touchable);
      this.stretch(bounds.reach, bounds.low, bounds.high);
    }
    // La lluvia está delante de todo lo demás: cada sombreador cuenta la que le toca.
    if (emitters.some(({ kind }) => kind === 'rain')) {
      this.root.traverse((object) => {
        const { material } = object as Mesh;
        if (material instanceof ShaderMaterial) material.defines = { ...material.defines, RAIN: '' };
      });
    }
    this.tide = 0;
    this.update(0, new Vector3(0, this.extent.high + stage.radius, 0));
  }

  private piece(id: string): Piece {
    const piece = this.pieces.get(id);
    if (!piece) throw new Error(`La maqueta trae una pieza sin texto: ${id}`);
    return piece;
  }

  /** Lo que ocupa la maqueta crece con lo que se le añade. */
  private stretch(reach: number, low: number, high: number) {
    const { extent } = this;
    extent.reach = Math.max(extent.reach, reach);
    extent.low = Math.min(extent.low, low);
    extent.high = Math.max(extent.high, high);
  }

  private material(id: string, vertexShader: string, fragmentShader: string, more: Uniforms = {}, defines: Record<string, unknown> = {}): ShaderMaterial {
    const { supposed, tint, picked, shown, span } = this.piece(id);
    return new ShaderMaterial({
      vertexShader,
      fragmentShader,
      defines: {
        ...defines,
        ...(span && { SPAN: '' }),
        ...(this.sea && { SEA: '' }),
        ...(this.emitters?.lights && { FIRES }),
      },
      uniforms: { ...this.shared, supposed, tint, picked, shown, ...more },
      side: DoubleSide,
      // Lo supuesto va siempre en la tanda de lo transparente: así separar no obliga a compilar nada.
      transparent: supposed.value > 0 && !('LAND' in defines),
    });
  }

  /** Añade el gemelo que solo escribe la profundidad, visible al separar. */
  private veil(mesh: Mesh): Mesh {
    const { vertexShader, uniforms, defines } = mesh.material as ShaderMaterial;
    const material = new ShaderMaterial({ vertexShader, fragmentShader: veilFragment, uniforms, defines, side: DoubleSide, transparent: true, colorWrite: false });
    let twin: Mesh;
    if (mesh instanceof InstancedMesh) {
      const copy = new InstancedMesh(mesh.geometry, material, mesh.count);
      copy.instanceMatrix = mesh.instanceMatrix;
      twin = copy;
    } else {
      twin = new Mesh(mesh.geometry, material);
    }
    twin.matrixAutoUpdate = false;
    twin.matrix.copy(mesh.matrixWorld);
    twin.frustumCulled = mesh.frustumCulled;
    twin.renderOrder = 1;
    mesh.renderOrder = 2;
    twin.visible = false;
    twin.userData = mesh.userData;
    this.veils.push(twin);
    this.root.add(twin);
    return twin;
  }

  private showVeils() {
    for (const veil of this.veils) veil.visible = this.split > 0 && this.piece(veil.userData.piece as string).shown.value > 0;
  }

  private place(mesh: Mesh, piece: string): Mesh | null {
    mesh.userData = { piece };
    mesh.matrixAutoUpdate = false;
    mesh.matrix.copy(mesh.matrixWorld);
    this.root.add(mesh);
    this.touchable.push(mesh);
    const look = this.piece(piece);
    if (look.span) this.spanned.push([mesh, look]);
    if ((mesh.material as ShaderMaterial).transparent) return this.veil(mesh);
    // Primero el suelo y las obras, luego las sombras de la gente y al final la gente: así no se oscurece ella misma.
    if (!(mesh instanceof InstancedMesh)) mesh.renderOrder = -2;
    return null;
  }

  private addSolid(mesh: Mesh, stone: string) {
    const { piece } = mesh.userData as { piece: string };
    const land = this.piece(piece).supposed.value ? { LAND: '' } : {};
    tighten(mesh);
    if (stone.startsWith('ground')) {
      const green = this.pieces.get(this.extras.green?.piece ?? '');
      mesh.geometry.setAttribute('slopes', slopesOf(mesh));
      mesh.material = this.material(piece, soilVertex, groundFragment, { barren: { value: green?.supposed.value ?? 0 } }, land);
      this.place(mesh, piece);
    } else if (stone === 'edge') {
      mesh.material = this.material(piece, edgeVertex, edgeFragment, {}, land);
      this.place(mesh, piece);
    } else if (stone === 'water') this.addWater(mesh, piece);
    else {
      const metal = this.extras.metals?.[stone];
      const defines = metal === undefined ? {} : { METAL: decimal(metal) };
      mesh.material = this.material(piece, worksVertex, worksFragment, { stone: { value: this.textures[stone] ?? this.textures.plain } }, defines);
      this.place(mesh, piece);
    }
  }

  /** Apunta las alturas de las piezas fijas y lo que ocupan. */
  private measureAll(meshes: Mesh[]) {
    const [a, b, c, point] = [new Vector3(), new Vector3(), new Vector3(), new Vector3()];
    const { heights } = this;
    for (const mesh of meshes) {
      const { name } = mesh.material as { name: string };
      const box = new Box3().setFromObject(mesh);
      this.stretch(0, box.min.y, box.max.y);
      if (name === 'edge') this.shared.foot.value = heights.foot = box.min.y;
      const { span, supposed } = this.piece((mesh.userData as { piece: string }).piece);
      if (name === 'edge' || span) continue;
      const soil = name.startsWith('ground');
      if (!soil) heights.startWork(supposed.value > 0);
      const position = mesh.geometry.getAttribute('position');
      const index = mesh.geometry.getIndex()!;
      // Una pared entera pueden ser dos triángulos: se mira también por dentro de cada uno.
      for (let i = 0; i < index.count; i += 3) {
        a.fromBufferAttribute(position, index.getX(i)).applyMatrix4(mesh.matrixWorld);
        b.fromBufferAttribute(position, index.getX(i + 1)).applyMatrix4(mesh.matrixWorld);
        c.fromBufferAttribute(position, index.getX(i + 2)).applyMatrix4(mesh.matrixWorld);
        const long = Math.max(Math.hypot(a.x - b.x, a.z - b.z), Math.hypot(b.x - c.x, b.z - c.z), Math.hypot(c.x - a.x, c.z - a.z));
        const steps = Math.min(48, Math.max(1, Math.ceil(long / heights.cell)));
        for (let u = 0; u <= steps; u++) {
          for (let v = 0; v <= steps - u; v++) {
            const [s, t] = [u / steps, v / steps];
            point.set(a.x + (b.x - a.x) * s + (c.x - a.x) * t, a.y + (b.y - a.y) * s + (c.y - a.y) * t, a.z + (b.z - a.z) * s + (c.z - a.z) * t);
            if (soil) heights.add(point.x, point.y, point.z);
            else heights.addWork(point.x, point.y, point.z);
          }
        }
      }
    }
    heights.fill();
    this.extent.ground = this.shared.soil.value = heights.mean();
  }

  // --- Agua -------------------------------------------------------------------------------------

  /** Mira qué agua hay: la lámina más grande es la que toca el borde del disco y la que sube con el mar. */
  private fillWater(waters: Mesh[], edge?: Mesh) {
    const wide = (mesh: Mesh) => {
      const size = new Box3().setFromObject(mesh).getSize(new Vector3());
      return size.x * size.z;
    };
    const [main] = [...waters].sort((a, b) => wide(b) - wide(a));
    this.shared.bedBase.value = this.extent.ground;
    if (!main) {
      if (this.sea) throw new Error('La maqueta tiene un mar que sube, pero no trae agua');
      return;
    }
    const { min, max } = new Box3().setFromObject(main);
    this.resting = (min.y + max.y) / 2;
    this.shared.bedBase.value = this.resting;
    this.sheets = [main];
    // Una poza en lo alto de una montaña no es el mar: lo que queda más abajo no está bajo el agua.
    if (!this.sea && this.resting > this.extent.ground + this.extent.radius * 0.02) return;
    this.shared.level.value = this.heights.level = this.resting;
    if (this.sea) {
      // Para subir y bajar tiene que cubrir el disco entero, no solo lo que hoy está mojado.
      main.geometry = sheetOf(this.extent.radius);
      main.removeFromParent();
      main.matrixAutoUpdate = false;
      main.matrix.makeTranslation(0, this.resting, 0);
      main.updateMatrixWorld(true);
      this.stretch(0, Math.min(...this.sea), Math.max(...this.sea));
    }
    if (edge) this.rim = new WaterRim(rimOf(edge));
  }

  private addWater(mesh: Mesh, piece: string) {
    const main = this.sheets.includes(mesh);
    this.piece(piece).afloat ||= main;
    const { beams = [] } = this.extras.spots;
    const more = {
      beams: { value: beams.map(({ at, width }) => new Vector4(at[0], at[1], at[2], width)) },
      beamGlow: { value: beams.map(({ color = BEAM, height }) => new Vector4(...new Color(color).toArray(), height)) },
    };
    const { clear, foam } = this.shared as Record<string, { value: number }>;
    const deepest = (this.sea ? Math.max(...this.sea) : this.resting) - this.heights.lowest();
    const defines = {
      ...(beams.length && { BEAMS: beams.length }),
      ...(this.zones.length && { ZONES: this.zones.length }),
      ...(!this.sea && { STILL: '' }),
      ...(foam.value > 0 && { FOAM: '' }),
      ...(deepest > ABYSS * clear.value && { ABYSS: ABYSS.toFixed(1) }),
    };
    mesh.material = this.material(piece, groundVertex, waterFragment, more, defines);
    const twin = this.place(mesh, piece);
    mesh.userData.water = true;
    // Es lo más caro de dibujar: va después del terreno, y así no se calcula la que queda debajo.
    if (!twin) mesh.renderOrder = 0.5;
    if (!main) return;
    if (twin) this.sheets.push(twin);
    if (!this.rim) return;
    this.rim.raise(this.resting);
    this.place(new Mesh(this.rim.geometry, this.material(piece, groundVertex, waterEdgeFragment)), piece);
  }

  // --- Copias -----------------------------------------------------------------------------------

  private bulkOf(geometry: BufferGeometry): Bulk {
    geometry.computeBoundingBox();
    const { min, max } = geometry.boundingBox!;
    return { tall: max.y, wide: Math.max(-min.z, max.z) };
  }

  /** Material de unas copias y lo que hay que saber para tocarlas. Las que flotan suben con el mar, y sus marcas también. */
  private copyMaterial(kind: string, piece: string, moving: boolean, geometry: BufferGeometry) {
    const { TILT, ...defines } = motionOf(kind, moving, this.bulkOf(geometry), this.extras.motions);
    const floats = 'FLOAT' in defines;
    if (moving) defines.MARCH = '1';
    this.piece(piece).afloat ||= floats;
    const shore = this.sea && defines.SHORE?.split(',').map(Number);
    const uniforms: Uniforms = {};
    const skin = entryFor(kind, this.extras.skins);
    // La imagen está sujeta al sitio, no al modelo: por encima de algo que anda pasaría como una sombra.
    if (skin && !moving) {
      uniforms.stone = { value: this.textures[skin[0]] ?? this.textures.plain };
      defines.SKIN = decimal(skin[1]);
      const metal = this.extras.metals?.[skin[0]];
      if (metal !== undefined) defines.METAL ??= decimal(metal);
    }
    return { material: this.material(piece, copyVertex, copyFragment, uniforms, defines), tilts: TILT !== undefined, ways: { floats, shore } };
  }

  private addCopies(mesh: InstancedMesh) {
    const { piece, copies } = mesh.userData as { piece: string; copies: string };
    const { material, ways } = this.copyMaterial(copies, piece, false, mesh.geometry);
    mesh.material = material;
    roundOff(mesh.geometry);
    mesh.computeBoundingBox();
    const { min, max } = mesh.boundingBox!.clone().applyMatrix4(mesh.matrixWorld);
    this.stretch(0, min.y, max.y);
    mesh.computeBoundingSphere();
    // Con el mar cambian de altura: la bola que dice si se ven tiene que cubrir todo el recorrido.
    if (this.sea) mesh.boundingSphere!.radius += Math.max(...this.sea.map((level) => Math.abs(level - this.resting)));
    this.place(mesh, piece);
    Object.assign(mesh.userData, ways);
    if (!ways.floats) this.addShade(mesh, copies, piece, {});
  }

  /**
   * La sombra de la gente y de los animales. Quien anda no la tiene en la luz del suelo; quien está quieto, solo en una
   * maqueta pequeña: en las grandes, una persona ocupa menos que un punto de esa imagen.
   */
  private addShade(mesh: InstancedMesh, kind: string, piece: string, defines: Record<string, string>) {
    const { tall } = this.bulkOf(mesh.geometry);
    const { width = 1 } = (this.textures.groundA?.image ?? {}) as { width?: number };
    const first = new Matrix4();
    mesh.getMatrixAt(0, first);
    const real = 'MARCH' in defines ? tall : tall * first.premultiply(mesh.matrixWorld).getMaxScaleOnAxis();
    if (!needsShade(kind, real) || (!('MARCH' in defines) && (2 * this.extras.stage.half) / width < 0.35)) return;
    const look = this.piece(piece);
    const { supposed, shown } = look;
    const bright = { value: onGround(this.extras.mood) / this.extras.lightTop };
    const shade = shadeOf(mesh, tall, { ...this.shared, supposed, shown, bright }, { ...defines, ...(this.sea && { SEA: '' }) });
    shade.matrixAutoUpdate = false;
    shade.matrix.copy(mesh.matrixWorld);
    if (supposed.value) {
      (shade.material as ShaderMaterial).transparent = true;
      mesh.renderOrder = 2.2;
    }
    shade.renderOrder = supposed.value ? 2.1 : -1;
    if (look.span) this.spanned.push([shade, look]);
    this.root.add(shade);
  }

  private addTroops(models: Map<string, BufferGeometry>) {
    const groups = new Map<string, Mover[]>();
    for (const mover of this.extras.movers) {
      const key = `${mover.kind} ${mover.piece}`;
      groups.set(key, [...(groups.get(key) ?? []), mover]);
    }
    for (const movers of groups.values()) {
      const [{ kind, piece }] = movers;
      roundOff(models.get(kind)!);
      const geometry = models.get(kind)!.clone();
      for (const name of ['_LIGHT_A', '_LIGHT_B']) {
        geometry.setAttribute(name, new InstancedBufferAttribute(new Float32Array(movers.length * 4), 4).setUsage(DynamicDrawUsage));
      }
      movers.forEach((mover, i) => {
        geometry.getAttribute('_LIGHT_A').setW(i, mover.tint / 1.6);
        geometry.getAttribute('_LIGHT_B').setW(i, ownAndShown(mover.phase, 1));
      });
      const { material, tilts, ways } = this.copyMaterial(kind, piece, true, geometry);
      const mesh = new InstancedMesh(geometry, material, movers.length);
      mesh.instanceMatrix.setUsage(DynamicDrawUsage);
      // Van de un lado a otro: calcular si se ven costaría más que dibujarlos.
      mesh.frustumCulled = false;
      this.troops.push({ mesh, movers, tilts });
      this.place(mesh, piece);
      Object.assign(mesh.userData, ways);
      if (!ways.floats) this.addShade(mesh, kind, piece, { MARCH: '' });
      const tall = this.bulkOf(geometry).tall;
      for (const path of new Set(movers.map((mover) => mover.path))) {
        const heights = this.extras.paths[path].points.map(([, y]) => y);
        this.stretch(0, Infinity, Math.max(...heights) + tall);
      }
    }
  }

  private march({ mesh, movers, tilts }: Troop, time: number) {
    const { spot } = this;
    const a = mesh.geometry.getAttribute('_LIGHT_A') as BufferAttribute;
    const b = mesh.geometry.getAttribute('_LIGHT_B') as BufferAttribute;
    const { array: m } = mesh.instanceMatrix;
    const top = this.extras.lightTop;
    for (let i = 0; i < movers.length; i++) {
      this.tracks[movers[i].path].at(movers[i], time, spot);
      const { dx, dz } = spot;
      const up = tilts ? spot.slope : 0;
      const long = 1 / Math.sqrt(1 + up * up);
      // Se escribe derecho en la lista, que para cientos de copias por imagen se nota. Hacia delante…
      const at = i * 16;
      m[at] = dx * long;
      m[at + 1] = up * long;
      m[at + 2] = dz * long;
      // …hacia arriba…
      m[at + 4] = -dx * up * long;
      m[at + 5] = long;
      m[at + 6] = -dz * up * long;
      // …hacia la derecha, y el sitio. Lo demás ya está a cero desde el principio.
      m[at + 8] = -dz;
      m[at + 10] = dx;
      m[at + 12] = spot.x;
      m[at + 13] = spot.y;
      m[at + 14] = spot.z;
      a.setXYZ(i, Math.sqrt(spot.a[0] / top), Math.sqrt(spot.a[1] / top), Math.sqrt(spot.a[2] / top));
      b.setXYZW(i, Math.sqrt(spot.b[0] / top), Math.sqrt(spot.b[1] / top), Math.sqrt(spot.b[2] / top), ownAndShown(movers[i].phase, spot.shown));
    }
    mesh.instanceMatrix.needsUpdate = a.needsUpdate = b.needsUpdate = true;
    mesh.boundingSphere = null;
  }

  /** Columnas, rayos y halos. */
  private addGlow() {
    const { spots, stage } = this.extras;
    const { shown, touchable } = buildGlow(spots, stage.radius / 1200, (id) => {
      const { supposed, tint, picked, shown } = this.piece(id);
      return { ...this.shared, supposed, tint, picked, shown };
    });
    if (!shown.length) return;
    this.root.add(...shown, ...touchable);
    this.touchable.push(...touchable);
    for (const { at, height } of spots.beams ?? []) this.stretch(0, at[1], at[1] + height * 0.6);
  }
}
