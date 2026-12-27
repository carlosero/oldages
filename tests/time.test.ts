import { describe, expect, it } from 'vitest';
import { formatAgo, formatCalendar, NEWEST, OLDEST, periodAt, toPosition, toYears } from '../src/lib/time';

describe('escala de la línea de tiempo', () => {
  it('va de 0 a 1 y siempre avanza', () => {
    expect(toPosition(OLDEST)).toBe(0);
    expect(toPosition(NEWEST)).toBe(1);
    const dates = [540e6, 300e6, 66e6, 5e6, 1e6, 80e3, 20e3, 12e3, 4560, 1464, 500];
    const positions = dates.map(toPosition);
    expect(positions).toEqual(positions.toSorted((a, b) => a - b));
  });

  it('ida y vuelta da la misma fecha', () => {
    for (const years of [400e6, 55e6, 3e6, 67500, 20000, 12600, 4560, 700]) {
      expect(toYears(toPosition(years)) / years).toBeCloseTo(1, 9);
    }
  });

  it('no se sale de sus límites', () => {
    expect(toPosition(4e9)).toBe(0);
    expect(toYears(2)).toBe(NEWEST);
    expect(toYears(-1)).toBe(OLDEST);
  });
});

describe('fechas en texto', () => {
  it('redondea para no fingir precisión', () => {
    expect(formatAgo(400e6)).toBe('hace 400 millones de años');
    expect(formatAgo(5e6)).toBe('hace 5 millones de años');
    expect(formatAgo(1e6)).toBe('hace 1 millón de años');
    expect(formatAgo(20013)).toBe('hace 20.000 años');
    expect(formatAgo(4560)).toBe('hace 4.560 años');
  });

  it('pasa a años antes y después de Cristo', () => {
    expect(formatCalendar(4560)).toBe('2550 a.C.');
    expect(formatCalendar(1464)).toBe('536 d.C.');
    expect(formatCalendar(2000)).toBe('1 a.C.');
  });

  it('conoce los periodos geológicos', () => {
    expect(periodAt(400e6)).toBe('Devónico');
    expect(periodAt(66e6)).toBe('Paleógeno');
    expect(periodAt(539e6)).toBe('Ediacárico');
  });
});
