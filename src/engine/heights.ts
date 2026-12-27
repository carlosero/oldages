interface Point {
  x: number;
  y: number;
  z: number;
}

/**
 * Altura aproximada de la maqueta en una cuadrícula. Sirve para que la cámara no la atraviese
 * y para saber qué marcas quedan escondidas detrás de algo.
 */
export class Heights {
  private readonly grid: Float32Array;
  private readonly cell: number;
  private top = 0;

  constructor(
    private readonly half: number,
    private readonly cells = 160,
  ) {
    this.grid = new Float32Array(cells * cells).fill(-Infinity);
    this.cell = (2 * half) / cells;
  }

  add(x: number, y: number, z: number) {
    const at = this.index(x, z);
    if (at < 0) return;
    this.grid[at] = Math.max(this.grid[at], y);
    this.top = Math.max(this.top, y);
  }

  /** Las casillas donde no cayó ningún punto toman la altura de sus vecinas. */
  fill() {
    const { grid, cells } = this;
    for (let round = 0; round < 6; round++) {
      const before = grid.slice();
      for (let i = 0; i < grid.length; i++) {
        if (before[i] > -Infinity) continue;
        const near = [i % cells > 0 ? i - 1 : -1, i % cells < cells - 1 ? i + 1 : -1, i - cells, i + cells]
          .map((k) => before[k] ?? -Infinity)
          .filter((y) => y > -Infinity);
        if (near.length) grid[i] = near.reduce((sum, y) => sum + y, 0) / near.length;
      }
    }
  }

  at(x: number, z: number): number {
    const at = this.index(x, z);
    return at < 0 ? -Infinity : this.grid[at];
  }

  /** ¿Hay algo entre ese punto y la cámara? */
  hides({ x, y, z }: Point, eye: Point): boolean {
    const [dx, dy, dz] = [eye.x - x, eye.y - y, eye.z - z];
    const length = Math.hypot(dx, dy, dz);
    for (let s = this.cell * 1.1; s < length; s += this.cell * 0.6) {
      const t = s / length;
      const height = y + dy * t;
      if (height > this.top) return false;
      if (this.at(x + dx * t, z + dz * t) > height + 2) return true;
    }
    return false;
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
