interface Point {
  x: number;
  y: number;
  z: number;
}

/** Casillas gruesas por lado con las que se busca lo más cercano. */
const COARSE = 40;

/** Casillas por lado. En un disco pequeño se mira desde más cerca y hay que pasar entre cosas más juntas. */
export const cellsFor = (radius: number) => Math.round(Math.min(480, Math.max(160, 40000 / radius)));

/** Tramo de una casilla que ocupa una obra, y el que se apuntó antes en esa misma casilla. */
interface Run {
  low: number;
  high: number;
  supposed: boolean;
  before: number;
}

/** Tramos ocupados de cada casilla, de abajo arriba y sin tocarse. Los de la casilla `i` van de `start[i]` a `start[i + 1]`. */
interface Spans {
  start: Uint32Array;
  low: Float32Array;
  high: Float32Array;
}

/** Las obras que cuentan, y lo mismo con el terreno en casillas más gruesas: buscar lo más cercano se hace en cada imagen. */
interface Standing {
  spans: Spans;
  rough: { cell: number; side: number; soil: Float32Array; spans: Spans };
}

const NONE: Spans = { start: new Uint32Array(1), low: new Float32Array(0), high: new Float32Array(0) };
const NOTHING: Standing = { spans: NONE, rough: { cell: 1, side: 0, soil: new Float32Array(0), spans: NONE } };

/** Ordena los tramos de cada casilla y junta los que casi se tocan: lo que queda entre ellos no es un hueco. */
function pile(count: number, joint: number, runsOf: (cell: number) => [low: number, high: number][]): Spans {
  const start = new Uint32Array(count + 1);
  const [low, high]: [number[], number[]] = [[], []];
  for (let i = 0; i < count; i++) {
    for (const [from, to] of runsOf(i).sort(([a], [b]) => (a < b ? -1 : 1))) {
      const last = low.length - 1;
      if (last >= start[i] && from <= high[last] + joint) high[last] = Math.max(high[last], to);
      else [low[last + 1], high[last + 1]] = [from, to];
    }
    start[i + 1] = low.length;
  }
  return { start, low: Float32Array.from(low), high: Float32Array.from(high) };
}

/**
 * Alturas aproximadas de la maqueta en una cuadrícula: el terreno y, encima, de dónde a dónde llega
 * cada obra. Sirve para que la cámara no la atraviese y para saber qué marcas quedan escondidas.
 * Debajo de una copa o de un arco se puede pasar, y también entre dos obras que están una sobre otra.
 */
export class Heights {
  /** Altura del agua, si la hay. */
  level = -Infinity;
  /** Hasta dónde baja el corte del disco: por debajo el suelo ya no tapa nada. */
  foot = -Infinity;
  readonly cell: number;

  private readonly soil: Float32Array;
  /** Las obras según se apuntan. `newest` es el último tramo de cada casilla, y `begun` el primero de la obra de ahora. */
  private runs: Run[] = [];
  private newest: Int32Array;
  private begun = 0;
  private supposed = false;
  private whole = NOTHING;
  private proven = NOTHING;
  private bare = false;
  private top = -Infinity;
  /** La última respuesta de `reach`. */
  private readonly last = { x: NaN, y: 0, z: 0, level: 0, away: 0 };

  constructor(
    private readonly half: number,
    private readonly cells = 160,
    /** Radio del disco: fuera no hay nada que tape ni que frene. */
    private readonly radius = Infinity,
  ) {
    this.soil = new Float32Array(cells * cells).fill(-Infinity);
    this.newest = new Int32Array(cells * cells).fill(-1);
    this.cell = (2 * half) / cells;
  }

  /** Apunta un punto del terreno. */
  add(x: number, y: number, z: number) {
    const at = this.index(x, z);
    if (at < 0) return;
    this.soil[at] = Math.max(this.soil[at], y);
    this.top = Math.max(this.top, y);
  }

  /** Empieza otra obra: los puntos que vengan ahora son suyos. Lo supuesto, al separar, ni tapa ni frena. */
  startWork(supposed = false) {
    this.begun = this.runs.length;
    this.supposed = supposed;
  }

  /** Apunta un punto de lo construido. */
  addWork(x: number, y: number, z: number) {
    const at = this.index(x, z);
    if (at < 0) return;
    const before = this.newest[at];
    if (before < this.begun) this.newest[at] = this.runs.push({ low: y, high: y, supposed: this.supposed, before }) - 1;
    const run = this.runs[this.newest[at]];
    run.low = Math.min(run.low, y);
    run.high = Math.max(run.high, y);
    this.top = Math.max(this.top, y);
  }

  /** Con lo supuesto separado solo cuenta lo comprobado. */
  set apart(on: boolean) {
    this.bare = on;
    this.last.x = NaN;
  }

