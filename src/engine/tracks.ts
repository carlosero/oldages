/** Recorrido por el que se mueven trineos, caminantes y barcos, con la luz medida en cada punto. */
export interface TrackData {
  points: number[][];
  a: number[][];
  b: number[][];
}

export interface Mover {
  kind: string;
  piece: string;
  path: string;
  /** Metros desde el comienzo del recorrido. */
  start: number;
  /** Metros hacia la izquierda de la línea. */
  side: number;
  /** Metros por segundo. Si es negativa, va en sentido contrario. */
  speed: number;
  phase: number;
  tint: number;
}

export interface Spot {
  x: number;
  y: number;
  z: number;
  /** Avance horizontal, de largo 1. */
  dx: number;
  dz: number;
  /** Cuánto sube por metro avanzado. */
  slope: number;
  /** De 0 a 1. Cerca de las puntas del recorrido se va borrando, para que nada aparezca ni desaparezca de golpe. */
  shown: number;
  a: number[];
  b: number[];
}

/** Metros que tarda en aparecer y en irse, si el recorrido es largo. */
const EDGE = 2.5;

export class Track {
  readonly length: number;
  /** Los barcos dan vueltas; los demás recorridos tienen dos puntas. */
  readonly closed: boolean;
  private readonly run: number[] = [0];

  constructor(private readonly data: TrackData) {
    const { points } = data;
    for (let i = 1; i < points.length; i++) {
      this.run.push(this.run[i - 1] + Math.hypot(points[i][0] - points[i - 1][0], points[i][2] - points[i - 1][2]));
    }
    this.length = this.run[points.length - 1];
    const [first, last] = [points[0], points[points.length - 1]];
    this.closed = Math.hypot(first[0] - last[0], first[2] - last[2]) < 0.5;
  }

  /** Dónde está quien empezó en `start` y lleva `time` segundos andando. */
  at({ start, side, speed }: Pick<Mover, 'start' | 'side' | 'speed'>, time: number, out: Spot): Spot {
    const { points, a, b } = this.data;
    const { run, length } = this;
    const s = (((start + speed * time) % length) + length) % length;
    let low = 0;
    let high = run.length - 1;
    while (high - low > 1) {
      const middle = (low + high) >> 1;
      if (run[middle] <= s) low = middle;
      else high = middle;
    }
    const span = run[high] - run[low] || 1;
    const t = (s - run[low]) / span;
    const [p, q] = [points[low], points[high]];
    const [dx, dz] = [(q[0] - p[0]) / span, (q[2] - p[2]) / span];
    const way = speed < 0 ? -1 : 1;
    out.x = p[0] + (q[0] - p[0]) * t + dz * side;
    out.y = p[1] + (q[1] - p[1]) * t;
    out.z = p[2] + (q[2] - p[2]) * t - dx * side;
    out.dx = dx * way;
    out.dz = dz * way;
    out.slope = ((q[1] - p[1]) / span) * way;
    const edge = Math.min(EDGE, length * 0.08);
    out.shown = this.closed ? 1 : Math.min(1, s / edge, (length - s) / edge);
    for (let k = 0; k < 3; k++) {
      out.a[k] = a[low][k] + (a[high][k] - a[low][k]) * t;
      out.b[k] = b[low][k] + (b[high][k] - b[low][k]) * t;
    }
    return out;
  }
}

export const emptySpot = (): Spot => ({ x: 0, y: 0, z: 0, dx: 1, dz: 0, slope: 0, shown: 1, a: [0, 0, 0], b: [0, 0, 0] });
