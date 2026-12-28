import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { BufferAttribute, BufferGeometry, Color, Mesh, Ray, Vector3, Vector4, type ShaderMaterial } from 'three';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { addFiles, buildScenes, readModel } from '../scripts/build-content.mjs';
import { Ash } from '../src/engine/ash';
import { slopesOf } from '../src/engine/bed';
import { complete, countOf, Emitters, placePuff, type Emitter, type Puff } from '../src/engine/emitters';
import { cellsFor, Heights, insideRing } from '../src/engine/heights';
import { spreadLabels, type Placed } from '../src/engine/labels';
import { clipOf, limitsOf } from '../src/engine/limits';
import { entryFor, motionOf } from '../src/engine/motions';
import { ruleFor } from '../src/engine/ruler';
import { airOf, presenceOf } from '../src/engine/sky';
import { emptySpot, Track } from '../src/engine/tracks';
import { runOf, sideOf, Surge } from '../src/engine/surge';
import { levelAt, rimOf, seaText, shownAt, stopFor, WaterRim } from '../src/engine/water';
import { findWorld, worlds } from '../src/lib/content';
import { findScene, groundOf, toStage, type MaquetteScene, type SceneVersion } from '../src/lib/scenes';

const FOLDER = 'content/escenas';
const names = readdirSync(FOLDER).filter((file) => file.endsWith('.json')).map((file) => file.replace('.json', ''));
const read = (name: string) => JSON.parse(readFileSync(`${FOLDER}/${name}.json`, 'utf8')) as MaquetteScene;

const source = () => ({ giza: read('giza') as any });
const giza = () => structuredClone(findWorld('E10')!);
const scene = findScene('E10')!;

describe('textos de la maqueta', () => {
  it('apunta en el mundo qué versiones se visitan por dentro', () => {
    const world = giza();
    for (const version of world.versions) delete version.maquette;
    buildScenes(source(), [world]);
    expect(world.versions.filter((version) => version.maquette).map(({ id }) => id)).toEqual(['evidencia', 'alterwelt']);
  });

  const sea = { stops: [{ label: 'Antes', level: -10, note: 'Seco.' }, { label: 'Hoy', level: 0, note: 'Mojado.' }] };

  it.each([
    ['una pieza comprobada sin fuente', /piramide: falta su fuente/, (s: ReturnType<typeof source>) => (s.giza.versions.evidencia.pieces[0].sources = [])],
    ['un relato sin lo que tiene en contra', /bloques: falta su fuente o lo que tiene en contra/, (s: ReturnType<typeof source>) => delete s.giza.versions.alterwelt.pieces[0].against],
    ['Alterwelt sin lo que tiene en contra', /alterwelt: falta lo que tiene en contra/, (s: ReturnType<typeof source>) => delete s.giza.versions.alterwelt.against],
    ['una marca fuera de la maqueta', /piramide: la marca cae fuera/, (s: ReturnType<typeof source>) => (s.giza.versions.evidencia.pieces[0].pins = [[9000, 0, 0]])],
    ['un nivel inventado', /nivel desconocido «seguro»/, (s: ReturnType<typeof source>) => (s.giza.versions.evidencia.pieces[0].level = 'seguro')],
    ['un relato antiguo sin decir de qué texto sale', /piramide: falta su fuente/, (s: ReturnType<typeof source>) => Object.assign(s.giza.versions.evidencia.pieces[0], { level: 'relato', sources: [], against: 'No hay restos.' })],
    ['una maqueta sin radio', /evidencia: falta el centro o el radio/, (s: ReturnType<typeof source>) => delete s.giza.radius],
    ['un mar con una sola parada', /el mar necesita al menos dos paradas/, (s: ReturnType<typeof source>) => (s.giza.versions.evidencia.sea = { stops: sea.stops.slice(1) })],
    ['una pieza que depende de un mar que no hay', /piramide: tiene «span», pero esa versión no tiene mar/, (s: ReturnType<typeof source>) => (s.giza.versions.evidencia.pieces[0].span = [0, 1])],
    ['una pieza que dura más que el mar', /«span» se sale de las paradas/, (s: ReturnType<typeof source>) => Object.assign(s.giza.versions.evidencia, { sea }) && (s.giza.versions.evidencia.pieces[0].span = [0, 4])],
    ['una pieza que solo existe entre dos paradas', /«span» no incluye ninguna parada/, (s: ReturnType<typeof source>) => Object.assign(s.giza.versions.evidencia, { sea }) && (s.giza.versions.evidencia.pieces[0].span = [0.2, 0.8])],
    ['una marca que flota donde no hay mar', /piramide: tiene «buoy», pero esa versión no tiene mar/, (s: ReturnType<typeof source>) => (s.giza.versions.evidencia.pieces[0].buoy = true)],
  ])('no deja pasar %s', (_, message, spoil) => {
    const broken = source();
    spoil(broken);
    expect(() => buildScenes(broken, [giza()])).toThrow(message);
  });

  it('lo que solo está para comparar se queda sin nivel', () => {
    const scenes = source();
    const [first, second] = scenes.giza.versions.evidencia.pieces;
    first.compare = true;
    delete second.level;
    second.compare = true;
    buildScenes(scenes, [giza()]);
    expect([first.level, second.level]).toEqual([undefined, undefined]);
  });

  it('cada versión puede tener su propio centro y su radio', () => {
    const scenes = source();
    Object.assign(scenes.giza.versions.alterwelt, { center: [370, -210], radius: 1400 });
    buildScenes(scenes, [giza()]);
    expect(scenes.giza.versions.evidencia).toMatchObject({ center: [380, -200], radius: 1200 });
    expect(scenes.giza.versions.alterwelt).toMatchObject({ center: [370, -210], radius: 1400 });
  });

  it('la cámara se queda quieta entre dos versiones del mismo sitio, y vuela si cambia el disco o si una lo pide', () => {
    const { evidencia, alterwelt } = scene.versions;
    const ground = groundOf(scene, 'evidencia', evidencia);
    expect(groundOf(scene, 'alterwelt', alterwelt)).toBe(ground);
    expect(groundOf(scene, 'alterwelt', { ...alterwelt, radius: 1400 })).not.toBe(ground);
    expect(groundOf(scene, 'alterwelt', { ...alterwelt, center: [0, 0] })).not.toBe(ground);
    expect(groundOf(scene, 'alterwelt', { ...alterwelt, fly: true })).not.toBe(ground);
  });

  it('pasa de metros al este y al norte a los ejes del dibujo', () => {
    expect(toStage(scene.versions.evidencia, [380, -200, 60])).toEqual([0, 60, 0]);
    expect(toStage(scene.versions.evidencia, [480, -100, 20])).toEqual([100, 20, -100]);
  });
});

