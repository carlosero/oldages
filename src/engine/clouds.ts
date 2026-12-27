import { DoubleSide, LinearMipmapLinearFilter, Mesh, PlaneGeometry, RepeatWrapping, Scene, ShaderMaterial, WebGLRenderTarget, type WebGLRenderer } from 'three';
import { paint } from './bed';

const SIZE = 512;

const vertex = /* glsl */ `
  varying vec2 vUv;
  void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;

/** Bultos como los de una coliflor, a cuatro tamaños. Todo se repite sin costura. */
const fragment = /* glsl */ `
  varying vec2 vUv;

  vec2 hash(vec2 p, float n) {
    p = mod(p, n);
    return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453);
  }

  /** Uno en medio de cada bulto y casi cero en las grietas. */
  float bump(vec2 uv, float n) {
    vec2 p = uv * n, i = floor(p), f = p - i;
    float near = 1.0;
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
      vec2 o = vec2(float(x), float(y));
      vec2 r = o + hash(i + o, n) - f;
      near = min(near, dot(r, r));
    }
    return 1.0 - near;
  }

  float wave(vec2 uv, float n) {
    vec2 p = uv * n, i = floor(p), f = p - i;
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i, n).x, hash(i + vec2(1.0, 0.0), n).x, f.x), mix(hash(i + vec2(0.0, 1.0), n).x, hash(i + vec2(1.0), n).x, f.x), f.y);
  }

  float pile(vec2 uv) {
    float big = bump(uv, 4.0);
    float h = big * 0.50 + bump(uv + 0.13, 9.0) * (0.12 + 0.14 * big) + bump(uv + 0.37, 21.0) * 0.14 + bump(uv + 0.71, 47.0) * 0.08;
    return clamp((h - 0.36) * 1.65, 0.0, 1.0);
  }

  void main() {
    float h = pile(vUv), e = 1.0 / 256.0;
    vec2 slope = vec2(pile(vUv + vec2(e, 0.0)) - h, pile(vUv + vec2(0.0, e)) - h) * 7.0;
    float wisp = wave(vUv, 5.0) * 0.45 + wave(vUv, 11.0) * 0.27 + wave(vUv, 23.0) * 0.16 + wave(vUv, 47.0) * 0.12;
    wisp = clamp((wisp - 0.22) * 1.8, 0.0, 1.0);
    gl_FragColor = vec4(h, clamp(slope * 0.5 + 0.5, 0.0, 1.0), wisp);
  }
`;

/**
 * Imagen de nubes que usan el humo, la niebla, la ceniza, el fuego y las cascadas. Se dibuja al cargar,
 * así que no hay que bajar nada. En rojo, el alto de los bultos; en verde y azul, su pendiente; en alfa, jirones.
 */
export function drawClouds(renderer: WebGLRenderer): WebGLRenderTarget {
  const target = new WebGLRenderTarget(SIZE, SIZE, {
    depthBuffer: false,
    generateMipmaps: true,
    minFilter: LinearMipmapLinearFilter,
    wrapS: RepeatWrapping,
    wrapT: RepeatWrapping,
    anisotropy: 4,
  });
  const quad = new Mesh(new PlaneGeometry(2, 2), new ShaderMaterial({ vertexShader: vertex, fragmentShader: fragment, side: DoubleSide, depthTest: false }));
  quad.frustumCulled = false;
  paint(renderer, new Scene().add(quad), target);
  quad.geometry.dispose();
  quad.material.dispose();
  return target;
}
