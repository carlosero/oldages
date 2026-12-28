import { scenes as data } from '../i18n';
import type { Level } from './content';

export interface Source {
  name: string;
  url: string;
}

interface PieceBase {
  id: string;
  name: string;
  text: string;
  against?: string;
  /** De dónde sale lo que se cuenta. Un relato de Alterwelt no lleva: se cita como «Relato Alterwelt». */
  sources: Source[];
  /** Lo que sostiene `against`. */
  againstSources?: Source[];
  /** Dónde van sus marcas: metros al este y al norte del punto de origen de la escena, y altura. */
  pins: [number, number, number][];
  /** Desde dónde se mira: rumbo, grados de altura y metros. */
  from: [number, number, number];
  main?: boolean;
  /** Terreno o agua: si el dedo cae al lado de algo más pequeño, gana lo pequeño. */
  backdrop?: boolean;
  /** En qué parte del recorrido del mar existe: paradas contadas desde 0, también medias. */
  span?: [number, number];
  /** No tiene modelo, solo su marca: está enterrada o dentro de otra. */
  unseen?: boolean;
  /** Cuando el mar la cubre, su marca se queda flotando encima en vez de esconderse. */
  buoy?: boolean;
}

/** Algo de la maqueta que se puede tocar. Lo que solo está para comparar tamaños no estaba allí: no lleva nivel. */
export type ScenePiece = PieceBase & ({ level: Level; compare?: undefined } | { compare: true; level?: undefined });

/** Una parada del mar: hasta dónde llega el agua, en metros sobre el cero de la maqueta, y qué se cuenta de ese momento. */
export interface SeaStop {
  label: string;
  level: number;
  note: string;
}

export interface SceneVersion {
  file: string;
  /** Nombre de cada imagen y su archivo. Lo apunta el proceso de contenido leyendo el modelo. */
  images: Record<string, string>;
  /** Centro del disco, en metros al este y al norte del punto de origen, y su radio. */
  center: [number, number];
  radius: number;
  when: string;
  intro: string;
  missing?: string;
  against?: { text: string; sources: Source[] };
  view: { at: [number, number, number]; from: [number, number, number] };
  pieces: ScenePiece[];
  /** Al entrar o salir de esta versión la cámara vuela a la vista propia, aunque comparta centro y radio con las demás. */
  fly?: boolean;
  /** El mar sube y baja entre estas paradas. `start` es en la que se empieza. */
  sea?: { stops: SeaStop[]; start?: number };
}

export interface MaquetteScene {
  world: string;
  title: string;
  folder: string;
  /** Cambia cuando cambian los archivos. */
  version: string;
  /** Valen para todas las versiones que no digan otro. */
  center?: [number, number];
  radius?: number;
  versions: Record<string, SceneVersion>;
}

/** Las maquetas llegan con sus textos al entrar en la primera (loadScenes, en src/i18n). */
export const findScene = (world: string) =>
  Object.values(data as Record<string, MaquetteScene>).find((scene) => scene.world === world);

/** Igual en las versiones que se comparan sin mover la cámara. */
export const groundOf = ({ folder }: Pick<MaquetteScene, 'folder'>, id: string, { center, radius, fly }: Pick<SceneVersion, 'center' | 'radius' | 'fly'>) =>
  [folder, ...center, radius, fly ? id : ''].join();

/** De metros al este y al norte a las coordenadas de la maqueta, donde el sur es positivo. */
export const toStage = ({ center }: Pick<SceneVersion, 'center'>, [east, north, height]: readonly [number, number, number]) =>
  [east - center[0], height, center[1] - north] as const;