describe('direcciones de la maqueta', () => {
  let app: typeof import('../src/lib/app');
  beforeAll(async () => {
    vi.stubGlobal('location', { hash: '' });
    app = await import('../src/lib/app');
  });

  it('entra por la ficha, con versión y con pieza', () => {
    const inside = (hash: string) => {
      const { world, version, inside, piece } = app.parseRoute(hash);
      return [world?.id, version?.id, inside, piece];
    };
    expect(inside('#/E10')).toEqual(['E10', 'evidencia', false, null]);
    expect(inside('#/E10/maqueta')).toEqual(['E10', 'evidencia', true, null]);
    expect(inside('#/E10/maqueta/rampas')).toEqual(['E10', 'evidencia', true, 'rampas']);
    expect(inside('#/E10/alterwelt/maqueta/luz')).toEqual(['E10', 'alterwelt', true, 'luz']);
  });

  it('una versión sin maqueta se queda en su ficha', () => {
    const [world, version] = worlds.flatMap((other) => other.versions.map((option) => [other, option] as const)).find(([, option]) => !option.maquette)!;
    expect(app.parseRoute(app.insideHref(world, version))).toMatchObject({ world, version, inside: false, piece: null });
  });

  it('cada dirección que escribe se vuelve a leer igual', () => {
    for (const world of worlds) {
      for (const version of world.versions.filter((option) => option.maquette)) {
        for (const piece of [null, ...findScene(world.id)!.versions[version.id].pieces.map(({ id }) => id)]) {
          expect(app.parseRoute(app.insideHref(world, version, piece))).toMatchObject({ world, version, inside: true, piece });
        }
      }
    }
  });
});

describe('recorridos', () => {
  const light = [[1, 1, 1], [0, 0, 0]];
  const east = new Track({ points: [[0, 0, 0], [100, 10, 0]], a: light, b: light });
  const at = (track: Track, start: number, speed: number, time: number, side = 0) => track.at({ start, side, speed }, time, emptySpot());

  it('avanza, sube y toma la luz de donde está', () => {
    expect(at(east, 10, 2, 20, 3)).toMatchObject({ x: 50, y: 5, z: -3, dx: 1, dz: 0, slope: 0.1, shown: 1, a: [0.5, 0.5, 0.5] });
  });

  it('puede ir al revés y vuelve a empezar al llegar al final', () => {
    expect(at(east, 10, -1, 20)).toMatchObject({ x: 90, dx: -1, slope: -0.1 });
    expect(at(east, 90, 1, 30).x).toBeCloseTo(20);
  });

  it('encoge en las puntas, salvo si el recorrido es una vuelta', () => {
    expect(at(east, 0, 0, 0).shown).toBe(0);
    const loop = new Track({ points: [[0, 0, 0], [30, 0, 0], [0, 0, 0]], a: [...light, light[0]], b: [...light, light[0]] });
    expect(at(loop, 0, 0, 0).shown).toBe(1);
  });

  it('en un recorrido corto encoge solo en las puntas', () => {
    const short = new Track({ points: [[0, 0, 0], [6, 0, 0]], a: light, b: light });
    expect(at(short, 3, 0, 0).shown).toBe(1);
  });
});

describe('movimientos', () => {
  const bulk = { tall: 6, wide: 1 };

  it('cada modelo se mueve según su nombre, y anda solo si sigue un recorrido', () => {
    expect(motionOf('man-walk', true, bulk)).toEqual({ WALK: '' });
    expect(motionOf('man-stand', false, bulk)).toEqual({});
    expect(motionOf('man-work', false, bulk)).toEqual({ WORK: '' });
    expect(motionOf('tree-oak', false, bulk)).toEqual({ SWAY: '0.005' });
    expect(motionOf('jars', false, bulk)).toEqual({});
  });

  it('manda lo que diga la maqueta, y gana el nombre más largo', () => {
    const own = { slab: { MOVING: '', HOVER: '0.55', PACE: '0.9' }, man: {}, 'man-row': { WORK: '' } };
    expect(motionOf('slab', true, bulk, own)).toEqual({ HOVER: '0.55', PACE: '0.9' });
    expect(motionOf('slab', false, bulk, own)).toEqual({});
    expect(motionOf('man-walk', true, bulk, own)).toEqual({});
    expect(motionOf('man-row-b', false, bulk, own)).toEqual({ WORK: '' });
    expect(motionOf('mango', false, bulk, own)).toEqual({});
  });

  it('la imagen de unas copias se pide por cómo empieza su nombre, y gana el más largo', () => {
    const skins = { crown: ['follaje', 560], 'crown-low': ['musgo', 4] };
    expect(entryFor('crown-3', skins)).toEqual(['follaje', 560]);
    expect(entryFor('crown-low-1', skins)).toEqual(['musgo', 4]);
    expect(entryFor('crowned', skins)).toBeUndefined();
    expect(entryFor('crown')).toBeUndefined();
  });

  it('lo que anda con muchas patas sabe hasta dónde llega su cuerpo, y los remos son de los barcos en marcha', () => {
    const own = { bug: { CRAWL: '' }, crab: { CRAWL: '4.0', BODY: '0.2' }, galley: { FLOAT: '', ROW: '2.75' } };
    expect(motionOf('bug', true, bulk, own)).toEqual({ CRAWL: '1.6', BODY: '0.35' });
    expect(motionOf('crab', true, bulk, own)).toEqual({ CRAWL: '4.0', BODY: '0.2' });
    expect(motionOf('bug', false, bulk, own)).toEqual({});
    expect(motionOf('galley-a', true, bulk, own)).toEqual({ FLOAT: '', ROW: '2.75' });
    expect(motionOf('galley-a', false, bulk, own)).toEqual({ FLOAT: '' });
  });

  it('las medidas que pone la página llevan punto decimal', () => {
    for (const value of Object.values(motionOf('bird-a', false, { tall: 1, wide: 100 / 12 }))) expect(value).toMatch(/^\d+\.\d+$/);
  });
});

