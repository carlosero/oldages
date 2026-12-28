import { describe, expect, it } from 'vitest';
import { Speed } from '../src/engine/speed';

describe('resolución y fluidez', () => {
  const run = (milliseconds: number, frames: number) => {
    let ratio = 2;
    const speed = new Speed({ getPixelRatio: () => ratio, setPixelRatio: (next) => (ratio = next) });
    for (let i = 0; i < frames; i++) speed.watch(milliseconds);
    return ratio;
  };

  it('un aparato que no da abasto baja la resolución, pero no del todo', () => {
    expect(run(60, 30)).toBeCloseTo(1.56);
    expect(run(60, 1000)).toBe(0.8);
  });

  it('el ahorro de batería, a 30 imágenes por segundo, no cuenta como lentitud', () => {
    expect(run(34, 1000)).toBe(2);
  });

  it('una pausa larga no cuenta', () => {
    expect(run(900, 1000)).toBe(2);
  });
});