  private get standing(): Standing {
    return this.bare ? this.proven : this.whole;
  }

  /** Lo más bajo del terreno: ahí el agua tiene más fondo. */
  lowest(): number {
    return this.soil.reduce((low, y) => (y > -Infinity && y < low ? y : low), Infinity);
  }

  /** Termina de apuntar. Las casillas donde no cayó ningún punto del terreno toman la altura de sus vecinas. */
  fill() {
    const { soil, cells, cell, runs, newest } = this;
    const inside = soil.map((_, i) => (this.reaches(i) ? 1 : 0));
    for (let round = 0; round < 6; round++) {
      const before = soil.slice();
      for (let i = 0; i < soil.length; i++) {
        if (before[i] > -Infinity || !inside[i]) continue;
        const near = [i % cells > 0 ? i - 1 : -1, i % cells < cells - 1 ? i + 1 : -1, i - cells, i + cells]
          .map((k) => before[k] ?? -Infinity)
          .filter((y) => y > -Infinity);
        if (near.length) soil[i] = near.reduce((sum, y) => sum + y, 0) / near.length;
      }
    }
    const only = (proven: boolean) =>
      this.stand(
        pile(soil.length, cell, (i) => {
          const own: [number, number][] = [];
          for (let k = newest[i]; k >= 0; k = runs[k].before) {
            const { low, high, supposed } = runs[k];
            // Una obra que casi toca el suelo está apoyada en él.
            if (!proven || !supposed) own.push([low < soil[i] + cell ? -Infinity : low, high]);
          }
          return own;
        }),
      );
    this.whole = only(false);
    this.proven = runs.some(({ supposed }) => supposed) ? only(true) : this.whole;
    this.runs = [];
    this.newest = new Int32Array(0);
    this.last.x = NaN;
  }

  private stand(spans: Spans): Standing {
    const { soil, cells } = this;
    const block = Math.ceil(cells / COARSE);
    const side = Math.ceil(cells / block);
    const within: number[][] = Array.from({ length: side * side }, () => []);
    for (let i = 0; i < soil.length; i++) within[Math.floor(Math.floor(i / cells) / block) * side + Math.floor((i % cells) / block)].push(i);
    return {
      spans,
      rough: {
        cell: block * this.cell,
        side,
        soil: Float32Array.from(within, (own) => own.reduce((high, i) => Math.max(high, soil[i]), -Infinity)),
        spans: pile(within.length, this.cell, (at) => within[at].flatMap((i) => spansAt(spans, i))),
      },
    };
  }

  /** Lo más alto que hay en ese sitio. */
  at(x: number, z: number): number {
    const at = this.index(x, z);
    if (at < 0) return -Infinity;
    const { start, high } = this.standing.spans;
    return start[at + 1] > start[at] ? Math.max(this.soil[at], high[start[at + 1] - 1]) : this.soil[at];
  }

  /** El terreno, o el agua si lo cubre. */
  ground(x: number, z: number): number {
    const at = this.index(x, z);
    return at < 0 ? -Infinity : Math.max(this.soil[at], this.level);
  }

  /** Altura media del terreno. */
  mean(): number {
    let [sum, count] = [0, 0];
    for (const y of this.soil) if (y > -Infinity) [sum, count] = [sum + Math.max(y, this.level), count + 1];
    return count ? sum / count : 0;
  }

  /** ¿Está ese punto dentro de algo, o a menos de `gap` de su techo o de su suelo? */
  blocks({ x, y, z }: Point, gap = 0): boolean {
    const at = this.index(x, z);
    if (at < 0) return false;
    return y < Math.max(this.soil[at], this.level) + gap || this.within(at, y, gap);
  }

  /**
   * Si la cámara se mete en algo, el sitio libre más cercano: encima, debajo de una copa, o más lejos o
   * más cerca de lo que mira. Subir a una pirámide es natural; subirse a una torre de dos kilómetros, no.
   */
  escape(eye: Point, target: Point, gap: number): Point | null {
    if (!this.blocks(eye, gap)) return null;
    const { x, y, z } = eye;
    const up = this.freeNear(this.index(x, z), y, gap);
    const rise = Math.abs(up - y);
    if (rise > this.cell * 6) {
      const [dx, dy, dz] = [x - target.x, y - target.y, z - target.z];
      const away = Math.hypot(dx, dy, dz) || 1;
      for (let side = this.cell / 2; side * 4 < rise; side += this.cell / 2) {
        for (const way of [side, -side]) {
          if (away + way < gap * 10) continue;
          const t = (away + way) / away;
          const spot = { x: target.x + dx * t, y: target.y + dy * t, z: target.z + dz * t };
          if (!this.blocks(spot, gap)) return spot;
        }
      }
    }
    return { x, y: up, z };
  }

