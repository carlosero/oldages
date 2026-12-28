import {
  BufferAttribute,
  Camera,
  Color,
  CustomBlending,
  DoubleSide,
  HalfFloatType,
  LinearMipmapLinearFilter,
  MaxEquation,
  Mesh,
  OneFactor,
  RGFormat,
  RedFormat,
  Scene,
  ShaderMaterial,
  Shape,
  ShapeGeometry,
  Vector2,
  Vector3,
  WebGLRenderTarget,
  type WebGLRenderer,
} from 'three';

const SIZE = 1024;
/** De lejos se leen reducidas: ni bailan ni cuestan de más. */
const SMALLER = { generateMipmaps: true, minFilter: LinearMipmapLinearFilter } as const;

/** Mira desde arriba: el lienzo es el cuadrado de las imágenes del suelo, con el norte en la primera fila. */
const soilVertex = /* glsl */ `
  uniform float side, grow, low, tall;
  varying float vUp;
  void main() {
    vec4 world = modelMatrix * vec4(position, 1.0);
    vUp = world.y;
    float up = (world.y - low) / tall;
    gl_Position = vec4(world.xz * grow / (side * 0.5), grow > 1.0 ? 0.95 - 0.4 * up : 0.4 - 0.9 * up, 1.0);
  }
`;

const soilFragment = /* glsl */ `
  uniform float base;
  varying float vUp;
  void main() { gl_FragColor = vec4(vUp - base, vUp - base, 0.0, 1.0); }
`;

/** El agua solo cuenta en el segundo número, y solo donde está más alta que el suelo. */
const pondFragment = /* glsl */ `
  uniform float base;
  varying float vUp;
  void main() { gl_FragColor = vec4(-6.0e4, vUp - base, 0.0, 1.0); }
`;

const pierFragment = /* glsl */ `
  uniform float base;
  varying float vUp;
  void main() {
    if (vUp < base) discard;
    gl_FragColor = vec4(1.0);
  }
`;

const zoneVertex = /* glsl */ `
  uniform float side;
  uniform vec2 nudge;
  void main() { gl_Position = vec4(position.xy / (side * 0.5) + nudge, 0.0, 1.0); }
`;

const zoneFragment = /* glsl */ `
  uniform vec3 which;
  void main() { gl_FragColor = vec4(which, 1.0); }
`;

/** Todo a la misma distancia de quien mira: lo que se dibuja no se tapa ni se sale por arriba. */
const flat = (side: number) => ({ side: { value: side }, grow: { value: 1 }, low: { value: 0 }, tall: { value: 1e9 } });

/** Un dibujo suelto, que no se mueve y se tapa por orden. */
function still(mesh: Mesh, order: number): Mesh {
  mesh.matrixAutoUpdate = mesh.matrixWorldAutoUpdate = false;
  mesh.frustumCulled = false;
  mesh.renderOrder = order;
  return mesh;
}

/**
 * Imagen con dos alturas del terreno visto desde arriba, contadas desde `base`: en rojo, el fondo, para que el
 * agua sepa qué tiene debajo a cualquier nivel; en verde, lo que se ve, con las pozas y ríos quietos (`ponds`)
 * por encima, para que la niebla se deshaga al tocarlos.
 */
export function drawBed(renderer: WebGLRenderer, soils: Mesh[], ponds: Mesh[], side: number, base: number): WebGLRenderTarget {
  const target = new WebGLRenderTarget(SIZE, SIZE, { type: HalfFloatType, format: RGFormat, samples: 4, ...SMALLER });
  const scene = new Scene();
  let [low, high] = [Infinity, -Infinity];
  for (const { geometry, matrixWorld } of soils) {
    geometry.computeBoundingBox();
    const box = geometry.boundingBox!.clone().applyMatrix4(matrixWorld);
    [low, high] = [Math.min(low, box.min.y), Math.max(high, box.max.y)];
  }
  // Primero, algo agrandado y por debajo: así el último punto antes del borde del disco no queda vacío.
  for (const [order, grow] of [1.02, 1].entries()) {
    const uniforms = { side: { value: side }, grow: { value: grow }, low: { value: low }, tall: { value: Math.max(high - low, 1) }, base: { value: base } };
    const material = new ShaderMaterial({ vertexShader: soilVertex, fragmentShader: soilFragment, uniforms, side: DoubleSide });
    for (const soil of soils) {
      const copy = new Mesh(soil.geometry, material);
      copy.matrixWorld.copy(soil.matrixWorld);
      scene.add(still(copy, order));
    }
  }
  const uniforms = { ...flat(side), base: { value: base } };
  const highest = { blending: CustomBlending, blendEquation: MaxEquation, blendSrc: OneFactor, blendDst: OneFactor, depthTest: false } as const;
  for (const pond of ponds) {
    const copy = new Mesh(pond.geometry, new ShaderMaterial({ vertexShader: soilVertex, fragmentShader: pondFragment, uniforms, side: DoubleSide, ...highest }));
    copy.matrixWorld.copy(pond.matrixWorld);
    scene.add(still(copy, 2));
  }
  paint(renderer, scene, target);
  for (const child of scene.children) ((child as Mesh).material as ShaderMaterial).dispose();
  return target;
}

