import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { beforeAll, describe, expect, it } from 'vitest';
import { bracket, momentAt, needsAt, seaLevelAt, type Manifest } from '../src/engine/moment';
import { toHalf, unpack, type Pack, type Plane } from '../src/engine/pack';

const load = (name: string): Pack => {
  const bytes = gunzipSync(readFileSync(`public/maps/${name}.bin`));
  return unpack(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer);
};
const manifest: Manifest = JSON.parse(readFileSync('public/maps/manifest.json', 'utf8'));

function fromHalf(half: number): number {
  const sign = half & 0x8000 ? -1 : 1;
  const exponent = (half >> 10) & 31;
  const fraction = half & 1023;
  return sign * (exponent ? 2 ** (exponent - 15) * (1 + fraction / 1024) : 2 ** -14 * (fraction / 1024));
}

/** Valor de un mapa en un lugar: norte positivo, este positivo. */
function at({ width, height, data }: Plane, lat: number, lon: number): number {
  const row = Math.min(height - 1, Math.floor(((90 - lat) / 180) * height));
  const column = Math.floor(((lon + 180) / 360) * width) % width;
  return fromHalf(data[row * width + column]);
}

describe('números de 16 bits', () => {
  it('guarda metros con error menor a uno por mil', () => {
    for (const value of [0, 1, -1, 0.35, 124, -124.1, 8848, -10935]) {
      expect(Math.abs(fromHalf(toHalf(value)) - value)).toBeLessThanOrEqual(Math.abs(value) / 1000);
    }
  });
});

describe('mapas publicados', () => {
  let now: Pack;
  let glacial: Pack;
  beforeAll(() => {
    now = load('now/2k');
    glacial = load('ice/20000');
  });
  const glacialHeight = (lat: number, lon: number) => at(now.relief, lat, lon) - at(glacial.sea, lat, lon);

  it('la Tierra de hoy está donde debe', () => {
    expect(at(now.relief, 28, 86.9)).toBeGreaterThan(3500); // Himalaya
    expect(at(now.relief, 11.35, 142.2)).toBeLessThan(-6000); // Fosa de las Marianas
    expect(at(now.relief, 29.98, 31.13)).toBeGreaterThan(0); // Giza
    expect(at(now.relief, 0, -30)).toBeLessThan(-2000); // Atlántico
  });

  it('lo que está bajo el nivel del mar sin ser mar sale seco', () => {
    for (const [lat, lon] of [[31.5, 35.5], [29.5, 27], [36.3, -116.9]]) expect(at(now.relief, lat, lon)).toBeGreaterThan(0);
    for (const [lat, lon] of [[43, 34], [39, 51], [58, 20]]) expect(at(now.relief, lat, lon)).toBeLessThan(0);
  });

  it('hace 20.000 años había tierra donde hoy hay mar', () => {
    for (const [lat, lon] of [[-5, 110], [54.7, 2.3], [65.9, -168.9], [27, 51]]) {
      expect(at(now.relief, lat, lon)).toBeLessThan(0);
      expect(glacialHeight(lat, lon)).toBeGreaterThan(0);
    }
  });

  it('y hielo sobre Canadá y Escandinavia, pero no en Beringia', () => {
    expect(at(glacial.ice, 60, -85)).toBeGreaterThan(1500);
    expect(at(glacial.ice, 62, 18)).toBeGreaterThan(1000);
    expect(at(glacial.ice, 66, -160)).toBeLessThan(30);
  });

  it('existen todos los mapas que anuncia la lista', () => {
    for (const { age } of manifest.deep) expect(Object.keys(load(`deep/${age}`))).toEqual(['relief', 'moisture']);
    for (const { years } of manifest.ice) expect(Object.keys(load(`ice/${years}`))).toEqual(['sea', 'surface', 'ice', 'moisture']);
  });
});

describe('qué mapas se mezclan en cada fecha', () => {
  it('encuentra los vecinos', () => {
    expect(bracket([0, 10, 20], 5)).toEqual([0, 10, 0.5]);
    expect(bracket([0, 10, 20], 20)).toEqual([20, 20, 0]);
    expect(bracket([0, 10, 20], 99)).toEqual([20, 20, 0]);
  });

  it('pide solo lo necesario', () => {
    expect(needsAt(400e6, manifest)).toEqual(['deep/400']);
    expect(needsAt(402e6, manifest)).toEqual(['deep/400', 'deep/405']);
    expect(needsAt(20000, manifest)).toEqual(['now', 'ice/20000']);
    expect(needsAt(21000, manifest)).toEqual(['now', 'ice/20000', 'ice/22500']);
  });

  it('no da saltos al pasar de un tramo a otro', () => {
    for (const edge of [80e3, 100e3, 1e6, 5e6]) {
      const before = momentAt(edge * 0.99999, manifest)!;
      const after = momentAt(edge * 1.00001, manifest)!;
      expect(before.equator).toBeCloseTo(after.equator, 1);
      expect(before.pole).toBeCloseTo(after.pole, 1);
      expect(before.iceAmount).toBeCloseTo(after.iceAmount, 2);
    }
  });

  it('mientras carga el exacto, usa el más cercano que ya tenga', () => {
    const have = new Set(['deep/300', 'deep/400']);
    const moment = momentAt(350e6, manifest, (name) => have.has(name))!;
    expect([moment.relief.from, moment.relief.to, moment.relief.mix]).toEqual(['deep/300', 'deep/400', 0.5]);
    expect(momentAt(350e6, manifest, () => false)).toBeNull();
    expect(momentAt(20000, manifest, (name) => name === 'now')).toBeNull();
  });

  it('dice el nivel del mar solo donde hay datos', () => {
    expect(seaLevelAt(20000, manifest)).toBeCloseTo(-124.1, 0);
    expect(Math.abs(seaLevelAt(0, manifest)!)).toBeLessThan(1);
    expect(seaLevelAt(90000, manifest)).toBeNull();
  });
});
