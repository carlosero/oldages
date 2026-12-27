/**
 * Decide qué mapas hay que mezclar para ver la Tierra en una fecha.
 *
 * Hay tres tramos, según de dónde salen los datos:
 *   - 5 a 540 millones de años: relieve de PaleoDEM, un mapa cada 5 millones.
 *   - 0 a 80.000 años: relieve de hoy, con el hielo y el mar de PaleoMIST cada 2.500.
 *   - Entre los dos no hay datos de hielo ni de mar. Se usa la costa de hoy y se avisa.
 */

export interface DeepEpoch {
  age: number;
  equator: number;
  pole: number;
  plants: number;
}

export interface IceEpoch {
  years: number;
  sea: number;
  equator: number;
  pole: number;
}

export interface Manifest {
  version: string;
  deep: DeepEpoch[];
  ice: IceEpoch[];
}

export interface Pair {
  from: string;
  to: string;
  mix: number;
}

export interface Moment {
  relief: Pair;
  moisture: Pair;
  /** null en el pasado remoto, donde no hay datos de hielo. */
  ice: Pair | null;
  /** Cuánto pesan el hielo y el mar de PaleoMIST: 1 con datos, 0 en el pasado remoto. */
  iceAmount: number;
  /** Temperaturas aproximadas a nivel del mar. Solo deciden colores. */
  equator: number;
  pole: number;
  /** Cuánta tierra tiene ya plantas, de 0 a 1. */
  plants: number;
}

export const NOW = 'now';
export const ICE_LIMIT = 80e3;
export const DEEP_START = 5e6;
/** Pasado el límite de los datos de hielo, tiempo que tarda el globo en volver a la costa de hoy. */
const FADE_END = 100e3;

export const deepName = (age: number) => `deep/${age}`;
export const iceName = (years: number) => `ice/${years}`;

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const clamp01 = (value: number) => Math.min(1, Math.max(0, value));

/** Los dos valores de una lista ordenada que rodean a otro, y a qué distancia queda de cada uno. */
export function bracket(sorted: readonly number[], at: number): [low: number, high: number, mix: number] {
  const last = sorted.length - 1;
  if (at <= sorted[0]) return [sorted[0], sorted[0], 0];
  if (at >= sorted[last]) return [sorted[last], sorted[last], 0];
  const high = sorted.findIndex((value) => value >= at);
  if (sorted[high] === at) return [at, at, 0];
  return [sorted[high - 1], sorted[high], (at - sorted[high - 1]) / (sorted[high] - sorted[high - 1])];
}

/**
 * Mezcla para una fecha. Con `available` usa solo los mapas ya cargados: así, mientras
 * llega el exacto, se ve el más cercano. Devuelve null si todavía no hay nada que mostrar.
 */
export function momentAt(
  years: number,
  manifest: Manifest,
  available: (name: string) => boolean = () => true,
): Moment | null {
  const iceSteps = manifest.ice.map((epoch) => epoch.years).filter((step) => available(iceName(step)));
  const deepAges = manifest.deep.map((epoch) => epoch.age).filter((age) => available(deepName(age)));

  if (years >= DEEP_START) {
    if (!deepAges.length) return null;
    const [low, high, mix] = bracket(deepAges, years / 1e6);
    const a = manifest.deep.find((epoch) => epoch.age === low)!;
    const b = manifest.deep.find((epoch) => epoch.age === high)!;
    const pair = { from: deepName(low), to: deepName(high), mix };
    return {
      relief: pair,
      moisture: pair,
      ice: null,
      iceAmount: 0,
      equator: lerp(a.equator, b.equator, mix),
      pole: lerp(a.pole, b.pole, mix),
      plants: lerp(a.plants, b.plants, mix),
    };
  }

  if (!available(NOW) || !iceSteps.length) return null;

  // Entre 80.000 y 100.000 años el globo vuelve poco a poco al mar y al hielo de hoy.
  const back = clamp01((years - ICE_LIMIT) / (FADE_END - ICE_LIMIT));
  const [low, high, share] = bracket(iceSteps, years > ICE_LIMIT ? ICE_LIMIT : years);
  const a = manifest.ice.find((epoch) => epoch.years === low)!;
  const b = manifest.ice.find((epoch) => epoch.years === high)!;
  const oldest = share > 0.5 ? high : low;
  const today = manifest.ice.find((epoch) => epoch.years === iceSteps[0])!;
  const ice =
    years > ICE_LIMIT
      ? { from: iceName(oldest), to: iceName(iceSteps[0]), mix: back }
      : { from: iceName(low), to: iceName(high), mix: share };
  const equator = lerp(lerp(a.equator, b.equator, share), today.equator, back);
  const pole = lerp(lerp(a.pole, b.pole, share), today.pole, back);

  const drift = clamp01((years - FADE_END) / (DEEP_START - FADE_END));
  const nearest = deepAges.length ? deepAges[0] : null;
  if (drift === 0 || nearest === null) {
    return {
      relief: { from: NOW, to: NOW, mix: 0 },
      moisture: ice,
      ice,
      iceAmount: 1,
      equator,
      pole,
      plants: 1,
    };
  }

  const first = manifest.deep.find((epoch) => epoch.age === nearest)!;
  return {
    relief: { from: NOW, to: deepName(nearest), mix: drift },
    moisture: { from: iceName(iceSteps[0]), to: deepName(nearest), mix: drift },
    ice,
    iceAmount: 1 - clamp01((years - 1e6) / 3e6),
    equator: lerp(equator, first.equator, drift),
    pole: lerp(pole, first.pole, drift),
    plants: 1,
  };
}

/** Mapas exactos para una fecha, sin repetir. */
export function needsAt(years: number, manifest: Manifest): string[] {
  const moment = momentAt(years, manifest)!;
  const names = [moment.relief, moment.moisture, moment.ice].flatMap((pair) =>
    pair === null ? [] : pair.mix === 0 ? [pair.from] : [pair.from, pair.to],
  );
  return [...new Set(names)];
}

/** Nivel medio del mar respecto al de hoy, en metros. null donde no hay datos. */
export function seaLevelAt(years: number, manifest: Manifest): number | null {
  if (years > ICE_LIMIT) return null;
  const [low, high, mix] = bracket(manifest.ice.map((epoch) => epoch.years), years);
  const at = (step: number) => manifest.ice.find((epoch) => epoch.years === step)!.sea;
  return lerp(at(low), at(high), mix);
}
