/** Ancho que puede ocupar la barra, en píxeles. */
const WIDEST = 120;
const UNITS = [[1000, 'km'], [1, 'm'], [0.01, 'cm'], [0.001, 'mm']] as const;

export interface Rule {
  /** Largo de la barra en la pantalla, en píxeles. */
  width: number;
  /** Lo que mide de verdad: «5 mm», «100 m», «2 km». */
  text: string;
}

/** La medida redonda más larga que cabe: 1, 2 o 5 seguido de ceros. */
export function ruleFor(metresPerPixel: number): Rule {
  // Menos de un milímetro no se mira en ninguna maqueta.
  const room = Math.max(metresPerPixel * WIDEST, 0.001);
  const ten = 10 ** Math.floor(Math.log10(room) + 1e-9);
  const metres = ([5, 2].find((step) => step * ten <= room) ?? 1) * ten;
  const [size, unit] = UNITS.find(([size]) => metres > size * 0.99) ?? UNITS[UNITS.length - 1];
  return { width: metres / metresPerPixel, text: `${Math.round(metres / size)} ${unit}` };
}
