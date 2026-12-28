import { AdditiveBlending, BufferAttribute, BufferGeometry, Color, Mesh, Points, ShaderMaterial, type IUniform, type Vector4 } from 'three';

type Triple = readonly [number, number, number];
type Uniforms = Record<string, IUniform>;

/** Fondo de la página. De lejos y desde arriba, la maqueta flota en él. */
export const BACKDROP = '#070a0c';
/** Cuánto se aclara el dibujo antes de pasarlo a la pantalla. */
export const EXPOSURE = 1.08;

/** Colores del cielo, metros a los que el terreno se pierde en el horizonte y cuántas estrellas hay, de 0 a 1. */
export interface Air {
  zenith: Triple;
  horizon: Triple;
  haze: number;
  stars: number;
}

export interface Light {
  /** Grados del sol sobre el horizonte. */
  height: number;
  sun: Triple;
  sky: Triple;
  air?: Partial<Air>;
}

/** A cuántas veces el radio del disco se pierde el terreno si la maqueta no dice otra cosa. */
const CLEAR = 4.5;

const clamp = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value));
const smooth = (a: number, b: number, value: number) => {
  const t = clamp((value - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
const greyOf = ([r, g, b]: Triple) => 0.3 * r + 0.59 * g + 0.11 * b;
const each = (make: (i: 0 | 1 | 2) => number): Triple => [make(0), make(1), make(2)];
/** El mismo color, con esa claridad. */
const lit = (color: Triple, grey: number) => each((i) => (color[i] * grey) / Math.max(greyOf(color), 1e-6));

/** La luz que llega al suelo. Es parecida en todas las maquetas de día, esté el sol alto o bajo. */
export const onGround = ({ height, sun, sky }: Light) => greyOf(sun) * Math.sin((height * Math.PI) / 180) + greyOf(sky);

/** El resplandor alrededor del sol: su color, y tan claro como lo que alumbra. */
export const glareOf = (light: Light) => lit(light.sun, onGround(light));

/**
 * El aire de una maqueta. Lo que no diga sale de su luz: arriba, el color del cielo más vivo; en el
 * horizonte, casi blanco, el del cielo y el del sol a medias. Con luz de luna, poca y azul, es de noche.
 */
export function airOf(light: Light, radius: number): Air {
  const { sun, sky, air = {} } = light;
  const ground = onGround(light);
  const night = sun[2] > sun[0] ? smooth(0.45, 0.32, ground) : 0;
  const [cool, warm] = [lit(sky, 1), lit(sun, 1)];
  const day = {
    zenith: lit(each((i) => Math.max(0.1, cool[i] * 2.6 - 1.6)), ground * 0.21),
    horizon: each((i) => (cool[i] * 0.45 + warm[i] * 0.55) * ground * 0.75),
  };
  const dark = { zenith: each((i) => sky[i] * 0.11), horizon: each((i) => sky[i] * 0.46) };
  return {
    zenith: each((i) => day.zenith[i] * (1 - night) + dark.zenith[i] * night),
    horizon: each((i) => day.horizon[i] * (1 - night) + dark.horizon[i] * night),
    haze: radius * CLEAR,
    stars: night,
    ...air,
  };
}

/**
 * Cuánto cielo hay, de 0 a 1. De lejos y desde arriba no hay ninguno; aparece poco a poco al bajar y
 * acercarse. `tilt` son los grados que se mira hacia abajo y `distance`, la distancia a lo que se mira entre el radio.
 */
export function presenceOf(tilt: number, distance: number): number {
  return smooth(30, 11, tilt) * smooth(1.15, 0.4, distance);
}

/** El color que, después de pasar por la pantalla, queda como `shown`. Solo vale para tonos oscuros. */
function beforeTone(shown: Color): Color {
  // NeutralToneMapping le quita a los tres canales casi todo el más bajo.
  const low = Math.min(shown.r, shown.g, shown.b);
  const from = Math.sqrt(low / 6.25);
  return new Color(shown.r + from - low, shown.g + from - low, shown.b + from - low).multiplyScalar(1 / EXPOSURE);
}

/**
 * Cielo y bruma para cualquier sombreador de la maqueta. Declara también el sol y el radio del disco.
 * Con `air` a cero no cuesta nada: ni se calcula. La lluvia solo se compila donde llueve.
 */
export const AIR = /* glsl */ `
  uniform vec3 toSun, sun, sky;
  uniform float radius;          // del disco, en metros
  uniform float air;             // cuánto cielo hay ahora: 0 de lejos y desde arriba, 1 a ras de suelo
  uniform vec3 zenith, horizon, glare;
  uniform float haze;            // metros a los que el terreno se pierde en el horizonte
  uniform float lens;            // en una pantalla estrecha se mira desde más lejos: cuántas veces menos
  uniform float soil;            // altura media del suelo

  /** El cielo en esa dirección. Del horizonte al cenit se apaga antes el rojo que el azul, y hacia el sol todo es más claro. */
  vec3 heaven(vec3 way) {
    float near = dot(way, toSun);
    float side = 0.5 + 0.5 * near;
    return mix(zenith, horizon, exp(-vec3(4.6, 3.1, 1.6) * max(way.y, 0.0))) * mix(0.82, 1.2, side * side) + glare * 0.16 * pow(max(near, 0.0), 6.0);
  }

  /**
   * Cuánta bruma hay hasta algo que está a \`far\` metros de la cámara, a \`off\` del centro y a \`up\` del suelo.
   * Hacia el borde del disco se espesa, por limpio que sea el aire, para que no se vea dónde acaba. Es
   * bruma baja: una torre que esté junto al borde asoma por encima.
   */
  float murk(float far, float off, float up) {
    far *= lens;
    float rim = smoothstep(0.7, 1.0, off / radius) * smoothstep(0.25, 1.0, far / radius) * smoothstep(0.08, 0.02, up / radius);
    float d = far / mix(haze, min(haze, radius * ${CLEAR.toFixed(1)}), rim);
    return 1.0 - exp(-3.0 * d * sqrt(d) * (1.0 + 9.0 * rim));
  }

  /** La bruma que hay hasta ese punto, en la medida en que haya cielo. */
  float mist(vec3 at) {
    return air * murk(distance(at, cameraPosition), length(at.xz), at.y - soil);
  }

  #ifdef RAIN
  uniform vec4 shaft;            // dónde llueve, a ras de suelo, y el radio
  uniform vec4 shaftWay;         // metros que el viento lleva a cada grano por metro que cae, de qué altura sale y lo que tapa cada metro
  uniform vec3 shaftHue;

  /** Lo que tapa la lluvia que hay entre la cámara y ese punto. Es más espesa en el centro y cerca del suelo. */
  float downpour(vec3 at) {
    // Al mover cada altura lo que la inclina el viento, lo que llueve es un cilindro de pie.
    vec3 from = cameraPosition - shaft.xyz, way = at - cameraPosition;
    vec2 o = (from.xz + shaftWay.xy * from.y) / shaft.w, d = (way.xz + shaftWay.xy * way.y) / shaft.w;
    float a = max(dot(d, d), 1e-9), b = dot(o, d), root = b * b - a * (dot(o, o) - 1.0);
    if (root <= 0.0) return 0.0;
    root = sqrt(root);
    float rise = abs(way.y) < 1e-4 ? 1e-4 : way.y;
    float low = -from.y / rise, high = (shaftWay.z - from.y) / rise;
    float start = max(max(0.0, (-b - root) / a), min(low, high)), end = min(min(1.0, (root - b) / a), max(low, high));
    if (end <= start) return 0.0;
    // La media de tres puntos es exacta para una espesura así.
    float half_ = 0.5 * (start + end);
    vec2 p = o + d * start, q = o + d * half_, r = o + d * end;
    vec3 thick = (1.0 - vec3(dot(p, p), dot(q, q), dot(r, r))) * (1.0 - (from.y + rise * vec3(start, half_, end)) / shaftWay.z);
    // Cae a cortinas, unas más anchas que otras.
    float folds = 1.0 + 0.30 * sin(q.x * 7.0 + 1.9 * sin(q.y * 5.0)) * sin(q.y * 9.0 + 1.3) + 0.22 * sin(q.x * 23.0 + 2.6 * sin(q.y * 8.0)) * sin(q.y * 19.0 + 1.7 * sin(q.x * 6.0));
    return 1.0 - exp(-shaftWay.w * (end - start) * length(way) * (thick.x + 4.0 * thick.y + thick.z) / 6.0 * folds);
  }
  #endif

  /** Lo que se ve de algo a través del aire: uno, todo. */
  float clearness(vec3 at) {
    float seen = air > 0.0 ? 1.0 - mist(at) : 1.0;
    #ifdef RAIN
      seen *= 1.0 - downpour(at);
    #endif
    return seen;
  }

  /** Lo lejano se funde con el cielo que tiene detrás, y lo que está tras la lluvia, con ella. */
  vec3 through(vec3 c, vec3 at) {
    if (air > 0.0) c = mix(heaven(normalize(at - cameraPosition)), c, 1.0 - mist(at));
    #ifdef RAIN
      c = mix(c, shaftHue, downpour(at));
    #endif
    return c;
  }
`;

const skyVertex = /* glsl */ `
  varying vec3 vWay;
  void main() {
    // El fondo entero, en el plano más lejano: solo se pinta donde no hay nada delante.
    gl_Position = vec4(position.xy, 1.0, 1.0);
    vec4 view = inverse(projectionMatrix) * gl_Position;
    vWay = transpose(mat3(viewMatrix)) * view.xyz;
  }
`;

const skyFragment = /* glsl */ `
  ${AIR}
  uniform vec3 dark; // el fondo de la página
  uniform float up;  // metros de la cámara sobre el suelo
  varying vec3 vWay;

  void main() {
    vec3 way = normalize(vWay);
    vec3 c = heaven(way);
    float near = max(dot(way, toSun), 0.0);
    c += glare * (0.30 * pow(near, 32.0) + 0.9 * pow(near, 900.0) + 7.0 * smoothstep(0.999962, 0.999978, near));
    // Por debajo del horizonte no hay nada: queda la bruma, que se apaga hacia abajo.
    float low = way.y < 0.0 ? murk(up / max(-way.y, 1e-5), radius * 2.0, 0.0) : 1.0;
    c = mix(dark, c, air * low);
    #ifdef RAIN
      c = mix(c, shaftHue, downpour(cameraPosition + way * radius * 60.0));
    #endif
    gl_FragColor = vec4(c, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    // Un grano que no se nota evita que el degradado se vea a franjas.
    gl_FragColor.rgb += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5) / 255.0;
  }
`;

const starVertex = /* glsl */ `
  attribute vec4 glow; // color y tamaño
  uniform float air, stars, pixel;
  varying vec3 vGlow;
  void main() {
    // Cerca del horizonte las apaga la bruma.
    vGlow = glow.rgb * air * stars * smoothstep(0.0, 0.22, position.y);
    gl_PointSize = glow.w * pixel;
    gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0);
    gl_Position.z = gl_Position.w;
  }
`;

const starFragment = /* glsl */ `
  varying vec3 vGlow;
  void main() {
    float d = length(gl_PointCoord - 0.5) * 2.0;
    gl_FragColor = vec4(vGlow * smoothstep(1.0, 0.0, d), 1.0);
  }
`;

const STARS = 3200;

/** Estrellas quietas, siempre las mismas: muchas flojas y pocas fuertes. */
function starField(): BufferGeometry {
  let seed = 7;
  const random = () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
  const position: number[] = [];
  const glow: number[] = [];
  for (let i = 0; i < STARS; i++) {
    const [up, turn] = [random(), random() * 2 * Math.PI];
    const flat = Math.sqrt(1 - up * up);
    position.push(Math.cos(turn) * flat, up, Math.sin(turn) * flat);
    const power = 0.3 + 0.7 * random() ** 6;
    const warm = random();
    glow.push(power * (0.78 + 0.22 * warm), power * 0.9, power * (1.05 - 0.25 * warm), 2 + 2.2 * power);
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  geometry.setAttribute('glow', new BufferAttribute(new Float32Array(glow), 4));
  return geometry;
}

/** El cielo de una maqueta: un fondo y, de noche, sus estrellas. */
export class Sky {
  readonly shown: (Mesh | Points)[] = [];
  private readonly own = { up: { value: 1 }, pixel: { value: 1 } };
  private readonly ends: { zenith: Color; horizon: Color };

  constructor(
    { stars, zenith, horizon }: Air,
    private readonly shared: Uniforms,
  ) {
    this.ends = { zenith: new Color(...zenith), horizon: new Color(...horizon) };
    const uniforms = { ...shared, ...this.own, stars: { value: stars }, dark: { value: beforeTone(new Color(BACKDROP)) } };
    const corners = new BufferGeometry();
    corners.setAttribute('position', new BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
    const back = new Mesh(corners, new ShaderMaterial({ vertexShader: skyVertex, fragmentShader: skyFragment, uniforms, depthWrite: false }));
    // Después de todo lo opaco: así no se calcula el cielo que queda tapado.
    back.renderOrder = 10;
    this.shown.push(back);
    if (stars > 0) {
      const field = new Points(
        starField(),
        new ShaderMaterial({ vertexShader: starVertex, fragmentShader: starFragment, uniforms, transparent: true, depthWrite: false, blending: AdditiveBlending }),
      );
      field.renderOrder = -1;
      this.shown.push(field);
    }
    for (const object of this.shown) object.frustumCulled = false;
  }

  /** `up` son los metros de la cámara sobre el suelo y `pixel`, los puntos de la pantalla por cada punto de la página. */
  update(up: number, pixel: number) {
    const air = this.shared.air.value as number;
    const [back, stars] = this.shown;
    // La lluvia se ve también contra el negro.
    back.visible = air > 0 || (this.shared.shaftWay.value as Vector4).w > 0;
    if (stars) stars.visible = air > 0;
    // Entre el negro de lejos y el cielo claro se pasa por el azul de arriba, y no por un gris.
    (this.shared.horizon.value as Color).lerpColors(this.ends.zenith, this.ends.horizon, air * air);
    // Cerca del suelo, la bruma de fuera del disco se cerraría de golpe: una franja oscura bajo el horizonte.
    this.own.up.value = Math.max(up, (this.shared.radius.value as number) * 0.24);
    this.own.pixel.value = pixel;
  }

  dispose() {
    for (const { geometry, material } of this.shown) {
      geometry.dispose();
      (material as ShaderMaterial).dispose();
    }
  }
}
