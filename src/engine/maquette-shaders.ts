/**
 * Sombreadores de la maqueta. La luz ya viene calculada desde Blender, así que aquí casi no hay
 * cuentas: se multiplica el color de cada cosa por la luz que le toca.
 *
 * `split` va de 0 (todo junto) a 1 (lo supuesto, aparte y translúcido).
 *
 * Lo que tiene que ver con el cielo y la bruma está en sky.ts.
 *
 * Partes que solo se compilan si la maqueta las usa: SPAN, una pieza que no está en todo el recorrido
 * del mar; SEA, el mar sube y baja; ZONES, trozos del agua que son otra pieza; FIRES, hay fuegos que alumbran;
 * METAL, la aspereza de lo que es de metal.
 */

import { AIR } from './sky';

/** Cuántos fuegos alumbran a la vez: los más cercanos a la cámara. */
export const FIRES = 8;

const VERTEX = /* glsl */ `
  invariant gl_Position;
  varying vec3 vAt;
`;

const FRAGMENT = /* glsl */ `
  ${AIR}
  uniform float split;     // 0 todo junto, 1 separado
  uniform float supposed;  // 1 si la pieza no está comprobada
  uniform float picked;    // 1 si es la pieza elegida
  uniform vec3 tint;       // color de su nivel
  varying vec3 vAt;

  /** Dirección a la que mira la cara, siempre hacia la cámara. */
  vec3 facing() {
    vec3 n = normalize(cross(dFdx(vAt), dFdy(vAt)));
    return dot(n, cameraPosition - vAt) < 0.0 ? -n : n;
  }

  float grey(vec3 c) { return dot(c, vec3(0.3, 0.59, 0.11)); }

  /** El suelo supuesto, al separar, queda liso como barro sin pintar. */
  vec3 plain(vec3 base) { return mix(base, vec3(0.22), 0.85 * split); }

  /** Lo supuesto se vuelve vidrio del color de su nivel, y la pieza elegida se tiñe un poco. */
  vec4 finish(vec3 c, vec3 n) {
    float rim = pow(1.0 - abs(dot(n, normalize(cameraPosition - vAt))), 2.0);
    float ghost = split * supposed;
    #ifdef LAND
      // Debajo del suelo no hay nada que enseñar: sigue macizo, y solo toma algo del color de su nivel.
      c = mix(c, tint * (0.02 + 0.5 * sqrt(max(grey(c), 0.0))), 0.6 * ghost);
      ghost = 0.0;
    #endif
    vec3 glass = tint * (0.10 + 0.95 * sqrt(max(grey(c), 0.0)) + 0.35 * rim);
    c = mix(c, glass, 0.88 * ghost);
    c = mix(c, tint * (0.12 + 1.15 * grey(c)), 0.45 * picked) + tint * (0.05 + 0.25 * rim) * picked;
    return vec4(through(c, vAt), mix(1.0, 0.30 + 0.45 * rim, ghost));
  }

  #ifdef FIRES
    uniform vec4 fires[FIRES];     // sitio de cada fuego y metros que alumbra
    uniform vec3 fireLight[FIRES]; // su luz, que tiembla

    vec3 firelight(vec3 n) {
      vec3 sum = vec3(0.0);
      for (int i = 0; i < FIRES; i++) {
        vec3 to = fires[i].xyz - vAt;
        float d = dot(to, to) / (fires[i].w * fires[i].w);
        float fade = max(0.0, 1.0 - d);
        sum += fireLight[i] * fade * fade / (1.0 + 18.0 * d) * (0.25 + 0.75 * max(dot(n, normalize(to)), 0.0));
      }
      return sum;
    }
  #else
    vec3 firelight(vec3 n) { return vec3(0.0); }
  #endif
`;

