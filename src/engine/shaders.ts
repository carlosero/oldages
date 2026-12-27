import { Color } from 'three';

/** Un color #rrggbb como vec3 lineal de GLSL. */
function rgb(hex: string): string {
  const { r, g, b } = new Color(hex);
  return `vec3(${r.toFixed(4)}, ${g.toFixed(4)}, ${b.toFixed(4)})`;
}

// Filas: polar, frío, templado, cálido. Columnas: de desierto a selva.
const LAND = [
  ['#a39d90', '#949180', '#858671', '#767d67', '#6c745f'],
  ['#a29279', '#888462', '#5f6b45', '#3b5133', '#2c432b'],
  ['#b79c74', '#96885c', '#667345', '#3d5a31', '#274524'],
  ['#cda56f', '#a27e4c', '#77733c', '#3a582a', '#19391a'],
];
const COLUMNS = LAND[0].length;

export const vertexShader = /* glsl */ `
  uniform mat4 unproject;
  varying vec3 vRay;

  void main() {
    vec4 far = unproject * vec4(position.xy, 1.0, 1.0);
    vRay = far.xyz / far.w - cameraPosition;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`;

/**
 * El planeta se dibuja por píxel: se lanza un rayo desde la cámara, se busca dónde toca
 * una esfera de radio 1 y allí se decide si hay mar, tierra o hielo.
 */
