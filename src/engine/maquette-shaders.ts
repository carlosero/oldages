/**
 * Sombreadores de la maqueta. La luz ya viene calculada desde Blender, así que aquí casi no hay
 * cuentas: se multiplica el color de cada cosa por la luz que le toca.
 *
 * `split` va de 0 (todo junto) a 1 (lo supuesto, aparte y translúcido).
 */

const VERTEX = /* glsl */ `
  invariant gl_Position;
  varying vec3 vAt;
`;

const FRAGMENT = /* glsl */ `
  uniform float split;     // 0 todo junto, 1 separado
  uniform float supposed;  // 1 si la pieza no está comprobada
  uniform float picked;    // 1 si es la pieza elegida
  uniform vec3 tint;       // color de su nivel
  uniform vec3 toSun, sun, sky;
  varying vec3 vAt;

  /** Dirección a la que mira la cara, siempre hacia la cámara. */
  vec3 facing() {
    vec3 n = normalize(cross(dFdx(vAt), dFdy(vAt)));
    return dot(n, cameraPosition - vAt) < 0.0 ? -n : n;
  }

  float grey(vec3 c) { return dot(c, vec3(0.3, 0.59, 0.11)); }

  /** Lo supuesto se vuelve vidrio del color de su nivel, y la pieza elegida se tiñe un poco. */
  vec4 finish(vec3 c, vec3 n) {
    float rim = pow(1.0 - abs(dot(n, normalize(cameraPosition - vAt))), 2.0);
    float ghost = split * supposed;
    vec3 glass = tint * (0.10 + 0.95 * sqrt(grey(c)) + 0.35 * rim);
    c = mix(c, glass, 0.88 * ghost);
    c = mix(c, tint * (0.12 + 1.15 * grey(c)), 0.45 * picked) + tint * (0.05 + 0.25 * rim) * picked;
    return vec4(c, mix(1.0, 0.30 + 0.45 * rim, ghost));
  }
`;

const OUTPUT = /* glsl */ `
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
`;

/**
 * El color por punto viaja como raíz cuadrada en 8 bits, para guardar mejor los tonos oscuros.
 * La transparencia dice cuánta luz ajena recibe: con 0 brilla por su cuenta.
 */
const PAINT = /* glsl */ `
  varying float vOwn;
  vec3 paint(vec4 c) {
    vOwn = 1.0 - c.a;
    return c.rgb * c.rgb * 1.6;
  }
`;

const OWN_LIGHT = /* glsl */ `
  varying float vOwn;
  vec3 shine(vec3 lit, vec3 paint) { return mix(lit, paint * 2.1, vOwn); }
`;

// --- Obras: piedra que se repite, color por cara e imagen de luz --------------------------------
export const worksVertex = /* glsl */ `
  ${VERTEX}
  ${PAINT}
  attribute vec4 color;
  attribute vec2 uv1;
  uniform float tileRange;
  varying vec2 vTile, vLight;
  varying vec3 vPaint;

  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0);
    vAt = world.xyz;
    vTile = uv * tileRange;
    vLight = uv1;
    vPaint = paint(color);
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

export const worksFragment = /* glsl */ `
  ${FRAGMENT}
  ${OWN_LIGHT}
  uniform sampler2D stone, lightA, lightB;
  uniform float lightTop;
  varying vec2 vTile, vLight;
  varying vec3 vPaint;

  void main() {
    // Sin lo supuesto tampoco está su sombra: para eso hay dos luces.
    vec3 light = mix(texture2D(lightA, vLight).rgb, texture2D(lightB, vLight).rgb, split * (1.0 - supposed)) * lightTop;
    gl_FragColor = finish(shine(vPaint * texture2D(stone, vTile).rgb * light, vPaint), facing());
    ${OUTPUT}
  }
`;

// --- Suelo: color y luz vistos desde arriba -----------------------------------------------------
export const groundVertex = /* glsl */ `
  ${VERTEX}
  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0);
    vAt = world.xyz;
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

