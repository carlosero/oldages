import { BufferAttribute, BufferGeometry, Color, FrontSide, Mesh, ShaderMaterial, Vector3, Vector4, type Ray } from 'three';
import type { Full, Uniforms } from './emitters';
import { AIR } from './sky';

const RINGS = 44;
/** Vértices alrededor, para una vuelta entera. */
const SIDES = 200;
/** Por dónde va la primera, de 0 a 1: con el movimiento apagado se queda ahí. */
const START = 0.42;

/** El frente no es un círculo: unas lenguas llegan más lejos que otras, y cada nube tiene las suyas. */
const LOBES = /* glsl */ `
  float lobe(float angle, float own) { return 0.86 + 0.09 * sin(angle * 3.0 + own) + 0.05 * sin(angle * 7.0 + own * 2.3); }
`;
const lobe = (angle: number, own: number) => 0.86 + 0.09 * Math.sin(angle * 3 + own) + 0.05 * Math.sin(angle * 7 + own * 2.3);

const vertex = /* glsl */ `
  ${LOBES}
  attribute vec3 place; // rumbo, de la cola al frente, y cuánto corre por ese lado
  uniform sampler2D clouds, bed;
  uniform float side, bedBase, level, tall, cells, own, blur;
  uniform vec3 foot;
  uniform vec4 run; // radio del frente, dónde va la cola entre ese radio, grosor y desgaste
  varying vec3 vAt, vOut;
  varying vec2 vSkin, vWay;
  varying float vWear;

  /** Lo redondo del morro, de 0 en la punta a 1, a esos metros por detrás del frente. Lo mismo que «thick», más abajo en este archivo. */
  float round_(float ahead) {
    float nose = 1.0 - clamp(ahead / (tall * 1.3), 0.0, 1.0);
    return sqrt(1.0 - nose * nose);
  }

  /** Grosor según los metros que faltan para el frente y los que hay desde la cola: alto en el morro y cada vez más bajo. */
  float thick(float ahead, float behind) {
    return tall * round_(ahead) * mix(0.34, 1.0, exp(-max(ahead, 0.0) / (tall * 3.5))) * smoothstep(0.0, tall * 5.0, behind);
  }

  void main() {
    vec2 way = vec2(sin(place.x), -cos(place.x));
    float front = run.x * lobe(place.x, own) * place.z;
    float tail = front * run.y;
    float r = mix(tail, front, place.y);
    float ahead = front - r, behind = r - tail + tall * 6.0 * (1.0 - smoothstep(0.0, 0.15, run.y)), e = tall * 0.2;
    float h = thick(ahead, behind) * run.z;
    float slope = (thick(ahead - e, behind + e) - thick(ahead + e, behind - e)) * run.z / (2.0 * e);
    vOut = normalize(vec3(-way.x * slope, 1.0, -way.y * slope));
    vWay = way;
    // La imagen crece con la nube: los bultos se hinchan mientras avanza, en vez de resbalar. En el morro
    // sigue la superficie hacia abajo, y así no se estira.
    vSkin = vec2(place.x, log(max(r, 1.0) / run.x) + tall * run.z * (1.0 - round_(ahead)) / max(r, tall)) * cells / 6.28318;
    vec4 big = textureLod(clouds, vSkin, 2.0), small = textureLod(clouds, vSkin * vec2(3.0, 2.7), 2.0);
    vec2 at = foot.xz + way * (r + h * (1.1 * (big.r - 0.55) + 0.3 * (small.r - 0.5)));
    // Pasa por encima de los cortados y se pega al mar: el suelo que sigue es uno alisado.
    vec2 uv = at / side + 0.5;
    float ground = max(max(texture2D(bed, uv).r, textureLod(bed, uv, blur).r) + bedBase, level);
    vAt = vec3(at.x, ground + h * (0.5 + 0.95 * big.r * mix(0.85, 1.15, small.r)), at.y);
    vWear = max(run.w, 1.0 - smoothstep(0.0, tall * 6.0, behind));
    gl_Position = projectionMatrix * viewMatrix * vec4(vAt, 1.0);
  }
`;

