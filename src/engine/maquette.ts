import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DataTexture,
  DoubleSide,
  DynamicDrawUsage,
  Group,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  InstancedMesh,
  Matrix4,
  Mesh,
  NoColorSpace,
  RepeatWrapping,
  ShaderMaterial,
  SRGBColorSpace,
  TextureLoader,
  Vector3,
  Vector4,
  type Intersection,
  type Object3D,
  type Raycaster,
  type Texture,
} from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { buildGlow, type Beam, type Halo, type Ray } from './glow';
import { Heights, insideRing } from './heights';
import {
  copyFragment,
  copyVertex,
  edgeFragment,
  edgeVertex,
  groundFragment,
  groundVertex,
  smokeFragment,
  smokeVertex,
  veilFragment,
  waterEdgeFragment,
  waterFragment,
  worksFragment,
  worksVertex,
} from './maquette-shaders';
import { emptySpot, Track, type Mover, type TrackData } from './tracks';

/** Lado del cuadrado que cubren las imágenes del suelo, en metros. */
const SIDE = 2432;
/** Medio lado de la cuadrícula de alturas: el disco entero. */
const HALF = 1216;

export interface PieceLook {
  id: string;
  supposed: boolean;
  color: string;
}

/** Luz de cada versión, igual que en Blender: hacia dónde está el sol o la luna y cuánto alumbra. */
interface Mood {
  azimuth: number;
  height: number;
  sun: [number, number, number];
  sky: [number, number, number];
  spark: [number, number, number];
}

const MOODS: Record<string, Mood> = {
  measured: { azimuth: 226, height: 47, sun: [0.987, 0.888, 0.73], sky: [0.15, 0.198, 0.3], spark: [9, 7.6, 5.6] },
  tale: { azimuth: 212, height: 41, sun: [0.19, 0.273, 0.414], sky: [0.072, 0.104, 0.2], spark: [1, 1.4, 2.1] },
};

interface Extras {
  lightTop: number;
  tileRange: number;
  paths: Record<string, TrackData>;
  movers: Mover[];
  zones: Record<string, number[][]>;
  spots: { smoke?: number[][]; beams?: Beam[]; rays?: Ray[]; halos?: Halo[] };
}

type Uniforms = Record<string, { value: unknown }>;

interface Piece {
  supposed: { value: number };
  tint: { value: Color };
  picked: { value: number };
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

/** Piezas de fondo: si el dedo cae al lado de algo más pequeño, gana lo pequeño. */
export const BACKDROP = new Set(['meseta', 'agua', 'canal', 'cantera']);

const radians = (degrees: number) => (degrees * Math.PI) / 180;

/** Cómo se mueve cada modelo. Los que andan solo lo hacen si siguen un recorrido. */
function motionOf(kind: string, moving: boolean): Record<string, string> {
  if (moving && /^(man|woman|robe)/.test(kind)) return { WALK: '' };
  if (moving && /^(donkey|cow)/.test(kind)) return { TROT: '' };
  if (/^man-work/.test(kind)) return { WORK: '' };
  if (/^(boat|skiff|ship)/.test(kind)) return { FLOAT: '' };
  if (moving && kind === 'slab') return { HOVER: '0.55', PACE: '0.9' };
  if (/^airship/.test(kind)) return { HOVER: '1.6', PACE: '0.32' };
  if (/^palm/.test(kind)) return { SWAY: '0.0016' };
  if (/^(tree|papyrus)/.test(kind)) return { SWAY: '0.004' };
  return {};
}

/** La maqueta de una versión: carga los modelos, les pone material y los mueve. */
export class Maquette {
  readonly root = new Group();
  readonly heights = new Heights(HALF);

  private readonly shared: Uniforms;
  private readonly pieces = new Map<string, Piece>();
  private readonly tracks: Record<string, Track>;
  private readonly troops: Troop[] = [];
  private readonly veils: Object3D[] = [];
  private readonly touchable: Object3D[] = [];
  private readonly spot = emptySpot();
  private readonly matrix = new Matrix4();

