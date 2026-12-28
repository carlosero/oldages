import { BufferAttribute, Vector3, type BufferGeometry } from 'three';

/** Coseno del ángulo entre dos caras a partir del que hay una arista: una caja la conserva; un tronco o un brazo, no. */
const EDGE = Math.cos((52 * Math.PI) / 180);
/** Y hasta el que dos caras se ven como una sola. */
const LEVEL = Math.cos((3 * Math.PI) / 180);
/** Parte de todo el modelo desde la que una cara es una pared o un tejado, no un trozo de algo redondo. */
const WALL = 0.025;
/** Una cara mucho más pequeña que su vecina es un chaflán, no la siguiente de una curva. */
const CHAMFER = 0.3;

/**
 * Da a cada punto la dirección media de las caras que lo tocan, para que lo redondo no enseñe sus caras planas.
 * Los modelos no la traen, y así pesan menos. Una cara es de algo redondo si es pequeña y se dobla un poco en sus tres
 * esquinas: un tejado solo se dobla en la cumbrera. Los puntos de las planas se quedan a cero, y la página dibuja la
 * cara tal cual. Dos puntos en el mismo sitio valen por uno aunque cambie el color.
 */
export function roundOff(geometry: BufferGeometry) {
  const index = geometry.getIndex();
  if (!index || geometry.hasAttribute('normal')) return;
  const position = geometry.getAttribute('position');
  const { count } = position;
  const at = new Float32Array(count * 3);
  let size = 0;
  for (let i = 0; i < count; i++) {
    at.set([position.getX(i), position.getY(i), position.getZ(i)], i * 3);
    size = Math.max(size, Math.abs(at[i * 3]), Math.abs(at[i * 3 + 1]), Math.abs(at[i * 3 + 2]));
  }

  const FINE = 30000; // casillas de la mitad del modelo: 2 veces eso cabe en 16 bits, y tres veces 16 bits, en un número
  const cell = (value: number) => Math.round((value / (size || 1)) * FINE) + FINE;
  const places = new Map<number, number>();
  const placeOf = new Uint32Array(count);
  for (let i = 0; i < count; i++) {
    const key = (cell(at[i * 3]) * 65536 + cell(at[i * 3 + 1])) * 65536 + cell(at[i * 3 + 2]);
    if (!places.has(key)) places.set(key, places.size);
    placeOf[i] = places.get(key)!;
  }

  // Hacia dónde mira cada cara, cuánto se abre en cada esquina y qué esquinas hay en cada sitio. Contando las caras por lo
  // que se abren, da igual cómo esté partida en triángulos la pared de un cilindro.
  const corners = index.count;
  const face = new Float32Array(corners);
  const open = new Float32Array(corners);
  const area = new Float32Array(corners / 3);
  const own = new Float32Array(count * 3);
  const first = new Uint32Array(places.size + 1);
  const [a, b, c, side, other, out] = Array.from({ length: 6 }, () => new Vector3());
  for (let t = 0; t < corners; t += 3) {
    const ring = [index.getX(t), index.getX(t + 1), index.getX(t + 2)];
    [a, b, c].forEach((point, n) => point.fromArray(at, ring[n] * 3));
    out.crossVectors(side.subVectors(b, a), other.subVectors(c, a));
    area[t / 3] = out.length();
    out.normalize().toArray(face, t);
    open[t] = side.angleTo(other);
    open[t + 1] = side.subVectors(a, b).angleTo(other.subVectors(c, b));
    open[t + 2] = Math.PI - open[t] - open[t + 1];
    ring.forEach((point, n) => {
      for (let axis = 0; axis < 3; axis++) own[point * 3 + axis] += face[t + axis] * open[t + n];
      first[placeOf[point] + 1]++;
    });
  }
  for (let p = 0; p < places.size; p++) first[p + 1] += first[p];
  const next = first.slice();
  const touching = new Uint32Array(corners);
  for (let corner = 0; corner < corners; corner++) touching[next[placeOf[index.getX(corner)]]++] = corner;

  // Qué caras son de algo redondo, y qué puntos son también de una plana.
  const total = area.reduce((sum, value) => sum + value, 0);
  const bends = (corner: number) => {
    const place = placeOf[index.getX(corner)];
    const least = area[Math.floor(corner / 3)] * CHAMFER;
    a.fromArray(face, corner - (corner % 3));
    for (let n = first[place]; n < first[place + 1]; n++) {
      const turn = b.fromArray(face, touching[n] - (touching[n] % 3)).dot(a);
      if (turn >= EDGE && turn < LEVEL && area[Math.floor(touching[n] / 3)] >= least) return true;
    }
    return false;
  };
  const round = Array.from(area, (value, t) => value < WALL * total && [0, 1, 2].every((n) => bends(t * 3 + n)));
  const flat = new Uint8Array(count);
  for (let corner = 0; corner < corners; corner++) if (!round[Math.floor(corner / 3)]) flat[index.getX(corner)] = 1;

  const normal = new Int8Array(count * 4);
  for (let i = 0; i < count; i++) {
    if (flat[i]) continue;
    const near = EDGE * a.fromArray(own, i * 3).length();
    out.set(0, 0, 0);
    for (let n = first[placeOf[i]]; n < first[placeOf[i] + 1]; n++) {
      const corner = touching[n];
      b.fromArray(face, corner - (corner % 3));
      if (round[Math.floor(corner / 3)] && b.dot(a) >= near) out.addScaledVector(b, open[corner]);
    }
    out.normalize().multiplyScalar(127).round().toArray(normal, i * 4);
  }
  geometry.setAttribute('normal', new BufferAttribute(normal, 4, true));
}