const fragment = /* glsl */ `
  ${AIR}
  uniform sampler2D clouds, bed;
  uniform vec3 tint, hue;
  uniform float time, side, bedBase, level, tall, split, supposed, picked, shown, dense, inside;
  varying vec3 vAt, vOut;
  varying vec2 vSkin, vWay;
  varying float vWear;

  void main() {
    vec4 big = texture2D(clouds, vSkin);
    vec4 mid = texture2D(clouds, vSkin * vec2(3.0, 2.7) - vec2(0.0, time * 0.02));
    vec4 fine = texture2D(clouds, vSkin * vec2(7.0, 7.1) - vec2(0.0, time * 0.05));
    float hollow = big.r * 0.52 + mid.r * 0.30 + fine.r * 0.18;
    // Hacia dónde crecen las dos coordenadas de la imagen: alrededor del volcán y hacia fuera.
    vec3 up = normalize(vOut), east = normalize(vec3(-vWay.y, 0.0, vWay.x)), north = normalize(cross(up, east));
    vec2 slope = (big.gb - 0.5) * 5.0 + (mid.gb - 0.5) * 3.0 + (fine.gb - 0.5) * 1.6;
    vec3 n = normalize(up - east * slope.x - north * slope.y);
    vec3 v = normalize(cameraPosition - vAt);

    float open = smoothstep(0.22, 0.78, hollow); // en las grietas entra poca luz
    float broad = smoothstep(-0.35, 0.65, dot(up, toSun));
    vec3 light = sun * (0.95 * max(dot(n, toSun), 0.0) * mix(0.35, 1.0, broad) + 0.12 * broad) * mix(0.36, 1.08, open);
    light += sky * mix(0.3, 1.25, open) * (0.8 + 0.4 * n.y);
    vec3 c = hue * light;
    float grey_ = dot(c, vec3(0.3, 0.59, 0.11));
    c = mix(c, tint * (0.08 + 0.9 * sqrt(grey_)), 0.8 * split * supposed);
    c = mix(c, tint * (0.12 + 1.1 * grey_), 0.45 * picked);

    // Se deshilacha en los bordes y contra el suelo, y al final se deshace a jirones.
    float over = (vAt.y - max(texture2D(bed, vAt.xz / side + 0.5).r + bedBase, level)) / tall;
    float rim = abs(dot(up, v));
    float left = (hollow - 0.45) * 0.9 + dense - vWear * (dense + 0.55);
    float alpha = smoothstep(0.0, 0.22, left) * smoothstep(0.0, 0.10, over + (hollow - 0.5) * 0.08) * smoothstep(0.02, 0.28, rim + (hollow - 0.5) * 0.5) * shown;
    // Pegada a la cámara no dejaría ver nada: se aclara al acercarse, y desde dentro no está.
    alpha *= smoothstep(0.1, 0.7, distance(vAt, cameraPosition) / tall + (hollow - 0.5) * 0.3) * (1.0 - inside);
    if (alpha < 0.02) discard;
    gl_FragColor = vec4(through(c, vAt), alpha);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

const { floor, hypot, min, PI } = Math;
const smooth = (a: number, b: number, value: number) => {
  const t = min(1, Math.max(0, (value - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
const radians = PI / 180;

/** Cómo va la nube en ese momento: radio del frente, dónde está su cola entre ese radio, cuánto abulta y lo deshecha que está. */
export function runOf({ size, height, every }: Pick<Full, 'size' | 'height' | 'every'>, time: number) {
  const turn = time / every + START;
  const age = turn - floor(turn);
  // Sale deprisa y se va frenando.
  const front = size * (0.05 + 0.95 * (1 - (1 - min(1, age / 0.9)) ** 2));
  return { turn: floor(turn), front, tail: 0.55 * smooth(0.25, 1, age), bulk: min(1, front / (height * 4)), wear: smooth(0.68, 1, age) };
}

/** Grosor de la nube, como en el sombreador: `ahead`, metros que faltan hasta el frente; `behind`, los que hay desde la cola. */
function thick(tall: number, ahead: number, behind: number): number {
  if (ahead < 0) return 0;
  const nose = 1 - min(1, ahead / (tall * 1.3));
  return tall * Math.sqrt(1 - nose * nose) * (0.34 + 0.66 * Math.exp(-ahead / (tall * 3.5))) * smooth(0, tall * 5, behind);
}

/** Cuánto corre hacia ese rumbo, en radianes: todo dentro del arco y nada al llegar a sus bordes. */
export function sideOf([from, to]: [number, number], angle: number): number {
  const span = (to - from + 360) % 360 || 360;
  if (span === 360) return 1;
  const into = (((angle / radians - from) % 360) + 360) % 360;
  return into > span ? 0 : Math.sqrt(smooth(0, min(20, span / 3), min(into, span - into)));
}

/** Alto del suelo o del agua en ese sitio. */
export type Ground = (x: number, z: number) => number;

/** Nube ardiente: baja del volcán pegada al suelo y al mar, se abre y se deshace. Es una sola superficie con bultos. */
export class Surge {
  readonly mesh: Mesh;
  private readonly run = { value: new Vector4() };
  private readonly own = { value: 0 };
  /** Uno con la cámara dentro de la nube; se acerca a uno al llegar a ella. */
  private readonly inside = { value: 0 };
  private readonly step = new Vector3();

  constructor(
    readonly emitter: Full,
    shared: Uniforms,
  ) {
    const { at, size, height, color, amount, arc, state } = emitter;
    const [from, to] = arc;
    const span = (to - from + 360) % 360 || 360;
    const sides = Math.ceil((SIDES * span) / 360);
    const place: number[] = [];
    const index: number[] = [];
    for (let i = 0; i <= RINGS; i++) {
      // Más juntos hacia el frente, que es redondo.
      const along = 1 - (1 - i / RINGS) ** 1.8;
      for (let k = 0; k <= sides; k++) {
        const angle = (from + (span * k) / sides) * radians;
        place.push(angle, along, sideOf(arc, angle));
        const n = i * (sides + 1) + k;
        if (i && k < sides) index.push(n - sides - 1, n + 1, n, n - sides - 1, n - sides, n + 1);
      }
    }
    const geometry = new BufferGeometry();
    const spots = new BufferAttribute(new Float32Array(place), 3);
    geometry.setAttribute('place', spots);
    // La página cuenta los triángulos por «position».
    geometry.setAttribute('position', spots);
    geometry.setIndex(index);
    const { supposed, tint, picked, shown } = state;
    const material = new ShaderMaterial({
      vertexShader: vertex,
      fragmentShader: fragment,
      uniforms: {
        ...shared, supposed, tint, picked, shown,
        foot: { value: new Vector3(...at) },
        tall: { value: height },
        cells: { value: Math.max(3, Math.round((0.62 * size) / height)) },
        blur: { value: Math.max(0, Math.log2((height * 1.5) / ((shared.side.value as number) / 1024))) },
        hue: { value: new Color(color) },
        dense: { value: 0.3 * amount },
        run: this.run,
        own: this.own,
        inside: this.inside,
      },
      side: FrontSide,
      alphaToCoverage: true,
    });
    this.mesh = new Mesh(geometry, material);
    this.mesh.frustumCulled = false;
  }

  update(time: number, eye: Vector3, ground: Ground) {
    const { turn, front, tail, bulk, wear } = runOf(this.emitter, time);
    this.run.value.set(front, tail, bulk, wear);
    this.own.value = turn * 2.4;
    this.inside.value = smooth(-this.emitter.height, 0, this.depth(eye, ground));
    this.mesh.visible = this.emitter.state.shown.value > 0 && this.inside.value < 1;
  }

  /** Metros que ese punto está metido en la nube, por donde menos. Fuera de ella, los que le faltan, en negativo. */
  private depth({ x, y, z }: Vector3, ground: Ground): number {
    const { x: front, y: tail, z: bulk } = this.run.value;
    const { at, height, arc } = this.emitter;
    const angle = Math.atan2(x - at[0], at[2] - z);
    const edge = front * lobe(angle, this.own.value) * sideOf(arc, angle);
    const r = hypot(x - at[0], z - at[2]);
    const behind = r - edge * tail + height * 5 * (1 - smooth(0, 0.15, tail));
    return min(edge - r, behind, ground(x, z) + thick(height, edge - r, behind) * bulk - y);
  }

  /** ¿Atraviesa ese rayo la nube antes de recorrer esos metros? */
  hides(ray: Ray, reach: number, ground: Ground): boolean {
    if (!this.mesh.visible || this.inside.value > 0.5 || this.run.value.w > 0.7) return false;
    for (let i = 1; i <= 60; i++) if (this.depth(ray.at((reach * i) / 60, this.step), ground) > 0) return true;
    return false;
  }
}
