import { Box3, BufferAttribute, BufferGeometry, CircleGeometry, DynamicDrawUsage, Mesh, Sphere, Vector3 } from 'three';

/** Un punto del borde del disco: dónde está y a qué altura queda ahí el terreno. */
type RimPoint = [x: number, bed: number, z: number];

/** Puntos de arriba del corte del disco, en orden alrededor del centro. */
export function rimOf(edge: Mesh): RimPoint[] {
  const position = edge.geometry.getAttribute('position');
  const points: RimPoint[] = [];
  let low = Infinity;
  const e = edge.matrixWorld.elements;
  for (let i = 0; i < position.count; i++) {
    const [x, y, z] = [position.getX(i), position.getY(i), position.getZ(i)];
    const at: RimPoint = [e[0] * x + e[4] * y + e[8] * z + e[12], e[1] * x + e[5] * y + e[9] * z + e[13], e[2] * x + e[6] * y + e[10] * z + e[14]];
    points.push(at);
    low = Math.min(low, at[1]);
  }
  const top = points.filter(([, y]) => y > low + 1e-3).map((at) => ({ at, angle: Math.atan2(at[2], at[0]) }));
  top.sort((a, b) => a.angle - b.angle);
  const rim: RimPoint[] = [];
  let last = -Infinity;
  for (const { at, angle } of top) {
    if (angle - last > 1e-5) rim.push(at);
    // Si el corte trae varias alturas en el mismo sitio, cuenta la de arriba.
    else if (at[1] > rim[rim.length - 1][1]) rim[rim.length - 1] = at;
    last = angle;
  }
  return rim;
}

/**
 * Canto del agua en el corte del disco: un paño entre el fondo y la superficie por donde el borde está
 * inundado. Donde el terreno asoma a mitad de un tramo, el paño termina justo ahí.
 */
export class WaterRim {
  readonly geometry = new BufferGeometry();
  private readonly points: BufferAttribute;

  constructor(private readonly rim: RimPoint[]) {
    this.points = new BufferAttribute(new Float32Array(rim.length * 12), 3).setUsage(DynamicDrawUsage);
    this.geometry.setAttribute('position', this.points);
    this.geometry.setIndex(rim.flatMap((_, i) => [0, 1, 2, 0, 2, 3].map((k) => i * 4 + k)));
    this.geometry.boundingSphere = new Sphere();
  }

  raise(level: number) {
    const { rim, points, geometry } = this;
    const box = new Box3();
    const corner = new Vector3();
    let wet = 0;
    rim.forEach((a, i) => {
      const b = rim[(i + 1) % rim.length];
      if (a[1] >= level && b[1] >= level) return;
      const [p, q] = [shoreOf(a, b, level), shoreOf(b, a, level)];
      [p, q, [q[0], level, q[2]], [p[0], level, p[2]]].forEach(([x, y, z], k) => {
        points.setXYZ(wet * 4 + k, x, y, z);
        box.expandByPoint(corner.set(x, y, z));
      });
      wet++;
    });
    // Los tramos en seco no se dibujan.
    geometry.setDrawRange(0, wet * 6);
    box.getBoundingSphere(geometry.boundingSphere!);
    points.needsUpdate = true;
  }
}

/** El punto `a` o, si queda en seco, el sitio del tramo donde el terreno se mete en el agua. */
function shoreOf(a: RimPoint, b: RimPoint, level: number): RimPoint {
  if (a[1] <= level) return a;
  const t = b[1] < level ? (a[1] - level) / (a[1] - b[1]) : 0;
  return [a[0] + (b[0] - a[0]) * t, level, a[2] + (b[2] - a[2]) * t];
}

/** Lámina de agua entera, para una maqueta que no la trae. */
export const sheetOf = (radius: number) => new CircleGeometry(radius, 256).rotateX(-Math.PI / 2);

/** De una posición entre paradas a la altura del agua. */
export function levelAt(levels: number[], position: number): number {
  const at = Math.min(levels.length - 1, Math.max(0, position));
  const low = Math.min(levels.length - 2, Math.floor(at));
  return levels.length < 2 ? levels[0] : levels[low] + (levels[low + 1] - levels[low]) * (at - low);
}

/** La parada más cercana en la que se cumple algo. Si ya se cumple ahora, o no lo hace en ninguna, la de ahora. */
export function stopFor(levels: number[], fits: (position: number) => boolean, now: number): number {
  if (fits(now)) return now;
  const stops = levels.map((_, stop) => stop).filter(fits);
  return stops.sort((a, b) => Math.abs(a - now) - Math.abs(b - now))[0] ?? now;
}

/** La altura del mar, para leerla: «−96 m», «+14 m», «0 m». Si entre paradas sube poco, con un decimal. */
export function seaText(levels: number[], position: number, locale: string): string {
  const digits = Math.max(...levels) - Math.min(...levels) < 10 ? 1 : 0;
  const level = Number(levelAt(levels, position).toFixed(digits));
  const size = Math.abs(level).toLocaleString(locale, { minimumFractionDigits: level && digits, maximumFractionDigits: digits });
  return `${level < 0 ? '−' : level > 0 ? '+' : ''}${size} m`;
}

/** Cuánto existe una pieza en ese momento, de 0 a 1. Aparece y se va en un cuarto de parada. */
export function shownAt(span: readonly [number, number] | undefined, position: number): number {
  if (!span) return 1;
  const FADE = 0.25;
  const [from, to] = span;
  return Math.min(1, Math.max(0, 1 - Math.max(from - position, position - to) / FADE));
}