describe('alturas', () => {
  const heights = new Heights(100, 10);
  for (let x = -90; x < 100; x += 20) for (let z = -90; z < 100; z += 20) heights.add(x, Math.abs(x) < 20 ? 50 : 0, z);
  heights.fill();

  it('una marca se esconde detrás de lo que la tapa', () => {
    const mark = { x: -90, y: 5, z: 0 };
    expect(heights.hides(mark, { x: 300, y: 20, z: 0 })).toBe(true);
    expect(heights.hides(mark, { x: 300, y: 400, z: 0 })).toBe(false);
    expect(heights.hides(mark, { x: -300, y: 20, z: 0 })).toBe(false);
  });

  it('rellena las casillas vacías y no sabe nada fuera', () => {
    const holed = new Heights(100, 10);
    holed.add(-10, 30, 10);
    expect(holed.at(10, 10)).toBe(-Infinity);
    holed.fill();
    expect(holed.at(10, 10)).toBe(30);
    expect(holed.at(500, 0)).toBe(-Infinity);
  });

  it('cada punto del terreno sabe lo empinadas que son la peor cara que lo toca y la media', () => {
    const geometry = new BufferGeometry();
    // Un llano de dos triángulos y una pared que nace en su borde este.
    geometry.setAttribute('position', new BufferAttribute(new Float32Array([0, 0, 0, 4, 0, 0, 0, 0, -4, 4, 0, -4, 4, 9, 0]), 3));
    geometry.setIndex([0, 1, 2, 1, 3, 2, 1, 3, 4]);
    const slopes = [...slopesOf(new Mesh(geometry)).array].map((flat) => Number(flat.toFixed(2)) + 0);
    expect(slopes.filter((_, i) => i % 2 === 0)).toEqual([0.98, -0.02, 0.98, -0.02, -0.02]);
    // La media deja pasar poco a poco del llano a la pared.
    expect(slopes.filter((_, i) => i % 2 === 1)).toEqual([1, 0.67, 1, 0.5, 0]);
  });

  it('la cuadrícula es más fina en un disco pequeño', () => {
    expect([1200, 11000, 250, 150, 40].map(cellsFor)).toEqual([160, 160, 160, 267, 480]);
  });

  it('reconoce si un punto cae dentro de una zona', () => {
    const ring = [[0, 0], [10, 0], [10, 10], [0, 10]];
    expect(insideRing(ring, 5, 5)).toBe(true);
    expect(insideRing(ring, 15, 5)).toBe(false);
  });

  /** Suelo llano de un kilómetro con una copa en alto y una torre de dos kilómetros. */
  const plain = () => {
    const made = new Heights(500, 100);
    for (let x = -495; x < 500; x += 10) for (let z = -495; z < 500; z += 10) made.add(x, 0, z);
    for (let x = -205; x < -100; x += 5) for (let z = -50; z < 50; z += 5) for (const y of [60, 90]) made.addWork(x, y, z);
    for (let x = 100; x < 200; x += 5) for (let z = -50; z < 50; z += 5) for (const y of [0, 2000]) made.addWork(x, y, z);
    made.fill();
    return made;
  };

  it('la cámara puede pasar por debajo de una copa', () => {
    const at = plain();
    expect(at.escape({ x: -150, y: 30, z: 0 }, { x: -150, y: 0, z: 300 }, 5)).toBeNull();
    expect(at.escape({ x: -150, y: 58, z: 0 }, { x: -150, y: 0, z: 300 }, 5)).toMatchObject({ y: 55 });
    expect(at.escape({ x: -150, y: 85, z: 0 }, { x: -150, y: 0, z: 300 }, 5)).toMatchObject({ y: 95 });
    expect(at.hides({ x: -300, y: 1, z: 0 }, { x: 0, y: 40, z: 0 })).toBe(false);
  });

  it('sale de una torre de lado, sin subirse a ella', () => {
    const target = { x: 150, y: 0, z: 200 };
    const out = plain().escape({ x: 150, y: 20, z: 40 }, target, 5)!;
    expect(out.y).toBeLessThan(40);
    expect(out.z).toBeGreaterThan(50);
  });

  it('no baja del suelo ni del agua', () => {
    const at = plain();
    expect(at.escape({ x: 0, y: -20, z: 0 }, { x: 0, y: 0, z: 300 }, 5)).toMatchObject({ y: 5 });
    at.level = 30;
    expect(at.escape({ x: 0, y: 20, z: 0 }, { x: 0, y: 0, z: 300 }, 5)).toMatchObject({ y: 35 });
  });

  it('la distancia a lo más cercano nunca se pasa de la verdadera', () => {
    const at = plain();
    expect(at.reach({ x: 0, y: 70, z: 300 })).toBeLessThanOrEqual(70);
    expect(at.reach({ x: 0, y: 70, z: 300 })).toBeGreaterThan(60);
    expect(at.reach({ x: 90, y: 1000, z: 0 })).toBeLessThanOrEqual(10);
  });

  /** Disco de 500 metros con una pared de verdad de 100 y, encima, una copa supuesta de 300 a 400. */
  const stacked = (apart = false) => {
    const made = new Heights(520, 100, 500);
    made.apart = apart;
    for (let x = -500; x <= 500; x += 5) for (let z = -500; z <= 500; z += 5) made.add(x, 0, z);
    made.startWork();
    for (let x = -100; x <= 100; x += 5) for (let z = -100; z <= 100; z += 5) for (const y of [0, 100]) made.addWork(x, y, z);
    made.startWork(true);
    for (let x = -300; x <= 300; x += 5) for (let z = -300; z <= 300; z += 5) for (const y of [300, 400]) made.addWork(x, y, z);
    made.fill();
    return made;
  };

  it('la cámara cabe entre dos obras que están una encima de otra', () => {
    const at = stacked();
    expect(at.blocks({ x: 0, y: 200, z: 0 }, 5)).toBe(false);
    expect(at.blocks({ x: 0, y: 50, z: 0 }, 5)).toBe(true);
    expect(at.blocks({ x: 0, y: 350, z: 0 }, 5)).toBe(true);
    expect(at.escape({ x: 0, y: 90, z: 0 }, { x: 0, y: 100, z: 300 }, 5)).toMatchObject({ y: 105 });
    expect(at.hides({ x: 0, y: 110, z: 0 }, { x: 900, y: 200, z: 0 })).toBe(false);
    expect(at.reach({ x: 0, y: 200, z: 0 })).toBe(100);
  });

  it('siempre encuentra un sitio libre, y desde él ya no se mueve', () => {
    const at = stacked();
    for (let y = -20; y < 430; y += 7.3) {
      const eye = { x: 3.7, y, z: -1.9 };
      const out = at.escape(eye, { x: 0, y: 250, z: 480 }, 3.3) ?? eye;
      expect(Object.values(out).every(Number.isFinite), `${y}`).toBe(true);
      expect(at.blocks(out, 3.3), `${y}`).toBe(false);
    }
  });

  it('al separar, lo supuesto deja de tapar y de frenar', () => {
    const at = stacked();
    const [mark, eye] = [{ x: 0, y: 110, z: 0 }, { x: 200, y: 900, z: 0 }];
    expect(at.hides(mark, eye)).toBe(true);
    at.apart = true;
    expect(at.hides(mark, eye)).toBe(false);
    expect(at.blocks({ x: 0, y: 350, z: 0 }, 5)).toBe(false);
    expect(at.at(0, 0)).toBe(100);
    at.apart = false;
    expect(at.hides(mark, eye)).toBe(true);
    expect(at.at(0, 0)).toBe(400);
  });

  it('da igual separar antes o después de montarla', () => {
    const [before, after] = [stacked(true), stacked()];
    after.apart = true;
    for (const y of [50, 200, 350]) expect(before.blocks({ x: 0, y, z: 0 }, 5)).toBe(after.blocks({ x: 0, y, z: 0 }, 5));
    expect(before.reach({ x: 0, y: 350, z: 0 })).toBe(after.reach({ x: 0, y: 350, z: 0 }));
    expect(after.reach({ x: 0, y: 350, z: 0 })).toBeGreaterThan(stacked().reach({ x: 0, y: 350, z: 0 }));
  });

  it('una marca en el corte, bajo el suelo, se ve desde fuera y no desde el otro lado', () => {
    const at = stacked();
    expect(at.hides({ x: 497, y: -40, z: 0 }, { x: 1500, y: 60, z: 0 })).toBe(false);
    expect(at.hides({ x: 497, y: -40, z: 0 }, { x: -1500, y: 60, z: 0 })).toBe(true);
    // Lo que cuelga por debajo del disco se ve desde cualquier lado.
    at.foot = -100;
    expect(at.hides({ x: 200, y: -300, z: 0 }, { x: 1500, y: -100, z: 0 })).toBe(false);
    expect(at.hides({ x: 200, y: -90, z: 0 }, { x: 1500, y: -60, z: 0 })).toBe(true);
  });
});