/** Imagen con lo construido que asoma del agua, visto desde arriba. */
export function drawPiers(renderer: WebGLRenderer, works: Mesh[], side: number, level: number): WebGLRenderTarget {
  const target = new WebGLRenderTarget(SIZE, SIZE, { format: RedFormat, depthBuffer: false });
  const uniforms = { ...flat(side), base: { value: level } };
  const material = new ShaderMaterial({ vertexShader: soilVertex, fragmentShader: pierFragment, uniforms, side: DoubleSide, depthTest: false });
  const scene = new Scene();
  for (const work of works) {
    const copy = new Mesh(work.geometry, material);
    copy.matrixWorld.copy(work.matrixWorld);
    scene.add(still(copy, 0));
  }
  paint(renderer, scene, target);
  material.dispose();
  return target;
}

/** Imagen con las zonas del agua que son otra pieza: una en rojo, otra en verde y otra en azul. */
export function drawZones(renderer: WebGLRenderer, zones: number[][][][], side: number): WebGLRenderTarget {
  const target = new WebGLRenderTarget(SIZE, SIZE, { samples: 4, depthBuffer: false, ...SMALLER });
  const scene = new Scene();
  // Se dibujan ocho veces, cada una corrida un poco, y se suman: así el borde queda suave.
  const SOFT = 8;
  zones.forEach((rings, at) => {
    const which = new Vector3(Number(at === 0), Number(at === 1), Number(at === 2)).divideScalar(SOFT);
    const shapes = rings.map((ring) => {
      const shape = new Shape();
      ring.forEach(([x, z], i) => (i ? shape.lineTo(x, z) : shape.moveTo(x, z)));
      return shape;
    });
    const geometry = new ShapeGeometry(shapes);
    for (let k = 0; k < SOFT; k++) {
      const [turn, far] = [(k * Math.PI) / 4, (k % 2 ? 3 : 1.4) / SIZE];
      const material = new ShaderMaterial({
        vertexShader: zoneVertex,
        fragmentShader: zoneFragment,
        uniforms: { side: { value: side }, which: { value: which }, nudge: { value: new Vector2(Math.cos(turn) * far, Math.sin(turn) * far) } },
        side: DoubleSide,
        depthTest: false,
        transparent: true,
        blending: CustomBlending,
        blendSrc: OneFactor,
        blendDst: OneFactor,
      });
      scene.add(still(new Mesh(geometry, material), 0));
    }
  });
  paint(renderer, scene, target);
  for (const child of scene.children as Mesh[]) {
    child.geometry.dispose();
    (child.material as ShaderMaterial).dispose();
  }
  return target;
}

/** Dibuja una escena suelta en una imagen, sobre fondo vacío, y deja la tarjeta como estaba. */
export function paint(renderer: WebGLRenderer, scene: Scene, target: WebGLRenderTarget) {
  const color = renderer.getClearColor(new Color());
  const alpha = renderer.getClearAlpha();
  renderer.setClearColor(0, 0);
  renderer.setRenderTarget(target);
  renderer.clear();
  renderer.render(scene, new Camera());
  renderer.setRenderTarget(null);
  renderer.setClearColor(color, alpha);
}

/**
 * Para cada punto, lo que miran hacia arriba las caras que lo tocan: la más empinada y la media. 1 es suelo llano, 0 una
 * pared y -1 un techo. La primera se queda un poco corta adrede, para no corregir nunca una cara bien calculada.
 */
export function slopesOf({ geometry, matrixWorld }: Mesh): BufferAttribute {
  const position = geometry.getAttribute('position');
  const index = geometry.getIndex()!;
  const slopes = new Float32Array(position.count * 2);
  const faces = new Uint16Array(position.count);
  for (let i = 0; i < position.count; i++) slopes[2 * i] = 1;
  const [a, b, c] = [new Vector3(), new Vector3(), new Vector3()];
  for (let i = 0; i < index.count; i += 3) {
    const corners = [index.getX(i), index.getX(i + 1), index.getX(i + 2)];
    [a, b, c].forEach((point, k) => point.fromBufferAttribute(position, corners[k]).applyMatrix4(matrixWorld));
    const { x, y, z } = b.sub(a).cross(c.sub(a));
    const flat = y / (Math.hypot(x, y, z) || 1);
    for (const corner of corners) {
      slopes[2 * corner] = Math.min(slopes[2 * corner], flat - 0.02);
      slopes[2 * corner + 1] += flat;
      faces[corner]++;
    }
  }
  for (let i = 0; i < position.count; i++) slopes[2 * i + 1] /= faces[i] || 1;
  return new BufferAttribute(slopes, 2);
}