export const groundFragment = /* glsl */ `
  ${FRAGMENT}
  uniform sampler2D ground, groundA, groundB, gravel, rock;
  uniform float lightTop, side;
  uniform float barren; // 1 si las plantas son supuestas: al separar, el verde se vuelve arena

  void main() {
    vec2 at = vAt.xz / side + 0.5;
    vec3 n = facing();
    float near = smoothstep(1300.0, 250.0, distance(cameraPosition, vAt));
    vec3 base = texture2D(ground, at).rgb;
    float green = smoothstep(-0.10, 0.10, (base.g - base.r * 0.86) / max(base.g, 0.01));
    base = mix(base, vec3(0.36, 0.27, 0.15), green * barren * split);
    // La grava solo trae claridad: da grano al suelo de cerca y rompe las manchas grandes de lejos.
    float fine = texture2D(gravel, vAt.xz / 15.0).r * 2.0;
    float broad = texture2D(gravel, vAt.zx / 97.0).r * 2.0;
    base *= mix(1.0, fine, 0.75 * near) * mix(1.0, broad, 0.45);
    // Vista desde arriba, la imagen se estira en las paredes: ahí se pone roca de lado.
    vec2 wall = (abs(n.x) > abs(n.z) ? vAt.zy : vAt.xy) / vec2(26.0, 17.0);
    base = mix(base, texture2D(rock, wall).rgb * 0.82, smoothstep(0.84, 0.62, n.y));
    vec3 light = mix(texture2D(groundA, at).rgb, texture2D(groundB, at).rgb, split) * lightTop;
    gl_FragColor = finish(base * light, n);
    ${OUTPUT}
  }
`;

// --- Corte del borde y canto del agua -----------------------------------------------------------
export const edgeVertex = /* glsl */ `
  ${VERTEX}
  varying vec2 vTile;
  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0);
    vAt = world.xyz;
    vTile = uv;
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

export const edgeFragment = /* glsl */ `
  ${FRAGMENT}
  uniform sampler2D layers;
  varying vec2 vTile;

  void main() {
    vec3 n = facing();
    vec3 light = sun * max(dot(n, toSun), 0.0) + sky * 0.75 + (sun + sky) * 0.07;
    // Se apaga hacia abajo, para que la maqueta flote en la oscuridad del sitio.
    gl_FragColor = finish(texture2D(layers, vTile).rgb * light * mix(0.35, 1.0, smoothstep(-46.0, 8.0, vAt.y)), n);
    ${OUTPUT}
  }
`;

export const waterEdgeFragment = /* glsl */ `
  ${FRAGMENT}
  void main() {
    vec3 n = facing();
    vec3 light = sun * max(dot(n, toSun), 0.0) * 0.7 + sky * 0.9 + (sun + sky) * 0.08;
    vec3 c = mix(vec3(0.030, 0.040, 0.026), vec3(0.150, 0.150, 0.085), smoothstep(3.0, 13.5, vAt.y));
    gl_FragColor = finish(c * light, n);
    ${OUTPUT}
  }