describe('límites de la cámara', () => {
  it('en Giza son los de siempre', () => {
    const limits = limitsOf({ radius: 1200, reach: 1200, low: -46, high: 150, ground: 40 }, 150);
    expect(limits.closest).toBeCloseTo(70, 0);
    expect(limits.gap).toBeCloseTo(7, 0);
    expect(limits.whole).toBeCloseTo(1344);
  });

  it.each([[40, 12], [60, 25], [1200, 150], [2500, 2450], [10000, 24000], [15000, 900]])(
    'con %i metros de radio y %i de alto todo cabe y nada parpadea',
    (radius, high) => {
      const extent = { radius, reach: radius * 1.2, low: -radius * 0.04, high, ground: 0 };
      const { closest, gap, whole, roam, middle } = limitsOf(extent, radius / 8);
      expect(closest).toBeLessThan(radius / 8);
      expect(whole).toBeGreaterThanOrEqual(Math.max(radius, high * 0.75));
      expect(Math.hypot(0, high - middle)).toBeLessThanOrEqual(roam);
      const away = whole / Math.tan((20 * Math.PI) / 180);
      const clip = (y: number, z: number, nearest: number) => clipOf({ x: 0, y, z }, Math.hypot(y, z), extent, gap, () => nearest);
      // De lejos el reparto de la precisión es muy bueno; de cerca, nada se corta por delante.
      const [near, far] = clip(away * 0.4, away, away);
      expect(far / near).toBeLessThan(40);
      expect(far).toBeGreaterThan(away + radius);
      const [close, wide] = clip(gap, radius / 2, gap);
      expect(close).toBeLessThan(gap / 2);
      expect(close).toBeGreaterThan(0);
      // Con 24 bits, dos caras a un metro por cada kilómetro de distancia todavía se distinguen.
      expect(((radius * radius) / close / 2 ** 24)).toBeLessThan(radius / 1000);
      expect(wide).toBeGreaterThan(radius * 1.5);
    },
  );
});

