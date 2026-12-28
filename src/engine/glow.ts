import {
  AdditiveBlending,
  BufferAttribute,
  BufferGeometry,
  Color,
  CylinderGeometry,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  MeshBasicMaterial,
  QuadraticBezierCurve3,
  ShaderMaterial,
  TubeGeometry,
  Vector2,
  Vector3,
  type IUniform,
} from 'three';

import { AIR } from './sky';

/** Columnas de luz, rayos y halos. Los sitios vienen con el modelo, y cada uno dice de qué pieza es. */
export interface Beam {
  piece: string;
  at: number[];
  height: number;
  width: number;
  color?: string;
}

export interface Ray {
  piece: string;
  color?: string;
  from: number[];
  to: number[];
  width: number;
  /** Cuánto se arquea hacia arriba, en metros. */
  bow: number;
}

export interface Halo {
  piece: string;
  at: number[];
  size: number;
  color: string;
}

type Uniforms = Record<string, IUniform>;

/** Colores de columnas y rayos cuando la maqueta no dice otro. */
export const BEAM = '#b590ff';
const RAY = '#bf81ff';

const OUTPUT = /* glsl */ `
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
`;

const beamVertex = /* glsl */ `
  uniform vec3 foot;
  uniform vec2 size;
  varying vec3 vAt;
  varying float vUp;
  void main() {
    vUp = position.y;
    vAt = foot + vec3(position.x, 0.0, position.z) * size.x * (0.6 + 0.8 * vUp) + vec3(0.0, vUp * size.y, 0.0);
    gl_Position = projectionMatrix * viewMatrix * vec4(vAt, 1.0);
  }
`;

const beamFragment = /* glsl */ `
  ${AIR}
  uniform vec3 foot, tint, hue;
  uniform vec2 size;
  uniform float time, split, supposed, picked, shown;
  varying vec3 vAt;
  varying float vUp;
  void main() {
    // Uno en el eje de la columna y cero en su borde, se mire desde donde se mire.
    float d = max(dot(normalize(vAt.xz - foot.xz), normalize(cameraPosition.xz - vAt.xz)), 0.0);
    float flow = 0.84 + 0.16 * sin(vUp * 34.0 - time * 1.9) * sin(vUp * 13.0 + time * 0.6);
    float halo = 0.20 * pow(d, 3.0) + 0.34 * pow(d, 14.0) * flow;
    float core = 1.1 * pow(d, 90.0);
    vec3 c = hue * halo + mix(hue, vec3(1.0), 0.8) * core;
    c = mix(c, tint * (halo * 1.4 + core * 0.35), 0.8 * split * supposed);
    c = c * (1.0 + 0.9 * picked) + tint * 0.35 * halo * picked;
    gl_FragColor = vec4(c * pow(max(1.0 - vUp, 0.0), 1.5) * shown * clearness(vAt), 1.0);
    ${OUTPUT}
  }
`;

