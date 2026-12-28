import { BufferAttribute, BufferGeometry, CustomBlending, InstancedMesh, OneFactor, ShaderMaterial, SrcColorFactor, ZeroFactor, type IUniform } from 'three';

type Uniforms = Record<string, IUniform>;

/** Gente y animales. Lo demás que se repite, o es grande y ya tiene su sombra en la luz del suelo, o no se echa de menos. */
const LIVING = /^(man|woman|child|nino|gente|sentado|pescador|marisca|robe|donkey|cow|goat|sheep|cerdo|gacela|toro|horse|elefante|auk|seal)(-|$)/;
/** Más altos que esto ya dejan sombra en la luz del suelo. */
const TALLEST = 3.6;

export const needsShade = (kind: string, tall: number) => LIVING.test(kind) && tall < TALLEST;

const vertex = /* glsl */ `
  attribute vec4 _LIGHT_A;
  #ifdef MARCH
    attribute vec4 _LIGHT_B;
  #endif
  #ifdef SEA
    uniform float level;
  #endif
  uniform vec3 toSun;
  uniform vec2 body;    // lo que ocupa en el suelo y lo que mide de alto, en metros del modelo
  uniform float bright; // la luz de un sitio llano al sol, en las unidades de las copias
  uniform float supposed, split, shown;
  varying vec2 vOn;     // a lo largo de la sombra y a lo ancho, en anchos del cuerpo
  varying float vReach, vDeep;

  void main() {
    mat4 stand = modelMatrix * instanceMatrix;
    vec3 foot = stand[3].xyz;
    float wide = length(stand[0].xyz) * body.x, tall = length(stand[1].xyz) * body.y;
    // Quien está a la sombra de algo solo tiene una mancha a los pies.
    float sunny = smoothstep(0.4, 0.8, dot(_LIGHT_A.rgb * _LIGHT_A.rgb, vec3(0.3, 0.59, 0.11)) / bright);
    float reach = sunny * tall * min(length(toSun.xz) / max(toSun.y, 0.05), 2.4);
    vDeep = mix(0.3, 0.6, sunny) * mix(1.0, 0.15, supposed * split) * shown;
    #ifdef MARCH
      vDeep *= floor(_LIGHT_B.w) / 63.0;
    #endif
    #ifdef SEA
      vDeep *= step(level, foot.y + 0.1);
    #endif
    vec2 away = -normalize(toSun.xz + vec2(1e-5));
    float along = mix(-wide, reach + wide, position.x), across = position.y * wide;
    vOn = vec2(along, across) / wide;
    vReach = reach / wide;
    vec3 at = foot + vec3(away.x * along - away.y * across, 0.03, away.y * along + away.x * across);
    // El suelo no es llano: se acerca un poco a la cámara, que no cambia dónde se ve pero sí que nada la tape.
    vec3 toEye = cameraPosition - at;
    float far = length(toEye);
    at += toEye / far * min(0.4, far * 0.1);
    // De lejos no se nota, y no merece la pena pintarla.
    vDeep *= smoothstep(700.0, 350.0, far);
    gl_Position = vDeep > 0.01 ? projectionMatrix * viewMatrix * vec4(at, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
  }
`;

const fragment = /* glsl */ `
  varying vec2 vOn;
  varying float vReach, vDeep;
  void main() {
    float on = clamp(vOn.x, 0.0, vReach), far = vReach > 0.0 ? on / vReach : 0.0;
    // Nace nítida en los pies y se deshace al alejarse.
    float edge = length(vec2(vOn.x - on, vOn.y));
    float deep = vDeep * (1.0 - smoothstep(mix(0.45, 0.05, far), 1.0, edge)) * mix(1.0, 0.45, far);
    gl_FragColor = vec4(vec3(1.0 - deep), 1.0);
  }
`;

const corners = new BufferAttribute(new Float32Array([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0]), 3);

/**
 * La sombra de unas copias en el suelo: una mancha alargada por cada una, en su mismo sitio.
 * No hay sombras calculadas al momento, y en la luz del suelo una persona ocupa menos que un punto.
 */
export function shadeOf(copies: InstancedMesh, tall: number, uniforms: Uniforms, defines: Record<string, string>): InstancedMesh {
  const { geometry } = copies;
  const { min, max } = geometry.boundingBox!;
  // El hueco más estrecho del cuerpo visto desde arriba, y algo del largo si es un animal.
  const [long, wide] = [max.x - min.x, max.z - min.z].sort((a, b) => b - a);
  const flat = new BufferGeometry();
  flat.setAttribute('position', corners);
  // Mira hacia arriba.
  flat.setIndex([0, 2, 1, 0, 3, 2]);
  for (const name of ['_LIGHT_A', '_LIGHT_B']) if (geometry.hasAttribute(name)) flat.setAttribute(name, geometry.getAttribute(name));
  const material = new ShaderMaterial({
    vertexShader: vertex,
    fragmentShader: fragment,
    uniforms: { ...uniforms, body: { value: [Math.min(0.62, 0.3 * wide + 0.14 * long), tall] } },
    defines,
    depthWrite: false,
    // Oscurece lo que haya debajo, sin color propio.
    blending: CustomBlending,
    blendSrc: ZeroFactor,
    blendDst: SrcColorFactor,
    blendSrcAlpha: ZeroFactor,
    blendDstAlpha: OneFactor,
  });
  const mesh = new InstancedMesh(flat, material, copies.count);
  mesh.instanceMatrix = copies.instanceMatrix;
  mesh.frustumCulled = false;
  return mesh;
}