describe('cielo', () => {
  const day = { height: 47, sun: [0.987, 0.888, 0.73], sky: [0.15, 0.198, 0.3] } as const;
  const moon = { height: 41, sun: [0.19, 0.273, 0.414], sky: [0.072, 0.104, 0.2] } as const;
  const grey = ([r, g, b]: readonly [number, number, number]) => 0.3 * r + 0.59 * g + 0.11 * b;

  it('al llegar a Giza no hay ninguno, y a ras de suelo está entero', () => {
    for (const { view: { from }, radius } of Object.values(scene.versions)) expect(presenceOf(from[1], from[2] / radius)).toBe(0);
    expect(presenceOf(88, 0.1)).toBe(0);
    expect(presenceOf(5, 0.1)).toBe(1);
    expect(presenceOf(-30, 0.1)).toBe(1);
  });

  it('aparece poco a poco, tanto al bajar como al acercarse', () => {
    for (let tilt = 90; tilt > -90; tilt -= 0.5) expect(presenceOf(tilt - 0.5, 0.2) - presenceOf(tilt, 0.2)).toSatisfy((step: number) => step >= 0 && step < 0.05);
    for (let away = 3; away > 0.01; away *= 0.98) expect(presenceOf(5, away * 0.98) - presenceOf(5, away)).toSatisfy((step: number) => step >= 0 && step < 0.05);
  });

  it('sale de la luz de la maqueta: de día azul arriba y claro en el horizonte, y con luna, estrellas', () => {
    const { zenith, horizon, stars } = airOf(day, 1200);
    expect(zenith[2]).toBeGreaterThan(zenith[0] * 3);
    expect(grey(horizon)).toBeGreaterThan(grey(zenith) * 2);
    expect(stars).toBe(0);
    const night = airOf(moon, 1200);
    expect(night.stars).toBe(1);
    expect(grey(night.horizon)).toBeLessThan(0.08);
  });

  it('un sol bajo y fuerte no quema el horizonte', () => {
    const low = airOf({ height: 12, sun: [2.419, 1.839, 1.21], sky: [0.374, 0.476, 0.663] }, 40);
    expect(Math.max(...low.horizon)).toBeLessThan(0.8);
    expect(low.stars).toBe(0);
  });

  it('manda lo que pida la maqueta, y lo demás se queda como estaba', () => {
    const usual = airOf(day, 1200);
    expect(airOf({ ...day, air: { haze: 900, stars: 0.5 } }, 1200)).toEqual({ ...usual, haze: 900, stars: 0.5 });
  });
});

describe('escala', () => {
  it.each([[1, 100, '100 m'], [20, 100, '2 km'], [0.25, 80, '20 m'], [0.5, 100, '50 m'], [0.003, 67, '20 cm'], [100, 100, '10 km'], [0.0001, 100, '1 cm'], [0.00005, 100, '5 mm'], [0.00001, 100, '1 mm']])(
    'a %d metros por punto mide %i puntos y dice «%s»',
    (scale, width, text) => {
      const rule = ruleFor(scale);
      expect(Math.round(rule.width)).toBe(width);
      expect(rule.text).toBe(text);
    },
  );

  it('siempre cabe y nunca es diminuta', () => {
    for (let scale = 0.00001; scale < 200; scale *= 1.07) {
      expect(ruleFor(scale).width).toBeGreaterThanOrEqual(48 - 1e-9);
      expect(ruleFor(scale).width).toBeLessThanOrEqual(120 + 1e-9);
    }
  });
});

describe('mar', () => {
  it('entre dos paradas el agua queda a media altura', () => {
    const levels = [-95, -60, 0];
    expect([-1, 0, 0.5, 1, 1.5, 2, 9].map((at) => levelAt(levels, at))).toEqual([-95, -95, -77.5, -60, -30, 0, 0]);
  });

  it('la altura se lee en metros, con su signo', () => {
    const coast = [-96, -60, 0, 14];
    expect([0, 0.5, 1.99, 2, 3].map((at) => seaText(coast, at, 'es'))).toEqual(['−96 m', '−78 m', '−1 m', '0 m', '+14 m']);
    expect(seaText([0, 1200], 1, 'es')).toBe('+1200 m');
    // Con pocos metros de por medio, uno a uno iría a saltos.
    expect([0, 0.5, 1].map((at) => seaText([0, 1.5], at, 'es'))).toEqual(['0 m', '+0,8 m', '+1,5 m']);
    expect(seaText([0, 1.5], 0.5, 'en')).toBe('+0.8 m');
  });

  it('al ir a una pieza, el mar se mueve lo justo para que se vea', () => {
    const levels = [0, 14, 44, 112];
    const above = (height: number) => (at: number) => levelAt(levels, at) <= height;
    expect(stopFor(levels, above(104), 3)).toBe(2); // el templo, desde el final
    expect(stopFor(levels, above(18), 3)).toBe(1);
    expect(stopFor(levels, above(18), 0)).toBe(0); // ya se ve: no se mueve
    expect(stopFor(levels, above(50), 1.4)).toBe(1.4);
    expect(stopFor(levels, above(-5), 2)).toBe(2); // no se ve nunca
    expect(stopFor(levels, (at) => shownAt([2.85, 3], at) === 1, 0)).toBe(3);
  });

  it('una pieza aparece y se va poco a poco', () => {
    expect([0, 0.75, 1, 2, 2.5, 2.75, 3].map((at) => shownAt([1, 2.5], at))).toEqual([0, 0, 1, 1, 1, 0, 0]);
    expect(shownAt([1, 2], 0.875)).toBeCloseTo(0.5);
    expect(shownAt(undefined, 5)).toBe(1);
  });

  it('el canto del agua va del fondo a la superficie, y termina donde el borde sale a la luz', () => {
    // Borde de cuatro puntos: dos hundidos y dos en seco, con su cara de abajo a -50.
    const top = [[10, -8, 0], [0, -4, 10], [-10, 6, 0], [0, 12, -10]];
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Float32Array([...top, ...top.map(([x, , z]) => [x, -50, z])].flat()), 3));
    const edge = new Mesh(geometry);
    const rim = rimOf(edge);
    expect(rim).toHaveLength(4);
    const water = new WaterRim(rim);
    const wet = () => {
      const at = water.geometry.getAttribute('position');
      let [low, high, area] = [Infinity, -Infinity, 0];
      for (let i = 0; i < (water.geometry.drawRange.count / 6) * 4; i += 4) {
        const tall = at.getY(i + 3) - at.getY(i) + (at.getY(i + 2) - at.getY(i + 1));
        area += (Math.hypot(at.getX(i + 1) - at.getX(i), at.getZ(i + 1) - at.getZ(i)) * tall) / 2;
        for (let k = 0; k < 4; k++) [low, high] = [Math.min(low, at.getY(i + k)), Math.max(high, at.getY(i + k))];
      }
      return { low, high, area };
    };
    water.raise(0);
    expect(wet()).toMatchObject({ low: -8, high: 0 });
    const before = wet().area;
    water.raise(3);
    expect(wet()).toMatchObject({ low: -8, high: 3 });
    expect(wet().area).toBeGreaterThan(before);
    water.raise(-20);
    expect(wet().area).toBe(0);
  });
});

