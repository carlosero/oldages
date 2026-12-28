import {
  BufferAttribute,
  Color,
  CustomBlending,
  CylinderGeometry,
  DynamicDrawUsage,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  MeshBasicMaterial,
  OneFactor,
  OneMinusSrcAlphaFactor,
  ShaderMaterial,
  SphereGeometry,
  Vector3,
  Vector4,
  type IUniform,
  type Ray,
} from 'three';
import { Ash } from './ash';
import { Falls } from './falls';
import { FIRES } from './maquette-shaders';
import { Rain } from './rain';
import { AIR } from './sky';
import { Surge, type Ground } from './surge';

/** Algo que sale de un sitio y se mueve. Los sitios vienen con el modelo; las medidas, en metros. */
export interface Emitter {
  kind: 'smoke' | 'steam' | 'ash' | 'fire' | 'mist' | 'fall' | 'spray' | 'surge' | 'rain';
  piece?: string | null;
  at: [number, number, number];
  size?: number;
  height?: number;
  /** Metros hacia el este y hacia el norte por cada metro de alto. */
  wind?: [number, number];
  amount?: number;
  color?: string;
  /** Solo la niebla: radio que queda libre en el centro. */
  hole?: number;
  /** Solo el fuego: metros que alumbra. */
  light?: number;
  /** Solo la ceniza: radio de la nube de arriba entre la altura, rayos por minuto y de qué pieza son. */
  spread?: number;
  bolts?: number;
  boltsPiece?: string | null;
  /** Solo la nube ardiente: segundos entre una y otra, y entre qué rumbos corre. */
  every?: number;
  arc?: [number, number];
}

export type Uniforms = Record<string, IUniform>;

/** Cómo está ahora la pieza a la que pertenece: si es supuesta, su color, si está elegida y cuánto existe. */
export interface PieceState {
  supposed: { value: number };
  tint: { value: Color };
  picked: { value: number };
  shown: { value: number };
}

export type Full = Required<Emitter> & { state: PieceState; boltsState: PieceState };

const USUAL: Record<Emitter['kind'], { size: number; height: (size: number) => number; color: string; wind: [number, number] }> = {
  smoke: { size: 0.9, height: () => 35, color: '#dddddd', wind: [0.765, 0.382] },
  steam: { size: 1.5, height: (size) => size * 12, color: '#ffffff', wind: [0.3, 0.1] },
  ash: { size: 400, height: (size) => size * 12, color: '#8d847b', wind: [0.35, 0.1] },
  fire: { size: 1, height: (size) => size * 1.5, color: '#ff8a3c', wind: [0, 0] },
  mist: { size: 60, height: (size) => size * 0.15, color: '#f4f6f8', wind: [0, 0] },
  fall: { size: 6, height: () => 40, color: '#ffffff', wind: [0, 0] },
  spray: { size: 6, height: (size) => size * 0.8, color: '#ffffff', wind: [0, 0] },
  surge: { size: 4000, height: (size) => size * 0.065, color: '#8d847b', wind: [0, 0] },
  rain: { size: 40, height: (size) => size * 0.8, color: '#c9d2dc', wind: [0.1, 0] },
};

/** Una bocanada: dónde está, cuánto mide y cómo se ve. Se reescribe en cada imagen. */
export interface Puff {
  x: number;
  y: number;
  z: number;
  size: number;
  /** Alto entre ancho. */
  tall: number;
  turn: number;
  alpha: number;
  /** 0 nube, 0.1 espuma, 0.25 niebla, 1 llama, 2 resplandor y chispas. */
  look: 0 | 0.1 | 0.25 | 1 | 2;
}

