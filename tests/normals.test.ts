import { BoxGeometry, BufferAttribute, BufferGeometry, CylinderGeometry, SphereGeometry, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { roundOff } from '../src/engine/normals';

/** Un modelo como los que llegan: solo con sus puntos. */
const bare = (from: BufferGeometry) => {
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', from.getAttribute('position'));
  geometry.setIndex(from.getIndex());
  roundOff(geometry);
  const at = geometry.getAttribute('position');
  const normal = geometry.getAttribute('normal');
  return Array.from({ length: at.count }, (_, i) => ({ at: new Vector3().fromBufferAttribute(at, i), normal: new Vector3().fromBufferAttribute(normal as BufferAttribute, i) }));
};

describe('las curvas de los modelos', () => {
  it('una caja conserva sus aristas', () => {
    for (const { normal } of bare(new BoxGeometry(1, 2, 3))) expect(normal.length()).toBe(0);
  });

  it('una esfera se ve redonda, también donde se cierra', () => {
    for (const { at, normal } of bare(new SphereGeometry(2, 14, 9))) expect(normal.normalize().angleTo(at)).toBeLessThan(0.16);
  });

  it('un tronco es redondo por los lados y plano por el corte', () => {
    const points = bare(new CylinderGeometry(1, 1, 4, 10, 6));
    const sides = points.filter(({ normal }) => normal.length() > 0);
    expect(sides).toHaveLength(11 * 7);
    for (const { at, normal } of sides) expect(normal.normalize().angleTo(at.setY(0))).toBeLessThan(0.05);
  });

  it('un tejado sigue plano aunque tenga poca pendiente', () => {
    const roof = new BufferGeometry();
    // Dos aguas de 25 grados sobre una casa de paredes altas; la cumbrera va de este a oeste.
    const at = [-5, 3, 3, 5, 3, 3, 5, 4.4, 0, -5, 4.4, 0, 5, 3, -3, -5, 3, -3];
    roof.setAttribute('position', new BufferAttribute(new Float32Array(at), 3));
    roof.setIndex([0, 1, 2, 0, 2, 3, 3, 2, 4, 3, 4, 5]);
    const flat = roof.toNonIndexed();
    flat.setIndex(Array.from({ length: 12 }, (_, i) => i));
    for (const geometry of [roof, flat]) for (const { normal } of bare(geometry)) expect(normal.length()).toBe(0);
  });

  it('un punto partido por el color vale como uno', () => {
    const ball = new SphereGeometry(1, 12, 8).toNonIndexed();
    ball.setIndex(Array.from({ length: ball.getAttribute('position').count }, (_, i) => i));
    for (const { at, normal } of bare(ball)) if (Math.abs(at.y) < 0.8) expect(normal.normalize().angleTo(at)).toBeLessThan(0.1);
  });
});
