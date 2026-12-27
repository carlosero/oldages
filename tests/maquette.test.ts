import { readdirSync, readFileSync, statSync } from 'node:fs';
import { beforeAll, describe, expect, it, vi } from 'vitest';
import { buildScenes } from '../scripts/build-content.mjs';
import { Heights, insideRing } from '../src/engine/heights';
import { spreadLabels, type Placed } from '../src/engine/labels';
import { emptySpot, Track } from '../src/engine/tracks';
import { findWorld } from '../src/lib/content';
import { findScene, toStage } from '../src/lib/scenes';

const source = () => ({ giza: JSON.parse(readFileSync('content/escenas/giza.json', 'utf8')) });
const giza = () => structuredClone(findWorld('E10')!);
const scene = findScene('E10')!;

describe('textos de la maqueta', () => {
  it('apunta en el mundo qué versiones se visitan por dentro', () => {
    const world = giza();
    for (const version of world.versions) delete version.maquette;
    buildScenes(source(), [world]);
    expect(world.versions.filter((version) => version.maquette).map(({ id }) => id)).toEqual(['evidencia', 'alterwelt']);
  });

  it.each([
    ['una pieza comprobada sin fuente', /piramide: falta su fuente/, (s: ReturnType<typeof source>) => (s.giza.versions.evidencia.pieces[0].sources = [])],
    ['un relato sin lo que tiene en contra', /bloques: falta su fuente o lo que tiene en contra/, (s: ReturnType<typeof source>) => delete s.giza.versions.alterwelt.pieces[0].against],
    ['Alterwelt sin lo que tiene en contra', /alterwelt: falta lo que tiene en contra/, (s: ReturnType<typeof source>) => delete s.giza.versions.alterwelt.against],
    ['una marca fuera de la maqueta', /piramide: la marca cae fuera/, (s: ReturnType<typeof source>) => (s.giza.versions.evidencia.pieces[0].pins = [[9000, 0, 0]])],
    ['un nivel inventado', /nivel desconocido «seguro»/, (s: ReturnType<typeof source>) => (s.giza.versions.evidencia.pieces[0].level = 'seguro')],
  ])('no deja pasar %s', (_, message, spoil) => {
    const broken = source();
    spoil(broken);
    expect(() => buildScenes(broken, [giza()])).toThrow(message);
  });

  it('pasa de metros al este y al norte a los ejes del dibujo', () => {
    expect(toStage(scene, [380, -200, 60])).toEqual([0, 60, 0]);
    expect(toStage(scene, [480, -100, 20])).toEqual([100, 20, -100]);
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

  it('un mundo sin maqueta se queda en su ficha', () => {
    expect(app.parseRoute('#/E01/maqueta')).toMatchObject({ inside: false, piece: null });
  });

  it('cada dirección que escribe se vuelve a leer igual', () => {
    const world = findWorld('E10')!;
    for (const version of world.versions.filter((option) => option.maquette)) {
      for (const piece of [null, ...scene.versions[version.id].pieces.map(({ id }) => id)]) {
        expect(app.parseRoute(app.insideHref(world, version, piece))).toMatchObject({ world, version, inside: true, piece });
      }
    }
  });
});

describe('recorridos', () => {
  const light = [[1, 1, 1], [0, 0, 0]];
  const east = new Track({ points: [[0, 0, 0], [100, 10, 0]], a: light, b: light });
  const at = (track: Track, start: number, speed: number, time: number, side = 0) => track.at({ start, side, speed }, time, emptySpot());

  it('avanza, sube y toma la luz de donde está', () => {
    expect(at(east, 10, 2, 20, 3)).toMatchObject({ x: 50, y: 5, z: -3, dx: 1, dz: 0, slope: 0.1, grown: 1, a: [0.5, 0.5, 0.5] });
  });

  it('puede ir al revés y vuelve a empezar al llegar al final', () => {
    expect(at(east, 10, -1, 20)).toMatchObject({ x: 90, dx: -1, slope: -0.1 });
    expect(at(east, 90, 1, 30).x).toBeCloseTo(20);
  });

  it('encoge en las puntas, salvo si el recorrido es una vuelta', () => {
    expect(at(east, 0, 0, 0).grown).toBe(0);
    const loop = new Track({ points: [[0, 0, 0], [30, 0, 0], [0, 0, 0]], a: [...light, light[0]], b: [...light, light[0]] });
    expect(at(loop, 0, 0, 0).grown).toBe(1);
  });
});

describe('alturas', () => {
  const heights = new Heights(100, 10);
  for (let x = -90; x < 100; x += 20) for (let z = -90; z < 100; z += 20) heights.add(x, Math.abs(x) < 20 ? 50 : 0, z);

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

  it('reconoce si un punto cae dentro de una zona', () => {
    const ring = [[0, 0], [10, 0], [10, 10], [0, 10]];
    expect(insideRing(ring, 5, 5)).toBe(true);
    expect(insideRing(ring, 15, 5)).toBe(false);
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

  it('el que no cabe en ningún lado se guarda', () => {
    const only = mark(50);
    spreadLabels([only.placed], 100, insets);
    expect(only.flags['data-tight']).toBe(true);
  });
});

describe.each(Object.values(scene.versions))('archivo $file', ({ file, pieces }) => {
  const folder = `public/scenes/${scene.folder}/`;
  const data = readFileSync(`${folder}${file}.glb`);
  const model = JSON.parse(data.toString('utf8', 20, 20 + data.readUInt32LE(12)));
  const { movers, paths, spots, lightTop } = model.scenes[0].extras;
  const extras = model.nodes.flatMap((node: { extras?: { piece?: string; model?: string } }) => node.extras ?? []);

  it('cada pieza del modelo tiene su texto, y cada texto su pieza', () => {
    const shown = new Set([...extras, ...movers].flatMap(({ piece }: { piece?: string }) => piece ?? []));
    // De estas solo hay una marca: el metal está en el barro, y la luz la dibuja la página.
    const drawn = new Set([...shown, 'metal', ...(spots.beams ? ['luz'] : [])]);
    const written = pieces.map(({ id }) => id);
    expect([...shown].filter((id) => !written.includes(id as string))).toEqual([]);
    expect(written.filter((id) => !drawn.has(id))).toEqual([]);
  });

  it('lo que se mueve tiene su modelo y su recorrido', () => {
    const models = new Set(extras.map((extra: { model?: string }) => extra.model));
    for (const mover of movers) {
      expect(models, mover.kind).toContain(mover.kind);
      expect(paths, mover.kind).toHaveProperty(mover.path);
    }
    expect(lightTop).toBeGreaterThan(0.5);
  });

  it('pesa poco y no guarda carpetas de quien lo hizo', () => {
    expect(data.toString('latin1')).not.toMatch(/\/Users\/|\/home\//);
    const other = Object.values(scene.versions).map((version) => version.file).filter((name) => name !== file);
    const files = readdirSync(folder).filter((name) => !other.some((start) => name.startsWith(start)));
    const total = files.reduce((sum, name) => sum + statSync(folder + name).size, 0);
    expect(total).toBeLessThan(7e6);
  });
});