const { sin, cos, sqrt, PI } = Math;
const clamp = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value));
const smooth = (a: number, b: number, value: number) => {
  const t = clamp((value - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
const part = (value: number) => value - Math.floor(value);

/** Lo que falta en un emisor toma un valor razonable. Los rayos, si no dicen otra cosa, son de la columna. */
export function complete(emitter: Emitter, state: PieceState, boltsState = state): Full {
  const usual = USUAL[emitter.kind];
  const size = emitter.size ?? usual.size;
  const height = emitter.height ?? usual.height(size);
  return {
    amount: 1, hole: 0, spread: 0.5, bolts: 0, boltsPiece: null, every: 25, arc: [0, 360], piece: null, color: usual.color, wind: usual.wind,
    ...emitter,
    size, height, light: emitter.light ?? size * 14, state, boltsState,
  };
}

/** Cuántas bocanadas lleva cada emisor. Las pone la forma, no el tamaño: así cuesta igual de cerca y de lejos. */
export function countOf({ kind, size, height, hole, amount }: Full): number {
  if (kind === 'smoke') return clamp(Math.round(18 * sqrt(height / 35)), 16, 30);
  if (kind === 'steam') return clamp(Math.round(8 * sqrt(height / 35)), 8, 20);
  if (kind === 'spray') return 16;
  if (kind === 'fire') return 9;
  if (kind !== 'mist') return 0;
  const wide = mistWidth(size, height);
  return clamp(Math.round((4.5 * (size * size - hole * hole) * Math.max(0.6, amount)) / (wide * wide)) + 6, 14, 70);
}

const mistWidth = (size: number, height: number) => Math.max(height * 1.8, size * 0.42);

/**
 * Dónde está la bocanada `k` de un emisor en ese momento. `own` es su número propio, de 0 a 1, y
 * `eye`, el seno del ángulo desde el que se mira: la niebla baja es ancha vista desde arriba y fina de lado.
 */
export function placePuff(e: Full, k: number, count: number, lane: number, own: number, time: number, eye: number, out: Puff): Puff {
  const [x, y, z] = e.at;
  const { size, height, wind } = e;
  const turn = 2 * PI * own;
  out.tall = 1;
  out.look = 0;
  if (e.kind === 'smoke' || e.kind === 'steam') {
    const light = e.kind === 'steam';
    // Lo alto sube más deprisa, como en la realidad, pero tarda más en llegar.
    const age = part(lane + (time * (light ? 0.4 : 0.266)) / sqrt(height));
    const sway = height * 0.063 * age;
    // El vapor sale de un sitio ancho: a bocanadas de varios tamaños, para que no parezca un bloque.
    const uneven = part(own * 5.31);
    const aside = light ? size * 0.42 * (1 - uneven) : 0;
    out.x = x + wind[0] * height * age * age + sway * sin(turn + time * 0.4) + aside * sin(turn * 3.3);
    out.y = y + height * (0.03 + 0.97 * age);
    out.z = z - wind[1] * height * age * age + sway * cos(turn * 1.7 + time * 0.3) + aside * cos(turn * 3.3);
    out.size = (size + height * (light ? 0.36 : 0.243) * age) * (light ? 0.5 + 0.55 * uneven : 1);
    out.turn = turn + age;
    out.alpha = (light ? 0.42 : 0.14) * smooth(0, 0.08, age) * (1 - age) ** (light ? 1.8 : 1.4);
  } else if (e.kind === 'mist') {
    // Repartidas en espiral, giran despacio alrededor del centro: así ninguna aparece ni se va de golpe.
    const inner = e.hole ? e.hole + mistWidth(size, height) * 0.35 : 0;
    const r = sqrt(inner * inner + (size * size - inner * inner) * ((k + 0.5) / count));
    const angle = k * 2.39996 + (time * 0.5 * sqrt(size / 60)) / Math.max(r, size * 0.3);
    const breath = time * 0.05 + turn;
    out.x = x + r * sin(angle);
    out.y = y + height * (own - 0.5) * 0.8 + height * 0.08 * sin(breath * 1.7);
    out.z = z + r * cos(angle);
    out.size = mistWidth(size, height) * (0.75 + 0.5 * own);
    out.tall = clamp((height * 1.5 * sqrt(1 - eye * eye)) / out.size + eye, 0.12, 1);
    out.turn = 0;
    out.alpha = 0.62 * (0.78 + 0.22 * sin(breath)) * (1 - 0.3 * (k / count));
    out.look = 0.25;
  } else if (e.kind === 'spray') {
    const age = part(lane + (time * 0.9) / sqrt(height));
    const leap = 0.45 + 0.55 * part(own * 7.31);
    const r = size * (0.15 + 0.6 * age) * (0.4 + 0.6 * part(own * 3.17));
    out.x = x + r * sin(turn) + wind[0] * height * age;
    out.y = y + height * leap * 2.6 * age * (1 - 0.72 * age);
    out.z = z + r * cos(turn) - wind[1] * height * age;
    out.size = size * (0.45 + 0.75 * age);
    out.turn = turn + age * 0.7;
    out.alpha = 0.5 * smooth(0, 0.12, age) * (1 - age) ** 1.3;
    out.look = 0.1;
  } else if (k < 3) {
    // Tres lenguas de fuego que no van a la par.
    const beat = 1 + 0.1 * sin(time * (6.1 + k * 1.7) + turn);
    const tall = height * [1, 0.8, 0.68][k] * beat;
    out.size = size * [1.15, 0.85, 0.8][k];
    out.x = x + size * [0, 0.2, -0.16][k];
    out.y = y + tall * 0.46;
    out.z = z + size * [0, -0.12, 0.18][k];
    out.tall = tall / out.size;
    out.turn = 0;
    out.alpha = 1;
    out.look = 1;
  } else if (k === 3) {
    out.x = x;
    out.y = y + height * 0.4;
    out.z = z;
    out.size = Math.max(size, height) * 4.2 * (1 + 0.04 * sin(time * 9 + turn));
    out.turn = 0;
    out.alpha = 0.3;
    out.look = 2;
  } else {
    const age = part(lane * 1.7 + (time * 0.55) / sqrt(height));
    out.x = x + size * (0.5 * sin(turn * 3) + 0.4 * age * sin(time * 1.3 + turn));
    out.y = y + height * (0.5 + 1.9 * age);
    out.z = z + size * (0.5 * cos(turn * 5) + 0.4 * age * cos(time * 1.1 + turn));
    out.size = size * 0.09 * (1 - 0.6 * age);
    out.turn = 0;
    out.alpha = 1.6 * (1 - age);
    out.look = 2;
  }
  return out;
}

const OUTPUT = /* glsl */ `
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
`;

const puffVertex = /* glsl */ `
  attribute vec4 spot;  // sitio y tamaño
  attribute vec4 paint; // color y densidad
  attribute vec4 pose;  // giro, número propio, clase y alto entre ancho
  varying vec2 vUv;
  varying vec3 vAt, vPose;
  varying vec4 vPaint;
  varying float vSoft;

  void main() {
    vUv = position.xy;
    vPaint = paint;
    vPose = pose.xyz;
    // La espuma nace en el agua: se deshace mucho más cerca de ella que el humo.
    vSoft = spot.w * min(pose.w, 1.0) * (pose.z > 0.05 && pose.z < 0.2 ? 0.09 : 0.28);
    vec3 right = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
    vec3 up = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
    vec2 corner = position.xy * vec2(1.0, pose.w) * spot.w;
    vAt = spot.xyz + right * corner.x + up * corner.y;
    gl_Position = projectionMatrix * viewMatrix * vec4(vAt, 1.0);
  }
`;

const puffFragment = /* glsl */ `
  ${AIR}
  uniform sampler2D clouds, bed;
  uniform float time, side, bedBase, level;
  varying vec2 vUv;
  varying vec3 vAt, vPose;
  varying vec4 vPaint;
  varying float vSoft;

  void main() {
    // El humo y el resplandor se deshacen al llegar al suelo o al agua, en vez de cortarse.
    float above = (vAt.y - max(texture2D(bed, vAt.xz / side + 0.5).g + bedBase, level)) / vSoft;
    if (vPose.z > 1.5) {
      float d = min(length(vUv) * 2.0, 1.0);
      gl_FragColor = vec4(vPaint.rgb * (pow(1.0 - d, 2.4) * 0.55 + pow(1.0 - d, 9.0) * 0.9) * smoothstep(-0.05, 0.4, above) * vPaint.a * clearness(vAt), 0.0);
    } else if (vPose.z > 0.5) {
      // Llama: ancha abajo, en punta arriba y rota por jirones que suben.
      float v = vUv.y + 0.5, u = vUv.x * 2.0;
      float wisp = texture2D(clouds, vec2(u * 0.16 + vPose.y * 5.1, v * 0.30 - time * 0.42)).a * 0.6
                 + texture2D(clouds, vec2(u * 0.33 - vPose.y * 3.3, v * 0.62 - time * 0.83)).a * 0.4 - 0.5;
      float wide = 0.06 + 0.78 * smoothstep(0.0, 0.16, v) * pow(1.0 - v, 0.75);
      float heat = clamp(1.0 - abs(u + wisp * 1.5 * v) / wide, 0.0, 1.0) * smoothstep(1.0, 0.45, v + wisp * 1.3);
      gl_FragColor = vec4((vPaint.rgb * vec3(1.0, 0.62, 0.35) * pow(heat, 0.8) * 1.7 + vec3(1.0, 0.72, 0.30) * pow(heat, 2.2) * 2.6) * vPaint.a * clearness(vAt), 0.0);
    } else {
      vec2 p = vUv * 2.0;
      float d = length(p);
      if (d > 1.0) discard;
      // Cada bocanada mira a su trozo de la imagen de nubes, que se deshace poco a poco.
      float co = cos(vPose.x), si = sin(vPose.x);
      vec2 q = mat2(co, si, -si, co) * vUv;
      vec4 big = texture2D(clouds, q * 0.42 + vPose.y * vec2(7.3, 3.7) + time * 0.004);
      vec4 fine = texture2D(clouds, q * 1.10 + vPose.y * vec2(2.9, 9.1) - time * 0.007);
      float body = big.r * 0.5 + fine.r * 0.2 + fine.a * 0.3;
      // Las de la niebla se funden unas con otras: borde más suave y nada de bola.
      float flat_ = vPose.z * 4.0;
      float alpha = smoothstep(1.05, 0.25, d + (0.5 - body) * mix(1.5, 2.1, flat_)) * smoothstep(1.0, mix(0.75, 0.35, flat_), d) * smoothstep(0.0, 1.0, above) * vPaint.a;
      vec2 lean = mat2(co, -si, si, co) * ((big.gb - 0.5) * 2.2 + (fine.gb - 0.5) * 1.2);
      vec3 n = normalize(vec3(p * mix(0.85, 0.2, flat_) - lean, 0.8));
      vec3 world = normalize((vec4(n, 0.0) * viewMatrix).xyz);
      float lit = 0.5 + 0.5 * dot(world, toSun);
      vec3 c = vPaint.rgb * (sun * mix(0.16, 1.0, lit * lit) * mix(0.72, 1.05, body) + sky * (1.0 + 0.25 * world.y));
      gl_FragColor = vec4(through(c, vAt), alpha);
    }
    ${OUTPUT}
    // El humo tapa lo que hay detrás; el fuego solo suma.
    gl_FragColor.rgb *= vPose.z > 0.5 ? 1.0 : gl_FragColor.a;
  }
`;

const SQUARE = [-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0];

/** Todo lo que sale de un sitio y se mueve: humo, vapor, ceniza, fuego, niebla, cascadas, espuma, nubes ardientes y lluvia. */
export class Emitters {
  readonly shown: Mesh[] = [];
  /** Bultos invisibles que reciben el toque. */
  readonly touchable: Mesh[] = [];
  /** Hasta dónde llegan: metros desde el eje del disco y alturas. */
  readonly bounds = { reach: 0, low: Infinity, high: -Infinity };

  /** Lo que comparten las bocanadas de un emisor: se calcula una vez por imagen. */
  private readonly sources: { emitter: Full; slant: number; color: Color; seen: number }[] = [];
  private readonly puffs: { source: Emitters['sources'][number]; at: number; count: number; lane: number; own: number }[] = [];
  private readonly geometry = new InstancedBufferGeometry();
  private readonly order: number[] = [];
  private readonly away: Float32Array;
  private readonly made: Puff[];
  private readonly ashes: Ash[] = [];
  private readonly surges: Surge[] = [];
  private readonly rains: Rain[] = [];
  private readonly falls: Falls | null = null;
  private readonly fires: { emitter: Full; at: Vector3; own: number; away: number }[];
  private readonly color = new Color();

  constructor(
    emitters: Full[],
    private readonly shared: Uniforms,
  ) {
    emitters.forEach((emitter, n) => {
      const count = countOf(emitter);
      const source = { emitter, slant: 0, color: new Color(), seen: 1 };
      if (count) this.sources.push(source);
      for (let k = 0; k < count; k++) {
        this.puffs.push({ source, at: k, count, lane: (k + n * 0.37) / count, own: part(n * 0.618 + k * 0.381) });
      }
      this.reachOut(emitter);
      // Estos dos llegan a medio disco: con un bulto taparían al dedo todo lo que hay debajo.
      if (emitter.piece && emitter.kind !== 'surge' && emitter.kind !== 'rain') this.addBody(emitter);
      if (emitter.kind === 'ash') this.ashes.push(new Ash(emitter, shared));
      if (emitter.kind === 'surge') this.surges.push(new Surge(emitter, shared));
      if (emitter.kind === 'rain') this.rains.push(new Rain(emitter, shared));
    });
    const falls = emitters.filter(({ kind }) => kind === 'fall');
    if (falls.length) {
      this.falls = new Falls(falls, shared);
      this.shown.push(this.falls.mesh);
    }
    for (const { shown, body } of this.ashes) {
      this.shown.push(...shown);
      if (body) this.touchable.push(body);
    }
    this.shown.push(...[...this.surges, ...this.rains].map(({ mesh }) => mesh));

    this.fires = emitters
      .filter(({ kind, light }) => kind === 'fire' && light > 0)
      .map((emitter, n) => ({ emitter, at: new Vector3(emitter.at[0], emitter.at[1] + emitter.height * 0.6, emitter.at[2]), own: part(n * 0.618), away: 0 }));

    const total = this.puffs.length;
    this.away = new Float32Array(total);
    this.made = this.puffs.map(() => ({ x: 0, y: 0, z: 0, size: 1, tall: 1, turn: 0, alpha: 0, look: 0 }));
    this.order = this.puffs.map((_, i) => i);
    if (!total) return;
    this.geometry.setAttribute('position', new BufferAttribute(new Float32Array(SQUARE), 3));
    this.geometry.setIndex([0, 1, 2, 0, 2, 3]);
    for (const name of ['spot', 'paint', 'pose']) {
      this.geometry.setAttribute(name, new InstancedBufferAttribute(new Float32Array(total * 4), 4).setUsage(DynamicDrawUsage));
    }
    const mesh = new Mesh(
      this.geometry,
      new ShaderMaterial({
        vertexShader: puffVertex,
        fragmentShader: puffFragment,
        uniforms: shared,
        transparent: true,
        depthWrite: false,
        blending: CustomBlending,
        blendSrc: OneFactor,
        blendDst: OneMinusSrcAlphaFactor,
      }),
    );
    mesh.frustumCulled = false;
    mesh.renderOrder = 3;
    this.shown.push(mesh);
  }

  /** ¿Hay fuegos que alumbran? Si no, los demás materiales se ahorran esa cuenta. */
  get lights(): boolean {
    return this.fires.length > 0;
  }

  /** Coloca las bocanadas y las ordena de atrás adelante, para que se tapen como es debido. */
  update(time: number, eye: Vector3, ground: Ground) {
    for (const ash of this.ashes) ash.update(time, eye);
    for (const surge of this.surges) surge.update(time, eye, ground);
    for (const rain of this.rains) rain.update(this.look(rain.emitter), eye);
    this.falls?.update((emitter) => this.look(emitter));
    this.kindle(time, eye);
    if (!this.puffs.length) return;
    const { puffs, made, away, order } = this;
    for (const source of this.sources) {
      const [x, y, z] = source.emitter.at;
      source.slant = Math.abs(eye.y - y) / Math.max(1e-3, sqrt((eye.x - x) ** 2 + (eye.y - y) ** 2 + (eye.z - z) ** 2));
      const { color, seen } = this.look(source.emitter);
      source.color.copy(color);
      source.seen = seen;
    }
    for (let i = 0; i < puffs.length; i++) {
      const { source, at, count, lane, own } = puffs[i];
      const { x, y, z } = placePuff(source.emitter, at, count, lane, own, time, source.slant, made[i]);
      away[i] = sqrt((x - eye.x) ** 2 + (y - eye.y) ** 2 + (z - eye.z) ** 2);
    }
    order.sort((a, b) => away[b] - away[a]);
    const { spot, paint, pose } = this.geometry.attributes as Record<string, InstancedBufferAttribute>;
    for (let to = 0; to < order.length; to++) {
      const from = order[to];
      const { source: { color, seen }, own } = puffs[from];
      const { x, y, z, size, tall, turn, alpha, look } = made[from];
      // Al acercarse mucho se aclara: dentro de una nube no se ve nada.
      const close = look >= 1 ? 1 : smooth(0.25, 1.1, away[from] / size);
      spot.setXYZW(to, x, y, z, size);
      paint.setXYZW(to, color.r, color.g, color.b, Math.min(look >= 1 ? 4 : 0.96, alpha * seen * close));
      pose.setXYZW(to, turn, own, look, tall);
    }
    spot.needsUpdate = paint.needsUpdate = pose.needsUpdate = true;
  }

  /** Color y presencia de un emisor según se separe, se elija o no exista en ese momento. */
  private look({ kind, color, amount, piece, state: { supposed, tint, picked, shown } }: Full) {
    const split = this.shared.split.value as number;
    const apart = split * supposed.value;
    this.color.set(color).lerp(tint.value, Math.max(0.8 * apart, 0.5 * picked.value));
    // Lo que no es de ninguna pieza casi se quita al separar, para que no estorbe. Y el fuego, para que no destaque.
    const less = !piece ? 0.75 * split : (kind === 'fire' ? 0.8 : 0.45) * apart;
    return { color: this.color, seen: shown.value * (1 - less) * amount };
  }

  /** La pieza de la nube que tapa lo que hay a esos metros en ese rayo, si alguna lo tapa ahora. */
  hiding(ray: Ray, reach: number, ground: Ground): string | null {
    return this.surges.find((surge) => surge.hides(ray, reach, ground))?.emitter.piece ?? null;
  }

  dispose() {
    for (const mesh of [...this.shown, ...this.touchable]) {
      mesh.geometry.dispose();
      (mesh.material as ShaderMaterial).dispose();
    }
  }

  /** Los fuegos más cercanos a la cámara alumbran; el que deja de contar se apaga antes, sin salto. */
  private kindle(time: number, eye: Vector3) {
    if (!this.fires.length) return;
    for (const fire of this.fires) fire.away = fire.at.distanceTo(eye);
    this.fires.sort((a, b) => a.away - b.away);
    const limit = this.fires[FIRES]?.away ?? Infinity;
    const places = this.shared.fires.value as Vector4[];
    const glows = this.shared.fireLight.value as Color[];
    for (let i = 0; i < FIRES; i++) {
      const fire = this.fires[i];
      if (!fire) {
        glows[i].set(0);
        continue;
      }
      const { emitter, at, own } = fire;
      const { x, y, z } = at;
      const flicker = 1 + 0.12 * sin(time * 7.3 + own * 40) + 0.08 * sin(time * 13.1 + own * 71);
      const fade = limit === Infinity ? 1 : clamp((limit - fire.away) / (limit * 0.2), 0, 1);
      places[i].set(x, y, z, emitter.light);
      const { supposed, shown } = emitter.state;
      const apart = (this.shared.split.value as number) * supposed.value;
      glows[i].set(emitter.color).multiplyScalar(2.2 * emitter.amount * flicker * fade * shown.value * (1 - 0.8 * apart));
    }
  }

  private reachOut({ kind, at: [x, y, z], size, height, wind, spread }: Full) {
    const { bounds } = this;
    const drift = kind === 'mist' || kind === 'fire' || kind === 'rain' ? 0 : Math.hypot(...wind) * height;
    const wide = kind === 'mist' ? size * 1.2 : kind === 'ash' ? Math.max(size, spread * height * 1.15) : size;
    bounds.reach = Math.max(bounds.reach, Math.hypot(x, z) + drift + wide);
    // La lluvia acaba en su sitio: donde empieza está contra el viento.
    if (kind === 'rain') bounds.reach = Math.max(bounds.reach, Math.hypot(x - wind[0] * height, z + wind[1] * height) + wide);
    bounds.low = Math.min(bounds.low, kind === 'fall' ? y - height : kind === 'mist' ? y - height / 2 : y);
    bounds.high = Math.max(bounds.high, kind === 'fall' ? y : kind === 'mist' ? y + height / 2 : y + height * (kind === 'ash' ? 1.1 : 1));
  }

  private addBody({ kind, piece, at: [x, y, z], size, height, wind, spread }: Full) {
    const unseen = new MeshBasicMaterial({ visible: false });
    let body: Mesh;
    if (kind === 'mist') {
      body = new Mesh(new SphereGeometry(1, 16, 8), unseen);
      body.scale.set(size, Math.max(height * 0.6, size * 0.03), size);
      body.position.set(x, y, z);
    } else {
      const wide = { smoke: 0.12, steam: 0.18, ash: 0.12, fire: 0, spray: 0, fall: 0, surge: 0, rain: 0 }[kind] * height;
      const down = kind === 'fall';
      const top = kind === 'ash' ? spread * height * 0.7 : size * 0.6 + wide;
      body = new Mesh(new CylinderGeometry(top, size * 0.6, height, 10, 1), unseen);
      body.position.set(x + (wind[0] * height) / 3, y + (down ? -height / 2 : height / 2), z - (wind[1] * height) / 3);
    }
    body.userData = { piece, airy: true };
    body.updateMatrixWorld();
    this.touchable.push(body);
  }
}

/** Sitio para los fuegos en los materiales que alumbran. */
export const emptyFires = () => ({
  fires: { value: Array.from({ length: FIRES }, () => new Vector4(0, 0, 0, 1)) },
  fireLight: { value: Array.from({ length: FIRES }, () => new Color(0)) },
});
