import { t } from '../i18n';

/**
 * El tiempo del sitio se cuenta en años antes del 2000.
 *
 * La línea de tiempo no es uniforme: cabe desde hace 540 millones de años hasta casi hoy,
 * y casi todos los mundos están en los últimos 80.000. El pasado remoto avanza parejo,
 * como los continentes, y los demás tramos usan una escala logarítmica entre estos puntos.
 */
const SCALE: ReadonlyArray<readonly [years: number, position: number]> = [
  [540e6, 0],
  [5e6, 0.21],
  [500e3, 0.25],
  [80e3, 0.32],
  [30e3, 0.42],
  [15e3, 0.52],
  [8e3, 0.64],
  [4e3, 0.77],
  [2e3, 0.885],
  [500, 1],
];

export const OLDEST = SCALE[0][0];
export const NEWEST = SCALE[SCALE.length - 1][0];

export const clampYears = (years: number) => Math.min(OLDEST, Math.max(NEWEST, years));

/** Cuánto se ha recorrido de un tramo, de 0 a 1, y la operación inversa. */
const share = (segment: number, older: number, newer: number, years: number) =>
  segment === 1 ? (older - years) / (older - newer) : Math.log(older / years) / Math.log(older / newer);
const unshare = (segment: number, older: number, newer: number, part: number) =>
  segment === 1 ? older - part * (older - newer) : older * (newer / older) ** part;

/** Años antes del 2000 → posición de 0 (lo más antiguo) a 1 (lo más reciente). */
export function toPosition(years: number): number {
  const value = clampYears(years);
  const segment = SCALE.findIndex(([newer], at) => at > 0 && value >= newer);
  const [older, from] = SCALE[segment - 1];
  const [newer, to] = SCALE[segment];
  return from + share(segment, older, newer, value) * (to - from);
}

/** Posición de 0 a 1 → años antes del 2000. */
export function toYears(position: number): number {
  const at = Math.min(1, Math.max(0, position));
  if (at === 1) return NEWEST;
  const segment = SCALE.findIndex(([, to], index) => index > 0 && at <= to);
  const [older, from] = SCALE[segment - 1];
  const [newer, to] = SCALE[segment];
  return unshare(segment, older, newer, (at - from) / (to - from));
}

const whole = new Intl.NumberFormat(t.time.locale, { useGrouping: 'always', maximumFractionDigits: 0 });
const oneDecimal = new Intl.NumberFormat(t.time.locale, { useGrouping: 'always', maximumFractionDigits: 1 });

/** Redondea a dos o tres cifras, para no fingir una precisión que los datos no tienen. */
export function roundYears(years: number): number {
  if (years >= 1e6) return Math.round(years / 1e5) * 1e5;
  const step = years >= 100e3 ? 5000 : years >= 20e3 ? 500 : years >= 5e3 ? 100 : 10;
  return Math.round(years / step) * step;
}

export function formatNumber(value: number): string {
  return whole.format(value);
}

/** «hace 400 millones de años», «hace 20.000 años» */
export function formatAgo(years: number): string {
  if (years < 1e6) return t.time.ago(whole.format(roundYears(years)));
  const millions = years / 1e6;
  return t.time.millionsAgo((millions >= 20 ? whole : oneDecimal).format(millions));
}

/** «9600 a.C.», «536 d.C.». Solo tiene sentido en los últimos 12.000 años. */
export function formatCalendar(years: number): string {
  const year = 2000 - years;
  const step = years > 3000 ? 50 : 10;
  // No hubo año cero: antes del 1 d.C. viene el 1 a.C.
  if (year < 1) return t.time.beforeChrist(`${Math.max(1, Math.round((1 - year) / step) * step)}`);
  return t.time.afterChrist(`${Math.round(year)}`);
}

export const usesCalendar = (years: number) => years < 12100;

/** Marcas de la escala que caben en la línea de tiempo: «400 M», «80.000». */
export const TICKS: ReadonlyArray<readonly [years: number, label: string]> = [
  500e6, 400e6, 300e6, 200e6, 100e6, 5e6, 1e6,
  200e3, 80e3, 40e3, 20e3, 12e3, 8e3, 5e3, 3e3, 2e3, 1e3,
].map((years) => [years, years >= 1e6 ? `${years / 1e6} M` : whole.format(years)]);

/** Límites de los periodos geológicos, en años (Comisión Internacional de Estratigrafía). */
const LIMITS = {
  ediacaran: [635e6, 538.8e6],
  cambrian: [538.8e6, 485.4e6],
  ordovician: [485.4e6, 443.8e6],
  silurian: [443.8e6, 419.2e6],
  devonian: [419.2e6, 358.9e6],
  carboniferous: [358.9e6, 298.9e6],
  permian: [298.9e6, 251.9e6],
  triassic: [251.9e6, 201.4e6],
  jurassic: [201.4e6, 145e6],
  cretaceous: [145e6, 66e6],
  paleogene: [66e6, 23e6],
  neogene: [23e6, 2.58e6],
  quaternary: [2.58e6, 0],
} as const;

export type Period = keyof typeof LIMITS;

export const PERIODS: ReadonlyArray<readonly [name: string, from: number, to: number]> = Object.entries(LIMITS).map(
  ([period, [from, to]]) => [t.time.periods[period as Period], from, to],
);

export function periodAt(years: number): string | null {
  return PERIODS.find(([, from, to]) => years <= from && years > to)?.[0] ?? null;
}