  private constructor(
    private readonly extras: Extras,
    mood: Mood,
    private readonly textures: Record<string, Texture>,
    looks: PieceLook[],
  ) {
    const flat = Math.cos(radians(mood.height));
    const toSun = new Vector3(
      Math.sin(radians(mood.azimuth)) * flat,
      Math.sin(radians(mood.height)),
      -Math.cos(radians(mood.azimuth)) * flat,
    );
    this.shared = {
      split: { value: 0 },
      time: { value: 0 },
      toSun: { value: toSun },
      sun: { value: new Color(...mood.sun) },
      sky: { value: new Color(...mood.sky) },
      glint: { value: new Color(...mood.spark) },
      lightTop: { value: extras.lightTop },
      tileRange: { value: extras.tileRange },
      side: { value: SIDE },
      ...Object.fromEntries(Object.entries(textures).map(([name, value]) => [name, { value }])),
    };
    for (const { id, supposed, color } of looks) {
      this.pieces.set(id, { supposed: { value: supposed ? 1 : 0 }, tint: { value: new Color(color) }, picked: { value: 0 } });
    }
    this.tracks = Object.fromEntries(Object.entries(extras.paths).map(([name, data]) => [name, new Track(data)]));
  }

  static async load(base: string, file: string, version: string, looks: PieceLook[]): Promise<Maquette> {
    const url = (name: string) => `${base}${name}?v=${version}`;
    const images = new TextureLoader();
    const image = async (name: string, repeat = false, plain = false) => {
      const texture = await images.loadAsync(url(`${name}.webp`));
      texture.flipY = false;
      texture.colorSpace = plain ? NoColorSpace : SRGBColorSpace;
      texture.anisotropy = 8;
      if (repeat) texture.wrapS = texture.wrapT = RepeatWrapping;
      return texture;
    };
    // Si de lo construido nada está comprobado, al separar no queda obra que alumbrar: sobra la segunda luz.
    const proven = looks.some(({ id, supposed }) => !supposed && id !== 'meseta');
    const names: [string, Promise<Texture>][] = [
      ['ground', image(`${file}-ground`)],
      ['groundA', image(`${file}-ground-a`)],
      ['groundB', image(`${file}-ground-b`)],
      ['lightA', image(`${file}-works-a`)],
      ...(proven ? [['lightB', image(`${file}-works-b`)] as [string, Promise<Texture>]] : []),
      ['depths', image(`${file}-water`, false, true)],
      ['layers', image('edge', true)],
      ['waves', image('waves', true, true)],
      ['gravel', image('gravel', true, true)],
      ['casing', image('casing', true)],
      ['masonry', image('masonry', true)],
      ['adobe', image('adobe', true)],
      ['rock', image('rock', true)],
      ['earth', image('earth', true)],
    ];
    const model = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url(`${file}.glb`));
    const [gltf, ...loaded] = await Promise.all([model, ...names.map(([, texture]) => texture)]);
    const white = new DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
    white.needsUpdate = true;
    const textures: Record<string, Texture> = { plain: white, ...Object.fromEntries(names.map(([name], at) => [name, loaded[at]])) };
    textures.lightB ??= textures.lightA;
    const maquette = new Maquette(gltf.scene.userData as Extras, MOODS[file], textures, looks);
    maquette.dress(gltf.scene);
    return maquette;
  }

  /** De 0 a 1: cuánto se separa lo supuesto. */
  set split(value: number) {
    this.shared.split.value = value;
    for (const veil of this.veils) veil.visible = value > 0;
  }

  get split(): number {
    return this.shared.split.value as number;
  }

  /** Mueve a la gente y al agua. `time` son segundos desde que se entró. */
  update(time: number) {
    this.shared.time.value = time;
    for (const troop of this.troops) this.march(troop, time);
  }

  /** Acerca el brillo de cada pieza al que le toca. Devuelve si alguna sigue cambiando. */
  highlight(id: string | null, step: number): boolean {
    let busy = false;
    for (const [name, { picked }] of this.pieces) {
      const goal = name === id ? 1 : 0;
      if (picked.value === goal) continue;
      picked.value = Math.abs(goal - picked.value) <= step ? goal : picked.value + Math.sign(goal - picked.value) * step;
      busy ||= picked.value !== goal;
    }
    return busy;
  }

  /** La pieza que toca ese rayo. Sin el fondo es unas diez veces más rápido: el terreno es lo que más cuesta. */
  touch(ray: Raycaster, backdrop = true): Touch | null {
    const among = backdrop ? this.touchable : this.touchable.filter(({ userData }) => !BACKDROP.has(userData.piece as string));
    const hits: Intersection[] = ray.intersectObjects(among, false);
    const hit = hits.find(({ object }) => object.visible);
    if (!hit) return null;
    const { zones } = this.extras;
    let piece = hit.object.userData.piece as string;
    const drawn = Object.values(zones).some((ring) => insideRing(ring, hit.point.x, hit.point.z));
    if (piece === 'agua' && drawn && this.pieces.has('canal')) piece = 'canal';
    return { piece, point: hit.point };
  }