const rayVertex = /* glsl */ `
  ${AIR}
  attribute float seed; // cada rayo son tres hilos: uno fuerte y dos finos
  uniform vec3 start, end;
  uniform float width, bow, time, scale;
  uniform float seedOf; // un rayo de tormenta tiene otra forma cada vez y no cambia mientras dura
  varying float vSide, vPower;

  float pick(float n) { return fract(sin(n * 91.345) * 47453.5453) * 2.0 - 1.0; }

  /** Línea quebrada que cambia despacio, sin parpadear. */
  float jag(float x, float own) {
    own += seedOf * 17.0;
    float i = floor(x), t = fract(x), beat = (seedOf > 0.0 ? 0.0 : time * 0.9) + own * 7.0;
    float k = floor(beat), m = smoothstep(0.0, 1.0, fract(beat));
    float a = mix(pick(i + own * 13.0 + k), pick(i + own * 13.0 + k + 1.0), m);
    float b = mix(pick(i + 1.0 + own * 13.0 + k), pick(i + 1.0 + own * 13.0 + k + 1.0), m);
    return mix(a, b, t);
  }

  vec3 path(float t) {
    float size = distance(start, end) / scale;
    float hold = smoothstep(0.0, 0.05, t) * smoothstep(1.0, 0.95, t);
    float loose = seed > 0.5 ? 1.7 : 1.0;
    vec3 across = normalize(cross(end - start, vec3(0.0, 1.0, 0.0)));
    float a = 8.0 * jag(t * size / 130.0, seed + 1.0) + 4.0 * jag(t * size / 47.0, seed + 2.0) + 1.6 * jag(t * size / 17.0, seed + 3.0);
    float b = 8.0 * jag(t * size / 110.0, seed + 4.0) + 4.0 * jag(t * size / 43.0, seed + 5.0) + 1.6 * jag(t * size / 16.0, seed + 6.0);
    return mix(start, end, t) + vec3(0.0, bow * 4.0 * t * (1.0 - t), 0.0) + (across * a + vec3(0.0, b, 0.0)) * hold * loose * scale;
  }

  void main() {
    float t = position.x;
    vec3 at = path(t);
    vec3 toEye = cameraPosition - at;
    // La cinta sigue el arco entero y no cada quiebro: así no se retuerce en las esquinas.
    vec3 way = normalize(end - start + vec3(0.0, bow * 4.0 * (1.0 - 2.0 * t), 0.0));
    vec3 side = cross(way, normalize(toEye));
    // De lejos no baja de un par de píxeles: si no, se cortaría.
    float half_ = max(width * 1.7, length(toEye) * 0.0042) * (seed > 0.5 ? 0.62 : 1.0);
    vSide = position.y;
    vPower = (seed > 0.5 ? 0.34 : 1.0) * (0.86 + 0.14 * sin(time * 2.3 + seed * 5.0 + t * 9.0)) * clearness(at);
    gl_Position = projectionMatrix * viewMatrix * vec4(at + side / max(length(side), 0.15) * position.y * half_, 1.0);
  }
`;

const rayFragment = /* glsl */ `
  uniform vec3 tint, hue;
  uniform float split, supposed, picked, shown, power;
  varying float vSide, vPower;
  void main() {
    float s = abs(vSide);
    float halo = 0.55 * pow(max(1.0 - s, 0.0), 2.6);
    float core = smoothstep(0.22, 0.04, s);
    vec3 c = hue * halo + mix(hue, vec3(1.0), 0.75) * core;
    c = mix(c, tint * (halo + 0.5 * core), 0.8 * split * supposed);
    gl_FragColor = vec4(c * vPower * power * shown * (1.0 + 0.9 * picked), 1.0);
    ${OUTPUT}
  }
`;

const haloVertex = /* glsl */ `
  ${AIR}
  attribute vec4 spot; // sitio y tamaño
  attribute vec3 hue;
  varying vec2 vUv;
  varying vec3 vHue;
  void main() {
    vUv = position.xy;
    vHue = hue * clearness(spot.xyz);
    vec4 view = viewMatrix * vec4(spot.xyz, 1.0);
    // Un poco hacia la cámara, para que el poste no lo corte.
    view.xyz *= 1.0 - min(0.4, spot.w * 0.12 / length(view.xyz));
    view.xy += position.xy * spot.w;
    gl_Position = projectionMatrix * view;
  }
`;

const haloFragment = /* glsl */ `
  uniform float split, supposed, shown;
  varying vec2 vUv;
  varying vec3 vHue;
  void main() {
    float d = min(length(vUv) * 2.0, 1.0);
    float soft = pow(1.0 - d, 2.4) * 0.55 + pow(1.0 - d, 9.0) * 0.9;
    gl_FragColor = vec4(vHue * soft * (1.0 - 0.7 * split * supposed) * shown, 1.0);
    ${OUTPUT}
  }
`;

const SQUARE = [-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0];

const material = (vertexShader: string, fragmentShader: string, uniforms: Uniforms) =>
  new ShaderMaterial({ vertexShader, fragmentShader, uniforms, blending: AdditiveBlending, transparent: true, depthWrite: false });

