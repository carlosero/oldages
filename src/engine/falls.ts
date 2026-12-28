import {
  BufferAttribute,
  CustomBlending,
  DoubleSide,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  OneFactor,
  OneMinusSrcAlphaFactor,
  ShaderMaterial,
  type Color,
} from 'three';
import type { Full, Uniforms } from './emitters';
import { AIR } from './sky';

const STEPS = 28;

const vertex = /* glsl */ `
  attribute vec4 spot;  // de dónde cae y su ancho
  attribute vec4 leap;  // cuánto cae, hacia dónde salta y un número propio
  attribute vec4 paint; // color y cuánta agua
  uniform float time;
  varying vec2 vUv;
  varying vec4 vPaint;
  varying vec3 vSide, vDrop, vAt;

  void main() {
    float down = position.y;
    vUv = vec2(position.x, down);
    vPaint = paint;
    vDrop = vec3(leap.x, spot.w, leap.w);
    float reach = length(leap.yz);
    // Sale de lado y enseguida cae a plomo, como el agua de un caño.
    vec3 middle = spot.xyz + vec3(leap.y, 0.0, leap.z) * leap.x * sqrt(down) - vec3(0.0, leap.x * down, 0.0);
    vec2 toEye = cameraPosition.xz - middle.xz;
    vec2 facing = reach > 0.001 ? leap.yz / reach : toEye / max(length(toEye), 0.001);
    vSide = vec3(-facing.y, 0.0, facing.x);
    // El viento la abre y la mece más cuanto más cae.
    float wide = spot.w * (0.62 + 0.38 * smoothstep(0.0, 0.35, down)) + leap.x * 0.07 * down * down;
    float sway = leap.x * 0.012 * down * down * sin(time * 0.5 + leap.w * 9.0 + down * 3.0);
    vec3 at = middle + vSide * (position.x * wide + sway) + vec3(facing.x, 0.0, facing.y) * wide * 0.3 * (0.25 - position.x * position.x);
    vAt = at;
    gl_Position = projectionMatrix * viewMatrix * vec4(at, 1.0);
  }
`;

const fragment = /* glsl */ `
  ${AIR}
  uniform sampler2D clouds;
  uniform float time;
  varying vec2 vUv;
  varying vec4 vPaint;
  varying vec3 vSide, vDrop, vAt;

  void main() {
    float tall = vDrop.x, wide = vDrop.y, u = vUv.x * 2.0, down = vUv.y;
    // Cuanto más cae, más corre: los hilos se estiran con la raíz de lo caído.
    float run = sqrt(down * tall) * 1.6 - time * 2.2;
    float across = vUv.x * clamp(wide / 9.0, 0.25, 3.0) + vDrop.z * 7.0;
    float threads = texture2D(clouds, vec2(across * 1.3, run * 0.018)).a * 0.55 + texture2D(clouds, vec2(across * 4.1, run * 0.040)).a * 0.45;
    float burst = texture2D(clouds, vec2(across * 0.6, run * 0.045 + 0.3)).r;
    float edge = smoothstep(1.0, 0.35, abs(u) + (0.5 - threads) * 1.1);
    // Una cascada muy alta llega abajo hecha niebla.
    float high = smoothstep(40.0, 400.0, tall);
    float thin = mix(1.0, 0.45, smoothstep(0.25, 1.0, down) * high);
    float alpha = edge * mix(0.30, 1.0, smoothstep(0.30, 0.72, threads * 0.7 + burst * 0.3)) * thin * smoothstep(1.0, mix(0.93, 0.58, high), down + (0.5 - threads) * 0.3 * high) * vPaint.a;
    vec3 front = normalize(cross(vSide, vec3(0.0, 1.0, 0.0)));
    float lit = 0.55 + 0.45 * abs(dot(front, toSun));
    vec3 c = vPaint.rgb * (sun * lit * mix(0.40, 1.05, smoothstep(0.25, 0.75, threads)) + sky * 1.1) * mix(0.75, 1.0, burst);
    gl_FragColor = vec4(through(c, vAt), alpha);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    gl_FragColor.rgb *= gl_FragColor.a;
  }
`;

/** Todas las cascadas, en un solo dibujo. */
export class Falls {
  readonly mesh: Mesh;
  private readonly paint: InstancedBufferAttribute;

  constructor(
    private readonly falls: Full[],
    shared: Uniforms,
  ) {
    const geometry = new InstancedBufferGeometry();
    const points: number[] = [];
    const index: number[] = [];
    for (let i = 0; i <= STEPS; i++) {
      for (const x of [-0.5, 0, 0.5]) points.push(x, i / STEPS, 0);
      if (i < STEPS) for (const k of [0, 1]) index.push(...[0, 1, 3, 3, 1, 4].map((at) => i * 3 + k + at));
    }
    geometry.setAttribute('position', new BufferAttribute(new Float32Array(points), 3));
    geometry.setIndex(index);
    this.paint = new InstancedBufferAttribute(new Float32Array(falls.length * 4), 4);
    geometry.setAttribute('paint', this.paint);
    geometry.setAttribute('spot', new InstancedBufferAttribute(new Float32Array(falls.flatMap(({ at, size }) => [...at, size])), 4));
    const leap = falls.flatMap(({ height, wind }, i) => [height, wind[0], -wind[1], (i * 0.618) % 1]);
    geometry.setAttribute('leap', new InstancedBufferAttribute(new Float32Array(leap), 4));
    const material = new ShaderMaterial({
      vertexShader: vertex,
      fragmentShader: fragment,
      uniforms: shared,
      side: DoubleSide,
      transparent: true,
      depthWrite: false,
      blending: CustomBlending,
      blendSrc: OneFactor,
      blendDst: OneMinusSrcAlphaFactor,
    });
    this.mesh = new Mesh(geometry, material);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 3;
  }

  update(look: (fall: Full) => { color: Color; seen: number }) {
    this.falls.forEach((fall, i) => {
      const { color, seen } = look(fall);
      this.paint.setXYZW(i, color.r, color.g, color.b, Math.min(1, 0.85 * seen));
    });
    this.paint.needsUpdate = true;
  }
}