  dispose() {
    this.root.traverse((object) => {
      if (!(object instanceof Mesh)) return;
      object.geometry.dispose();
      (object.material as ShaderMaterial).dispose();
      if (object instanceof InstancedMesh) object.dispose();
    });
    for (const texture of Object.values(this.textures)) texture.dispose();
  }

  // --- Vestir los modelos ---------------------------------------------------------------------

  private dress(scene: Group) {
    scene.updateMatrixWorld(true);
    const models = new Map<string, BufferGeometry>();
    const meshes: Mesh[] = [];
    scene.traverse((object) => object instanceof Mesh && meshes.push(object));
    for (const mesh of meshes) {
      const { model } = mesh.userData as { model?: string };
      if (model) models.set(model, mesh.geometry);
      else if (mesh instanceof InstancedMesh) this.addCopies(mesh);
      else this.addSolid(mesh);
    }
    this.heights.fill();
    this.addTroops(models);
    const { spots } = this.extras;
    if (spots.smoke?.length) this.addSmoke(spots.smoke);
    if (spots.beams) this.addGlow();
    this.update(0);
  }

  private piece(id: string): Piece {
    const piece = this.pieces.get(id);
    if (!piece) throw new Error(`La maqueta trae una pieza sin texto: ${id}`);
    return piece;
  }

  private material(id: string, vertexShader: string, fragmentShader: string, more: Uniforms = {}, defines = {}): ShaderMaterial {
    const piece = this.piece(id);
    const solid = piece.supposed.value === 0;
    return new ShaderMaterial({
      vertexShader,
      fragmentShader,
      defines,
      uniforms: { ...this.shared, ...(piece as unknown as Uniforms), ...more },
      side: DoubleSide,
      // Lo supuesto va siempre en la tanda de lo transparente: así separar no obliga a compilar nada.
      transparent: !solid,
    });
  }

  /** Añade el gemelo que solo escribe la profundidad, visible al separar. */
  private veil(mesh: Mesh) {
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
    this.veils.push(twin);
    this.root.add(twin);
  }

  private place(mesh: Mesh, piece: string) {
    mesh.userData = { piece };
    mesh.matrixAutoUpdate = false;
    mesh.matrix.copy(mesh.matrixWorld);
    this.root.add(mesh);
    this.touchable.push(mesh);
    if (this.piece(piece).supposed.value) this.veil(mesh);
  }

  private addSolid(mesh: Mesh) {
    const { piece } = mesh.userData as { piece: string };
    const stone = (mesh.material as { name: string }).name;
    if (stone.startsWith('ground')) {
      const plants = this.pieces.get('plantas') ?? this.pieces.get('agua');
      mesh.material = this.material(piece, groundVertex, groundFragment, { barren: { value: plants?.supposed.value ?? 0 } });
    } else if (stone === 'edge') mesh.material = this.material(piece, edgeVertex, edgeFragment);
    else if (stone === 'water-edge') mesh.material = this.material(piece, groundVertex, waterEdgeFragment);
    else if (stone === 'water') {
      const canal = this.pieces.get('canal');
      const { beams = [] } = this.extras.spots;
      const more = {
        canalTint: canal?.tint ?? this.piece(piece).tint,
        pickedCanal: canal?.picked ?? { value: 0 },
        beams: { value: beams.map(({ at, width }) => new Vector4(at[0], at[1], at[2], width)) },
      };
      mesh.material = this.material(piece, groundVertex, waterFragment, more, beams.length ? { BEAMS: beams.length } : {});
    } else mesh.material = this.material(piece, worksVertex, worksFragment, { stone: { value: this.textures[stone] ?? this.textures.plain } });
    this.place(mesh, piece);
    if (stone !== 'water' && stone !== 'water-edge' && stone !== 'edge') this.measure(mesh);
  }

