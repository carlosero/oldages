import { describe, expect, it } from 'vitest';
import english from '../src/generated/en/worlds.json';
import { eras, type World } from '../src/lib/content';
import { layOut } from '../src/ui/layout';

const measure = (text: string) => text.length * 6.6;

describe.each([
  ['español', eras],
  ['inglés', (english.worlds as unknown as World[]).filter((world) => world.dated)],
])('carriles de la línea de tiempo en %s', (_, worlds) => {
  it.each([1052, 1392, 1872])('con %i píxeles ningún nombre tapa a otro ni se sale', (width) => {
    const bars = layOut(worlds, width, true, measure);
    expect(bars).toHaveLength(16);
    for (const bar of bars) {
      expect(bar.left).toBeGreaterThanOrEqual(0);
      expect(bar.right).toBeLessThanOrEqual(width + 1);
      for (const other of bars) {
        if (other === bar || other.lane !== bar.lane) continue;
        expect(bar.right <= other.left || bar.left >= other.right, `${bar.world.name} / ${other.world.name}`).toBe(true);
      }
    }
    expect(Math.max(...bars.map((bar) => bar.lane))).toBeLessThan(7);
  });
});
