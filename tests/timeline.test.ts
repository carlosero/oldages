import { describe, expect, it } from 'vitest';
import { eras } from '../src/lib/content';
import { layOut } from '../src/ui/layout';

const measure = (text: string) => text.length * 6.6;

describe('carriles de la línea de tiempo', () => {
  it.each([1052, 1392, 1872])('con %i píxeles ningún nombre tapa a otro ni se sale', (width) => {
    const bars = layOut(eras, width, true, measure);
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
