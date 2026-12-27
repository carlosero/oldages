import { scenes as data } from '../i18n';
import type { Level } from './content';

export interface Source {
  name: string;
  url: string;
}

/** Algo de la maqueta que se puede tocar. */
export interface ScenePiece {
  id: string;
  name: string;
  level: Level;
  text: string;
  against?: string;
  sources: Source[];
  /** Dónde van sus marcas: metros al este y al norte de la Gran Pirámide, y altura sobre el mar. */
  pins: [number, number, number][];
  /** Desde dónde se mira: rumbo, grados de altura y metros. */
  from: [number, number, number];
  main?: boolean;
}

export interface SceneVersion {
  file: string;
  when: string;
  intro: string;
  missing?: string;
  against?: { text: string; sources: Source[] };
  view: { at: [number, number, number]; from: [number, number, number] };
  pieces: ScenePiece[];
}

export interface MaquetteScene {
  world: string;
  title: string;
  folder: string;
  /** Cambia cuando cambian los archivos. */
  version: string;
  center: [number, number];
  radius: number;
  versions: Record<string, SceneVersion>;
}

/** Las maquetas llegan con sus textos al entrar en la primera (loadScenes, en src/i18n). */
export const findScene = (world: string) =>
  Object.values(data as Record<string, MaquetteScene>).find((scene) => scene.world === world);

/** De metros al este y al norte a las coordenadas de la maqueta, donde el sur es positivo. */
export const toStage = ({ center }: MaquetteScene, [east, north, height]: readonly [number, number, number]) =>
  [east - center[0], height, center[1] - north] as const;
