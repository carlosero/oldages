interface Point {
  x: number;
  y: number;
  z: number;
}

const BLOCK = 4;

/**
 * Alturas aproximadas de la maqueta en una cuadrícula: el terreno y, encima, de dónde a dónde llega
 * lo construido. Sirve para que la cámara no la atraviese y para saber qué marcas quedan escondidas.
 * Debajo de una copa o de un arco se puede pasar.
 */
export class Heights {
  /** Altura del agua, si la hay. */
  level = -Infinity;
  /** La última respuesta de `reach`. */
  private readonly last = { x: NaN, y: 0, z: 0, level: 0, away: 0 };
  readonly cell: number;

  private readonly soil: Float32Array;
  private readonly low: Float32Array;
  private readonly high: Float32Array;
  /** Lo mismo en casillas de BLOCK x BLOCK: buscar lo más cercano se hace en cada imagen. */
  private rough = { soil: new Float32Array(0), low: new Float32Array(0), high: new Float32Array(0) };
  private top = -Infinity;

  constructor(
    private readonly half: number,
    private readonly cells = 160,
  ) {
    this.soil = new Float32Array(cells * cells).fill(-Infinity);
    this.low = new Float32Array(cells * cells).fill(Infinity);
    this.high = new Float32Array(cells * cells).fill(-Infinity);
    this.cell = (2 * half) / cells;
  }

  /** Apunta un punto del terreno. */
  add(x: number, y: number, z: number) {
    const at = this.index(x, z);
    if (at < 0) return;
    this.soil[at] = Math.max(this.soil[at], y);
    this.top = Math.max(this.top, y);
  }

  /** Apunta un punto de lo construido. */
  addWork(x: number, y: number, z: number) {
    const at = this.index(x, z);
    if (at < 0) return;
    this.low[at] = Math.min(this.low[at], y);
    this.high[at] = Math.max(this.high[at], y);
    this.top = Math.max(this.top, y);
  }

  /** Lo más bajo del terreno: ahí el agua tiene más fondo. */
  lowest(): number {
    return this.soil.reduce((low, y) => (y > -Infinity && y < low ? y : low), Infinity);
  }

  /** Las casillas donde no cayó ningún punto del terreno toman la altura de sus vecinas. */
  fill() {
    const { soil, cells } = this;
    for (let round = 0; round < 6; round++) {
      const before = soil.slice();
      for (let i = 0; i < soil.length; i++) {
        if (before[i] > -Infinity) continue;
        const near = [i % cells > 0 ? i - 1 : -1, i % cells < cells - 1 ? i + 1 : -1, i - cells, i + cells]
          .map((k) => before[k] ?? -Infinity)
          .filter((y) => y > -Infinity);
        if (near.length) soil[i] = near.reduce((sum, y) => sum + y, 0) / near.length;
      }
    }
    // Una obra que casi toca el suelo está apoyada en él.
    for (let i = 0; i < soil.length; i++) if (this.low[i] < soil[i] + this.cell) this.low[i] = -Infinity;
    const blocks = Math.ceil(cells / BLOCK);
    const rough = {
      soil: new Float32Array(blocks * blocks).fill(-Infinity),
      low: new Float32Array(blocks * blocks).fill(Infinity),
      high: new Float32Array(blocks * blocks).fill(-Infinity),
    };
    for (let i = 0; i < soil.length; i++) {
      const at = Math.floor(Math.floor(i / cells) / BLOCK) * blocks + Math.floor((i % cells) / BLOCK);
      rough.soil[at] = Math.max(rough.soil[at], soil[i]);
      rough.low[at] = Math.min(rough.low[at], this.low[i]);
      rough.high[at] = Math.max(rough.high[at], this.high[i]);
    }
    this.rough = rough;
  }

  /** Lo más alto que hay en ese sitio. */
  at(x: number, z: number): number {
    const at = this.index(x, z);
    return at < 0 ? -Infinity : Math.max(this.soil[at], this.high[at]);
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
    return y < Math.max(this.soil[at], this.level) + gap || (y < this.high[at] + gap && y > this.low[at] - gap);
  }

  /**
   * Si la cámara se mete en algo, el sitio libre más cercano: encima, debajo de una copa, o más lejos o
   * más cerca de lo que mira. Subir a una pirámide es natural; subirse a una torre de dos kilómetros, no.
   */
  escape(eye: Point, target: Point, gap: number): Point | null {
    if (!this.blocks(eye, gap)) return null;
    const { x, y, z } = eye;
    const at = this.index(x, z);
    const floor = Math.max(this.soil[at], this.level) + gap;
    const start = Math.max(y, floor);
    const [under, roof] = [this.low[at] - gap, this.high[at] + gap];
    let up = start;
    if (start > under && start < roof) up = under >= floor && start - under < roof - start ? under : roof;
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
      const height = y + dy * t;
      if (dy >= 0 && height > this.top) return false;
      const at = this.index(x + dx * t, z + dz * t);
      if (at < 0) continue;
      if (this.soil[at] > height + spare || (this.high[at] > height + spare && this.low[at] < height - spare)) return true;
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
    const { soil, low, high } = this.rough;
    const blocks = Math.ceil(this.cells / BLOCK);
    const half = (this.cell * BLOCK) / 2;
    let best = Infinity;
    for (let at = 0; at < soil.length; at++) {
      const floor = Math.max(soil[at], this.level);
      const top = Math.max(floor, high[at]);
      if (top === -Infinity) continue;
      const dx = Math.max(0, Math.abs(((at % blocks) * 2 + 1) * half - this.half - x) - half);
      const dz = Math.max(0, Math.abs((Math.floor(at / blocks) * 2 + 1) * half - this.half - z) - half);
      const flat = dx * dx + dz * dz;
      if (flat >= best) continue;
      // Bajo una copa, lo cercano es el suelo o la propia copa.
      const dy = y >= top ? y - top : y < low[at] ? Math.max(0, Math.min(y - floor, low[at] - y)) : 0;
      best = Math.min(best, flat + dy * dy);
    }
    return Math.sqrt(best);
  }

  private index(x: number, z: number): number {
    const i = Math.floor((x + this.half) / this.cell);
    const j = Math.floor((z + this.half) / this.cell);
    return i < 0 || j < 0 || i >= this.cells || j >= this.cells ? -1 : j * this.cells + i;
  }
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