describe('emisores', () => {
  const state = { supposed: { value: 0 }, tint: { value: new Color() }, picked: { value: 0 }, shown: { value: 1 } };
  const sizes: Record<Emitter['kind'], [number, number][]> = {
    smoke: [[0.4, 8], [3, 200]],
    steam: [[1, 10], [60, 800]],
    ash: [[600, 24000]],
    fire: [[0.5, 0.8], [40, 60]],
    mist: [[30, 2], [3000, 400]],
    fall: [[8, 900]],
    spray: [[3, 2], [80, 60]],
    surge: [],
    rain: [],
  };

  it.each(Object.entries(sizes).flatMap(([kind, list]) => list.map(([size, height]) => [kind as Emitter['kind'], size, height] as const)))(
    '%s de %d por %d metros se queda en su sitio y cuesta poco',
    (kind, size, height) => {
      const emitter = complete({ kind, at: [0, 100, 0], size, height, wind: [0.2, 0] }, state);
      const count = countOf(emitter);
      expect(count).toBeLessThanOrEqual(70);
      const puff: Puff = { x: 0, y: 0, z: 0, size: 1, tall: 1, turn: 0, alpha: 0, look: 0 };
      for (let k = 0; k < count; k++) {
        for (const time of [0, 7.3, 500]) {
          placePuff(emitter, k, count, k / count, (k * 0.381) % 1, time, 0.3, puff);
          expect(Object.values(puff).every(Number.isFinite)).toBe(true);
          expect(Math.hypot(puff.x, puff.z)).toBeLessThan(size * 1.3 + height * 0.5);
          expect(Math.abs(puff.y - 100)).toBeLessThan(height * 2.6);
          expect(puff.alpha).toBeGreaterThanOrEqual(0);
        }
      }
    },
  );

  it('una tormenta nunca da más de tres destellos por segundo', () => {
    const ash = new Ash(complete({ kind: 'ash', at: [0, 0, 0], size: 500, height: 9000, bolts: 600 }, state), { split: { value: 0 } });
    const flash = (ash as unknown as { flash: { value: { w: number } } }).flash.value;
    const eye = new Vector3(20000, 3000, 0);
    ash.update(0, eye);
    expect(flash.w).toBe(0);
    const rises: number[] = [];
    let last = 0;
    for (let time = 0; time < 300; time += 1 / 60) {
      ash.update(time, eye);
      if (flash.w > last + 0.05) rises.push(time);
      last = flash.w;
    }
    expect(rises.length).toBeGreaterThan(50);
    for (const start of rises) expect(rises.filter((time) => time >= start && time < start + 1).length).toBeLessThanOrEqual(3);
  });

  it('los rayos supuestos son de su pieza: se tocan un momento después de caer y al separar se apagan', () => {
    const split = { value: 0 };
    const guess = { ...state, supposed: { value: 1 } };
    const ash = new Ash(complete({ kind: 'ash', at: [0, 0, 0], size: 500, height: 9000, bolts: 8, piece: 'columna', boltsPiece: 'rayos' }, state, guess), { split });
    const body = ash.body!;
    expect(body.userData).toEqual({ piece: 'rayos' });
    const eye = new Vector3(20000, 3000, 0);
    const spent = (what: () => boolean) => {
      let count = 0;
      for (let i = 0; i < 7500; i++) {
        ash.update(i / 100, eye);
        count += Number(what());
      }
      return count / 100;
    };
    const lit = () => (ash as unknown as { bolt: { visible: boolean } }).bolt.visible;
    expect(spent(lit)).toBeCloseTo(4.2, 0); // diez rayos en 75 segundos
    expect(spent(() => body.visible)).toBeGreaterThan(15);
    split.value = 1;
    expect(spent(lit)).toBe(0);
    expect(spent(() => body.visible)).toBe(0);
  });

  it('la nube ardiente sale del volcán, llega a su sitio y se deshace antes de que salga otra', () => {
    const cloud = { size: 7000, height: 450, every: 25 };
    const life = Array.from({ length: 100 }, (_, i) => runOf(cloud, (i / 100 + 0.58) * 25 + 0.001));
    expect(life[0].front).toBeLessThan(7000 * 0.08);
    expect(life[99].front).toBeCloseTo(7000, -1);
    for (let i = 1; i < 100; i++) expect(life[i].front).toBeGreaterThanOrEqual(life[i - 1].front);
    expect(life[0].wear).toBe(0);
    expect(life[99].wear).toBeGreaterThan(0.95);
    // Con el movimiento apagado se queda a medio camino, entera.
    const still = runOf(cloud, 0);
    expect(still.front).toBeGreaterThan(3000);
    expect(still.wear).toBe(0);
  });

  it('la nube ardiente solo corre entre sus rumbos, también si cruza el norte', () => {
    const degrees = Math.PI / 180;
    expect([0, 90, 200].map((at) => sideOf([0, 360], at * degrees))).toEqual([1, 1, 1]);
    expect([140, 150, 200, 250, 260].map((at) => Math.round(sideOf([150, 250], at * degrees)))).toEqual([0, 0, 1, 0, 0]);
    expect([290, 330, 0, 20, 70, 180].map((at) => Math.round(sideOf([300, 60], at * degrees)))).toEqual([0, 1, 1, 1, 0, 0]);
  });

  it('se toca lo que tapa la nube ardiente, y nada más', () => {
    const emitter = complete({ kind: 'surge', piece: 'oleada', at: [0, 100, 0], size: 7000, height: 450, arc: [90, 270] }, state);
    const surge = new Surge(emitter, { side: { value: 20000 } });
    const flat = () => 0;
    surge.update(0, new Vector3(0, 9000, 3000), flat);
    const from = (x: number, z: number) => new Ray(new Vector3(x, 9000, z), new Vector3(0, -1, 0));
    expect(surge.hides(from(0, 3000), 9000, flat)).toBe(true); // al sur, dentro
    expect(surge.hides(from(0, 6900), 9000, flat)).toBe(false); // todavía no ha llegado
    expect(surge.hides(from(0, -3000), 9000, flat)).toBe(false); // al norte no corre
    expect(surge.hides(from(0, 3000), 8000, flat)).toBe(false); // algo más alto que la nube
  });

  it('desde dentro de la nube ardiente no se ve, y se puede tocar lo que hay detrás', () => {
    const surge = new Surge(complete({ kind: 'surge', at: [0, 0, 0], size: 7000, height: 450 }, state), { side: { value: 20000 } });
    const flat = () => 0;
    const seen = (x: number, y: number) => {
      surge.update(0, new Vector3(x, y, 0), flat);
      return [surge.mesh.visible, surge.hides(new Ray(new Vector3(3000, 9000, 0), new Vector3(0, -1, 0)), 9000, flat)];
    };
    expect(seen(3000, 100)).toEqual([false, false]); // dentro
    expect(seen(3000, 1500)).toEqual([true, true]); // por encima
    expect(seen(6000, 100)).toEqual([true, true]); // delante, antes de que llegue
  });

  it('la lluvia cae en su sitio y viene de donde sopla el viento', () => {
    const shared = Object.entries({ split: 0, sun: new Color(1, 1, 1), sky: new Color(1, 1, 1), shaft: new Vector4(), shaftWay: new Vector4(), shaftHue: new Color() });
    const uniforms = Object.fromEntries(shared.map(([name, value]) => [name, { value }]));
    const emitters = new Emitters([complete({ kind: 'rain', piece: 'pomez', at: [1000, 0, 0], size: 500, height: 2000, wind: [0.5, 0] }, state)], uniforms);
    // Lo que hay debajo se tiene que poder tocar.
    expect(emitters.touchable).toEqual([]);
    expect(emitters.bounds).toEqual({ reach: 1500, low: 0, high: 2000 });
    const around = (x: number, y: number) => {
      emitters.update(0, new Vector3(x, y, 0), () => 0);
      return emitters.shown[0].visible;
    };
    expect([around(1000, 5), around(1000, 1800), around(100, 1800), around(100, 5), around(0, 2500)]).toEqual([true, false, true, false, false]);
  });

  it('por encima de la nube de ceniza se dibuja la que deja ver el disco', () => {
    const ash = new Ash(complete({ kind: 'ash', at: [0, 0, 0], size: 500, height: 9000 }, state), { split: { value: 0 } });
    const seen = (high: number) => {
      ash.update(0, new Vector3(20000, high, 0));
      return ash.shown.filter(({ visible }) => visible).map(({ material }) => 'GLASS' in (material as ShaderMaterial).defines);
    };
    expect(seen(3000)).toEqual([false, false]);
    expect(seen(9000)).toEqual([true, true]);
  });
});

