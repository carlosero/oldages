export interface Insets {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

/** Una marca sobre el dibujo: un elemento de la página que sigue a un punto. */
export interface Placed {
  element: HTMLElement;
  x: number;
  y: number;
  /** Ancho de su nombre. */
  width: number;
  main: boolean;
  /** Las marcas de una misma pieza llevan el mismo nombre: con verlo una vez basta. */
  piece?: string;
}

/** Izquierda, arriba, derecha y abajo, en píxeles. */
export type Box = readonly [left: number, top: number, right: number, bottom: number];

/**
 * Los nombres se reparten a derecha o izquierda del punto, primero los principales y, entre
 * iguales, de derecha a izquierda. El que no cabe se ve al pasar por encima.
 * `blocked` son los botones que flotan sobre el dibujo.
 */
export function spreadLabels(visible: Placed[], width: number, insets: Insets, blocked: Box[] = []) {
  visible.sort((a, b) => Number(b.main) - Number(a.main) || b.x - a.x);
  const dots = visible.map(({ x, y }): Box => [x - 8, y - 8, x + 8, y + 8]);
  const taken = [...blocked];
  const named = new Set<string>();
  const apart = (a: Box, b: Box) => a[2] < b[0] || a[0] > b[2] || a[3] < b[1] || a[1] > b[3];
  const free = (box: Box, own: number) =>
    box[0] > insets.left + 4 &&
    box[2] < width - insets.right - 4 &&
    taken.every((other) => apart(box, other)) &&
    dots.every((dot, at) => at === own || apart(box, dot));
  visible.forEach(({ x, y, width: size, element, piece }, at) => {
    const right: Box = [x + 12, y - 11, x + 16 + size, y + 11];
    const left: Box = [x - 16 - size, y - 11, x - 12, y + 11];
    const again = piece !== undefined && named.has(piece);
    const box = again ? null : free(right, at) ? right : free(left, at) ? left : null;
    if (box) taken.push(box);
    if (box && piece !== undefined) named.add(piece);
    element.toggleAttribute('data-flip', box === left);
    element.toggleAttribute('data-tight', box === null);
  });
}
