/** Lo que ocupa una maqueta: un cilindro alrededor de su centro, en metros. */
export interface Extent {
  /** Radio del disco. */
  radius: number;
  /** Radio y alturas de todo lo que se dibuja, también humo y nubes. */
  reach: number;
  low: number;
  high: number;
  /** Altura media del terreno. */
  ground: number;
}

export interface Limits {
  /** Lo más que se acerca la cámara a lo que mira. */
  closest: number;
  /** Hueco que deja con el suelo y las paredes. */
  gap: number;
  /** Tamaño que tiene que caber en la pantalla al alejarse del todo. */
  whole: number;
  /** Altura y radio de la bola de la que no sale lo que se mira. */
  middle: number;
  roam: number;
  /** Metros que recorre un vuelo largo. */
  pace: number;
  /** Lo que hay es tan alto que al arrastrar con dos dedos conviene subir, y no solo ir por el suelo. */
  climb: boolean;
}

/** Los límites salen del tamaño de la maqueta y de la pieza que se mira desde más cerca. */
export function limitsOf({ radius, low, high, ground }: Extent, nearest = Infinity): Limits {
  const tall = Math.max(0, high - ground);
  // También se mira lo que asoma en el corte o cuelga por debajo del disco.
  const foot = Math.min(low, ground);
  const rise = Math.max(0, high - foot);
  const closest = Math.min(radius * 0.058, nearest * 0.6);
  return {
    closest,
    gap: closest * 0.1,
    whole: Math.max(radius, tall * 0.75) * 1.12,
    middle: foot + rise / 2,
    roam: Math.hypot(radius, rise / 2),
    pace: Math.max(radius, tall) * 0.75,
    climb: tall > radius * 0.7,
  };
}

interface Point {
  x: number;
  y: number;
  z: number;
}

/**
 * Entre qué distancias se dibuja. La tarjeta reparte la precisión desde `near`: cuanto más lejos
 * empiece, menos parpadean las caras que casi se tocan. Desde fuera de la maqueta empieza justo antes
 * de ella; desde dentro, a medio camino de lo más cercano.
 */
export function clipOf(eye: Point, distance: number, { reach, low, high }: Extent, gap: number, nearest: () => number): [near: number, far: number] {
  const flat = Math.hypot(eye.x, eye.z);
  const out = Math.hypot(Math.max(0, flat - reach), Math.max(0, eye.y - high, low - eye.y));
  const near = out > gap ? Math.max(out * 0.9, Math.min(distance * 0.02, out)) : Math.min(distance * 0.02, nearest() * 0.45);
  const far = Math.hypot(flat + reach, Math.max(Math.abs(eye.y - low), Math.abs(eye.y - high)));
  return [Math.max(near, gap * 0.15), far * 1.02];
}