describe('nombres sobre el dibujo', () => {
  const mark = (x: number, main = false) => {
    const flags: Record<string, boolean> = {};
    const element = { toggleAttribute: (name: string, on: boolean) => (flags[name] = on) } as unknown as HTMLElement;
    return { flags, placed: { element, x, y: 100, width: 80, main } satisfies Placed };
  };
  const insets = { top: 0, right: 0, bottom: 0, left: 0 };

  it('gana el principal, y el que no cabe a la derecha pasa a la izquierda', () => {
    const [near, main] = [mark(200), mark(240, true)];
    spreadLabels([near.placed, main.placed], 600, insets);
    expect(main.flags).toEqual({ 'data-flip': false, 'data-tight': false });
    expect(near.flags).toEqual({ 'data-flip': true, 'data-tight': false });
  });

  it('ninguno se escribe encima de un botón', () => {
    const only = mark(200);
    spreadLabels([only.placed], 600, insets, [[210, 80, 400, 120]]);
    expect(only.flags['data-flip']).toBe(true);
  });

  it('una pieza con varias marcas se nombra una vez', () => {
    const [one, two, other] = [mark(500), mark(300), mark(100)];
    spreadLabels([{ ...one.placed, piece: 'techos' }, { ...two.placed, piece: 'techos' }, { ...other.placed, piece: 'pozo' }], 900, insets);
    expect([one, two, other].map(({ flags }) => flags['data-tight'])).toEqual([false, true, false]);
  });

  it('la pieza elegida se nombra siempre, aunque tape el punto de otra', () => {
    const [chosen, beside, before] = [mark(200), mark(260, true), mark(140, true)];
    spreadLabels([beside.placed, before.placed, { ...chosen.placed, chosen: true }], 600, insets);
    expect(chosen.flags).toEqual({ 'data-flip': false, 'data-tight': false });
    const [plain, near, far] = [mark(200), mark(260, true), mark(140, true)];
    spreadLabels([near.placed, far.placed, plain.placed], 600, insets);
    expect(plain.flags['data-tight']).toBe(true);
  });

  it('el que no cabe en ningún lado se guarda', () => {
    const only = mark(50);
    spreadLabels([only.placed], 100, insets);
    expect(only.flags['data-tight']).toBe(true);
  });
});

// --- Todas las maquetas de content/escenas/ --------------------------------------------------------

/** Lo que admite un teléfono, por versión. */
const HEAVIEST = 5e6;
const TRIANGLES = 1.2e6;
/** Cuántos números admite cada movimiento. Donde cabe uno, también puede ir vacío y sale del tamaño del modelo. */
const MOTIONS: Record<string, number> = {
  WALK: 0, TROT: 0, WORK: 0, FLOAT: 0, TILT: 0, MOVING: 0,
  CRAWL: 1, BODY: 1, HOVER: 1, PACE: 1, SWAY: 1, FLAP: 1, WAIST: 1, ROW: 1, METAL: 1,
  SHORE: 2,
};
const NUMBER = String.raw`-?(?:\d*\.\d+|\d+\.)`;
const TAKES = [/^$/, new RegExp(`^(${NUMBER})?$`), new RegExp(`^${NUMBER}, ?${NUMBER}$`)];

