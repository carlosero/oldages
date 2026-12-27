/** Ancho que puede ocupar la barra, en píxeles. */
const WIDEST = 120;

export interface Rule {
  /** Largo de la barra en la pantalla, en píxeles. */
  width: number;
  /** Lo que mide de verdad: «100 m», «2 km». */
  text: string;
}

/** La medida redonda más larga que cabe: 1, 2 o 5 seguido de ceros. */
export function ruleFor(metresPerPixel: number): Rule {
  const room = metresPerPixel * WIDEST;
  const ten = 10 ** Math.floor(Math.log10(room));
  const metres = ([5, 2].find((step) => step * ten <= room) ?? 1) * ten;
  const text = metres >= 1000 ? `${Math.round(metres / 1000)} km` : metres >= 1 ? `${Math.round(metres)} m` : `${Math.round(metres * 100)} cm`;
  return { width: metres / metresPerPixel, text };
}
