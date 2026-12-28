import {
  BufferAttribute,
  BufferGeometry,
  Color,
  CylinderGeometry,
  DoubleSide,
  FrontSide,
  Mesh,
  MeshBasicMaterial,
  ShaderMaterial,
  Vector2,
  Vector3,
  Vector4,
  type ShaderMaterialParameters,
  type Side,
} from 'three';
import type { Full, Uniforms } from './emitters';
import { rayMesh } from './glow';
import { AIR } from './sky';

/** Dónde queda la nube de arriba y a qué altura entra la columna en ella, entre la altura total. */
const MIDDLE = 0.8;
/** Cuántas veces da la vuelta la imagen de nubes alrededor de la columna. */
const TURNS = 2;
/** Segundos que dura un rayo, con su repetición, y los que se puede tocar donde cayó. */
const STRIKE = 0.42;
const LINGER = 2;

const vertex = /* glsl */ `
  attribute vec3 skin; // vuelta, largo recorrido y radio
  attribute vec2 lean; // hacia dónde mira la superficie: hacia fuera y hacia arriba
  uniform sampler2D clouds;
  uniform float time, tall, cell;
  uniform vec3 foot;
  uniform vec2 wind;
  varying vec3 vAt, vOut;
  varying vec3 vSkin;
  varying vec2 vFlat;
  varying float vUp;

  void main() {
    float around = length(position.xz);
    vec2 way = around > 0.0 ? position.xz / around : vec2(0.0);
    vOut = normalize(vec3(way.x * lean.x, lean.y, way.y * lean.x));
    vUp = position.y / tall;
    vSkin = skin;
    vFlat = position.xz / cell;
    #ifdef TOP
      // La nube de arriba se ensancha sin parar: dos copias se relevan para que no se note la vuelta.
      float a = fract(time / 56.0), b = fract(time / 56.0 + 0.5);
      vec2 pa = vFlat * (1.0 - 0.3 * a), pb = vFlat * (1.0 - 0.3 * b) + 0.37, side = vec2(skin.x, skin.y - time * 0.006);
      float relay = abs(1.0 - 2.0 * a), level = smoothstep(0.35, 0.75, abs(lean.y));
      float bump = mix(textureLod(clouds, side, 3.0).r, mix(textureLod(clouds, pa, 3.0).r, textureLod(clouds, pb, 3.0).r, relay), level);
      float small = mix(textureLod(clouds, side * vec2(3.0, 2.7), 3.0).r, mix(textureLod(clouds, pa * 2.7, 3.0).r, textureLod(clouds, pb * 2.7, 3.0).r, relay), level);
      float size = cell * 0.24;
      small = mix(0.55, small, 0.3);
    #else
      vec2 p = vec2(skin.x, skin.y - time * 0.034);
      float bump = textureLod(clouds, p, 3.0).r;
      float small = textureLod(clouds, p * vec2(3.0, 2.7) + vec2(0.0, time * 0.012), 3.0).r;
      float size = skin.z * 0.62;
    #endif
    vec3 at = position + vOut * (bump - 0.55 + 0.32 * (small - 0.55)) * size;
    // El viento la dobla cada vez más y estira la nube de arriba hacia ese lado.
    float up = clamp(at.y / tall, 0.0, 1.0);
    #ifdef TOP
      float down = max(dot(at.xz, wind) / max(length(wind), 0.001), 0.0);
      at.xz += normalize(wind + 0.0001) * down * min(length(wind), 1.5) * 0.7;
      up = mix(up, ${MIDDLE.toFixed(2)}, 0.8);
    #endif
    at.xz += wind * tall * pow(up, 1.8);
    vAt = foot + at;
    gl_Position = projectionMatrix * viewMatrix * vec4(vAt, 1.0);
  }
`;

