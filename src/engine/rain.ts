import {
  BufferAttribute,
  Color,
  CustomBlending,
  DoubleSide,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  OneFactor,
  OneMinusSrcAlphaFactor,
  ShaderMaterial,
  Vector3,
  Vector4,
} from 'three';
import type { Full, Uniforms } from './emitters';
import { AIR } from './sky';

/** Lados de las cajas de granos que lleva consigo la cámara, en metros, y los granos de cada una. */
const BOXES = [8, 32, 128];
const GRAINS = 1100;
/** Grueso de un grano, en metros, y los que cae en un segundo: valen para el agua y para la piedra pómez. */
const GRAIN = 0.012;
const SPEED = 9;
/** Lo que dura cada raya, en segundos: como en una foto. */
const BLUR = 0.032;

const vertex = /* glsl */ `
  ${AIR}
  attribute vec4 seat;  // sitio en su caja, de 0 a 1, y el lado de la caja
  uniform vec3 drop;    // metros que recorre en un segundo
  uniform float time;
  varying vec2 vUv;
  varying float vAlpha;

  void main() {
    // Cada caja está delante de la cámara y los granos dan la vuelta en ella: con unos pocos parece que llueve en todas partes.
    float box = seat.w;
    vec3 ahead = -vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]);
    vec3 middle = cameraPosition + ahead * box * 0.5;
    vec3 at = middle + mod(seat.xyz * box + drop * time - middle, box) - 0.5 * box;
    vec3 off = abs(at - middle) / (0.5 * box);
    float far = dot(at - cameraPosition, ahead);
    // Nunca más fino que un punto de la pantalla: lo que gana en ancho lo pierde en fuerza.
    float thin = max(${GRAIN.toFixed(3)}, far * 0.0024 / projectionMatrix[1][1]);
    vec3 way = normalize(drop);
    float tall = max(length(drop) * ${BLUR}, thin * 1.6);
    vec3 side = normalize(cross(way, at - cameraPosition));
    vUv = position.xy;
    vec2 q = (at.xz - shaft.xz + shaftWay.xy * (at.y - shaft.y)) / shaft.w;
    vAlpha = smoothstep(1.0, 0.7, max(off.x, max(off.y, off.z))) * smoothstep(0.03, 0.12, far / box)
      * smoothstep(1.0, 0.75, length(q)) * smoothstep(1.0, 0.9, (at.y - shaft.y) / shaftWay.z) * sqrt(${GRAIN.toFixed(3)} / thin) * clearness(at);
    at += side * position.x * thin + way * position.y * tall;
    gl_Position = vAlpha > 0.0 ? projectionMatrix * viewMatrix * vec4(at, 1.0) : vec4(0.0, 0.0, 2.0, 1.0);
  }
`;

const fragment = /* glsl */ `
  uniform vec3 shaftHue;
  uniform float strength;
  varying vec2 vUv;
  varying float vAlpha;

  void main() {
    float alpha = smoothstep(1.0, 0.2, abs(vUv.x) * 2.0) * smoothstep(1.0, 0.4, abs(vUv.y) * 2.0) * vAlpha * strength;
    gl_FragColor = vec4(shaftHue * 1.5, alpha);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    gl_FragColor.rgb *= gl_FragColor.a;
  }
`;

/**
 * Lo que cae del cielo, sea agua o piedra pómez. De lejos es una bruma con forma de cilindro inclinado que
 * calcula cada sombreador (véase «downpour» en sky.ts); de cerca, granos delante de la cámara.
 */
export class Rain {
  readonly mesh: Mesh;
  private readonly strength = { value: 0 };
  private readonly light: Color;

  constructor(
    readonly emitter: Full,
    private readonly shared: Uniforms,
  ) {
    const { at, size, height, wind } = emitter;
    (shared.shaft.value as Vector4).set(at[0], at[1], at[2], size);
    (shared.shaftWay.value as Vector4).set(wind[0], -wind[1], height, 0);
    const [sun, sky] = [shared.sun.value as Color, shared.sky.value as Color];
    this.light = sun.clone().multiplyScalar(0.34).add(sky.clone().multiplyScalar(1.1));

    const geometry = new InstancedBufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3));
    geometry.setIndex([0, 1, 2, 0, 2, 3]);
    let seed = 11;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const seats = BOXES.flatMap((box) => Array.from({ length: GRAINS }, () => [random(), random(), random(), box]).flat());
    geometry.setAttribute('seat', new InstancedBufferAttribute(new Float32Array(seats), 4));
    const material = new ShaderMaterial({
      vertexShader: vertex,
      fragmentShader: fragment,
      uniforms: { ...shared, strength: this.strength, drop: { value: new Vector3(wind[0], -1, -wind[1]).multiplyScalar(SPEED) } },
      side: DoubleSide,
      transparent: true,
      depthWrite: false,
      blending: CustomBlending,
      blendSrc: OneFactor,
      blendDst: OneMinusSrcAlphaFactor,
    });
    this.mesh = new Mesh(geometry, material);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 4;
  }

  update({ color, seen }: { color: Color; seen: number }, eye: Vector3) {
    const { at, size, height, wind } = this.emitter;
    (this.shared.shaftHue.value as Color).copy(color).multiply(this.light);
    // Atravesarlo entero por abajo tapa algo menos de la mitad de lo que hay detrás.
    (this.shared.shaftWay.value as Vector4).w = (0.42 * seen) / size;
    const up = eye.y - at[1];
    const off = Math.hypot(eye.x - at[0] + wind[0] * up, eye.z - at[2] - wind[1] * up);
    this.strength.value = Math.min(1, 0.75 * seen);
    this.mesh.visible = seen > 0 && off < size + 128 && up < height + 128;
  }
}
