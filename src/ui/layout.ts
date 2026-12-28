import { canVisit, type World } from '../lib/content';
import { toPosition } from '../lib/time';

export interface Bar {
  world: World;
  /** Tramo que dura el mundo, en píxeles. */
  start: number;
  end: number;
  /** Caja que ocupan el tramo y su nombre. */
  left: number;
  right: number;
  lane: number;
}

/** Cuánto ha agrandado quien visita la letra de su navegador: 1 es lo normal. */
export const textScale = () => parseFloat(getComputedStyle(document.documentElement).fontSize) / 16 || 1;

const fontOf = (scale: number) => `500 ${14 * scale}px "Alegreya Sans"`;
const NAME_EXTRA = 22;
/** Lo que ocupa el cubo de los mundos que se visitan. */
const CUBE_EXTRA = 20;
const GAP = 14;

let ruler: CanvasRenderingContext2D | null = null;
function textWidth(text: string): number {
  ruler ??= document.createElement('canvas').getContext('2d');
  if (!ruler) return text.length * 7;
  ruler.font = fontOf(textScale());
  return ruler.measureText(text).width;
}

/** Reparte los mundos en carriles para que ningún nombre tape a otro. */
export function layOut(worlds: World[], width: number, named: boolean, measure = textWidth): Bar[] {
  const lanes: [left: number, right: number][][] = [];
  const bars = worlds
    .map((world) => {
      const start = toPosition(world.from!) * width;
      return { world, start, end: Math.max(toPosition(world.to!) * width, start + (named ? 6 : 4)) };
    })
    .toSorted((a, b) => a.start - b.start);

  return bars.map((bar) => {
    const name = named ? measure(bar.world.name) + NAME_EXTRA + (canVisit(bar.world) ? CUBE_EXTRA : 0) : 0;
    const left = bar.start + name <= width ? bar.start : Math.max(0, Math.min(bar.start, bar.end - name));
    const right = Math.max(bar.end, left + name);
    const gap = named ? GAP : 3;
    let lane = lanes.findIndex((taken) => taken.every(([from, to]) => right + gap <= from || left >= to + gap));
    if (lane < 0) lane = lanes.push([]) - 1;
    lanes[lane].push([left, right]);
    return { ...bar, left, right, lane };
  });
}