const fragment = /* glsl */ `
  ${AIR}
  uniform sampler2D clouds;
  uniform vec3 tint, hue;
  uniform float time, tall, cell, split, supposed, picked, shown, wide;
  uniform vec3 foot;
  uniform vec2 wind;
  uniform vec4 flash; // dónde cayó el último rayo y cuánto brilla
  varying vec3 vAt, vOut;
  varying vec3 vSkin;
  varying vec2 vFlat;
  varying float vUp;

  void main() {
    // Tres tamaños de bulto: el grande ya mueve la superficie, los otros solo le cambian la luz.
    vec4 big, mid, fine;
    vec3 east, north; // hacia dónde crecen las dos coordenadas de la imagen
    #ifdef TOP
      float a = fract(time / 56.0), b = fract(time / 56.0 + 0.5), relay = abs(1.0 - 2.0 * a);
      vec2 pa = vFlat * (1.0 - 0.3 * a), pb = vFlat * (1.0 - 0.3 * b) + 0.37;
      big = mix(texture2D(clouds, pa), texture2D(clouds, pb), relay);
      mid = mix(texture2D(clouds, pa * 2.7), texture2D(clouds, pb * 2.7), relay);
      fine = mix(texture2D(clouds, pa * 7.1), texture2D(clouds, pb * 7.1), relay);
      east = vec3(1.0, 0.0, 0.0);
      north = vec3(0.0, 0.0, 1.0);
      float flat_ = smoothstep(0.35, 0.75, abs(normalize(vOut).y));
      if (flat_ < 1.0) {
        vec2 p = vSkin.xy - vec2(0.0, time * 0.006);
        big = mix(texture2D(clouds, p), big, flat_);
        mid = mix(texture2D(clouds, p * vec2(3.0, 2.7)), mid, flat_);
        fine = mix(texture2D(clouds, p * vec2(7.0, 7.1)), fine, flat_);
        east = normalize(mix(vec3(-vOut.z, 0.0, vOut.x), east, flat_));
        north = normalize(mix(vec3(0.0, 1.0, 0.0), north, flat_));
      }
    #else
      vec2 p = vSkin.xy - vec2(0.0, time * 0.034);
      big = texture2D(clouds, p);
      mid = texture2D(clouds, p * vec2(3.0, 2.7) + vec2(0.0, time * 0.012));
      fine = texture2D(clouds, p * vec2(7.0, 7.1) + vec2(0.0, time * 0.03));
      east = normalize(vec3(-vOut.z, 0.0, vOut.x));
      north = normalize(cross(east, vOut));
      north *= sign(north.y);
    #endif
    #ifdef TOP
      vec2 slope = (big.gb - 0.5) * 4.6 + (mid.gb - 0.5) * 3.0 + (fine.gb - 0.5) * 1.8;
    #else
      vec2 slope = (big.gb - 0.5) * 7.0 + (mid.gb - 0.5) * 5.0 + (fine.gb - 0.5) * 3.2;
    #endif
    vec3 n = normalize(normalize(vOut) - east * slope.x - north * slope.y);
    vec3 v = normalize(cameraPosition - vAt);

    float hollow = big.r * 0.45 + mid.r * 0.33 + fine.r * 0.22;
    float open = smoothstep(0.22, 0.78, hollow); // en las grietas entra poca luz
    // La nube de arriba le quita el sol a la columna.
    float shade = 1.0;
    float rise = foot.y + tall * ${MIDDLE.toFixed(2)} - vAt.y;
    if (rise > 0.0 && wide > 0.0) {
      vec2 hit = vAt.xz + toSun.xz / max(toSun.y, 0.05) * rise - foot.xz - wind * tall * ${(MIDDLE ** 1.8).toFixed(3)};
      shade = mix(0.22, 1.0, smoothstep(0.75, 1.15, length(hit) / wide));
      shade = mix(1.0, shade, smoothstep(0.0, 0.04 * tall, rise));
    }
    float facing = dot(n, toSun);
    float broad = smoothstep(-0.35, 0.65, dot(normalize(vOut), toSun)); // el lado entero que mira al sol
    vec3 light = sun * shade * (0.95 * max(facing, 0.0) * mix(0.35, 1.0, broad) + 0.10 * broad) * mix(0.36, 1.08, open);
    light += sky * mix(0.25, 1.25, open) * (0.8 + 0.4 * n.y);
    vec3 c = hue * mix(0.62, 1.12, smoothstep(0.0, 0.75, vUp)) * light;
    // Un rayo alumbra la ceniza por dentro.
    float near = distance(vAt, flash.xyz) / (0.10 * tall);
    c += vec3(0.60, 0.55, 1.0) * flash.w * exp(-near * near) * mix(0.15, 0.75, open);

    float grey_ = dot(c, vec3(0.3, 0.59, 0.11));
    c = mix(c, tint * (0.08 + 0.9 * sqrt(grey_)), 0.8 * split * supposed);
    c = mix(c, tint * (0.12 + 1.1 * grey_), 0.45 * picked);
    // El borde se deshilacha en vez de cortarse.
    float rim = abs(dot(normalize(vOut), v));
    float alpha = smoothstep(0.03, 0.30, rim + (hollow - 0.5) * 0.5) * shown;
    if (alpha < 0.02) discard;
    #ifdef GLASS
      // Desde arriba deja ver el disco que quedaría debajo. La columna, solo a plomo: de lado apenas estorba.
      #ifdef TOP
        vec2 below = vAt.xz - v.xz * (vAt.y - foot.y) / max(v.y, 0.001);
        alpha *= mix(mix(1.0, 0.3, smoothstep(0.5, 0.9, v.y)), 0.08, smoothstep(1.3, 0.9, length(below) / radius));
      #else
        alpha *= mix(1.0, 0.12, smoothstep(0.84, 0.95, v.y));
      #endif
    #endif
    gl_FragColor = vec4(through(c, vAt), alpha);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

type Ring = [radius: number, height: number];

/** Superficie de revolución. `along` dice cuánto avanza la imagen de nubes a lo largo del perfil. */
function turnOnLathe(profile: Ring[], sides: number, turns: number, along: (from: Ring, to: Ring) => number): BufferGeometry {
  const position: number[] = [];
  const skin: number[] = [];
  const lean: number[] = [];
  const index: number[] = [];
  let run = 0;
  profile.forEach(([radius, height], i) => {
    const [before, after] = [profile[Math.max(0, i - 1)], profile[Math.min(profile.length - 1, i + 1)]];
    const [dr, dy] = [after[0] - before[0], after[1] - before[1]];
    const size = Math.hypot(dr, dy) || 1;
    if (i) run += along(profile[i - 1], profile[i]);
    for (let k = 0; k <= sides; k++) {
      const angle = (2 * Math.PI * k) / sides;
      position.push(Math.cos(angle) * radius, height, Math.sin(angle) * radius);
      skin.push((turns * k) / sides, run, radius);
      lean.push(dy / size, -dr / size);
      if (i && k < sides) {
        const at = i * (sides + 1) + k;
        index.push(at - sides - 1, at, at + 1, at - sides - 1, at + 1, at - sides);
      }
    }
  });
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  geometry.setAttribute('skin', new BufferAttribute(new Float32Array(skin), 3));
  geometry.setAttribute('lean', new BufferAttribute(new Float32Array(lean), 2));
  return geometry.setIndex(index);
}

const steps = (count: number) => Array.from({ length: count + 1 }, (_, i) => i / count);
const random = (n: number) => {
  const value = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return value - Math.floor(value);
};

/** La columna, de abajo arriba. Sin nube encima, se cierra en una cabeza redonda. */
export function columnProfile(size: number, height: number, spread: number): Ring[] {
  const top = spread > 0 ? MIDDLE : 0.98;
  return steps(150).map((t) => {
    const up = t * top;
    const wide = size * 0.5 * (1 + 0.5 * up) + height * 0.125 * up ** 1.15;
    const closed = spread > 0 ? 1 + 0.9 * Math.max(0, (t - 0.86) / 0.14) ** 2 : Math.sqrt(Math.max(0, 1 - Math.max(0, (t - 0.8) / 0.2) ** 2));
    return [Math.max(wide * closed, height * 0.002), up * height];
  });
}

/** La nube de arriba: plana por debajo, abombada en el centro y fina en el borde. */
export function crownProfile(height: number, spread: number): Ring[] {
  const wide = spread * height;
  return steps(96).map((t) => {
    const angle = Math.PI * (t - 0.5);
    const out = Math.cos(angle) ** 0.75;
    const thick = angle < 0 ? 0.05 : 0.055 + 0.13 * (1 - out) ** 1.4;
    return [wide * out, height * (MIDDLE + Math.sin(angle) * thick)];
  });
}

/** Columna de ceniza de un volcán. Son dos superficies con bultos que suben, no miles de bocanadas. */
export class Ash {
  readonly shown: Mesh[] = [];
  private readonly flash = { value: new Vector4(0, 0, 0, 0) };
  private readonly power = { value: 0 };
  private readonly seed = { value: 0 };
  private readonly bolt: Mesh | null = null;
  /** Bulto invisible que recibe el toque de los rayos, si son de otra pieza. */
  readonly body: Mesh | null = null;
  private readonly ends = [new Vector3(), new Vector3()] as const;
  /** Cada superficie va dos veces: la maciza, y la que deja ver el disco, para cuando la cámara está por encima. */
  private readonly clouds: Mesh[] = [];
  private readonly glasses: Mesh[] = [];

  constructor(
    private readonly emitter: Full,
    private readonly shared: Uniforms,
  ) {
    const { at, size, height, wind, spread, color, bolts, boltsPiece, amount } = emitter;
    const { supposed, tint, picked, shown } = emitter.state;
    const uniforms = {
      ...shared,
      supposed,
      tint,
      picked,
      shown,
      foot: { value: new Vector3(...at) },
      tall: { value: height },
      cell: { value: height * 0.42 },
      wide: { value: spread * height },
      wind: { value: new Vector2(wind[0], -wind[1]) },
      hue: { value: new Color(color).multiplyScalar(amount) },
      flash: this.flash,
    };
    const add = (geometry: BufferGeometry, side: Side, defines = {}) => {
      const make = (more: ShaderMaterialParameters) => {
        const mesh = new Mesh(geometry, new ShaderMaterial({ vertexShader: vertex, fragmentShader: fragment, uniforms, defines, ...more }));
        mesh.frustumCulled = false;
        this.shown.push(mesh);
        return mesh;
      };
      this.clouds.push(make({ side: DoubleSide, alphaToCoverage: true }));
      const glass = make({ side, transparent: true, defines: { ...defines, GLASS: '' } });
      // Es lo que está más cerca: se dibuja encima de todo.
      glass.renderOrder = 5 + this.glasses.length;
      this.glasses.push(glass);
    };
    // Los bultos crecen con la columna, como en las de verdad: el avance se mide en vueltas, no en metros.
    const round = TURNS / (2 * Math.PI);
    add(turnOnLathe(columnProfile(size, height, spread), 120, TURNS, (a, b) => (Math.hypot(b[0] - a[0], b[1] - a[1]) * round) / ((a[0] + b[0]) / 2)), DoubleSide);
    if (spread > 0) {
      const cell = height * 0.42;
      const turns = Math.max(1, Math.round((2 * Math.PI * spread * height) / cell));
      add(turnOnLathe(crownProfile(height, spread), 160, turns, (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]) / cell), FrontSide, { TOP: '' });
    }
    if (bolts > 0) {
      const { supposed, tint, picked, shown } = emitter.boltsState;
      const more = { ...uniforms, supposed, tint, picked, shown, power: this.power, seedOf: this.seed };
      this.bolt = rayMesh(this.ends[0], this.ends[1], height * 0.0022, 0, '#a99cff', more, height / 600, 72);
      this.shown.push(this.bolt);
      if (!boltsPiece) return;
      this.body = new Mesh(new CylinderGeometry(height * 0.02, height * 0.02, 1, 6), new MeshBasicMaterial({ visible: false }));
      this.body.userData = { piece: boltsPiece };
    }
  }

  /** Los rayos: siempre del lado que se ve, y nunca más de dos destellos seguidos. */
  update(time: number, eye: Vector3) {
    const { bolt, body, emitter } = this;
    const here = emitter.state.shown.value > 0;
    // Desde dentro de la nube de arriba tampoco se ve: solo tiene cara por fuera.
    const above = eye.y > emitter.at[1] + emitter.height * (MIDDLE - 0.07);
    for (const cloud of this.clouds) cloud.visible = here && !above;
    for (const glass of this.glasses) glass.visible = here && above;
    if (!bolt) return;
    // Al separar, los supuestos se apagan.
    const { supposed, shown } = emitter.boltsState;
    const strength = shown.value * (1 - (this.shared.split.value as number) * supposed.value);
    // Un destello cada tres segundos como mucho: más podría hacer daño a quien tiene epilepsia.
    const every = Math.max(3, 60 / emitter.bolts);
    const turn = Math.floor(time / every);
    const since = time - (turn + 0.25 + 0.6 * random(turn)) * every;
    bolt.visible = strength > 0 && since >= 0 && since < STRIKE;
    // Dura menos de lo que se tarda en llevar el dedo.
    if (body) body.visible = strength > 0.5 && since >= 0 && since < LINGER;
    if (!bolt.visible) {
      this.flash.value.w = this.power.value = 0;
      return;
    }
    const pulse = strength * (Math.exp(-since * 11) + (since > 0.17 ? 0.8 * Math.exp(-(since - 0.17) * 13) : 0));
    this.power.value = pulse * 1.6;
    if (this.seed.value !== turn + 1) {
      this.seed.value = turn + 1;
      const { at, size, height, wind } = emitter;
      const [low, high] = [0.12 + 0.3 * random(turn + 0.3), 0.2 + 0.2 * random(turn + 0.7)];
      const facing = Math.atan2(eye.z - at[2], eye.x - at[0]) + (random(turn + 0.5) - 0.5) * 2;
      this.ends.forEach((end, i) => {
        const up = low + i * high;
        const angle = facing + i * (random(turn + 0.9) - 0.5) * 0.8;
        const out = (size * 0.5 * (1 + 0.5 * up) + height * 0.125 * up ** 1.15) * 1.5;
        const bend = height * up ** 1.8;
        end.set(at[0] + Math.cos(angle) * out + wind[0] * bend, at[1] + up * height, at[2] + Math.sin(angle) * out - wind[1] * bend);
      });
      if (body) {
        const way = this.ends[1].clone().sub(this.ends[0]);
        body.scale.y = way.length();
        body.position.copy(this.ends[0]).addScaledVector(way, 0.5);
        body.quaternion.setFromUnitVectors(new Vector3(0, 1, 0), way.normalize());
        body.updateMatrixWorld();
      }
    }
    const { value } = this.flash;
    const [a, b] = this.ends;
    value.set((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2, pulse * 2.4);
  }
}