  /** Apunta las alturas de una pieza fija. */
  private measure(mesh: Mesh) {
    const position = mesh.geometry.getAttribute('position');
    const point = new Vector3();
    for (let i = 0; i < position.count; i++) {
      point.fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld);
      this.heights.add(point.x, point.y, point.z);
    }
  }

  private addCopies(mesh: InstancedMesh) {
    const { piece, copies } = mesh.userData as { piece: string; copies: string };
    mesh.material = this.material(piece, copyVertex, copyFragment, {}, motionOf(copies, false));
    mesh.computeBoundingSphere();
    this.place(mesh, piece);
  }

  private addTroops(models: Map<string, BufferGeometry>) {
    const groups = new Map<string, Mover[]>();
    for (const mover of this.extras.movers) {
      const key = `${mover.kind} ${mover.piece}`;
      groups.set(key, [...(groups.get(key) ?? []), mover]);
    }
    for (const movers of groups.values()) {
      const [{ kind, piece }] = movers;
      const geometry = models.get(kind)!.clone();
      for (const name of ['_LIGHT_A', '_LIGHT_B']) {
        geometry.setAttribute(name, new InstancedBufferAttribute(new Float32Array(movers.length * 4), 4).setUsage(DynamicDrawUsage));
      }
      movers.forEach((mover, i) => {
        geometry.getAttribute('_LIGHT_A').setW(i, mover.tint / 1.6);
        geometry.getAttribute('_LIGHT_B').setW(i, mover.phase / (2 * Math.PI));
      });
      const mesh = new InstancedMesh(geometry, this.material(piece, copyVertex, copyFragment, {}, motionOf(kind, true)), movers.length);
      mesh.instanceMatrix.setUsage(DynamicDrawUsage);
      // Van de un lado a otro: calcular si se ven costaría más que dibujarlos.
      mesh.frustumCulled = false;
      this.troops.push({ mesh, movers, tilts: /^(sledge|rope)/.test(kind) });
      this.place(mesh, piece);
    }
  }

  private march({ mesh, movers, tilts }: Troop, time: number) {
    const { spot, matrix } = this;
    const a = mesh.geometry.getAttribute('_LIGHT_A') as BufferAttribute;
    const b = mesh.geometry.getAttribute('_LIGHT_B') as BufferAttribute;
    const top = this.extras.lightTop;
    movers.forEach((mover, i) => {
      this.tracks[mover.path].at(mover, time, spot);
      const { dx, dz, grown: g } = spot;
      const up = tilts ? spot.slope : 0;
      const long = g / Math.hypot(1, up);
      // Columnas: hacia delante, hacia arriba y hacia la derecha.
      matrix.set(
        dx * long, -dx * up * long, -dz * g, spot.x,
        up * long, long, 0, spot.y,
        dz * long, -dz * up * long, dx * g, spot.z,
        0, 0, 0, 1,
      );
      mesh.setMatrixAt(i, matrix);
      a.setXYZ(i, Math.sqrt(spot.a[0] / top), Math.sqrt(spot.a[1] / top), Math.sqrt(spot.a[2] / top));
      b.setXYZ(i, Math.sqrt(spot.b[0] / top), Math.sqrt(spot.b[1] / top), Math.sqrt(spot.b[2] / top));
    });
    mesh.instanceMatrix.needsUpdate = a.needsUpdate = b.needsUpdate = true;
    mesh.boundingSphere = null;
  }

  /** Columnas, rayos y halos. Todos son la pieza «luz». */
  private addGlow() {
    const { shown, touchable } = buildGlow(this.extras.spots, { ...this.shared, ...(this.piece('luz') as unknown as Uniforms) });
    for (const mesh of touchable) {
      mesh.userData = { piece: 'luz' };
      mesh.updateMatrixWorld();
    }
    this.root.add(...shown, ...touchable);
    this.touchable.push(...touchable);
  }

  private addSmoke(sources: number[][]) {
    const PUFFS = 8;
    const geometry = new InstancedBufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3));
    geometry.setIndex([0, 1, 2, 0, 2, 3]);
    const puffs = sources.flatMap((source, at) => Array.from({ length: PUFFS }, (_, k) => ({ source, puff: [(k + at * 0.37) / PUFFS, (at * 0.618 + k * 0.381) % 1] })));
    geometry.setAttribute('source', new InstancedBufferAttribute(new Float32Array(puffs.flatMap(({ source }) => source)), 3));
    geometry.setAttribute('puff', new InstancedBufferAttribute(new Float32Array(puffs.flatMap(({ puff }) => puff)), 2));
    const smoke = new Mesh(
      geometry,
      new ShaderMaterial({ vertexShader: smokeVertex, fragmentShader: smokeFragment, uniforms: this.shared, transparent: true, depthWrite: false }),
    );
    smoke.frustumCulled = false;
    smoke.renderOrder = 3;
    this.root.add(smoke);
  }
}

