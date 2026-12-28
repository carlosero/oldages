import type { Manifest } from '../engine/moment';
import { eras, findVersion, findWorld, isActive, momentOf, myths, type Version, type World } from './content';
import { createStore } from './store';
import { clampYears, toPosition, toYears } from './time';

export type Mode = 'eras' | 'myths';

export interface Route {
  mode: Mode;
  world: World | null;
  version: Version | null;
  /** Fecha suelta, cuando la dirección es #/hace/20000 */
  years: number | null;
  /** Se está dentro de la maqueta: #/E10/maqueta o #/E10/alterwelt/maqueta */
  inside: boolean;
  /** Pieza elegida dentro de la maqueta: #/E10/maqueta/rampas */
  piece: string | null;
}

const MAQUETTE = 'maqueta';

/** El sitio abre en plena edad de hielo: el mapa se reconoce y ya es otro mundo. */
export const START_YEARS = 20000;

export function parseRoute(hash: string): Route {
  const parts = hash.replace(/^#\/?/, '').split('/');
  const [first = '', second] = parts;
  const outside = { years: null, inside: false, piece: null };
  const world = findWorld(first.toUpperCase());
  if (world) {
    const at = parts.indexOf(MAQUETTE, 1);
    const version = findVersion(world, at === 1 ? null : second);
    const inside = at > 0 && version.maquette === true;
    return { ...outside, mode: world.dated ? 'eras' : 'myths', world, version, inside, piece: (inside && parts[at + 1]) || null };
  }
  const years = first === 'hace' && Number(second) > 0 ? clampYears(Number(second)) : null;
  return { ...outside, mode: first === 'mitos' ? 'myths' : 'eras', world: null, version: null, years };
}

export function hrefTo(world: World, version: Version = world.versions[0]): string {
  return version === world.versions[0] ? `#/${world.id}` : `#/${world.id}/${version.id}`;
}

/** Dirección de la maqueta de una versión y, si se quiere, de una de sus piezas. */
export function insideHref(world: World, version: Version, piece?: string | null): string {
  return `${hrefTo(world, version)}/${MAQUETTE}${piece ? `/${piece}` : ''}`;
}

export const HOME = '#/';
export const MYTHS = '#/mitos';

const firstRoute = parseRoute(location.hash);

function dateOf(route: Route): number | null {
  if (route.world && route.version) return route.world.dated ? (momentOf(route.world, route.version) ?? null) : null;
  return route.years;
}

/** Lo que está abierto. La dirección de la página manda, así que cada vista se puede compartir. */
export const route = createStore<Route>(firstRoute);

/** Fecha que muestra el globo (years) y a la que va (goal), en años antes del 2000. */
export const clock = createStore({ years: dateOf(firstRoute) ?? START_YEARS, goal: dateOf(firstRoute) ?? START_YEARS });

export const manifest = createStore<Manifest | null>(null);

export const go = (hash: string) => {
  if (location.hash !== hash) location.hash = hash;
};

/** Cambia la dirección sin dejar un paso en el historial: «atrás» sale de la maqueta, no recorre sus piezas. */
export const swap = (hash: string) => {
  if (location.hash !== hash) location.replace(hash);
};

let journey = 0;

/** Recorre la línea de tiempo hasta una fecha. */
export function travelTo(years: number) {
  cancelAnimationFrame(journey);
  const goal = clampYears(years);
  const from = toPosition(clock.get().years);
  const span = toPosition(goal) - from;
  if (Math.abs(span) < 1e-4 || matchMedia('(prefers-reduced-motion: reduce)').matches) {
    clock.set({ years: goal, goal });
    return;
  }
  const duration = 700 + 1700 * Math.sqrt(Math.abs(span));
  const start = performance.now();
  const step = (now: number) => {
    const t = Math.min(1, Math.max(0, (now - start) / duration));
    const eased = t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
    clock.set({ years: t === 1 ? goal : toYears(from + span * eased), goal });
    if (t < 1) journey = requestAnimationFrame(step);
  };
  journey = requestAnimationFrame(step);
}

/** Mueve la fecha a mano. Si había una ficha abierta, se cierra: ya se está en otro momento. */
export function scrubTo(years: number) {
  cancelAnimationFrame(journey);
  if (route.get().world) go(HOME);
  const value = clampYears(years);
  clock.set({ years: value, goal: value });
}

let remembering = 0;

/** Al soltar, la fecha queda en la dirección para poder compartirla. Se espera al último paso: Safari no deja escribirla más de diez veces por segundo. */
export function rememberDate() {
  clearTimeout(remembering);
  remembering = window.setTimeout(() => {
    if (!route.get().world) history.replaceState(null, '', `#/hace/${Math.round(clock.get().years)}`);
  }, 250);
}

/** Eras con fecha en orden, de la más antigua a la más reciente. */
export const stops = eras
  .filter((world) => !world.undated)
  .toSorted((a, b) => b.moment! - a.moment!);

export function neighbours(world: World): { before: World | null; after: World | null } {
  const list = world.dated ? eras.toSorted((a, b) => b.moment! - a.moment!) : myths;
  const at = list.indexOf(world);
  return { before: list[at - 1] ?? null, after: list[at + 1] ?? null };
}

/** Identificadores de los mundos que ocurren en una fecha, separados por comas. */
export const activeIds = (years: number) =>
  eras.filter((world) => isActive(world, years)).map((world) => world.id).join();

function applyRoute() {
  const next = parseRoute(location.hash);
  route.set(next);
  const date = dateOf(next);
  if (date !== null) travelTo(date);
}

export function startRouter(): () => void {
  addEventListener('hashchange', applyRoute);
  return () => removeEventListener('hashchange', applyRoute);
}