/** Una pieza que no está en todo el recorrido del mar aparece y se va grano a grano, sin mezclarse con lo de detrás. */
const APPEAR = /* glsl */ `
  #if defined(SPAN) || defined(MARCH)
    void sift(float shown) { if (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= shown) discard; }
  #endif
  #ifdef SPAN
    uniform float shown;
  #endif
  #ifdef MARCH
    varying float vShown; // quien camina hace lo mismo en las puntas de su recorrido
  #endif
  void appear() {
    #ifdef SPAN
      sift(shown);
    #endif
    #ifdef MARCH
      sift(vShown);
    #endif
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

const SHEEN = /* glsl */ `
  uniform vec3 bounce; // color medio del suelo, que devuelve parte de la luz: arena, hierba, ceniza

  /** Lo que devuelve una cara de ese color. El metal, sobre todo lo que tiene alrededor: cielo, suelo y sol. */
  vec3 sheen(vec3 paint, vec3 skin, vec3 light, vec3 n) {
    vec3 hue = paint * skin;
    #ifdef METAL
      vec3 r = reflect(normalize(vAt - cameraPosition), n);
      // Está batido a mano: cada veta de su imagen mira a otro lado, y brilla y se apaga al dar la vuelta.
      r = normalize(r + vec3(0.0, (grey(skin) - 0.6) * 0.7, 0.0));
      float open = grey(sun * toSun.y + sky);
      float lit = clamp(grey(light) / open, 0.0, 1.2);
      vec3 above = mix(sky * 2.3 + sun * 0.12, sky * 1.2, smoothstep(0.0, 0.6, r.y));
      if (air > 0.0) above = mix(above, heaven(r), air);
      vec3 around = mix(bounce * open, above, smoothstep(-METAL, METAL, r.y)) * mix(0.35, 1.0, lit);
      // El sol, en ancho y en estrecho. Cuanto más áspero, más se abre su destello; a la sombra no hay.
      float near = max(dot(r, toSun), 0.0), narrow = 0.5 / pow(METAL, 4.0);
      vec3 flash = sun * (0.7 * pow(near, 3.0) + min(0.16 * (narrow + 1.0), 4.0) * pow(near, narrow)) * smoothstep(0.35, 0.8, lit);
      return hue * (around + light * 0.45 + flash);
    #else
      return hue * light;
    #endif
  }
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
  ${APPEAR}
  ${OWN_LIGHT}
  ${SHEEN}
  uniform sampler2D stone, lightA, lightB;
  uniform float lightTop;
  varying vec2 vTile, vLight;
  varying vec3 vPaint;

  void main() {
    appear();
    vec3 n = facing();
    // Sin lo supuesto tampoco está su sombra: para eso hay dos luces.
    vec3 light = mix(texture2D(lightA, vLight).rgb, texture2D(lightB, vLight).rgb, split * (1.0 - supposed)) * lightTop;
    light += firelight(n);
    gl_FragColor = finish(shine(sheen(vPaint, texture2D(stone, vTile).rgb, light, n), vPaint), n);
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

/** El terreno lleva además, en cada punto, lo inclinadas que están las caras que lo tocan: la más empinada y la media. */
export const soilVertex = /* glsl */ `
  ${VERTEX}
  attribute vec2 slopes;
  varying vec2 vSlopes;
  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0);
    vAt = world.xyz;
    vSlopes = slopes;
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

export const groundFragment = /* glsl */ `
  ${FRAGMENT}
  ${APPEAR}
  uniform sampler2D ground, groundA, groundB, gravel, rock;
  uniform float lightTop, side;
  uniform float grain;  // tamaño del grano que se repite: crece con la maqueta
  uniform float barren; // 1 si las plantas son supuestas: al separar, el verde se vuelve suelo pelado
  uniform vec3 bare;
  varying vec2 vSlopes;
  #ifdef SEA
    uniform float level;
  #endif

  void main() {
    appear();
    vec2 at = vAt.xz / side + 0.5;
    vec3 n = facing();
    float near = smoothstep(1300.0, 250.0, distance(cameraPosition, vAt) / grain);
    vec3 base = texture2D(ground, at).rgb;
    float green = smoothstep(-0.10, 0.10, (base.g - base.r * 0.86) / max(base.g, 0.01));
    base = mix(base, bare, green * barren * split);
    // La grava solo trae claridad: da grano al suelo de cerca y rompe las manchas grandes de lejos.
    float fine = texture2D(gravel, vAt.xz / (15.0 * grain)).r * 2.0;
    float broad = texture2D(gravel, vAt.zx / (97.0 * grain)).r * 2.0;
    base *= mix(1.0, fine, 0.75 * near) * mix(1.0, broad, 0.45);
    // Vista desde arriba, la imagen se estira en las paredes: ahí se pone roca de lado.
    // Con el margen, una pared a 45 grados justos no elige lado al azar en cada punto.
    vec2 wall = (abs(n.x) > abs(n.z) * 1.03 + 0.001 ? vAt.zy : vAt.xy) / (vec2(26.0, 17.0) * grain);
    // Firefox en un Mac mezcla a veces dos triángulos y ve una pared donde no la hay: nunca es más empinado que lo que tiene cerca.
    float flat_ = max(n.y, vSlopes.x);
    // En un talud irregular decide la pendiente media: por caras sueltas, la roca saldría en dientes.
    float cliff = max(smoothstep(0.84, 0.62, vSlopes.y) * smoothstep(0.98, 0.88, flat_), smoothstep(0.5, 0.3, flat_));
    base = mix(base, texture2D(rock, wall).rgb * 0.82, cliff);
    #ifdef SEA
      // Una franja mojada sigue a la orilla, esté donde esté.
      base *= 1.0 - 0.45 * smoothstep(1.6 * grain, 0.0, vAt.y - level - 0.5 * grain * broad);
    #endif
    #ifdef LAND
      // En la luz de lo comprobado no está este suelo: al separar sigue con la otra, sin sus sombras pequeñas.
      base = plain(base);
      vec3 apart = textureLod(groundA, at, 4.0).rgb;
    #else
      vec3 apart = texture2D(groundB, at).rgb;
    #endif
    vec3 light = mix(texture2D(groundA, at).rgb, apart, split) * lightTop;
    gl_FragColor = finish(base * (light + firelight(n)), n);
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
  uniform float foot; // cara de abajo de la maqueta
  varying vec2 vTile;

  void main() {
    vec3 n = facing();
    vec3 light = sun * max(dot(n, toSun), 0.0) + sky * 0.75 + (sun + sky) * 0.07;
    vec3 base = texture2D(layers, vTile).rgb;
    #ifdef LAND
      base = plain(base);
    #endif
    // Se apaga hacia abajo, para que la maqueta flote en la oscuridad del sitio.
    gl_FragColor = finish(base * light * mix(0.35, 1.0, smoothstep(foot, foot + radius * 0.045, vAt.y)), n);
    ${OUTPUT}
  }
`;

export const waterEdgeFragment = /* glsl */ `
  ${FRAGMENT}
  ${APPEAR}
  uniform vec3 shallow, deep;
  uniform float clear, level;
  void main() {
    appear();
    vec3 n = facing();
    vec3 light = sun * max(dot(n, toSun), 0.0) * 0.7 + sky * 0.9 + (sun + sky) * 0.08;
    vec3 c = mix(deep * 0.7, shallow * 1.3, smoothstep(-15.7 * clear, 0.0, vAt.y - level));
    gl_FragColor = finish(c * light, n);
    ${OUTPUT}
  }
`;

// --- Agua ---------------------------------------------------------------------------------------
/** Repite un trozo por cada zona. Con listas de GLSL la tarjeta tarda un 15 % más en dibujar toda la maqueta. */
const eachZone = (part: (i: number, at: string) => string) => ['r', 'g', 'b'].map((at, i) => `\n#if ZONES > ${i}\n${part(i, at)}\n#endif\n`).join('');

export const waterFragment = /* glsl */ `
  ${FRAGMENT}
  ${APPEAR}
  uniform sampler2D ground, groundA, groundB, bed, waves;
  uniform float lightTop, side, time;
  uniform float bedBase;          // altura desde la que se cuenta el fondo
  uniform vec3 glint, shallow, deep;
  uniform float clear;            // metros a los que deja de verse el fondo
  uniform float rough, swell;     // fuerza de las olas y metros que cubre su imagen
  uniform float foam;             // espuma en la orilla
  uniform float surf;             // metros de hondo hasta donde llega, y donde empiezan a calmarse las olas
  // STILL: el agua no sube ni baja; ABYSS: a cuántas veces \`clear\` empieza lo hondo; FOAM: hay espuma. Solo se
  // compilan si la maqueta los usa.
  #ifdef STILL
    uniform sampler2D piers;      // lo construido que asoma del agua
  #endif
  #ifdef ZONES
    uniform sampler2D zones;
    ${eachZone((i) => `uniform vec3 zoneTint${i}; uniform vec2 zoneState${i};`)}
  #endif
  #ifdef BEAMS
    uniform vec4 beams[BEAMS];     // pie de cada columna de luz y su ancho
    uniform vec4 beamGlow[BEAMS];  // su color y su alto
  #endif

  void main() {
    appear();
    vec2 at = vAt.xz / side + 0.5;
    float depth = max(vAt.y - bedBase - texture2D(bed, at).r, 0.0);
    vec3 toEye = cameraPosition - vAt;
    float far = length(toEye);
    vec3 v = toEye / far;
    // Dos capas de olas que se cruzan. De lejos la propia imagen se aplana y no parpadea.
    vec2 s = texture2D(waves, vAt.xz / swell + time * vec2(0.006, 0.021)).rg - 0.5;
    s += texture2D(waves, vAt.zx / (swell * 2.756) + time * vec2(0.007, -0.005)).rg - 0.5;
    s *= rough * smoothstep(0.0, 6.0 * surf, depth);
    vec3 n = normalize(vec3(-s.x, 1.0, -s.y));

    vec2 spot = at;
    #ifdef STILL
      // La luz se midió en el fondo, y el rayo que toca el agua aquí llega allí algo más lejos del sol: mirando en
      // ese sitio, la sombra de un barco nace en su casco y no a unos metros. Bajo un muelle no hay sombra que buscar.
      vec2 under = at - toSun.xz / max(toSun.y, 0.5) * min(depth, 12.0) / side;
      spot = mix(under, at, texture2D(piers, under).r);
    #endif
    vec3 light = mix(texture2D(groundA, spot).rgb, texture2D(groundB, spot).rgb, split) * lightTop;
    float open = grey(sun * toSun.y + sky);
    #ifdef FIRES
      light += firelight(n);
    #endif
    #ifdef ABYSS
      // En lo hondo no se nota el relieve del fondo: queda la sombra de lo grande.
      vec3 wide = mix(textureLod(groundA, at, 6.0).rgb, textureLod(groundB, at, 6.0).rgb, split) * lightTop;
      light = mix(light, (sun * toSun.y + sky) * smoothstep(0.15, 0.7, grey(wide) / open), smoothstep(ABYSS * clear, 3.0 * ABYSS * clear, depth));
    #endif
    float lit = clamp(grey(light) / open, 0.0, 1.2);

    // El fondo se ve en la orilla y se pierde con la hondura.
    vec3 floor_ = texture2D(ground, at).rgb * 0.62;
    // El agua muy clara también tiñe: sin esto, un metro de mar sobre la arena parece arena seca.
    vec3 veil = shallow / max(shallow.r, max(shallow.g, shallow.b));
    floor_ *= mix(vec3(1.0), veil, 0.7 * smoothstep(4.0, 12.0, clear) * (1.0 - exp(-depth / (0.07 * clear))));
    vec3 silt = mix(shallow, deep, smoothstep(0.6 * clear, 7.5 * clear, depth));
    vec3 body = mix(silt, floor_, exp(-depth / clear)) * light;

    float fresnel = 0.02 + 0.98 * pow(1.0 - max(dot(n, v), 0.0), 5.0);
    vec3 r = reflect(-v, n);
    vec3 above = mix(sky * 2.3 + sun * 0.12, sky * 1.2, smoothstep(0.0, 0.6, max(r.y, 0.0)));
    if (air > 0.0) above = mix(above, heaven(r), air);
    float spark = pow(max(dot(r, toSun), 0.0), mix(700.0, 60.0, smoothstep(radius / 6.0, radius * 2.0, far)));
    vec3 c = mix(body, above * mix(0.45, 1.0, lit), fresnel * 0.8);
    float soon = min(clear, 4.0);
    c += glint * spark * lit * smoothstep(0.15 * soon, 1.2 * soon, depth);
    #ifdef FOAM
      // Olas que llegan a la orilla en franjas y se deshacen.
      float grit = texture2D(waves, vAt.zx / (swell * 0.31) + time * 0.02).g * 0.65 + texture2D(waves, vAt.xz / (swell * 0.83)).r * 0.65;
      float wash = 0.5 + 0.5 * sin(depth / surf * 5.0 + time * 0.9 + grit * 5.0);
      float line = smoothstep(surf, 0.0, depth) * smoothstep(0.35, 0.95, wash * 0.6 + grit * 0.75);
      c = mix(c, light * 0.86, foam * line);
    #endif
    #ifdef BEAMS
      // Reflejo de cada columna: se mira por dónde pasa el rayo rebotado al llegar a ella.
      for (int i = 0; i < BEAMS; i++) {
        vec2 gap = beams[i].xz - vAt.xz;
        float reach = length(gap);
        vec2 way = normalize(r.xz);
        float along = dot(way, gap);
        float aside = abs(way.x * gap.y - way.y * gap.x);
        float tall = beamGlow[i].w;
        float up = vAt.y + r.y / max(length(r.xz), 0.05) * reach - beams[i].y;
        float band = exp(-pow(aside / (beams[i].w * 0.8 + reach * 0.012), 2.0));
        c += beamGlow[i].rgb * band * step(0.0, along) * smoothstep(-0.04 * tall, 0.013 * tall, up) * exp(-max(up, 0.0) / (0.435 * tall)) * (0.10 + fresnel);
      }
    #endif

    // Una forma dibujada por nosotros, como la de un canal, se marca con rayas al separar.
    vec3 mark = tint;
    float drawn = supposed, chosen = picked;
    #ifdef ZONES
      vec3 zone = texture2D(zones, at).rgb;
      ${eachZone((i, at) => `
        mark = mix(mark, zoneTint${i}, step(0.01, zone.${at}));
        drawn = mix(drawn, zoneState${i}.x, zone.${at});
        chosen = mix(chosen, zoneState${i}.y, zone.${at});`)}
    #endif
    float hatch = smoothstep(0.38, 0.5, abs(fract((vAt.x + vAt.z) / (radius * 26.0 / 1200.0)) - 0.5));
    c = mix(c, mark * (0.10 + 0.55 * grey(light)) * mix(0.75, 1.15, hatch), 0.58 * split * drawn);
    c = mix(c, mark * (0.09 + 0.62 * grey(light)), 0.43 * chosen);
    gl_FragColor = vec4(through(c, vAt), 1.0 - 0.58 * split * supposed);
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
  varying vec3 vPaint, vLight, vRound;
  #ifdef MARCH
    varying float vShown;
  #endif
  #ifdef SKIN
    varying vec3 vSkin; // el sitio de cada punto antes de que lo mueva el viento: así la imagen no resbala
  #endif
  #ifdef SEA
    uniform sampler2D bed;
    uniform float side, bedBase, level, rise; // cuánto ha subido el agua desde donde se colocaron los barcos
  #endif

  #ifndef PACE
    #define PACE 1.0 // lo muy grande se mueve más despacio
  #endif
  #ifndef WAIST
    #define WAIST 0.9
  #endif

  vec3 stir(vec3 p, float own) {
    float a = own * 6.2831;
    float now = time * PACE;
    #ifdef ROW
      // Los remos, todos a una: hacia atrás por dentro del agua y hacia delante por el aire. La vela y las vergas van más altas.
      float oar = max(abs(p.z) - ROW, 0.0) * step(p.y, ROW);
      float sweep = 0.42 * cos(now * 2.5 + a);
      p += oar * vec3(sin(sweep), 0.22 * max(0.0, -sin(now * 2.5 + a)), -sign(p.z) * (1.0 - cos(sweep)));
    #endif
    #if defined(WALK)
      // Las piernas se cruzan; el cuerpo sube y baja un poco.
      float swing = sin(now * 5.4 + a) * (p.z > 0.0 ? 1.0 : -1.0);
      float leg = max(0.86 - p.y, 0.0);
      p.x += swing * 0.46 * leg;
      p.y += 0.12 * leg * max(0.0, cos(now * 5.4 + a) * (p.z > 0.0 ? 1.0 : -1.0)) + 0.025 * abs(cos(now * 5.4 + a));
    #elif defined(TROT)
      float leg = max(0.62 - p.y, 0.0);
      p.x += sin(now * 5.0 + a) * sign(p.x * p.z) * 0.42 * leg;
    #elif defined(CRAWL)
      // Muchas patas: la onda las recorre de atrás adelante, y cada lado va a contrapié. El cuerpo no se mueve.
      float step_ = now * 9.0 + p.x * CRAWL + a + (p.z > 0.0 ? 0.0 : 3.1416);
      float leg = abs(p.z) * smoothstep(BODY, BODY * 1.8, abs(p.z));
      p.x += 0.45 * leg * sin(step_);
      p.y += 0.22 * leg * max(0.0, cos(step_));
    #elif defined(FLAP)
      // Bate las alas a ratos y entre medias planea.
      float wing = max(abs(p.z) - FLAP, 0.0);
      float effort = smoothstep(-0.4, 0.4, sin(now * 0.45 + a * 3.0));
      float lift = mix(0.16 + 0.04 * sin(now * 1.1 + a), 0.62 * sin(now * 8.5 + a), effort);
      p.y += wing * lift + 0.10 * FLAP * effort * cos(now * 8.5 + a);
      p.z -= sign(p.z) * wing * 0.5 * lift * lift;
    #elif defined(WORK)
      // De la cintura para arriba, un golpe de herramienta detrás de otro.
      float beat = 0.16 * sin(now * 3.4 + a) + 0.07 * sin(now * 6.8 + a);
      float up = max(p.y - WAIST, 0.0);
      p.x += beat * up;
      p.y -= 0.4 * abs(beat) * up * step(0.0, p.x);
    #elif defined(FLOAT)
      float roll = 0.016 * sin(now * 0.9 + a);
      p.y += 0.05 * sin(now * 1.1 + a) + p.z * roll;
      p.z -= p.y * roll;
    #elif defined(HOVER)
      // Lo que flota sube, baja y gira apenas.
      float beat = now + a;
      float turn = 0.05 * sin(beat * 0.6 + a);
      p = vec3(p.x - p.z * turn, p.y + HOVER * sin(beat), p.z + p.x * turn);
    #elif defined(SWAY)
      float up = p.y * p.y * SWAY;
      p.x += up * (0.6 + sin(now * 0.9 + a));
      p.z += up * 0.7 * sin(now * 1.3 + a * 2.0);
    #endif
    return p;
  }

  void main() {
    #ifdef MARCH
      vShown = floor(_LIGHT_B.w) / 63.0;
    #endif
    vec3 p = stir(position, fract(_LIGHT_B.w));
    #ifdef SEA
      vec3 foot = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
      #ifdef FLOAT
        // Los barcos suben con el mar, y donde no hay agua bastante no están.
        p *= smoothstep(0.3, 1.5, level - bedBase - texture2D(bed, foot.xz / side + 0.5).r);
      #endif
      #ifdef SHORE
        // Solo está con cierta agua por encima del pie: un pino hasta que se moja, una foca siempre en la orilla.
        p *= smoothstep(-0.3, 0.3, level - foot.y - vec2(SHORE).x) - smoothstep(-0.3, 0.3, level - foot.y - vec2(SHORE).y);
      #endif
    #endif
    vec4 world = modelMatrix * instanceMatrix * vec4(p, 1.0);
    #if defined(SEA) && defined(FLOAT)
      world.y += rise;
    #endif
    vAt = world.xyz;
    mat3 turn = mat3(modelMatrix) * mat3(instanceMatrix);
    vRound = turn * (normal / vec3(dot(turn[0], turn[0]), dot(turn[1], turn[1]), dot(turn[2], turn[2])));
    #ifdef SKIN
      vSkin = (modelMatrix * instanceMatrix * vec4(position, 1.0)).xyz / SKIN;
    #endif
    vPaint = paint(color) * _LIGHT_A.w * 1.6;
    vec3 l = mix(_LIGHT_A.rgb, _LIGHT_B.rgb, split * (1.0 - supposed));
    vLight = l * l * lightTop;
    gl_Position = projectionMatrix * viewMatrix * world;
  }
`;

export const copyFragment = /* glsl */ `
  ${FRAGMENT}
  ${APPEAR}
  ${OWN_LIGHT}
  ${SHEEN}
  varying vec3 vPaint, vLight, vRound;

  /** Lo redondo se ve redondo (engine/normals.ts). La cara plana dice de qué lado se mira, y vale ella donde no hay curva. */
  vec3 rounded() {
    vec3 n = facing();
    float long_ = length(vRound);
    if (long_ == 0.0) return n;
    return dot(vRound, n) < 0.0 ? -vRound / long_ : vRound / long_;
  }

  // SKIN: metros que cubre una imagen que se repite. Cae por los tres lados y en cada cara gana el que la ve de frente.
  #ifdef SKIN
    uniform sampler2D stone;
    varying vec3 vSkin;
    vec3 skin(vec3 n) {
      vec3 side = pow(abs(n), vec3(4.0));
      side /= side.x + side.y + side.z;
      return texture2D(stone, vSkin.zy).rgb * side.x + texture2D(stone, vSkin.xz).rgb * side.y + texture2D(stone, vSkin.xy).rgb * side.z;
    }
  #else
    vec3 skin(vec3 n) { return vec3(1.0); }
  #endif

  void main() {
    appear();
    vec3 n = rounded();
    // Solo se midió la luz que cae desde arriba. Se separa en cielo, sol y lo que sobra, que viene de focos cercanos.
    vec3 dome = min(vLight, sky);
    vec3 beam = min(vLight - dome, sun * toSun.y);
    vec3 rest = vLight - dome - beam;
    vec3 light = dome * (0.5 + 0.5 * n.y) + beam * max(dot(n, toSun), 0.0) / toSun.y + rest * 0.85;
    light += vLight * bounce * (0.5 - 0.5 * n.y) + firelight(n);
    gl_FragColor = finish(shine(sheen(vPaint, skin(n), light, n), vPaint), n);
    ${OUTPUT}
  }
`;

/** Gemelo invisible de lo supuesto: marca la superficie de delante para que el vidrio no se amontone. */
export const veilFragment = /* glsl */ `
  ${APPEAR}
  void main() {
    appear();
    gl_FragColor = vec4(0.0);
  }
`;