  /** ¿Hay algo entre ese punto y la cámara? */
  hides({ x, y, z }: Point, eye: Point): boolean {
    const [dx, dy, dz] = [eye.x - x, eye.y - y, eye.z - z];
    const length = Math.hypot(dx, dy, dz);
    // Lo que asoma menos que esto no llega a tapar: en Giza son dos metros.
    const spare = this.cell * 0.13;
    for (let s = this.cell * 1.1; s < length; s += this.cell * 0.6) {
      const t = s / length;
      const [px, height, pz] = [x + dx * t, y + dy * t, z + dz * t];
      if (dy >= 0 && height > this.top) return false;
      const at = this.index(px, pz);
      if (at < 0) {
        // Una vez fuera del disco y alejándose, ya no se cruza con nada.
        if (px * dx + pz * dz > 0) return false;
      } else if ((this.soil[at] > height + spare && height > this.foot) || this.within(at, height, -spare)) return true;
    }
    return false;
  }

  /** Metros hasta lo más cercano, sin contar gente ni plantas. Se queda corto antes que pasarse. */
  reach({ x, y, z }: Point): number {
    const { last, level } = this;
    // Se pregunta en cada imagen, y casi siempre la cámara sigue donde estaba.
    if (last.x === x && last.y === y && last.z === z && last.level === level) return last.away;
    return Object.assign(last, { x, y, z, level, away: this.nearest(x, y, z) }).away;
  }

  private nearest(x: number, y: number, z: number): number {
    const { cell, side, soil, spans } = this.standing.rough;
    const half = cell / 2;
    let best = Infinity;
    for (let at = 0; at < soil.length; at++) {
      const floor = Math.max(soil[at], this.level);
      if (floor === -Infinity && spans.start[at] === spans.start[at + 1]) continue;
      const dx = Math.max(0, Math.abs(((at % side) * 2 + 1) * half - this.half - x) - half);
      const dz = Math.max(0, Math.abs((Math.floor(at / side) * 2 + 1) * half - this.half - z) - half);
      const flat = dx * dx + dz * dz;
      if (flat >= best) continue;
      let dy = Math.max(0, y - floor);
      for (let k = spans.start[at]; k < spans.start[at + 1]; k++) dy = Math.min(dy, Math.max(0, y - spans.high[k], spans.low[k] - y));
      best = Math.min(best, flat + dy * dy);
    }
    return Math.sqrt(best);
  }

  /** ¿Cae esa altura dentro de alguna obra de la casilla, agrandada en `gap`? */
  private within(at: number, y: number, gap: number): boolean {
    const { start, low, high } = this.standing.spans;
    for (let k = start[at]; k < start[at + 1]; k++) if (y < high[k] + gap && y > low[k] - gap) return true;
    return false;
  }

  /** La altura libre más cercana en esa casilla. Mira cada hueco, de abajo arriba; el último no tiene techo. */
  private freeNear(at: number, y: number, gap: number): number {
    const { start, low, high } = this.standing.spans;
    let [best, floor] = [Infinity, Math.max(this.soil[at], this.level) + gap];
    for (let k = start[at]; k <= start[at + 1]; k++) {
      const roof = k < start[at + 1] ? low[k] - gap : Infinity;
      const spot = Math.min(roof, Math.max(floor, y));
      if (roof >= floor && Math.abs(spot - y) < Math.abs(best - y)) best = spot;
      if (roof < Infinity) floor = Math.max(floor, high[k] + gap);
    }
    return best;
  }

  /** ¿Toca esa casilla el disco? */
  private reaches(at: number): boolean {
    const near = (k: number) => Math.max(0, Math.abs((k + 0.5) * this.cell - this.half) - this.cell / 2);
    return Math.hypot(near(at % this.cells), near(Math.floor(at / this.cells))) <= this.radius;
  }

  private index(x: number, z: number): number {
    if (x * x + z * z > this.radius * this.radius) return -1;
    const i = Math.floor((x + this.half) / this.cell);
    const j = Math.floor((z + this.half) / this.cell);
    return i < 0 || j < 0 || i >= this.cells || j >= this.cells ? -1 : j * this.cells + i;
  }
}

function spansAt({ start, low, high }: Spans, at: number): [low: number, high: number][] {
  return Array.from({ length: start[at + 1] - start[at] }, (_, k) => [low[start[at] + k], high[start[at] + k]]);
}

/** ¿Está el punto dentro del polígono? */
export function insideRing(ring: number[][], x: number, z: number): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [[xi, zi], [xj, zj]] = [ring[i], ring[j]];
    if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}