describe.each(names)('maqueta de %s', (name) => {
  const folder = `public/scenes/${name}`;
  let raw: MaquetteScene;
  try {
    raw = read(name);
  } catch (error) {
    // Un archivo a medias hace fallar su prueba, con su nombre, y no las de las demás maquetas.
    it('se puede leer', () => { throw error; });
    return;
  }

  it('cuadra con su mundo y tiene todos sus archivos', () => {
    const copy = structuredClone(raw);
    buildScenes({ [name]: copy }, structuredClone(worlds));
    addFiles(name, copy, folder);
  });

  describe.each(Object.entries(raw.versions ?? {}))('%s', (_, version: SceneVersion) => {
    const { file, pieces, sea } = version;
    const path = `${folder}/${file}.glb`;
    const open = () => {
      if (!existsSync(path)) throw new Error(`Falta ${path}: se hace con blender/README.md`);
      const model = readModel(path);
      const nodes: { mesh?: number; extras?: { piece?: string; model?: string; copies?: string }; extensions?: any }[] = model.nodes;
      return { model, nodes, extras: model.scenes[0].extras };
    };

    it('cada pieza del modelo tiene su texto, y cada texto su pieza', () => {
      const { nodes, extras } = open();
      const { movers, spots, zones } = extras;
      const glows = ['emitters', 'beams', 'rays', 'halos'].flatMap((kind) => spots[kind] ?? []).flatMap(({ piece, boltsPiece }) => [{ piece }, { piece: boltsPiece }]);
      const drawn = new Set([...nodes.map((node) => node.extras ?? {}), ...movers, ...glows].flatMap(({ piece }: { piece?: string | null }) => piece ?? []));
      const written = pieces.map(({ id }) => id);
      expect([...drawn].filter((id) => !written.includes(id as string)), 'sin texto').toEqual([]);
      // Una zona del agua es una pieza sin modelo, y lo enterrado solo tiene su marca.
      const missing = pieces.filter(({ id, unseen }) => !unseen && !drawn.has(id) && !(id in zones));
      expect(missing.map(({ id }) => id), 'sin modelo').toEqual([]);
    });

    it('mide lo mismo en los textos que en el modelo', () => {
      const { extras, nodes, model } = open();
      const { stage, mood, zones, lightTop } = extras;
      expect(stage.radius).toBe(version.radius ?? raw.radius);
      expect(stage.half).toBeGreaterThanOrEqual(stage.radius);
      expect(stage.side).toBeGreaterThanOrEqual(stage.radius * 2);
      for (const color of [mood.sun, mood.sky, mood.spark]) expect(color).toHaveLength(3);
      expect(mood.height).toBeGreaterThan(0);
      expect(lightTop).toBeGreaterThan(0.05);
      expect(Object.keys(zones).length, 'hasta tres zonas').toBeLessThanOrEqual(3);
      const made = nodes.flatMap(({ mesh }) => (mesh === undefined ? [] : model.materials[model.meshes[mesh].primitives[0].material]?.name));
      expect(made.some((material) => material?.startsWith('ground')), 'sin suelo').toBe(true);
      if (sea) expect(made, 'un mar que sube necesita su lámina de agua').toContain('water');
    });

    it('lo que se mueve tiene su modelo, su recorrido y un movimiento que existe', () => {
      const { nodes, extras } = open();
      const models = new Set(nodes.map((node) => node.extras?.model));
      for (const mover of extras.movers) {
        expect(models, mover.kind).toContain(mover.kind);
        expect(extras.paths, mover.kind).toHaveProperty(mover.path);
      }
      for (const [kind, motion] of Object.entries(extras.motions ?? {})) {
        for (const [key, value] of Object.entries(motion as Record<string, string>)) {
          expect(MOTIONS, kind).toHaveProperty(key);
          expect(value, `${kind}: ${key} lleva ${MOTIONS[key]} números, como texto y con punto decimal`).toMatch(TAKES[MOTIONS[key]]);
        }
      }
    });

    it('las copias con imagen la tienen, y dicen cada cuántos metros se repite', () => {
      const { nodes, extras } = open();
      const still = nodes.flatMap((node) => node.extras?.copies ?? []) as string[];
      for (const [kind, [stone, metres]] of Object.entries((extras.skins ?? {}) as Record<string, [string, number]>)) {
        expect(extras.images, kind).toHaveProperty(stone);
        expect(metres, kind).toBeGreaterThan(0);
        expect(still.filter((name) => entryFor(name, { [kind]: true })), `copias quietas de «${kind}»`).not.toHaveLength(0);
      }
    });

    it('un teléfono puede con ella', () => {
      const { model, nodes, extras } = open();
      const files = new Set(Object.values(extras.images as Record<string, string>).map((image) => `${folder}/${image}.webp`));
      const weight = [path, ...files].reduce((sum, at) => sum + statSync(at).size, 0);
      expect(weight, 'bytes que se bajan').toBeLessThan(HEAVIEST);
      const triangles = nodes.reduce((sum, { mesh, extras: own, extensions }) => {
        if (mesh === undefined) return sum;
        const batch = extensions?.EXT_mesh_gpu_instancing;
        const copies = batch ? model.accessors[batch.attributes.TRANSLATION].count : own?.model ? extras.movers.filter(({ kind }: { kind: string }) => kind === own.model).length : 1;
        return sum + (copies * model.accessors[model.meshes[mesh].primitives[0].indices].count) / 3;
      }, 0);
      expect(triangles, 'triángulos').toBeLessThan(TRIANGLES);
    });

    it('no guarda carpetas de quien la hizo', () => {
      expect(readFileSync(path).toString('latin1')).not.toMatch(/\/Users\/|\/home\//);
    });
  });
});