export const fragmentShader = /* glsl */ `
  #define PI 3.14159265359
  #define TAU 6.28318530718

  uniform sampler2D reliefA, reliefB, moistureA, moistureB;
  uniform sampler2D seaA, seaB, topA, topB, iceA, iceB;
  uniform float reliefMix, moistureMix, iceMix, iceAmount;
  uniform float equator, pole, plants;
  uniform float myth;       // 0 día, 1 noche de los tiempos míticos
  uniform float todayCoast; // cuánto se marca la costa de hoy
  uniform float relief;     // exageración del relieve
  uniform float ready;      // 0 mientras carga el primer mapa
  uniform vec3 sun;
  varying vec3 vRay;

  const vec3 LAND[${LAND.length * COLUMNS}] = vec3[${LAND.length * COLUMNS}](${LAND.flat().map(rgb).join(', ')});

  float hash(vec3 p) {
    p = fract(p * 0.3183099 + 0.1);
    p *= 17.0;
    return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
  }

  float noise(vec3 x) {
    vec3 i = floor(x);
    vec3 f = fract(x);
    f = f * f * (3.0 - 2.0 * f);
    return mix(
      mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
      mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y),
      f.z
    );
  }

  float cloudy(vec3 p) {
    return noise(p) * 0.53 + noise(p * 2.03 + 7.1) * 0.27 + noise(p * 4.1 + 3.7) * 0.13 + noise(p * 8.2 + 1.3) * 0.07;
  }

  // Muestreo cúbico: devuelve la altura y su pendiente sin que se noten los cuadros del mapa.
  vec3 heightAndSlope(sampler2D map, vec2 uv) {
    ivec2 size = textureSize(map, 0);
    vec2 at = uv * vec2(size) - 0.5;
    vec2 cell = floor(at);
    vec2 f = at - cell;
    vec2 f2 = f * f;
    vec2 f3 = f2 * f;
    vec4 wx = vec4(1.0 - 3.0 * f.x + 3.0 * f2.x - f3.x, 4.0 - 6.0 * f2.x + 3.0 * f3.x, 1.0 + 3.0 * f.x + 3.0 * f2.x - 3.0 * f3.x, f3.x) / 6.0;
    vec4 wy = vec4(1.0 - 3.0 * f.y + 3.0 * f2.y - f3.y, 4.0 - 6.0 * f2.y + 3.0 * f3.y, 1.0 + 3.0 * f.y + 3.0 * f2.y - 3.0 * f3.y, f3.y) / 6.0;
    vec4 dx = vec4(-1.0 + 2.0 * f.x - f2.x, -4.0 * f.x + 3.0 * f2.x, 1.0 + 2.0 * f.x - 3.0 * f2.x, f2.x) / 2.0;
    vec4 dy = vec4(-1.0 + 2.0 * f.y - f2.y, -4.0 * f.y + 3.0 * f2.y, 1.0 + 2.0 * f.y - 3.0 * f2.y, f2.y) / 2.0;
    vec3 total = vec3(0.0);
    for (int j = 0; j < 4; j++) {
      vec4 row;
      for (int i = 0; i < 4; i++) {
        ivec2 texel = ivec2(cell) + ivec2(i - 1, j - 1);
        texel.x = (texel.x + size.x) % size.x;
        texel.y = clamp(texel.y, 0, size.y - 1);
        row[i] = texelFetch(map, texel, 0).r;
      }
      float value = dot(row, wx);
      total += vec3(value * wy[j], dot(row, dx) * wy[j], value * dy[j]);
    }
    // De metros por texel a metros por radián, hacia el este y hacia el norte.
    return vec3(total.x, total.y * float(size.x) / TAU, -total.z * float(size.y) / PI);
  }

  vec3 landColor(float warmth, float wet) {
    float row = warmth < 0.0 ? clamp((warmth + 11.0) / 11.0, 0.0, 1.0)
      : warmth < 12.0 ? 1.0 + warmth / 12.0
      : 2.0 + clamp((warmth - 12.0) / 11.0, 0.0, 1.0);
    float column = clamp(wet, 0.0, 1.0) * ${(COLUMNS - 1).toFixed(1)};
    int r = min(int(row), ${LAND.length - 2});
    int c = min(int(column), ${COLUMNS - 2});
    float y = row - float(r);
    float x = column - float(c);
    int at = r * ${COLUMNS} + c;
    return mix(mix(LAND[at], LAND[at + 1], x), mix(LAND[at + ${COLUMNS}], LAND[at + ${COLUMNS + 1}], x), y);
  }

  vec3 waterColor(float depth, float warmth) {
    vec3 shallow = mix(${rgb('#4d7a80')}, ${rgb('#368a92')}, smoothstep(8.0, 24.0, warmth));
    vec3 color = mix(shallow, ${rgb('#184d69')}, 1.0 - exp(-depth / 28.0));
    color = mix(color, ${rgb('#0c2f4e')}, 1.0 - exp(-depth / 600.0));
    return mix(color, ${rgb('#06182f')}, smoothstep(1500.0, 6500.0, depth));
  }

  float starfield(vec3 direction) {
    vec3 grid = direction * 150.0;
    vec3 cell = floor(grid);
    float seed = hash(cell);
    if (seed < 0.982) return 0.0;
    vec3 offset = vec3(hash(cell + 3.1), hash(cell + 5.7), hash(cell + 9.2)) * 0.6 + 0.2;
    float spread = length(grid - cell - offset);
    return smoothstep(0.17, 0.0, spread) * pow(fract(seed * 971.0), 2.0);
  }

  vec3 surface(vec3 p, vec3 view) {
    vec2 uv = vec2(atan(p.x, p.z) / TAU + 0.5, acos(clamp(p.y, -1.0, 1.0)) / PI);

    vec3 ground = heightAndSlope(reliefA, uv);
    if (reliefMix > 0.0) ground = mix(ground, heightAndSlope(reliefB, uv), reliefMix);
    float wet = mix(texture(moistureA, uv).r, texture(moistureB, uv).r, moistureMix);
    float level = mix(texture(seaA, uv).r, texture(seaB, uv).r, iceMix) * iceAmount;
    float thick = mix(texture(iceA, uv).r, texture(iceB, uv).r, iceMix) * iceAmount;
    float top = mix(texture(topA, uv).r, texture(topB, uv).r, iceMix);

    float broad = cloudy(p * 5.0);
    float fine = cloudy(p * 26.0);
    float grain = noise(p * 190.0);

    float height = ground.x - level;
    float ice = smoothstep(15.0, 190.0, thick + (fine - 0.5) * 260.0 * step(1.0, thick));
    height = mix(height, max(height, top - level), ice);

    // La misma curva de temperatura que pipeline/climate.py
    float seaWarmth = equator - (equator - pole) * pow(abs(p.y), 2.9);
    float warmth = seaWarmth - 6.0 * max(height, 0.0) / 1000.0;

    float edge = max(fwidth(height) * 0.75, 0.35);
    float land = max(smoothstep(-edge, edge, height), ice);

    // Pendiente del suelo, en unidades del radio de la Tierra
    vec3 east = normalize(vec3(p.z, 0.0, -p.x) + vec3(1e-6, 0.0, 0.0));
    vec3 north = cross(p, east);
    vec2 tilt = vec2(ground.y / max(sqrt(1.0 - p.y * p.y), 0.05), ground.z) / 6371000.0;
    float steep = length(tilt);
    float strength = relief * mix(0.16, 1.0, land) * mix(1.0, 0.12, ice);
    vec3 normal = normalize(p - (east * tilt.x + north * tilt.y) * strength);

    // Tierra
    float patch_ = cloudy(p * 13.0 + 2.7);
    // Donde ni sobra ni falta agua, bosque y pasto se mezclan en manchas
    float mixed = wet * (1.0 - wet) * 4.0;
    wet = clamp(wet + ((broad - 0.5) * 0.22 + (patch_ - 0.5) * 0.42 + (fine - 0.5) * 0.30) * (0.25 + 0.75 * mixed), 0.0, 1.0);
    vec3 color = landColor(warmth + (fine - 0.5) * 5.0, wet);
    float dry = smoothstep(0.32, 0.05, wet) * smoothstep(4.0, 18.0, warmth);
    color = mix(color, ${rgb('#b27a4c')}, dry * smoothstep(0.42, 0.72, broad) * 0.55);
    float bare = smoothstep(0.012, 0.05, steep) * smoothstep(17.0, 4.0, warmth);
    color = mix(color, ${rgb('#857867')}, bare * 0.55);

    // Antes de las plantas, la tierra es roca y polvo; el verde empieza por lo más húmedo
    vec3 rock = mix(${rgb('#b08a63')}, ${rgb('#7d6654')}, smoothstep(0.1, 0.8, wet));
    rock = mix(rock, ${rgb('#9a5f43')}, smoothstep(0.45, 0.7, broad) * 0.6);
    float covered = smoothstep(1.0 - plants, 1.25 - plants, wet) * step(0.001, plants);
    color = mix(rock, color, plants >= 1.0 ? 1.0 : covered);
    color *= 0.80 + 0.26 * patch_ + 0.16 * fine + 0.10 * grain;

    // Nieve por frío y por altura. Con datos de hielo casi no se usa: Beringia, por ejemplo,
    // era helada pero seca, y no tuvo glaciares.
    vec3 snow = mix(${rgb('#dfe7ee')}, ${rgb('#f7f9fb')}, fine);
    color = mix(color, snow, smoothstep(mix(-14.5, -22.0, iceAmount), mix(-19.0, -29.0, iceAmount), warmth + (fine - 0.5) * 6.0));
    color = mix(color, mix(${rgb('#cfdde8')}, ${rgb('#f6f9fc')}, smoothstep(60.0, 900.0, thick)), ice);

    // Mar y banquisa
    vec3 water = waterColor(max(-height, 0.0), seaWarmth);
    float floes = smoothstep(-16.0, -19.5, seaWarmth + (cloudy(p * 11.0) - 0.5) * 9.0);
    water = mix(water, mix(${rgb('#a9c0cf')}, ${rgb('#eaf1f6')}, smoothstep(0.35, 0.6, fine)), floes * 0.92);
    color = mix(water, color, land);

    // Línea fina por donde pasa hoy la costa
    if (todayCoast > 0.0) {
      float line = 1.0 - smoothstep(0.35, 1.25, abs(ground.x) / max(fwidth(ground.x), 0.05));
      float useful = smoothstep(12.0, 45.0, -level) * (1.0 - ice * 0.65);
      color = mix(color, ${rgb('#fff3d6')}, line * useful * todayCoast * 0.42);
    }

    // Luz
    float facing = dot(p, sun);
    float light = max(dot(normal, sun), 0.0) * smoothstep(-0.12, 0.22, facing);
    vec3 half_ = normalize(sun + view);
    float shine = pow(max(dot(p, half_), 0.0), 60.0) * (1.0 - land) * (1.0 - floes);
    vec3 day = color * (vec3(0.055, 0.075, 0.11) + vec3(1.0, 0.955, 0.88) * light * 1.38);
    day += vec3(0.75, 0.9, 1.0) * shine * 0.03;

    if (myth > 0.0) {
      // De noche, a la luz de la luna: queda la forma de la tierra, sin datos que leer.
      float grey = dot(color, vec3(0.3, 0.55, 0.15));
      vec3 dim = mix(vec3(grey), color, 0.28);
      vec3 night = dim * (vec3(0.05, 0.06, 0.1) + vec3(0.50, 0.62, 0.95) * light * 0.85);
      float shore = 1.0 - smoothstep(0.4, 2.2, abs(height) / max(fwidth(height), 0.05));
      night += ${rgb('#ee9d72')} * shore * (0.10 + 0.32 * max(facing, 0.0));
      night += vec3(0.55, 0.65, 0.95) * shine * 0.05;
      day = mix(day, night, myth);
    }

    // Aire: el borde del planeta se ve a través de más atmósfera
    float rim = pow(1.0 - max(dot(p, view), 0.0), 3.6);
    vec3 air = mix(${rgb('#8fc0ea')}, ${rgb('#8f86c9')}, myth) * mix(1.0, 0.35, myth);
    day = mix(day, air * smoothstep(-0.25, 0.7, facing), rim * 0.62);
    return day;
  }

  void main() {
    vec3 ray = normalize(vRay);
    float along = -dot(cameraPosition, ray);
    vec3 nearest = cameraPosition + ray * along;
    float miss = length(nearest);
    float pixel = fwidth(miss);
    float inside = along > 0.0 ? 1.0 - smoothstep(1.0 - pixel, 1.0 + pixel, miss) : 0.0;

    vec3 space = vec3(0.0024, 0.0034, 0.0045);
    vec3 color = space + vec3(0.82, 0.88, 1.0) * starfield(ray) * mix(0.5, 1.0, myth);

    // Halo de la atmósfera
    float lit = smoothstep(-0.45, 0.75, dot(nearest / max(miss, 1e-4), sun));
    float halo = exp(-max(miss - 1.0, 0.0) * 62.0) * 0.55 + exp(-max(miss - 1.0, 0.0) * 13.0) * 0.045;
    color += mix(${rgb('#5b9fe0')}, ${rgb('#6a62b8')}, myth) * halo * lit * mix(1.0, 0.55, myth);

    if (inside > 0.0) {
      float depth = sqrt(max(1.0 - miss * miss, 0.0));
      vec3 p = normalize(nearest - ray * depth);
      vec3 planet = ready > 0.0 ? surface(p, -ray) : vec3(0.0);
      planet = mix(vec3(0.010, 0.016, 0.022) * (0.4 + max(dot(p, sun), 0.0)), planet, ready);
      color = mix(color, planet, inside);
    }

    // Curva suave: aclara los medios y no quema el hielo
    color = 1.0 - exp(-color * 1.55);
    color += (hash(vec3(gl_FragCoord.xy, 1.0)) - 0.5) / 255.0;
    gl_FragColor = vec4(color, 1.0);
    #include <colorspace_fragment>
  }
`;