function ribbon(steps: number): BufferGeometry {
  const points: number[] = [];
  const seeds: number[] = [];
  const index: number[] = [];
  for (let thread = 0; thread < 3; thread++) {
    const base = points.length / 3;
    for (let i = 0; i <= steps; i++) {
      points.push(i / steps, -1, 0, i / steps, 1, 0);
      seeds.push(thread, thread);
      if (i < steps) index.push(...[0, 1, 2, 2, 1, 3].map((k) => base + i * 2 + k));
    }
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(points), 3));
  geometry.setAttribute('seed', new BufferAttribute(new Float32Array(seeds), 1));
  return geometry.setIndex(index);
}

/** Un rayo entre dos puntos. `scale` agranda sus quiebros con la maqueta. */
export function rayMesh(start: Vector3, end: Vector3, width: number, bow: number, color: string, uniforms: Uniforms, scale: number, steps: number): Mesh {
  const own = { start: { value: start }, end: { value: end }, width: { value: width }, bow: { value: bow }, scale: { value: scale }, hue: { value: new Color(color) } };
  const mesh = new Mesh(ribbon(steps), material(rayVertex, rayFragment, { seedOf: { value: 0 }, power: { value: 1 }, ...uniforms, ...own }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 4;
  return mesh;
}

/** Lo que brilla y, aparte, los bultos invisibles que reciben el toque. `of` da lo que cambia en cada pieza. */
export function buildGlow({ beams = [], rays = [], halos = [] }: { beams?: Beam[]; rays?: Ray[]; halos?: Halo[] }, scale: number, of: (piece: string) => Uniforms) {
  const shown: Mesh[] = [];
  const touchable: Mesh[] = [];
  const addBody = (piece: string, geometry: BufferGeometry, at: [number, number, number] = [0, 0, 0]) => {
    const body = new Mesh(geometry, new MeshBasicMaterial({ visible: false }));
    body.position.set(...at);
    body.userData = { piece };
    body.updateMatrixWorld();
    touchable.push(body);
  };
  for (const { piece, at, height, width, color = BEAM } of beams) {
    const tube = new CylinderGeometry(1, 1, 1, 28, 6, true).translate(0, 0.5, 0);
    const uniforms = { ...of(piece), foot: { value: new Vector3(...at) }, size: { value: new Vector2(width, height) }, hue: { value: new Color(color) } };
    shown.push(new Mesh(tube, material(beamVertex, beamFragment, uniforms)));
    addBody(piece, new CylinderGeometry(width * 0.5, width * 0.3, height, 8, 1, true), [at[0], at[1] + height / 2, at[2]]);
  }
  for (const { piece, from, to, width, bow, color = RAY } of rays) {
    const [start, end] = [new Vector3(...from), new Vector3(...to)];
    shown.push(rayMesh(start, end, width, bow, color, of(piece), scale, Math.ceil(start.distanceTo(end) / (5 * scale))));
    const middle = start.clone().add(end).multiplyScalar(0.5);
    middle.y += 2 * bow;
    addBody(piece, new TubeGeometry(new QuadraticBezierCurve3(start, middle, end), 20, 7 * scale, 5));
  }
  for (const piece of new Set(halos.map((halo) => halo.piece))) {
    const own = halos.filter((halo) => halo.piece === piece);
    const geometry = new InstancedBufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Float32Array(SQUARE), 3));
    geometry.setIndex([0, 1, 2, 0, 2, 3]);
    geometry.setAttribute('spot', new InstancedBufferAttribute(new Float32Array(own.flatMap(({ at, size }) => [...at, size])), 4));
    geometry.setAttribute('hue', new InstancedBufferAttribute(new Float32Array(own.flatMap(({ color }) => new Color(color).toArray())), 3));
    shown.push(new Mesh(geometry, material(haloVertex, haloFragment, of(piece))));
  }
  for (const mesh of shown) {
    mesh.frustumCulled = false;
    mesh.renderOrder = 4;
  }
  return { shown, touchable };
}
