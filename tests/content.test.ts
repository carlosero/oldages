import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { build, inline, parseSection } from '../scripts/build-content.mjs';
import { canVisit, findNote, findVersion, isActive, momentOf, placeOf, worlds } from '../src/lib/content';

const markdown = readFileSync('content/compendio.md', 'utf8');
const places = JSON.parse(readFileSync('content/mundos.json', 'utf8'));

describe('lector del compendio', () => {
  it('separa enlaces, negritas y menciones a otros mundos', () => {
    expect(inline('un [dato](https://a.b/c), **fuerte** y E15.')).toEqual([
      'un ',
      { text: 'dato', href: 'https://a.b/c' },
      ', ',
      { text: 'fuerte', strong: true },
      ' y ',
      { text: 'E15', world: 'E15' },
      '.',
    ]);
  });

  it('une una tabla con la viñeta que la anuncia', () => {
    const { notes, extras } = parseSection(['- **Escena:** los Soles son:', '', '| Sol | Fin |', '| --- | --- |', '| Agua | Diluvio |']);
    expect(notes[0]).toHaveProperty('table.rows', [[['Agua'], ['Diluvio']]]);
    expect(extras).toEqual([]);
  });

  it('se detiene si una ficha y su ubicación no cuadran', () => {
    const broken = structuredClone(places);
    broken.E10.versions[0].scene = 'Una viñeta que no existe';
    expect(() => build(markdown, broken)).toThrow(/E10\/evidencia: no encuentro la viñeta/);
  });

  it('no deja mostrar Alterwelt sin lo que tiene en contra', () => {
    const broken = structuredClone(places);
    const version = broken.E10.versions.find((option: { id: string }) => option.id === 'alterwelt');
    delete version.against;
    expect(() => build(markdown, broken)).toThrow(/E10\/alterwelt: falta lo que tiene en contra/);
  });
});

describe('los 25 mundos', () => {
  it('están todos y ninguno es «descartado»', () => {
    expect(worlds).toHaveLength(25);
    expect(new Set(worlds.map((world) => world.level))).toEqual(new Set(['comprobado', 'posible', 'especulativo', 'relato']));
  });

  it('no quedan notas del documento original dirigidas a quien lo diseña', () => {
    expect(JSON.stringify(worlds)).not.toMatch(/pestaña|"libre\. /i);
  });

  it('cada versión tiene escena, y las eras una fecha dentro de la línea de tiempo', () => {
    for (const world of worlds) {
      for (const version of world.versions) {
        expect(findNote(world, version.scene)?.text.length, `${world.id}/${version.id}`).toBeGreaterThan(0);
        if (world.dated) expect(momentOf(world, version)).toBeGreaterThan(500);
        else expect(placeOf(world, version), world.id).toBeTruthy();
      }
    }
  });

  it('los que se visitan tienen su foto, ligera, para la lista', () => {
    for (const world of worlds.filter(canVisit)) {
      expect(world.cover, `${world.id}: falta portada.webp junto a su maqueta`).toMatch(/^scenes\/\w+\/portada\.webp\?v=\w+$/);
      const photo = readFileSync(`public/${world.cover!.split('?')[0]}`);
      expect(photo.length, world.id).toBeLessThan(110_000);
    }
  });

  it('Giza cambia de fecha con la versión de Alterwelt', () => {
    const giza = worlds.find((world) => world.id === 'E10')!;
    expect(momentOf(giza, findVersion(giza, 'evidencia'))).toBe(4560);
    expect(momentOf(giza, findVersion(giza, 'alterwelt'))).toBe(12600);
    expect(findVersion(giza, 'alterwelt').level).toBe('relato');
  });

  it('se encienden en su época', () => {
    const active = (years: number) => worlds.filter((world) => isActive(world, years)).map((world) => world.id);
    expect(active(20000)).toEqual(['E06', 'E14']);
    expect(active(400e6)).toEqual(['E01']);
    expect(active(66e6)).toEqual([]);
  });
});
