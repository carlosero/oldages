import { worlds as data } from '../i18n';

export type Level = 'comprobado' | 'posible' | 'especulativo' | 'relato';
export const LEVELS: readonly Level[] = ['comprobado', 'posible', 'especulativo', 'relato'];

export type Inline =
  | string
  | { text: string; href: string }
  | { text: string; world: string }
  | { text: string; strong: true }
  | { text: string; em: true };

export interface Note {
  label: string | null;
  text: Inline[];
  items?: Inline[][];
  table?: Table;
}

export interface Table {
  head: Inline[][];
  rows: Inline[][][];
}

export type Block =
  | ({ kind: 'note' } & Note)
  | { kind: 'text'; text: Inline[] }
  | ({ kind: 'table' } & Table);

export interface Place {
  name: string;
  lat: number;
  lon: number;
}

/** Una de las formas de contar un mundo: lo medido, un texto antiguo, Alterwelt... */
export interface Version {
  id: string;
  name: string;
  level: Level;
  /** Etiqueta de la viñeta del compendio que describe la escena. */
  scene: string;
  /** Viñetas con lo que tiene en contra, que se muestran junto a la escena. */
  against?: string[];
  moment?: number;
  place?: Place;
  /** Tiene una maqueta que se puede visitar. */
  maquette?: boolean;
}

export interface Spot extends Place {
  note: string;
  level: Level;
  version?: string;
}

export interface World {
  id: string;
  dated: boolean;
  name: string;
  title: string;
  when: string;
  glimpse: string;
  level: Level;
  from?: number;
  to?: number;
  moment?: number;
  undated?: boolean;
  openStart?: boolean;
  openEnd?: boolean;
  caveat?: string;
  place: Place | null;
  zoom: number;
  versions: Version[];
  /** Foto de su maqueta, si tiene. */
  cover?: string;
  spots?: Spot[];
  notes: Note[];
  extras: { title: string | null; blocks: Block[] }[];
}

interface Content {
  levels: Record<Level, string>;
  worlds: World[];
}

const content = data as Content;

export const levelMeaning = content.levels;
export const worlds = content.worlds;
export const eras = worlds.filter((world) => world.dated);
export const myths = worlds.filter((world) => !world.dated);

/** Se puede entrar en alguna de sus versiones. */
export const canVisit = (world: World) => world.versions.some((version) => version.maquette);

const byId = new Map(worlds.map((world) => [world.id, world]));
export const findWorld = (id: string | null | undefined) => (id ? byId.get(id) : undefined);

export function findVersion(world: World, id: string | null | undefined): Version {
  return world.versions.find((version) => version.id === id) ?? world.versions[0];
}

export const placeOf = (world: World, version: Version) => version.place ?? world.place;
export const momentOf = (world: World, version: Version) => version.moment ?? world.moment;

export const findNote = (world: World, label: string) => world.notes.find((note) => note.label === label);

/** ¿Está este mundo ocurriendo en ese año? */
export function isActive(world: World, years: number): boolean {
  if (!world.dated || world.undated || !world.from || !world.to) return false;
  return years <= world.from * 1.01 && years >= world.to * 0.99;
}
