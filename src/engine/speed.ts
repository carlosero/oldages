import type { WebGLRenderer } from 'three';

/**
 * Milisegundos por imagen a partir de los que se entiende que el aparato no da abasto.
 * Safari, en ahorro de batería, dibuja una cada 33 a propósito, aunque le sobre fuerza.
 */
const SLOW = 40;
/** Imágenes lentas, más o menos seguidas, que hacen falta para bajar la resolución. */
const PATIENCE = 24;
const COARSEST = 0.8;

/** Si el aparato no da abasto, baja la resolución antes que la fluidez. */
export class Speed {
  private slowFrames = 0;

  constructor(private readonly renderer: Pick<WebGLRenderer, 'getPixelRatio' | 'setPixelRatio'>) {}

  /** Lo que tardó la última imagen, o 0 si no venía otra justo antes. Dice si cambió la resolución. */
  watch(milliseconds: number): boolean {
    if (!milliseconds || milliseconds > 400) return false;
    this.slowFrames = milliseconds > SLOW ? this.slowFrames + 1 : Math.max(0, this.slowFrames - 0.5);
    const ratio = this.renderer.getPixelRatio();
    if (this.slowFrames < PATIENCE || ratio <= COARSEST) return false;
    this.slowFrames = 0;
    this.renderer.setPixelRatio(Math.max(COARSEST, ratio * 0.78));
    return true;
  }
}
