/** Movimientos de un modelo y su medida. Van tal cual al sombreador de las copias. */
export type Motion = Record<string, string>;

/** Medidas de un modelo, en metros: su alto y lo que sobresale hacia los lados. */
export interface Bulk {
  tall: number;
  wide: number;
}

/** Mover las patas o los remos sin avanzar no tiene sentido: esto es solo para lo que sigue un recorrido. */
const STEPS = ['WALK', 'TROT', 'CRAWL', 'ROW'];

/** Lo habitual según cómo empieza el nombre del modelo. Cada maqueta puede cambiarlo en `motions`. */
const USUAL: [names: RegExp, motion: Motion][] = [
  [/^man-work/, { WORK: '' }],
  [/^(man|woman|child|robe|people)/, { WALK: '' }],
  [/^(donkey|cow|ox|horse|camel|goat|sheep|dog|deer|gazelle|boar|lion)/, { TROT: '' }],
  [/^(boat|skiff|ship|raft|canoe|trireme)/, { FLOAT: '' }],
  [/^(bird|gull|vulture|stork|crane-bird|macaw|eagle|bat)/, { FLAP: '' }],
  [/^(tree|palm|conifer|canopy|papyrus|reed|fern|bush|shrub|grass|vine|branch|leaf)/, { SWAY: '' }],
  [/^(sledge|rope|cart|wagon|chariot)/, { TILT: '' }],
];

/** Lo que se pone cuando el movimiento no trae medida: sale del tamaño del modelo. */
const measureOf: Record<string, (bulk: Bulk) => number> = {
  SWAY: ({ tall }) => 0.03 / Math.max(tall, 0.01),
  FLAP: ({ wide }) => wide * 0.12,
  CRAWL: ({ wide }) => 1.6 / Math.max(wide, 0.001),
  BODY: ({ wide }) => wide * 0.35,
  ROW: ({ wide }) => wide * 0.45,
  WAIST: ({ tall }) => tall * 0.53,
  HOVER: () => 1,
  PACE: () => 1,
  METAL: () => 0.35,
};

/** Lo que le toca a un modelo en una lista de la maqueta: gana el nombre más largo por el que empieza. */
export function entryFor<T>(kind: string, list: Record<string, T> = {}): T | undefined {
  const [name] = Object.keys(list)
    .filter((start) => kind === start || kind.startsWith(`${start}-`))
    .sort((a, b) => b.length - a.length);
  return name === undefined ? undefined : list[name];
}

/** En el sombreador, un número entero sin punto sería de otro tipo. */
export const decimal = (value: number) => (Number.isInteger(value) ? value.toFixed(1) : String(Number(value.toPrecision(6))));

/** Cómo se mueve un modelo. `own` es lo que pide la maqueta, y gana a lo habitual. */
export function motionOf(kind: string, moving: boolean, bulk: Bulk, own?: Record<string, Motion>): Motion {
  const wanted = entryFor(kind, own) ?? USUAL.find(([names]) => names.test(kind))?.[1] ?? {};
  const { MOVING, ...motion } = wanted;
  if (MOVING !== undefined && !moving) return {};
  const entries = Object.entries(motion).filter(([key]) => moving || !STEPS.includes(key));
  if (entries.some(([key]) => key === 'CRAWL') && !('BODY' in motion)) entries.push(['BODY', '']);
  return Object.fromEntries(entries.map(([key, value]) => [key, value === '' && measureOf[key] ? decimal(measureOf[key](bulk)) : value]));
}