`;

// --- Agua ---------------------------------------------------------------------------------------
export const waterFragment = /* glsl */ `
  ${FRAGMENT}
  uniform sampler2D ground, groundA, groundB, depths, waves;
  uniform float lightTop, side, time;
  uniform vec3 canalTint, glint;
  uniform float pickedCanal;
  #ifdef BEAMS
    uniform vec4 beams[BEAMS]; // pie de cada columna de luz y su ancho
  #endif

  void main() {
    vec2 at = vAt.xz / side + 0.5;
    vec3 map = texture2D(depths, at).rgb;
    float depth = map.r * 10.0;
    vec3 toEye = cameraPosition - vAt;
    float far = length(toEye);
    vec3 v = toEye / far;
    // Dos capas de olas que se cruzan. De lejos la propia imagen se aplana y no parpadea.
    vec2 s = texture2D(waves, vAt.xz / 41.0 + time * vec2(0.006, 0.021)).rg - 0.5;
    s += texture2D(waves, vAt.zx / 113.0 + time * vec2(0.007, -0.005)).rg - 0.5;
    s *= 0.34 * smoothstep(0.0, 1.8, depth);
    vec3 n = normalize(vec3(-s.x, 1.0, -s.y));

    vec3 light = mix(texture2D(groundA, at).rgb, texture2D(groundB, at).rgb, split) * lightTop;
    float lit = clamp(grey(light) / grey(sun * toSun.y + sky), 0.0, 1.2);

    // Agua de crecida: turbia, con el fondo a la vista solo en la orilla.
    vec3 bed = texture2D(ground, at).rgb * 0.62;
    vec3 silt = mix(vec3(0.120, 0.112, 0.062), vec3(0.036, 0.058, 0.046), smoothstep(0.4, 5.0, depth));
    vec3 body = mix(silt, bed, exp(-depth * 1.5)) * light;

    float fresnel = 0.02 + 0.98 * pow(1.0 - max(dot(n, v), 0.0), 5.0);
    vec3 r = reflect(-v, n);
    vec3 above = mix(sky * 2.3 + sun * 0.12, sky * 1.2, smoothstep(0.0, 0.6, max(r.y, 0.0)));
    float spark = pow(max(dot(r, toSun), 0.0), mix(700.0, 60.0, smoothstep(200.0, 2400.0, far)));
    vec3 c = mix(body, above * mix(0.45, 1.0, lit), fresnel * 0.8);
    c += glint * spark * lit * smoothstep(0.1, 0.8, depth);
    #ifdef BEAMS
      // Reflejo de cada columna: se mira por dónde pasa el rayo rebotado al llegar a ella.
      for (int i = 0; i < BEAMS; i++) {
        vec2 gap = beams[i].xz - vAt.xz;
        float reach = length(gap);
        vec2 way = normalize(r.xz);
        float along = dot(way, gap);
        float aside = abs(way.x * gap.y - way.y * gap.x);
        float up = vAt.y + r.y / max(length(r.xz), 0.05) * reach - beams[i].y;
        float band = exp(-pow(aside / (beams[i].w * 0.8 + reach * 0.012), 2.0));
        c += vec3(0.40, 0.28, 0.95) * band * step(0.0, along) * smoothstep(-30.0, 10.0, up) * exp(-max(up, 0.0) / 330.0) * (0.10 + fresnel);
      }
    #endif

    // La forma del canal y del puerto es un dibujo supuesto: se marca al separar.
    float drawn = max(map.g, supposed);
    float hatch = smoothstep(0.38, 0.5, abs(fract((vAt.x + vAt.z) / 26.0) - 0.5));
    c = mix(c, canalTint * (0.10 + 0.55 * grey(light)) * mix(0.75, 1.15, hatch), 0.58 * split * drawn);
    c = mix(c, canalTint * (0.10 + 0.7 * grey(light)), 0.45 * pickedCanal * drawn);
    c = mix(c, tint * (0.08 + 0.55 * grey(light)), 0.40 * picked * (1.0 - map.g));
    gl_FragColor = vec4(c, 1.0 - 0.58 * split * supposed);
    ${OUTPUT}
  }
`;

// --- Copias: gente, animales, plantas, barcos y bloques -------------------------------------------
export const copyVertex = /* glsl */ `
  ${VERTEX}
  ${PAINT}
  attribute vec4 color;
  attribute vec4 _LIGHT_A; // luz medida en su sitio y, en w, qué tan clara es esta copia
  attribute vec4 _LIGHT_B; // lo mismo sin lo supuesto y, en w, un número propio
  uniform float time, split, supposed, lightTop;
  varying vec3 vPaint, vLight;

  vec3 stir(vec3 p, float own) {
    float a = own * 6.2831;
    #if defined(WALK)
      // Las piernas se cruzan; el cuerpo sube y baja un poco.
      float swing = sin(time * 5.4 + a) * (p.z > 0.0 ? 1.0 : -1.0);
      float leg = max(0.86 - p.y, 0.0);
      p.x += swing * 0.46 * leg;
      p.y += 0.12 * leg * max(0.0, cos(time * 5.4 + a) * (p.z > 0.0 ? 1.0 : -1.0)) + 0.025 * abs(cos(time * 5.4 + a));
    #elif defined(TROT)
      float leg = max(0.62 - p.y, 0.0);
      p.x += sin(time * 5.0 + a) * sign(p.x * p.z) * 0.42 * leg;
    #elif defined(WORK)
      // De la cintura para arriba, un golpe de herramienta detrás de otro.
      float beat = 0.16 * sin(time * 3.4 + a) + 0.07 * sin(time * 6.8 + a);
      float up = max(p.y - 0.9, 0.0);
      p.x += beat * up;
      p.y -= 0.4 * abs(beat) * up * step(0.0, p.x);
    #elif defined(FLOAT)
      float roll = 0.016 * sin(time * 0.9 + a);
      p.y += 0.05 * sin(time * 1.1 + a) + p.z * roll;
      p.z -= p.y * roll;
    #elif defined(HOVER)
      // Lo que flota sube, baja y gira apenas.
      float beat = time * PACE + a;
      float turn = 0.05 * sin(beat * 0.6 + a);
      p = vec3(p.x - p.z * turn, p.y + HOVER * sin(beat), p.z + p.x * turn);
    #elif defined(SWAY)
      float up = p.y * p.y * SWAY;
      p.x += up * (0.6 + sin(time * 0.9 + a));
      p.z += up * 0.7 * sin(time * 1.3 + a * 2.0);
    #endif
    return p;
  }

  void main() {
    vec4 world = modelMatrix * instanceMatrix * vec4(stir(position, _LIGHT_B.w), 1.0);
    vAt = world.xyz;
    vPaint = paint(color) * _LIGHT_A.w * 1.6;
    vec3 l = mix(_LIGHT_A.rgb, _LIGHT_B.rgb, split * (1.0 - supposed));
    vLight = l * l * lightTop;
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

export const copyFragment = /* glsl */ `
  ${FRAGMENT}
  ${OWN_LIGHT}
  const vec3 SAND = vec3(0.42, 0.31, 0.17);
  varying vec3 vPaint, vLight;

  void main() {
    vec3 n = facing();
    // Solo se midió la luz que cae desde arriba. Se separa en cielo, sol y lo que sobra, que viene de focos cercanos.
    vec3 dome = min(vLight, sky);
    vec3 beam = min(vLight - dome, sun * toSun.y);
    vec3 rest = vLight - dome - beam;
    vec3 light = dome * (0.5 + 0.5 * n.y) + beam * max(dot(n, toSun), 0.0) / toSun.y + rest * 0.85;
    light += vLight * SAND * (0.5 - 0.5 * n.y); // lo que rebota en la arena
    gl_FragColor = finish(shine(vPaint * light, vPaint), n);
    ${OUTPUT}
  }
`;

/** Gemelo invisible de lo supuesto: marca la superficie de delante para que el vidrio no se amontone. */
export const veilFragment = /* glsl */ `
  void main() { gl_FragColor = vec4(0.0); }
`;

// --- Humo de hornos y hornillos -------------------------------------------------------------------
export const smokeVertex = /* glsl */ `
  attribute vec3 source;
  attribute vec2 puff; // qué lugar ocupa en la columna y un número propio
  uniform float time;
  varying vec2 vUv;
  varying float vAge, vOwn;

  void main() {
    float age = fract(puff.x + time * 0.045);
    vAge = age;
    vOwn = puff.y;
    vUv = position.xy;
    float turn = 6.2831 * puff.y;
    vec3 at = source + vec3(age * age * 26.0, 1.0 + age * 34.0, -age * 13.0);
    at.xz += 2.2 * age * vec2(sin(turn + time * 0.4), cos(turn * 1.7 + time * 0.3));
    vec4 view = viewMatrix * vec4(at, 1.0);
    float c = cos(turn + age), s = sin(turn + age);
    view.xy += mat2(c, s, -s, c) * position.xy * (0.9 + 8.5 * age);
    gl_Position = projectionMatrix * view;
  }
`;

export const smokeFragment = /* glsl */ `
  uniform vec3 toSun, sun, sky;
  uniform float split;
  varying vec2 vUv;
  varying float vAge, vOwn;

  void main() {
    float d = length(vUv) * 2.0;
    float soft = smoothstep(1.0, 0.0, d) * (0.75 + 0.25 * sin(vUv.x * 9.0 + vOwn * 40.0) * cos(vUv.y * 8.0));
    float alpha = soft * 0.22 * smoothstep(0.0, 0.08, vAge) * pow(1.0 - vAge, 1.4) * (1.0 - 0.75 * split);
    gl_FragColor = vec4((sun * 0.55 + sky) * 0.72, alpha);
    ${OUTPUT}
  }
`;
